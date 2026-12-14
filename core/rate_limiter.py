"""
rate_limiter.py — Dynamic Per-Plan & Per-User Sliding-Window Rate Limiter.
Reads plan RPM, per-second Burst RPS, and PDF/min caps from `billing_catalog`
(plus optional per-user overrides on `users`) with fast in-memory caching and
instant invalidation whenever Admin updates Catalog plans or user settings.
"""
from __future__ import annotations

import math
import re
import threading
import time
from collections import deque
from datetime import datetime
from typing import Any, Deque, Dict, Optional, Tuple

_LOCK = threading.Lock()
_CACHE_LOCK = threading.Lock()

_WINDOWS_RPM: Dict[str, Deque[float]] = {}
_WINDOWS_RPS: Dict[str, Deque[float]] = {}
_WINDOWS_PDF: Dict[str, Deque[float]] = {}
_LAST_SWEEP = 0.0

_CATALOG_CACHE: Dict[str, Dict[str, Any]] = {}
_CATALOG_CACHE_AT = 0.0
_CATALOG_TTL_SEC = 15.0

_BUILTIN_FALLBACK_PLANS: Dict[str, Dict[str, Any]] = {
    "free": {"id": "free", "name": "Developer Sandbox", "rate_limit_rpm": 30, "burst_rps": 2, "pdf_rpm": 3},
    "starter": {"id": "starter", "name": "Starter Plan", "rate_limit_rpm": 120, "burst_rps": 5, "pdf_rpm": 10},
    "growth": {"id": "growth", "name": "Growth Plan", "rate_limit_rpm": 300, "burst_rps": 15, "pdf_rpm": 25},
    "enterprise": {"id": "enterprise", "name": "Enterprise Scale", "rate_limit_rpm": 1000, "burst_rps": 40, "pdf_rpm": 60},
}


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
    base = "Unlimited req/min" if int(rpm or 0) <= 0 else f"{int(rpm):,} req/min"
    return base


def invalidate_rate_limit_cache() -> None:
    """Clears cached catalog rate limits immediately after an Admin edit."""
    global _CATALOG_CACHE_AT
    with _CACHE_LOCK:
        _CATALOG_CACHE_AT = 0.0


def reset_rate_limit_windows(api_key: Optional[str] = None) -> None:
    """Resets in-memory sliding windows (all keys or one specific api_key)."""
    with _LOCK:
        if api_key is None:
            _WINDOWS_RPM.clear()
            _WINDOWS_RPS.clear()
            _WINDOWS_PDF.clear()
        else:
            _WINDOWS_RPM.pop(api_key, None)
            _WINDOWS_RPS.pop(api_key, None)
            _WINDOWS_PDF.pop(api_key, None)


def _load_catalog_rate_map() -> Dict[str, Dict[str, Any]]:
    global _CATALOG_CACHE, _CATALOG_CACHE_AT
    now = time.monotonic()
    with _CACHE_LOCK:
        if _CATALOG_CACHE and (now - _CATALOG_CACHE_AT) < _CATALOG_TTL_SEC:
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


def _prune_deque(q: Deque[float], cutoff: float) -> None:
    while q and q[0] <= cutoff:
        q.popleft()


def _maybe_sweep(now: float) -> None:
    global _LAST_SWEEP
    if now - _LAST_SWEEP < 300.0:
        return
    _LAST_SWEEP = now
    for store, win in ((_WINDOWS_RPS, 2.0), (_WINDOWS_RPM, 65.0), (_WINDOWS_PDF, 65.0)):
        stale = [k for k, dq in store.items() if not dq or (now - dq[-1]) > win]
        for k in stale:
            store.pop(k, None)


def check_and_consume_rate_limit(api_key: str, user: Dict[str, Any], path: str) -> Dict[str, Any]:
    """
    Checks Burst RPS, API RPM, and heavy PDF/AI RPM for a user key.
    Only appends timestamps if all active windows allow the call.
    """
    cfg = resolve_user_rate_limits(user)
    rpm = cfg["rate_limit_rpm"]
    burst_rps = cfg["burst_rps"]
    pdf_rpm = cfg["pdf_rpm"]
    is_pdf = ("/pdf/" in path) or ("ai-12-month-prediction" in path)

    now = time.monotonic()

    with _LOCK:
        _maybe_sweep(now)
        q_rps = _WINDOWS_RPS.setdefault(api_key, deque())
        q_rpm = _WINDOWS_RPM.setdefault(api_key, deque())
        q_pdf = _WINDOWS_PDF.setdefault(api_key, deque())

        _prune_deque(q_rps, now - 1.0)
        _prune_deque(q_rpm, now - 60.0)
        _prune_deque(q_pdf, now - 60.0)

        if burst_rps > 0 and len(q_rps) >= burst_rps:
            retry_sec = max(1, int(math.ceil(1.0 - (now - q_rps[0]))))
            reset_rpm = max(1, int(math.ceil(60.0 - (now - q_rpm[0])))) if q_rpm else retry_sec
            rem_rpm = max(0, rpm - len(q_rpm)) if rpm > 0 else "unlimited"
            headers = {
                "X-RateLimit-Plan": cfg["plan_id"],
                "X-RateLimit-Limit": str(rpm) if rpm > 0 else "unlimited",
                "X-RateLimit-Remaining": str(rem_rpm),
                "X-RateLimit-Reset": str(reset_rpm),
                "Retry-After": str(retry_sec),
            }
            return {
                "allowed": False,
                "limit_type": "burst_rps",
                "limit_value": burst_rps,
                "retry_after": retry_sec,
                "headers": headers,
                **cfg,
            }

        if rpm > 0 and len(q_rpm) >= rpm:
            retry_sec = max(1, int(math.ceil(60.0 - (now - q_rpm[0]))))
            headers = {
                "X-RateLimit-Plan": cfg["plan_id"],
                "X-RateLimit-Limit": str(rpm),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(retry_sec),
                "Retry-After": str(retry_sec),
            }
            return {
                "allowed": False,
                "limit_type": "rpm",
                "limit_value": rpm,
                "retry_after": retry_sec,
                "headers": headers,
                **cfg,
            }

        if is_pdf and pdf_rpm > 0 and len(q_pdf) >= pdf_rpm:
            retry_sec = max(1, int(math.ceil(60.0 - (now - q_pdf[0]))))
            rem_rpm = max(0, rpm - len(q_rpm)) if rpm > 0 else "unlimited"
            headers = {
                "X-RateLimit-Plan": cfg["plan_id"],
                "X-RateLimit-Limit": str(rpm) if rpm > 0 else "unlimited",
                "X-RateLimit-Remaining": str(rem_rpm),
                "X-RateLimit-Reset": str(retry_sec),
                "X-RateLimit-PDF-Limit": str(pdf_rpm),
                "X-RateLimit-PDF-Remaining": "0",
                "Retry-After": str(retry_sec),
            }
            return {
                "allowed": False,
                "limit_type": "pdf_rpm",
                "limit_value": pdf_rpm,
                "retry_after": retry_sec,
                "headers": headers,
                **cfg,
            }

        # Request allowed — record usage in all applicable windows
        q_rps.append(now)
        q_rpm.append(now)
        if is_pdf:
            q_pdf.append(now)

        rem_rpm = max(0, rpm - len(q_rpm)) if rpm > 0 else "unlimited"
        reset_sec = max(1, int(math.ceil(60.0 - (now - q_rpm[0])))) if (rpm > 0 and q_rpm) else 0
        headers = {
            "X-RateLimit-Plan": cfg["plan_id"],
            "X-RateLimit-Limit": str(rpm) if rpm > 0 else "unlimited",
            "X-RateLimit-Remaining": str(rem_rpm),
            "X-RateLimit-Reset": str(reset_sec),
        }
        if is_pdf and pdf_rpm > 0:
            headers["X-RateLimit-PDF-Limit"] = str(pdf_rpm)
            headers["X-RateLimit-PDF-Remaining"] = str(max(0, pdf_rpm - len(q_pdf)))

        return {
            "allowed": True,
            "limit_type": "ok",
            "limit_value": rpm,
            "retry_after": 0,
            "headers": headers,
            **cfg,
        }
