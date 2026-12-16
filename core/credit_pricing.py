"""
credit_pricing.py — Configurable Per-Endpoint & Global Default Credit Metering.
Stores global defaults (`default_api_credits=3`, `default_pdf_credits=10`) in
`billing_settings` and per-endpoint overrides in `endpoint_credit_pricing` with
fast thread-safe in-memory caching and instant Admin invalidation.
"""
from __future__ import annotations

import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

DEFAULT_API_CREDITS = 2.0
DEFAULT_PDF_CREDITS = 100.0

_CACHE_LOCK = threading.Lock()
_CACHE_AT = 0.0
_CACHE_VERSION_SEEN = -1
_CACHE_TTL_SEC = 10.0
_CACHE_DEFAULTS: Dict[str, float] = {
    "default_api_credits": DEFAULT_API_CREDITS,
    "default_pdf_credits": DEFAULT_PDF_CREDITS,
}
_CACHE_OVERRIDES: Dict[str, float] = {}


def normalize_credit_path(raw_path: str) -> str:
    """Normalizes /v3-json/..., /v1/..., or /api/v1/... to canonical path like /pdf/palmistry."""
    p = "/" + (raw_path or "").strip().lstrip("/")
    for pref in ("/v3-json", "/api/v1", "/v1"):
        if p == pref:
            return "/"
        if p.startswith(pref + "/"):
            p = p[len(pref):]
            break
    if len(p) > 1 and p.endswith("/"):
        p = p.rstrip("/")
    return p


def is_pdf_or_heavy_path(norm_path: str) -> bool:
    p = normalize_credit_path(norm_path)
    return p.startswith("/pdf/") or "/pdf/" in p or "ai-12-month-prediction" in p


def invalidate_credit_pricing_cache() -> None:
    global _CACHE_AT, _CACHE_VERSION_SEEN
    with _CACHE_LOCK:
        _CACHE_AT = 0.0
        _CACHE_VERSION_SEEN = -1
    try:
        from core.rate_limiter import bump_meta_version
        bump_meta_version("credit_ver")
    except Exception:
        pass


def _load_pricing_cache() -> None:
    global _CACHE_AT, _CACHE_VERSION_SEEN, _CACHE_DEFAULTS, _CACHE_OVERRIDES
    try:
        from core.pricing_engine import maybe_apply_due_schedules
        maybe_apply_due_schedules()
    except Exception:
        pass
    now = time.monotonic()
    cur_ver = 1
    try:
        from core.rate_limiter import get_meta_version
        cur_ver = get_meta_version("credit_ver")
    except Exception:
        pass
    with _CACHE_LOCK:
        if _CACHE_AT > 0 and cur_ver == _CACHE_VERSION_SEEN and (now - _CACHE_AT) < _CACHE_TTL_SEC:
            return

    api_def = DEFAULT_API_CREDITS
    pdf_def = DEFAULT_PDF_CREDITS
    overrides: Dict[str, float] = {}
    try:
        from core.auth_db import get_conn

        with get_conn() as conn:
            rows = conn.execute(
                "SELECT key, value FROM billing_settings WHERE key IN ('default_api_credits', 'default_pdf_credits')"
            ).fetchall()
            for r in rows:
                if r["key"] == "default_api_credits":
                    api_def = max(0.0, float(r["value"]))
                elif r["key"] == "default_pdf_credits":
                    pdf_def = max(0.0, float(r["value"]))
            ov_rows = conn.execute(
                "SELECT endpoint_path, credits_cost FROM endpoint_credit_pricing"
            ).fetchall()
            for r in ov_rows:
                np = normalize_credit_path(r["endpoint_path"])
                overrides[np] = max(0.0, float(r["credits_cost"]))
    except Exception:
        pass

    with _CACHE_LOCK:
        _CACHE_DEFAULTS = {
            "default_api_credits": api_def,
            "default_pdf_credits": pdf_def,
        }
        _CACHE_OVERRIDES = overrides
        _CACHE_AT = now
        _CACHE_VERSION_SEEN = cur_ver


def get_credit_defaults() -> Dict[str, Any]:
    _load_pricing_cache()
    with _CACHE_LOCK:
        api_v = _CACHE_DEFAULTS["default_api_credits"]
        pdf_v = _CACHE_DEFAULTS["default_pdf_credits"]
    return {
        "default_api_credits": int(api_v) if float(api_v).is_integer() else round(api_v, 2),
        "default_pdf_credits": int(pdf_v) if float(pdf_v).is_integer() else round(pdf_v, 2),
    }


def get_endpoint_credit_cost(raw_path: str) -> float:
    _load_pricing_cache()
    norm = normalize_credit_path(raw_path)
    with _CACHE_LOCK:
        if norm in _CACHE_OVERRIDES:
            return float(_CACHE_OVERRIDES[norm])
        if is_pdf_or_heavy_path(norm):
            return float(_CACHE_DEFAULTS["default_pdf_credits"])
        return float(_CACHE_DEFAULTS["default_api_credits"])


def save_credit_pricing_config(
    *,
    default_api_credits: Optional[float] = None,
    default_pdf_credits: Optional[float] = None,
    overrides: Optional[List[Dict[str, Any]]] = None,
    updated_by: str = "",
) -> Dict[str, Any]:
    from core.auth_db import get_conn

    now = datetime.now().isoformat()
    with get_conn() as conn:
        if default_api_credits is not None:
            val_a = max(0.0, round(float(default_api_credits), 2))
            sval_a = str(int(val_a) if val_a.is_integer() else val_a)
            for k_api in ("default_api_credits", "credit_cost_other_api"):
                conn.execute(
                    """
                    INSERT INTO billing_settings (key, value, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
                    """,
                    (k_api, sval_a, now),
                )
        if default_pdf_credits is not None:
            val_p = max(0.0, round(float(default_pdf_credits), 2))
            sval_p = str(int(val_p) if val_p.is_integer() else val_p)
            for k_pdf in ("default_pdf_credits", "credit_cost_pdf"):
                conn.execute(
                    """
                    INSERT INTO billing_settings (key, value, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
                    """,
                    (k_pdf, sval_p, now),
                )
        if overrides:
            for item in overrides:
                ep = normalize_credit_path(str(item.get("endpoint_path") or ""))
                if not ep or ep == "/":
                    continue
                if item.get("reset_to_default"):
                    conn.execute("DELETE FROM endpoint_credit_pricing WHERE endpoint_path=?", (ep,))
                else:
                    cost = max(0.0, round(float(item.get("credits_cost", 0.0)), 2))
                    cat = str(item.get("category") or ("PDF Reports" if is_pdf_or_heavy_path(ep) else "API"))[:60]
                    lbl = str(item.get("label") or "")[:120]
                    conn.execute(
                        """
                        INSERT INTO endpoint_credit_pricing (endpoint_path, category, label, credits_cost, updated_at, updated_by)
                        VALUES (?, ?, ?, ?, ?, ?)
                        ON CONFLICT(endpoint_path) DO UPDATE SET
                            category=excluded.category,
                            label=excluded.label,
                            credits_cost=excluded.credits_cost,
                            updated_at=excluded.updated_at,
                            updated_by=excluded.updated_by
                        """,
                        (ep, cat, lbl, cost, now, (updated_by or "")[:120]),
                    )
        conn.commit()
    invalidate_credit_pricing_cache()
    return get_credit_defaults()


def list_admin_credit_pricing(app: Any) -> Dict[str, Any]:
    """Lists global defaults + every active API & PDF endpoint with custom override status."""
    from core.portal_builder import CATEGORY_ORDER, _humanize_endpoint_name

    _load_pricing_cache()
    defs = get_credit_defaults()
    with _CACHE_LOCK:
        ov_map = dict(_CACHE_OVERRIDES)

    seen: Dict[str, Dict[str, Any]] = {}
    openapi = app.openapi() if app is not None else {}
    for raw_path, methods in sorted((openapi.get("paths") or {}).items()):
        if not raw_path.startswith("/v1/"):
            continue
        clean_path = normalize_credit_path(raw_path)
        for method, details in methods.items():
            m_up = method.upper()
            if m_up not in ("GET", "POST"):
                continue
            tags = details.get("tags") or ["Utilities"]
            tag = tags[0] if tags else "Utilities"
            if tag in ("Documentation", "System"):
                continue
            is_pdf = is_pdf_or_heavy_path(clean_path)
            default_cost = defs["default_pdf_credits"] if is_pdf else defs["default_api_credits"]
            is_custom = clean_path in ov_map
            eff_cost = ov_map[clean_path] if is_custom else default_cost
            eff_clean = int(eff_cost) if float(eff_cost).is_integer() else round(float(eff_cost), 2)
            def_clean = int(default_cost) if float(default_cost).is_integer() else round(float(default_cost), 2)
            label = _humanize_endpoint_name(clean_path, details.get("summary") or "")
            if clean_path not in seen:
                seen[clean_path] = {
                    "endpoint_path": clean_path,
                    "methods": [m_up],
                    "category": tag,
                    "label": label,
                    "is_pdf": is_pdf,
                    "default_credits": def_clean,
                    "credits_cost": eff_clean,
                    "is_custom": is_custom,
                }
            elif m_up not in seen[clean_path]["methods"]:
                seen[clean_path]["methods"].append(m_up)

    # Also include any manual overrides saved for paths not present in OpenAPI
    for ep, cost in ov_map.items():
        if ep not in seen:
            is_pdf = is_pdf_or_heavy_path(ep)
            def_c = defs["default_pdf_credits"] if is_pdf else defs["default_api_credits"]
            eff_clean = int(cost) if float(cost).is_integer() else round(float(cost), 2)
            seen[ep] = {
                "endpoint_path": ep,
                "methods": ["GET"],
                "category": "PDF Reports" if is_pdf else "Custom",
                "label": ep.strip("/").split("/")[-1].replace("-", " ").title(),
                "is_pdf": is_pdf,
                "default_credits": def_c,
                "credits_cost": eff_clean,
                "is_custom": True,
            }

    order_idx = {c: i for i, c in enumerate(CATEGORY_ORDER)}
    endpoints = sorted(
        seen.values(),
        key=lambda x: (order_idx.get(x["category"], 999), x["endpoint_path"]),
    )
    categories = [c for c in CATEGORY_ORDER if any(e["category"] == c for e in endpoints)]
    return {
        "defaults": defs,
        "categories": categories,
        "endpoints": endpoints,
        "custom_count": sum(1 for e in endpoints if e["is_custom"]),
        "total_endpoints": len(endpoints),
    }
