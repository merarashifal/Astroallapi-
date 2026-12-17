"""
rate_limiter.py — Shared Cross-Worker Sliding-Window Rate Limiter.
Uses SQLite WAL (`rate_limit_state.sqlite`) so multi-worker Gunicorn deployments
share exact 1x Burst RPS, API RPM, and PDF RPM counters with immediate cache
invalidation across every worker when Admin edits Catalog plans or user overrides.
"""
from __future__ import annotations

import math
import os
import re
import sqlite3
import threading
import time
from datetime import datetime
from typing import Any, Dict, Optional

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
RL_DB_PATH = os.path.join(BASE_DIR, "rate_limit_state.sqlite")

_LOCAL_LOCK = threading.Lock()
_CACHE_LOCK = threading.Lock()

_CATALOG_CACHE: Dict[str, Dict[str, Any]] = {}
_CATALOG_CACHE_AT = 0.0
_CATALOG_VERSION_SEEN = -1
_CATALOG_TTL_SEC = 10.0

_LAST_SWEEP = 0.0
_SCHEMA_READY = False

_BUILTIN_FALLBACK_PLANS: Dict[str, Dict[str, Any]] = {
    "free": {"id": "free", "name": "Developer Sandbox", "rate_limit_rpm": 30, "burst_rps": 2, "pdf_rpm": 3},
    "starter": {"id": "starter", "name": "Starter Plan", "rate_limit_rpm": 120, "burst_rps": 5, "pdf_rpm": 10},
    "growth": {"id": "growth", "name": "Growth Plan", "rate_limit_rpm": 300, "burst_rps": 15, "pdf_rpm": 25},
    "enterprise": {"id": "enterprise", "name": "Enterprise Scale", "rate_limit_rpm": 1000, "burst_rps": 40, "pdf_rpm": 60},
}


def _rl_conn() -> sqlite3.Connection:
    global _SCHEMA_READY
    conn = sqlite3.connect(RL_DB_PATH, timeout=15.0, isolation_level=None, check_same_thread=False)
    conn.execute("PRAGMA busy_timeout=15000")
    conn.execute("PRAGMA temp_store=MEMORY")
    if not _SCHEMA_READY:
        with _LOCAL_LOCK:
            if not _SCHEMA_READY:
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute("PRAGMA synchronous=NORMAL")
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS rl_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        bucket TEXT NOT NULL,
                        ident TEXT NOT NULL,
                        ts REAL NOT NULL
                    )
                    """
                )
                conn.execute("CREATE INDEX IF NOT EXISTS idx_rl_bucket_ident_ts ON rl_events(bucket, ident, ts)")
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS rl_meta (
                        k TEXT PRIMARY KEY,
                        v INTEGER NOT NULL DEFAULT 1
                    )
                    """
                )
                conn.execute("INSERT OR IGNORE INTO rl_meta(k, v) VALUES ('catalog_ver', 1)")
                conn.execute("INSERT OR IGNORE INTO rl_meta(k, v) VALUES ('credit_ver', 1)")
                _SCHEMA_READY = True
    return conn


def get_meta_version(key: str) -> int:
    try:
        conn = _rl_conn()
        try:
            row = conn.execute("SELECT v FROM rl_meta WHERE k=?", (key,)).fetchone()
            return int(row[0]) if row else 1
        finally:
            conn.close()
    except Exception:
        return 1


def bump_meta_version(key: str) -> None:
    try:
        conn = _rl_conn()
        try:
            conn.execute(
                "INSERT INTO rl_meta(k, v) VALUES (?, 2) ON CONFLICT(k) DO UPDATE SET v = v + 1",
                (key,),
            )
        finally:
            conn.close()
    except Exception:
        pass


def parse_rpm_from_label(label: str) -> int:
    """Extracts integer RPM from display strings like '1,000 req/min' or '300'."""
    txt = (label or "").strip().lower()
    if not txt or "unlimited" in txt or "∞" in txt:
        return 0
    cleaned = txt.replace(",", "")
    m = re.search(r"(\d+)", cleaned)
    return max(0, int(m.group(1))) if m else 0


def format_rate_limit_label(rpm: int, burst_rps: int = 0, pdf_rpm: int = 0) -> str:
    """Formats a crisp human-readable rate limit label when admin leaves text blank."""
    return "Unlimited req/min" if int(rpm or 0) <= 0 else f"{int(rpm):,} req/min"


def invalidate_rate_limit_cache() -> None:
    """Clears local AND cross-worker catalog caches immediately after an Admin edit."""
    global _CATALOG_CACHE_AT, _CATALOG_VERSION_SEEN
    with _CACHE_LOCK:
        _CATALOG_CACHE_AT = 0.0
        _CATALOG_VERSION_SEEN = -1
    bump_meta_version("catalog_ver")


def reset_rate_limit_windows(api_key: Optional[str] = None) -> None:
    """Resets shared sliding windows across workers (all keys or one specific key)."""
    try:
        conn = _rl_conn()
        try:
            if api_key is None:
                conn.execute("DELETE FROM rl_events")
            else:
                conn.execute("DELETE FROM rl_events WHERE ident=?", (api_key,))
        finally:
            conn.close()
    except Exception:
        pass


def _load_catalog_rate_map() -> Dict[str, Dict[str, Any]]:
    global _CATALOG_CACHE, _CATALOG_CACHE_AT, _CATALOG_VERSION_SEEN
    now = time.monotonic()
    cur_ver = get_meta_version("catalog_ver")
    with _CACHE_LOCK:
        if _CATALOG_CACHE and cur_ver == _CATALOG_VERSION_SEEN and (now - _CATALOG_CACHE_AT) < _CATALOG_TTL_SEC:
            return _CATALOG_CACHE

    loaded: Dict[str, Dict[str, Any]] = dict(_BUILTIN_FALLBACK_PLANS)
    try:
        from core.auth_db import get_conn

        with get_conn() as conn:
            rows = conn.execute(
                "SELECT id, name, rate_limit, rate_limit_rpm, burst_rps, pdf_rpm FROM billing_catalog"
            ).fetchall()
        for r in rows:
            pid = (r["id"] or "").strip()
            if not pid:
                continue
            rpm = int(r["rate_limit_rpm"] if r["rate_limit_rpm"] is not None else parse_rpm_from_label(r["rate_limit"] or ""))
            loaded[pid] = {
                "id": pid,
                "name": r["name"] or pid,
                "rate_limit": r["rate_limit"] or "",
                "rate_limit_rpm": max(0, rpm),
                "burst_rps": max(0, int(r["burst_rps"] or 0)),
                "pdf_rpm": max(0, int(r["pdf_rpm"] or 0)),
            }
    except Exception:
        pass

    with _CACHE_LOCK:
        _CATALOG_CACHE = loaded
        _CATALOG_CACHE_AT = now
        _CATALOG_VERSION_SEEN = cur_ver
    return loaded


def resolve_user_rate_limits(user: Dict[str, Any]) -> Dict[str, Any]:
    """Resolves active plan ID, expiry downgrade to 'free', and user-specific overrides."""
    raw_plan_id = (user.get("plan_id") or "free").strip() or "free"
    exp_str = (user.get("plan_expires_at") or "").strip()
    plan_expired = False
    if raw_plan_id != "free" and exp_str:
        today_str = datetime.now().strftime("%Y-%m-%d")
        if exp_str[:10] < today_str:
            plan_expired = True

    effective_plan_id = "free" if plan_expired else raw_plan_id
    catalog = _load_catalog_rate_map()
    plan_cfg = catalog.get(effective_plan_id) or catalog.get("free") or _BUILTIN_FALLBACK_PLANS["free"]

    rpm = int(plan_cfg.get("rate_limit_rpm", 0) or 0)
    burst_rps = int(plan_cfg.get("burst_rps", 0) or 0)
    pdf_rpm = int(plan_cfg.get("pdf_rpm", 0) or 0)

    # Also honor active Top-Up Pack rate limits (if user has no paid plan or pack grants higher limits)
    topup_id = (user.get("active_topup_pack_id") or "").strip()
    if topup_id and topup_id in catalog:
        tcfg = catalog[topup_id]
        rpm = max(rpm, int(tcfg.get("rate_limit_rpm", 0) or 0))
        burst_rps = max(burst_rps, int(tcfg.get("burst_rps", 0) or 0))
        pdf_rpm = max(pdf_rpm, int(tcfg.get("pdf_rpm", 0) or 0))

    user_rpm_ov = user.get("rate_limit_override_rpm")
    if user_rpm_ov is not None and str(user_rpm_ov).strip() != "":
        rpm = max(0, int(user_rpm_ov))

    user_pdf_ov = user.get("pdf_rpm_override")
    if user_pdf_ov is not None and str(user_pdf_ov).strip() != "":
        pdf_rpm = max(0, int(user_pdf_ov))

    return {
        "plan_id": effective_plan_id,
        "plan_name": str(plan_cfg.get("name") or effective_plan_id),
        "plan_expired": plan_expired,
        "rate_limit_rpm": rpm,
        "burst_rps": burst_rps,
        "pdf_rpm": pdf_rpm,
        "has_custom_override": (user_rpm_ov is not None or user_pdf_ov is not None),
    }


def _maybe_sweep_old(conn: sqlite3.Connection, now_wall: float) -> None:
    global _LAST_SWEEP
    if now_wall - _LAST_SWEEP < 180.0:
        return
    _LAST_SWEEP = now_wall
    conn.execute("DELETE FROM rl_events WHERE ts < ?", (now_wall - 120.0,))


def check_and_consume_rate_limit(api_key: str, user: Dict[str, Any], path: str) -> Dict[str, Any]:
    """
    Cross-worker atomic sliding-window rate check (Per-Plan Burst/API/PDF + Server-Wide Global Stops).
    Only inserts event timestamps when BOTH plan limits and global server ceilings allow the request.
    """
    cfg = resolve_user_rate_limits(user)
    rpm = cfg["rate_limit_rpm"]
    burst_rps = cfg["burst_rps"]
    pdf_rpm = cfg["pdf_rpm"]
    is_pdf = ("/pdf/" in path) or ("ai-12-month-prediction" in path)
    now = time.time()

    g_rpm = 1500
    g_rps = 50
    g_pdf = 24
    try:
        from core.pricing_engine import get_pricing_variables
        pv = get_pricing_variables(apply_due=False)
        g_rpm = max(0, int(pv.get("global_max_api_rpm", 1500) or 0))
        g_rps = max(0, int(pv.get("global_max_burst_rps", 50) or 0))
        g_pdf = max(0, int(pv.get("global_max_pdf_rpm", 24) or 0))
    except Exception:
        pass

    conn = _rl_conn()
    try:
        conn.execute("BEGIN IMMEDIATE")
        _maybe_sweep_old(conn, now)

        # Clean expired window events for this key
        conn.execute("DELETE FROM rl_events WHERE ident=? AND bucket='rps' AND ts <= ?", (api_key, now - 1.0))
        conn.execute("DELETE FROM rl_events WHERE ident=? AND bucket IN ('rpm','pdf') AND ts <= ?", (api_key, now - 60.0))

        # Clean expired global server-wide events
        if g_rps > 0 or g_rpm > 0 or (is_pdf and g_pdf > 0):
            conn.execute("DELETE FROM rl_events WHERE ident='__GLOBAL__' AND bucket='g_rps' AND ts <= ?", (now - 1.0,))
            conn.execute("DELETE FROM rl_events WHERE ident='__GLOBAL__' AND bucket IN ('g_rpm','g_pdf') AND ts <= ?", (now - 60.0,))

        rps_rows = conn.execute(
            "SELECT ts FROM rl_events WHERE bucket='rps' AND ident=? ORDER BY ts ASC", (api_key,)
        ).fetchall()
        rpm_rows = conn.execute(
            "SELECT ts FROM rl_events WHERE bucket='rpm' AND ident=? ORDER BY ts ASC", (api_key,)
        ).fetchall()
        pdf_rows = (
            conn.execute("SELECT ts FROM rl_events WHERE bucket='pdf' AND ident=? ORDER BY ts ASC", (api_key,)).fetchall()
            if is_pdf
            else []
        )

        cnt_rps = len(rps_rows)
        cnt_rpm = len(rpm_rows)
        cnt_pdf = len(pdf_rows)

        if burst_rps > 0 and cnt_rps >= burst_rps:
            retry_sec = max(1, int(math.ceil(1.0 - (now - float(rps_rows[0][0])))))
            reset_rpm = max(1, int(math.ceil(60.0 - (now - float(rpm_rows[0][0]))))) if rpm_rows else retry_sec
            rem_rpm = max(0, rpm - cnt_rpm) if rpm > 0 else "unlimited"
            conn.execute("COMMIT")
            return {
                "allowed": False,
                "limit_type": "burst_rps",
                "limit_value": burst_rps,
                "retry_after": retry_sec,
                "headers": {
                    "X-RateLimit-Plan": cfg["plan_id"],
                    "X-RateLimit-Limit": str(rpm) if rpm > 0 else "unlimited",
                    "X-RateLimit-Remaining": str(rem_rpm),
                    "X-RateLimit-Reset": str(reset_rpm),
                    "Retry-After": str(retry_sec),
                },
                **cfg,
            }

        if rpm > 0 and cnt_rpm >= rpm:
            retry_sec = max(1, int(math.ceil(60.0 - (now - float(rpm_rows[0][0])))))
            conn.execute("COMMIT")
            return {
                "allowed": False,
                "limit_type": "rpm",
                "limit_value": rpm,
                "retry_after": retry_sec,
                "headers": {
                    "X-RateLimit-Plan": cfg["plan_id"],
                    "X-RateLimit-Limit": str(rpm),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(retry_sec),
                    "Retry-After": str(retry_sec),
                },
                **cfg,
            }

        if is_pdf and pdf_rpm > 0 and cnt_pdf >= pdf_rpm:
            retry_sec = max(1, int(math.ceil(60.0 - (now - float(pdf_rows[0][0])))))
            rem_rpm = max(0, rpm - cnt_rpm) if rpm > 0 else "unlimited"
            conn.execute("COMMIT")
            return {
                "allowed": False,
                "limit_type": "pdf_rpm",
                "limit_value": pdf_rpm,
                "retry_after": retry_sec,
                "headers": {
                    "X-RateLimit-Plan": cfg["plan_id"],
                    "X-RateLimit-Limit": str(rpm) if rpm > 0 else "unlimited",
                    "X-RateLimit-Remaining": str(rem_rpm),
                    "X-RateLimit-Reset": str(retry_sec),
                    "X-RateLimit-PDF-Limit": str(pdf_rpm),
                    "X-RateLimit-PDF-Remaining": "0",
                    "Retry-After": str(retry_sec),
                },
                **cfg,
            }

        # Layer 2: Server-Wide Aggregate Capacity Guardrails (protects host from multi-tenant overload)
        if g_rps > 0:
            g_rps_rows = conn.execute(
                "SELECT ts FROM rl_events WHERE bucket='g_rps' AND ident='__GLOBAL__' ORDER BY ts ASC"
            ).fetchall()
            if len(g_rps_rows) >= g_rps:
                retry_sec = max(1, int(math.ceil(1.0 - (now - float(g_rps_rows[0][0])))))
                rem_rpm = max(0, rpm - cnt_rpm) if rpm > 0 else "unlimited"
                conn.execute("COMMIT")
                return {
                    "allowed": False,
                    "global_stop": True,
                    "limit_type": "global_burst_rps",
                    "limit_value": g_rps,
                    "retry_after": retry_sec,
                    "headers": {
                        "X-RateLimit-Plan": cfg["plan_id"],
                        "X-RateLimit-Limit": str(rpm) if rpm > 0 else "unlimited",
                        "X-RateLimit-Remaining": str(rem_rpm),
                        "X-RateLimit-Reset": str(retry_sec),
                        "X-Server-Capacity-Guard": "global_burst_rps",
                        "Retry-After": str(retry_sec),
                    },
                    **cfg,
                }

        if g_rpm > 0:
            g_rpm_rows = conn.execute(
                "SELECT ts FROM rl_events WHERE bucket='g_rpm' AND ident='__GLOBAL__' ORDER BY ts ASC"
            ).fetchall()
            if len(g_rpm_rows) >= g_rpm:
                retry_sec = max(1, int(math.ceil(60.0 - (now - float(g_rpm_rows[0][0])))))
                rem_rpm = max(0, rpm - cnt_rpm) if rpm > 0 else "unlimited"
                conn.execute("COMMIT")
                return {
                    "allowed": False,
                    "global_stop": True,
                    "limit_type": "global_api_rpm",
                    "limit_value": g_rpm,
                    "retry_after": retry_sec,
                    "headers": {
                        "X-RateLimit-Plan": cfg["plan_id"],
                        "X-RateLimit-Limit": str(rpm) if rpm > 0 else "unlimited",
                        "X-RateLimit-Remaining": str(rem_rpm),
                        "X-RateLimit-Reset": str(retry_sec),
                        "X-Server-Capacity-Guard": "global_api_rpm",
                        "Retry-After": str(retry_sec),
                    },
                    **cfg,
                }

        if is_pdf and g_pdf > 0:
            g_pdf_rows = conn.execute(
                "SELECT ts FROM rl_events WHERE bucket='g_pdf' AND ident='__GLOBAL__' ORDER BY ts ASC"
            ).fetchall()
            if len(g_pdf_rows) >= g_pdf:
                retry_sec = max(1, int(math.ceil(60.0 - (now - float(g_pdf_rows[0][0])))))
                rem_rpm = max(0, rpm - cnt_rpm) if rpm > 0 else "unlimited"
                conn.execute("COMMIT")
                return {
                    "allowed": False,
                    "global_stop": True,
                    "limit_type": "global_pdf_rpm",
                    "limit_value": g_pdf,
                    "retry_after": retry_sec,
                    "headers": {
                        "X-RateLimit-Plan": cfg["plan_id"],
                        "X-RateLimit-Limit": str(rpm) if rpm > 0 else "unlimited",
                        "X-RateLimit-Remaining": str(rem_rpm),
                        "X-RateLimit-Reset": str(retry_sec),
                        "X-Server-Capacity-Guard": "global_pdf_rpm",
                        "Retry-After": str(retry_sec),
                    },
                    **cfg,
                }

        # Record hits atomically across active plan & global windows
        if burst_rps > 0:
            conn.execute("INSERT INTO rl_events(bucket, ident, ts) VALUES ('rps', ?, ?)", (api_key, now))
        if rpm > 0:
            conn.execute("INSERT INTO rl_events(bucket, ident, ts) VALUES ('rpm', ?, ?)", (api_key, now))
        if is_pdf and pdf_rpm > 0:
            conn.execute("INSERT INTO rl_events(bucket, ident, ts) VALUES ('pdf', ?, ?)", (api_key, now))
        if g_rps > 0:
            conn.execute("INSERT INTO rl_events(bucket, ident, ts) VALUES ('g_rps', '__GLOBAL__', ?)", (now,))
        if g_rpm > 0:
            conn.execute("INSERT INTO rl_events(bucket, ident, ts) VALUES ('g_rpm', '__GLOBAL__', ?)", (now,))
        if is_pdf and g_pdf > 0:
            conn.execute("INSERT INTO rl_events(bucket, ident, ts) VALUES ('g_pdf', '__GLOBAL__', ?)", (now,))
        conn.execute("COMMIT")

        new_rpm_cnt = cnt_rpm + (1 if rpm > 0 else 0)
        rem_rpm = max(0, rpm - new_rpm_cnt) if rpm > 0 else "unlimited"
        oldest_rpm = float(rpm_rows[0][0]) if rpm_rows else now
        reset_sec = max(1, int(math.ceil(60.0 - (now - oldest_rpm)))) if rpm > 0 else 0
        headers = {
            "X-RateLimit-Plan": cfg["plan_id"],
            "X-RateLimit-Limit": str(rpm) if rpm > 0 else "unlimited",
            "X-RateLimit-Remaining": str(rem_rpm),
            "X-RateLimit-Reset": str(reset_sec),
        }
        if is_pdf and pdf_rpm > 0:
            headers["X-RateLimit-PDF-Limit"] = str(pdf_rpm)
            headers["X-RateLimit-PDF-Remaining"] = str(max(0, pdf_rpm - (cnt_pdf + 1)))

        return {
            "allowed": True,
            "limit_type": "ok",
            "limit_value": rpm,
            "retry_after": 0,
            "headers": headers,
            **cfg,
        }
    except Exception:
        try:
            conn.execute("ROLLBACK")
        except Exception:
            pass
        return {
            "allowed": True,
            "limit_type": "ok",
            "limit_value": rpm,
            "retry_after": 0,
            "headers": {
                "X-RateLimit-Plan": cfg["plan_id"],
                "X-RateLimit-Limit": str(rpm) if rpm > 0 else "unlimited",
                "X-RateLimit-Remaining": "unlimited" if rpm <= 0 else str(rpm),
                "X-RateLimit-Reset": "0",
            },
            **cfg,
        }
    finally:
        conn.close()


def check_public_rate_limit(bucket: str, identifier: str, limit: int, window_sec: int = 60) -> Optional[int]:
    """
    Lightweight cross-worker sliding-window limiter for public auth/form endpoints.
    Returns None if allowed, or retry_after_seconds (int >= 1) if blocked.
    """
    if limit <= 0 or not identifier:
        return None
    now = time.time()
    cutoff = now - float(window_sec)
    bname = f"pub:{bucket}"
    conn = _rl_conn()
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("DELETE FROM rl_events WHERE bucket=? AND ident=? AND ts <= ?", (bname, identifier, cutoff))
        rows = conn.execute(
            "SELECT ts FROM rl_events WHERE bucket=? AND ident=? ORDER BY ts ASC", (bname, identifier)
        ).fetchall()
        if len(rows) >= limit:
            retry_after = max(1, int(math.ceil(float(window_sec) - (now - float(rows[0][0])))))
            conn.execute("COMMIT")
            return retry_after
        conn.execute("INSERT INTO rl_events(bucket, ident, ts) VALUES (?, ?, ?)", (bname, identifier, now))
        conn.execute("COMMIT")
        return None
    except Exception:
        try:
            conn.execute("ROLLBACK")
        except Exception:
            pass
        return None
    finally:
        conn.close()
