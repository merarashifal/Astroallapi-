"""
admin_db.py — Unified Super Admin data layer for AstroAllAPI (users.db)
and the Chat & Voice SaaS module (chat_saas.db).
"""
from __future__ import annotations

import json
import os
import re
import secrets
import sqlite3
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from core.auth_db import _format_catalog_row, get_admin_emails, get_conn, is_admin_user
from core.email_service import send_abandoned_cart_email
from core.rate_limiter import (
    format_rate_limit_label,
    invalidate_rate_limit_cache,
    parse_rpm_from_label,
    reset_rate_limit_windows,
)


def get_chat_db_path() -> str:
    return os.getenv("CHAT_DB_PATH", "/opt/chat-astro-api/chat_saas.db").strip()


def _open_chat_conn() -> Optional[sqlite3.Connection]:
    p = get_chat_db_path()
    if not p or not Path(p).is_file():
        return None
    conn = sqlite3.connect(p, timeout=8.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


# ─── AstroAllAPI Overview ─────────────────────────────────────────────────────

def get_admin_overview() -> Dict[str, Any]:
    with get_conn() as conn:
        u_stats = conn.execute(
            """
            SELECT
                COUNT(*) AS total_users,
                SUM(CASE WHEN email_verified = 1 THEN 1 ELSE 0 END) AS verified_users,
                SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) AS active_users,
                SUM(CASE WHEN is_active = 0 AND email_verified = 1 THEN 1 ELSE 0 END) AS suspended_users,
                SUM(CASE WHEN COALESCE(plan_id, 'free') != 'free' THEN 1 ELSE 0 END) AS paid_plan_users,
                COALESCE(SUM(credit_balance), 0) AS total_credits_outstanding,
                COALESCE(SUM(request_count), 0) AS total_api_calls
            FROM users
            """
        ).fetchone()

        inv_stats = conn.execute(
            """
            SELECT
                COUNT(*) AS paid_invoices_count,
                COALESCE(SUM(total_amount), 0) AS total_revenue_inr,
                COALESCE(SUM(discount_amount), 0) AS total_discount_inr
            FROM invoices
            WHERE payment_status = 'PAID'
            """
        ).fetchone()

        abandoned_po = conn.execute(
            "SELECT COUNT(*) AS c, COALESCE(SUM(total_amount), 0) AS val FROM payment_orders WHERE status = 'CREATED'"
        ).fetchone()
        abandoned_ce = conn.execute(
            "SELECT COUNT(*) AS c FROM cart_events WHERE status IN ('OPEN', 'RECOVERED_SENT')"
        ).fetchone()
        active_coupons = conn.execute(
            "SELECT COUNT(*) AS c FROM discount_coupons WHERE active = 1"
        ).fetchone()

        recent_orders = [
            dict(r)
            for r in conn.execute(
                """
                SELECT po.id, po.user_id, po.gateway, po.gateway_order_id, po.gateway_payment_id,
                       po.item_title, po.total_amount, po.discount_amount, po.coupon_code,
                       po.credits_to_grant, po.status, po.created_at, po.paid_at,
                       u.email AS user_email, u.name AS user_name
                FROM payment_orders po
                LEFT JOIN users u ON u.id = po.user_id
                ORDER BY po.created_at DESC
                LIMIT 25
                """
            ).fetchall()
        ]
        recent_invoices = [
            dict(r)
            for r in conn.execute(
                """
                SELECT i.*, u.email AS user_email, u.name AS user_name
                FROM invoices i
                LEFT JOIN users u ON u.id = i.user_id
                ORDER BY i.created_at DESC
                LIMIT 25
                """
            ).fetchall()
        ]
        cutoff_24h = (datetime.now() - timedelta(hours=24)).isoformat()
        throttle_row = conn.execute(
            "SELECT COUNT(*) AS c FROM api_usage_logs WHERE status_code = 429 AND created_at >= ?",
            (cutoff_24h,),
        ).fetchone()
        top_throttled = [
            dict(r)
            for r in conn.execute(
                """
                SELECT l.user_id, u.email, u.name, u.plan_id, COUNT(*) AS hits_429,
                       MAX(l.created_at) AS last_hit_at
                FROM api_usage_logs l
                LEFT JOIN users u ON u.id = l.user_id
                WHERE l.status_code = 429 AND l.created_at >= ?
                GROUP BY l.user_id
                ORDER BY hits_429 DESC
                LIMIT 10
                """,
                (cutoff_24h,),
            ).fetchall()
        ]

    chat_ov = chat_admin_summary()
    return {
        "api": {
            "total_users": int(u_stats["total_users"] or 0),
            "verified_users": int(u_stats["verified_users"] or 0),
            "active_users": int(u_stats["active_users"] or 0),
            "suspended_users": int(u_stats["suspended_users"] or 0),
            "paid_plan_users": int(u_stats["paid_plan_users"] or 0),
            "total_credits_outstanding": round(float(u_stats["total_credits_outstanding"] or 0), 2),
            "total_api_calls": int(u_stats["total_api_calls"] or 0),
            "paid_invoices_count": int(inv_stats["paid_invoices_count"] or 0),
            "total_revenue_inr": round(float(inv_stats["total_revenue_inr"] or 0), 2),
            "total_discount_inr": round(float(inv_stats["total_discount_inr"] or 0), 2),
            "abandoned_orders_count": int(abandoned_po["c"] or 0),
            "abandoned_orders_value_inr": round(float(abandoned_po["val"] or 0), 2),
            "open_cart_intents_count": int(abandoned_ce["c"] or 0),
            "active_coupons_count": int(active_coupons["c"] or 0),
            "rate_limit_throttles_24h": int(throttle_row["c"] or 0) if throttle_row else 0,
        },
        "chat": chat_ov,
        "recent_orders": recent_orders,
        "recent_invoices": recent_invoices,
        "top_throttled_users": top_throttled,
    }


# ─── Users & Validity Management ──────────────────────────────────────────────

def admin_list_users(q: str = "", status_filter: str = "all", limit: int = 100) -> List[Dict[str, Any]]:
    clauses: List[str] = []
    params: List[Any] = []
    clean_q = (q or "").strip()
    if clean_q:
        like = f"%{clean_q}%"
        clauses.append("(email LIKE ? OR name LIKE ? OR id LIKE ? OR api_key LIKE ? OR company_name LIKE ?)")
        params.extend([like, like, like, like, like])

    sf = (status_filter or "all").lower()
    if sf == "verified":
        clauses.append("email_verified = 1")
    elif sf == "unverified":
        clauses.append("email_verified = 0")
    elif sf == "suspended":
        clauses.append("is_active = 0 AND email_verified = 1")
    elif sf == "paid":
        clauses.append("COALESCE(plan_id, 'free') != 'free'")

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    lim = max(1, min(int(limit or 100), 500))
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT id, email, name, company_name, api_key, auth_provider,
                   is_active, email_verified, plan_id, plan_expires_at,
                   credit_balance, monthly_quota, rate_limit_override_rpm, pdf_rpm_override,
                   request_count, created_at, last_seen
            FROM users
            {where}
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (*params, lim),
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        adm = is_admin_user(d)
        d["is_admin"] = adm
        d["unlimited_hits"] = adm
        out.append(d)
    return out


def admin_get_user_detail(user_id: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not row:
            return None
        user = dict(row)
        user.pop("password_hash", None)
        user["is_admin"] = is_admin_user(user)
        user["unlimited_hits"] = user["is_admin"]
        invoices = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM invoices WHERE user_id=? ORDER BY created_at DESC LIMIT 25",
                (user_id,),
            ).fetchall()
        ]
        ledger = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM ledger_entries WHERE user_id=? ORDER BY id DESC LIMIT 25",
                (user_id,),
            ).fetchall()
        ]
        orders = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM payment_orders WHERE user_id=? ORDER BY created_at DESC LIMIT 25",
                (user_id,),
            ).fetchall()
        ]
    return {"user": user, "invoices": invoices, "ledger": ledger, "orders": orders}


def admin_update_user(
    user_id: str,
    *,
    credit_delta: Optional[float] = None,
    set_credit_balance: Optional[float] = None,
    plan_id: Optional[str] = None,
    plan_expires_at: Optional[str] = None,
    extend_days: Optional[int] = None,
    monthly_quota: Optional[int] = None,
    rate_limit_override_rpm: Optional[int] = None,
    pdf_rpm_override: Optional[int] = None,
    clear_rate_overrides: bool = False,
    is_active: Optional[bool] = None,
    email_verified: Optional[bool] = None,
    note: str = "Admin balance & validity adjustment",
) -> Dict[str, Any]:
    now = datetime.now().isoformat()
    conn = get_conn()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not row:
            raise ValueError("User not found")

        curr_bal = float(row["credit_balance"] or 0.0)
        new_bal = curr_bal
        delta_applied = 0.0

        w_roll = max(0.0, float(row["wallet_rollover"] or 0.0))
        w_cyc = max(0.0, float(row["wallet_cycle"] or 0.0))
        w_aio = max(0.0, float(row["wallet_aio"] or 0.0))
        w_api = max(0.0, float(row["wallet_api_only"] or 0.0))
        w_pdf = max(0.0, float(row["wallet_pdf_only"] or 0.0))
        w_chat = max(0.0, float(row["wallet_chat_only"] or 0.0))
        cap_base = max(0.0, float(row["cap_budget_base"] or 0.0))

        if set_credit_balance is not None:
            new_bal = max(0.0, round(float(set_credit_balance), 2))
            delta_applied = round(new_bal - curr_bal, 2)
            w_roll = 0.0
            w_cyc = 0.0
            w_api = 0.0
            w_pdf = 0.0
            w_chat = 0.0
            w_aio = new_bal
            cap_base = new_bal
        elif credit_delta is not None and float(credit_delta) != 0.0:
            delta_applied = round(float(credit_delta), 2)
            if delta_applied > 0:
                w_aio = round(w_aio + delta_applied, 2)
                cap_base = round(cap_base + delta_applied, 2)
            else:
                rem = abs(delta_applied)
                for attr_name, val in (("w_aio", w_aio), ("w_cyc", w_cyc), ("w_roll", w_roll), ("w_api", w_api), ("w_pdf", w_pdf), ("w_chat", w_chat)):
                    take = min(rem, val)
                    rem = round(rem - take, 2)
                    if attr_name == "w_aio": w_aio = round(w_aio - take, 2)
                    elif attr_name == "w_cyc": w_cyc = round(w_cyc - take, 2)
                    elif attr_name == "w_roll": w_roll = round(w_roll - take, 2)
                    elif attr_name == "w_api": w_api = round(w_api - take, 2)
                    elif attr_name == "w_pdf": w_pdf = round(w_pdf - take, 2)
                    elif attr_name == "w_chat": w_chat = round(w_chat - take, 2)
            new_bal = max(0.0, round(w_roll + w_cyc + w_aio + w_api + w_pdf + w_chat, 2))

        new_plan_id = (plan_id.strip() if plan_id is not None else (row["plan_id"] or "free")) or "free"
        new_quota = int(monthly_quota) if monthly_quota is not None else int(row["monthly_quota"] or 500)
        new_active = (1 if is_active else 0) if is_active is not None else int(row["is_active"] or 0)
        new_verified = (1 if email_verified else 0) if email_verified is not None else int(row["email_verified"] or 0)

        new_exp = row["plan_expires_at"] or ""
        if plan_expires_at is not None:
            new_exp = plan_expires_at.strip()
        elif extend_days is not None and int(extend_days) != 0:
            base_dt = datetime.now()
            if new_exp:
                try:
                    parsed = datetime.strptime(new_exp[:10], "%Y-%m-%d")
                    if parsed > base_dt:
                        base_dt = parsed
                except ValueError:
                    pass
            new_exp = (base_dt + timedelta(days=int(extend_days))).strftime("%Y-%m-%d")

        new_rpm_ov = None if clear_rate_overrides else (
            max(0, int(rate_limit_override_rpm)) if rate_limit_override_rpm is not None else row["rate_limit_override_rpm"]
        )
        new_pdf_ov = None if clear_rate_overrides else (
            max(0, int(pdf_rpm_override)) if pdf_rpm_override is not None else row["pdf_rpm_override"]
        )

        conn.execute(
            """
            UPDATE users
            SET credit_balance=?, wallet_rollover=?, wallet_cycle=?, wallet_aio=?,
                wallet_api_only=?, wallet_pdf_only=?, wallet_chat_only=?, cap_budget_base=?, wallet_migrated=1,
                plan_id=?, plan_expires_at=?, monthly_quota=?,
                rate_limit_override_rpm=?, pdf_rpm_override=?, is_active=?, email_verified=?
            WHERE id=?
            """,
            (
                new_bal, w_roll, w_cyc, w_aio, w_api, w_pdf, w_chat, cap_base,
                new_plan_id, new_exp, new_quota, new_rpm_ov, new_pdf_ov, new_active, new_verified, user_id,
            ),
        )

        if delta_applied != 0.0:
            conn.execute(
                """
                INSERT INTO ledger_entries (user_id, entry_type, category, amount, balance_after, description, reference_id, created_at)
                VALUES (?, ?, 'ADMIN_ADJUST', ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    "CREDIT" if delta_applied > 0 else "DEBIT",
                    abs(delta_applied),
                    new_bal,
                    note.strip() or "Admin balance adjustment",
                    f"ADM-{secrets.token_hex(4).upper()}",
                    now,
                ),
            )

        conn.commit()
        if clear_rate_overrides or rate_limit_override_rpm is not None or pdf_rpm_override is not None:
            reset_rate_limit_windows(row["api_key"])
        invalidate_rate_limit_cache()
        updated = dict(conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone())
        updated.pop("password_hash", None)
        return updated
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ─── API Plans & Packs Catalog CRUD ───────────────────────────────────────────

def admin_list_catalog() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM billing_catalog ORDER BY kind ASC, sort_order ASC, price_inr ASC, id ASC"
        ).fetchall()
    return [_format_catalog_row(r) for r in rows]


def admin_upsert_catalog_item(
    *,
    item_id: Optional[str],
    kind: str,
    product_scope: str = "api",
    name: str,
    price_inr: float,
    credits: int,
    chat_credits: int = 0,
    monthly_quota: int = 0,
    validity_days: int = 30,
    rate_limit: str = "",
    rate_limit_rpm: Optional[int] = None,
    burst_rps: int = 0,
    pdf_rpm: int = 0,
    quota_api_credits: Optional[int] = None,
    quota_pdf_credits: Optional[int] = None,
    quota_chat_text_credits: Optional[int] = None,
    quota_chat_voice_credits: Optional[int] = None,
    razorpay_plan_id: str = "",
    badge: str = "",
    features: Optional[List[str]] = None,
    popular: bool = False,
    active: bool = True,
    sort_order: int = 50,
) -> Dict[str, Any]:
    from core.pricing_engine import compute_default_product_quotas, get_pricing_variables

    clean_kind = (kind or "pack").strip().lower()
    if clean_kind not in ("plan", "pack"):
        raise ValueError("Item kind must be 'plan' or 'pack'.")
    clean_scope = (product_scope or "combined").strip().lower()
    if clean_scope not in ("api", "api_only", "pdf_only", "chat", "chat_only", "combined", "all_in_one"):
        raise ValueError("product_scope must be 'combined', 'api_only', 'pdf_only', 'chat_only', 'api', or 'chat'.")
    clean_name = (name or "").strip()
    if not clean_name:
        raise ValueError("Item name is required.")

    slug_base = re.sub(r"[^a-z0-9]+", "_", clean_name.lower()).strip("_") or clean_kind
    cid = (item_id or "").strip().lower() or f"{clean_kind}_{slug_base}_{secrets.token_hex(2)}"
    now = datetime.now().isoformat()
    feat_json = json.dumps([f.strip() for f in (features or []) if f and f.strip()])
    clean_rate_label = (rate_limit or "").strip()
    eff_rpm = max(0, int(rate_limit_rpm)) if rate_limit_rpm is not None else parse_rpm_from_label(clean_rate_label)
    eff_burst = max(0, int(burst_rps or 0))
    eff_pdf_rpm = max(0, int(pdf_rpm or 0))
    clean_rzp_plan = (razorpay_plan_id or "").strip()
    if not clean_rate_label and (clean_kind == "plan" or eff_rpm > 0):
        clean_rate_label = format_rate_limit_label(eff_rpm, eff_burst, eff_pdf_rpm)

    eff_credits = max(0, int(credits))
    eff_chat_credits = max(0, int(chat_credits or 0))
    pvars = get_pricing_variables(apply_due=False)
    defaults = compute_default_product_quotas(eff_credits or eff_chat_credits, clean_scope, pvars)
    q_api = max(0, int(quota_api_credits)) if quota_api_credits is not None else defaults["quota_api_credits"]
    q_pdf = max(0, int(quota_pdf_credits)) if quota_pdf_credits is not None else defaults["quota_pdf_credits"]
    q_ctxt = max(0, int(quota_chat_text_credits)) if quota_chat_text_credits is not None else defaults["quota_chat_text_credits"]
    q_cvoice = max(0, int(quota_chat_voice_credits)) if quota_chat_voice_credits is not None else defaults["quota_chat_voice_credits"]

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO billing_catalog (
                id, kind, product_scope, name, price_inr, credits, chat_credits, monthly_quota, validity_days,
                rate_limit, rate_limit_rpm, burst_rps, pdf_rpm,
                quota_api_credits, quota_pdf_credits, quota_chat_text_credits, quota_chat_voice_credits,
                razorpay_plan_id, badge, features_json, popular, active, sort_order, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                kind=excluded.kind,
                product_scope=excluded.product_scope,
                name=excluded.name,
                price_inr=excluded.price_inr,
                credits=excluded.credits,
                chat_credits=excluded.chat_credits,
                monthly_quota=excluded.monthly_quota,
                validity_days=excluded.validity_days,
                rate_limit=excluded.rate_limit,
                rate_limit_rpm=excluded.rate_limit_rpm,
                burst_rps=excluded.burst_rps,
                pdf_rpm=excluded.pdf_rpm,
                quota_api_credits=excluded.quota_api_credits,
                quota_pdf_credits=excluded.quota_pdf_credits,
                quota_chat_text_credits=excluded.quota_chat_text_credits,
                quota_chat_voice_credits=excluded.quota_chat_voice_credits,
                razorpay_plan_id=excluded.razorpay_plan_id,
                badge=excluded.badge,
                features_json=excluded.features_json,
                popular=excluded.popular,
                active=excluded.active,
                sort_order=excluded.sort_order,
                updated_at=excluded.updated_at
            """,
            (
                cid,
                clean_kind,
                clean_scope,
                clean_name,
                max(0.0, float(price_inr)),
                eff_credits,
                eff_chat_credits,
                max(0, int(monthly_quota)),
                max(0, int(validity_days)),
                clean_rate_label,
                eff_rpm,
                eff_burst,
                eff_pdf_rpm,
                q_api,
                q_pdf,
                q_ctxt,
                q_cvoice,
                clean_rzp_plan,
                (badge or "").strip(),
                feat_json,
                1 if popular else 0,
                1 if active else 0,
                int(sort_order),
                now,
            ),
        )
        conn.commit()
        invalidate_rate_limit_cache()
        return _format_catalog_row(conn.execute("SELECT * FROM billing_catalog WHERE id=?", (cid,)).fetchone())


def admin_delete_catalog_item(item_id: str) -> bool:
    cid = (item_id or "").strip()
    if cid == "free":
        raise ValueError("The base 'free' sandbox tier cannot be deleted.")
    with get_conn() as conn:
        res = conn.execute("DELETE FROM billing_catalog WHERE id=?", (cid,))
        conn.commit()
        invalidate_rate_limit_cache()
        return res.rowcount > 0


# ─── Discount Coupons CRUD ────────────────────────────────────────────────────

def _format_coupon(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["active"] = bool(d.get("active"))
    return d


def admin_list_coupons() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM discount_coupons ORDER BY created_at DESC").fetchall()
    return [_format_coupon(r) for r in rows]


def admin_upsert_coupon(
    *,
    coupon_id: Optional[str] = None,
    code: str,
    description: str = "",
    scope: str = "all",
    discount_type: str = "percent",
    discount_value: float,
    max_discount_inr: float = 0.0,
    min_order_inr: float = 0.0,
    applicable_items: str = "",
    max_uses: int = 0,
    per_user_limit: int = 1,
    expires_at: str = "",
    active: bool = True,
) -> Dict[str, Any]:
    clean_code = re.sub(r"[^A-Z0-9_-]", "", (code or "").strip().upper())
    if len(clean_code) < 3:
        raise ValueError("Coupon code must be at least 3 alphanumeric characters.")
    clean_scope = (scope or "all").strip().lower()
    if clean_scope not in ("all", "api", "chat"):
        raise ValueError("Scope must be 'all', 'api', or 'chat'.")
    clean_type = (discount_type or "percent").strip().lower()
    if clean_type not in ("percent", "flat"):
        raise ValueError("Discount type must be 'percent' or 'flat'.")
    val = float(discount_value)
    if val <= 0:
        raise ValueError("Discount value must be greater than 0.")
    if clean_type == "percent" and val > 100:
        raise ValueError("Percentage discount cannot exceed 100%.")

    now = datetime.now().isoformat()
    cid = (coupon_id or "").strip() or f"cpn_{uuid.uuid4().hex[:12]}"
    with get_conn() as conn:
        dup = conn.execute(
            "SELECT id FROM discount_coupons WHERE code=? AND id!=?",
            (clean_code, cid),
        ).fetchone()
        if dup:
            raise ValueError(f"Coupon code '{clean_code}' already exists.")

        conn.execute(
            """
            INSERT INTO discount_coupons (
                id, code, description, scope, discount_type, discount_value,
                max_discount_inr, min_order_inr, applicable_items, max_uses,
                per_user_limit, times_used, expires_at, active, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                code=excluded.code,
                description=excluded.description,
                scope=excluded.scope,
                discount_type=excluded.discount_type,
                discount_value=excluded.discount_value,
                max_discount_inr=excluded.max_discount_inr,
                min_order_inr=excluded.min_order_inr,
                applicable_items=excluded.applicable_items,
                max_uses=excluded.max_uses,
                per_user_limit=excluded.per_user_limit,
                expires_at=excluded.expires_at,
                active=excluded.active,
                updated_at=excluded.updated_at
            """,
            (
                cid,
                clean_code,
                (description or "").strip(),
                clean_scope,
                clean_type,
                round(val, 2),
                max(0.0, float(max_discount_inr or 0.0)),
                max(0.0, float(min_order_inr or 0.0)),
                ",".join([x.strip() for x in (applicable_items or "").split(",") if x.strip()]),
                max(0, int(max_uses or 0)),
                max(0, int(per_user_limit if per_user_limit is not None else 1)),
                (expires_at or "").strip(),
                1 if active else 0,
                now,
                now,
            ),
        )
        conn.commit()
        return _format_coupon(conn.execute("SELECT * FROM discount_coupons WHERE id=?", (cid,)).fetchone())


def admin_delete_coupon(coupon_id: str) -> bool:
    with get_conn() as conn:
        res = conn.execute("DELETE FROM discount_coupons WHERE id=?", ((coupon_id or "").strip(),))
        conn.commit()
        return res.rowcount > 0


# ─── Abandoned Carts & Checkout Recovery ──────────────────────────────────────

def _parse_age_minutes(iso_ts: str, now_dt: datetime) -> int:
    try:
        dt = datetime.fromisoformat(iso_ts)
        return max(0, int((now_dt - dt).total_seconds() // 60))
    except Exception:
        return 0


def admin_list_abandoned_carts(min_age_minutes: int = 0, include_dismissed: bool = False) -> List[Dict[str, Any]]:
    now_dt = datetime.now()
    items: List[Dict[str, Any]] = []
    with get_conn() as conn:
        po_statuses = ("'CREATED'", "'ABANDONED_DISMISSED'") if include_dismissed else ("'CREATED'",)
        po_rows = conn.execute(
            f"""
            SELECT po.id, po.user_id, po.gateway_order_id, po.pack_id, po.plan_id,
                   po.item_title, po.total_amount, po.coupon_code, po.status,
                   po.recovery_sent_at, po.recovery_count, po.created_at,
                   u.email, u.name
            FROM payment_orders po
            LEFT JOIN users u ON u.id = po.user_id
            WHERE po.status IN ({','.join(po_statuses)})
            ORDER BY po.created_at DESC
            LIMIT 200
            """
        ).fetchall()

        po_user_latest_ts: Dict[str, str] = {}
        for r in po_rows:
            age_m = _parse_age_minutes(r["created_at"], now_dt)
            if age_m < min_age_minutes:
                continue
            uid = r["user_id"]
            if uid not in po_user_latest_ts:
                po_user_latest_ts[uid] = r["created_at"]
            items.append(
                {
                    "cart_ref": f"po:{r['id']}",
                    "source": "razorpay_order",
                    "user_id": uid,
                    "email": r["email"] or "",
                    "name": r["name"] or "",
                    "product_area": "api",
                    "item_id": r["plan_id"] or r["pack_id"] or "",
                    "item_title": r["item_title"],
                    "amount_inr": round(float(r["total_amount"] or 0.0), 2),
                    "coupon_code": r["coupon_code"] or "",
                    "status": r["status"],
                    "recovery_sent_at": r["recovery_sent_at"] or "",
                    "recovery_count": int(r["recovery_count"] or 0),
                    "created_at": r["created_at"],
                    "age_minutes": age_m,
                    "gateway_order_id": r["gateway_order_id"],
                }
            )

        ce_statuses = ("'OPEN'", "'RECOVERED_SENT'", "'DISMISSED'") if include_dismissed else ("'OPEN'", "'RECOVERED_SENT'")
        ce_rows = conn.execute(
            f"""
            SELECT ce.*, u.email, u.name
            FROM cart_events ce
            LEFT JOIN users u ON u.id = ce.user_id
            WHERE ce.status IN ({','.join(ce_statuses)})
            ORDER BY ce.updated_at DESC
            LIMIT 200
            """
        ).fetchall()
        for r in ce_rows:
            if r["user_id"] in po_user_latest_ts and r["status"] != "DISMISSED":
                continue
            age_m = _parse_age_minutes(r["updated_at"] or r["created_at"], now_dt)
            if age_m < min_age_minutes:
                continue
            items.append(
                {
                    "cart_ref": f"ce:{r['id']}",
                    "source": "cart_intent",
                    "user_id": r["user_id"],
                    "email": r["email"] or "",
                    "name": r["name"] or "",
                    "product_area": r["product_area"] or "api",
                    "item_id": r["item_id"] or "",
                    "item_title": r["item_title"] or r["item_id"] or "Prepaid Credits",
                    "amount_inr": round(float(r["amount_inr"] or 0.0), 2),
                    "coupon_code": r["coupon_code"] or "",
                    "status": r["status"],
                    "recovery_sent_at": r["recovery_sent_at"] or "",
                    "recovery_count": int(r["recovery_count"] or 0),
                    "created_at": r["updated_at"] or r["created_at"],
                    "age_minutes": age_m,
                    "gateway_order_id": "",
                }
            )

    items.sort(key=lambda x: x["created_at"], reverse=True)
    return items


def _parse_cart_ref(cart_ref: str) -> Tuple[str, str]:
    if ":" not in (cart_ref or ""):
        raise ValueError("Invalid cart reference.")
    prefix, raw_id = cart_ref.split(":", 1)
    if prefix not in ("po", "ce") or not raw_id.strip():
        raise ValueError("Invalid cart reference.")
    return prefix, raw_id.strip()


def admin_send_cart_recovery(
    cart_ref: str,
    *,
    recovery_coupon: str = "",
    base_url: str = "https://astroallapi.com",
) -> Dict[str, Any]:
    prefix, raw_id = _parse_cart_ref(cart_ref)
    now = datetime.now().isoformat()
    clean_cpn = (recovery_coupon or "").strip().upper()

    with get_conn() as conn:
        if prefix == "po":
            row = conn.execute(
                """
                SELECT po.id, po.user_id, po.item_title, po.total_amount, po.status, u.email, u.name
                FROM payment_orders po
                LEFT JOIN users u ON u.id = po.user_id
                WHERE po.id=?
                """,
                (raw_id,),
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT ce.id, ce.user_id, ce.item_title, ce.amount_inr AS total_amount, ce.status, u.email, u.name
                FROM cart_events ce
                LEFT JOIN users u ON u.id = ce.user_id
                WHERE ce.id=?
                """,
                (raw_id,),
            ).fetchone()

        if not row:
            raise ValueError("Cart or checkout order not found.")
        email = (row["email"] or "").strip()
        if not email:
            raise ValueError("User does not have an email address on file.")

        checkout_url = f"{base_url.rstrip('/')}/accounts?tab=recharge"
        if clean_cpn:
            checkout_url += f"&coupon={clean_cpn}"

        res = send_abandoned_cart_email(
            email,
            item_title=row["item_title"] or "AstroAllAPI Credits",
            amount_inr=float(row["total_amount"] or 0.0),
            checkout_url=checkout_url,
            coupon_code=clean_cpn,
            name=row["name"] or "",
        )
        if not res.get("sent"):
            raise RuntimeError(res.get("error") or "Failed to send recovery email.")

        if prefix == "po":
            conn.execute(
                "UPDATE payment_orders SET recovery_sent_at=?, recovery_count = COALESCE(recovery_count, 0) + 1 WHERE id=?",
                (now, raw_id),
            )
        else:
            conn.execute(
                """
                UPDATE cart_events
                SET status='RECOVERED_SENT', recovery_sent_at=?, recovery_count = COALESCE(recovery_count, 0) + 1, updated_at=?
                WHERE id=?
                """,
                (now, now, raw_id),
            )
        conn.commit()
        return {"sent": True, "to": email, "cart_ref": cart_ref, "coupon_code": clean_cpn}


def admin_dismiss_cart(cart_ref: str) -> bool:
    prefix, raw_id = _parse_cart_ref(cart_ref)
    now = datetime.now().isoformat()
    with get_conn() as conn:
        if prefix == "po":
            res = conn.execute("UPDATE payment_orders SET status='ABANDONED_DISMISSED' WHERE id=?", (raw_id,))
        else:
            res = conn.execute("UPDATE cart_events SET status='DISMISSED', updated_at=? WHERE id=?", (now, raw_id))
        conn.commit()
        return res.rowcount > 0


# ─── Chat & Voice SaaS Module Bridge (chat_saas.db) ───────────────────────────

def chat_admin_summary() -> Dict[str, Any]:
    conn = _open_chat_conn()
    if conn is None:
        return {"connected": False, "db_path": get_chat_db_path()}
    try:
        t_stats = conn.execute(
            """
            SELECT
                COUNT(*) AS total_tenants,
                SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) AS active_tenants,
                COALESCE(SUM(cumulative_credits), 0) AS total_chat_credits
            FROM tenants
            """
        ).fetchone()
        packs_c = conn.execute("SELECT COUNT(*) AS c FROM platform_packs").fetchone()["c"]
        matrix_c = conn.execute("SELECT COUNT(*) AS c FROM consumption_matrix").fetchone()["c"]
        return {
            "connected": True,
            "db_path": get_chat_db_path(),
            "total_tenants": int(t_stats["total_tenants"] or 0),
            "active_tenants": int(t_stats["active_tenants"] or 0),
            "total_chat_credits": int(t_stats["total_chat_credits"] or 0),
            "packs_count": int(packs_c or 0),
            "matrix_count": int(matrix_c or 0),
        }
    except Exception as exc:
        return {"connected": False, "db_path": get_chat_db_path(), "error": str(exc)}
    finally:
        conn.close()


def chat_admin_full_data(q: str = "") -> Dict[str, Any]:
    conn = _open_chat_conn()
    if conn is None:
        return {
            "connected": False,
            "db_path": get_chat_db_path(),
            "matrix": [],
            "packs": [],
            "tenants": [],
            "ledger": [],
        }
    try:
        matrix = [
            dict(r) for r in conn.execute("SELECT * FROM consumption_matrix ORDER BY action_key ASC").fetchall()
        ]
        packs = [
            {**dict(r), "active": bool(r["active"])}
            for r in conn.execute("SELECT * FROM platform_packs ORDER BY sort_order ASC, price_inr ASC").fetchall()
        ]
        clean_q = (q or "").strip()
        if clean_q:
            like = f"%{clean_q}%"
            t_rows = conn.execute(
                """
                SELECT id, sso_user_id, email, name, company_name, kundli_provider,
                       cumulative_credits, credits_expires_at, is_active, created_at, updated_at
                FROM tenants
                WHERE email LIKE ? OR name LIKE ? OR id LIKE ? OR company_name LIKE ?
                ORDER BY created_at DESC LIMIT 100
                """,
                (like, like, like, like),
            ).fetchall()
        else:
            t_rows = conn.execute(
                """
                SELECT id, sso_user_id, email, name, company_name, kundli_provider,
                       cumulative_credits, credits_expires_at, is_active, created_at, updated_at
                FROM tenants ORDER BY created_at DESC LIMIT 100
                """
            ).fetchall()
        tenants = [{**dict(r), "is_active": bool(r["is_active"])} for r in t_rows]
        ledger = [
            dict(r)
            for r in conn.execute(
                """
                SELECT l.*, t.email AS tenant_email
                FROM platform_ledger l
                LEFT JOIN tenants t ON t.id = l.tenant_id
                ORDER BY l.created_at DESC LIMIT 30
                """
            ).fetchall()
        ]
        return {
            "connected": True,
            "db_path": get_chat_db_path(),
            "matrix": matrix,
            "packs": packs,
            "tenants": tenants,
            "ledger": ledger,
        }
    finally:
        conn.close()


def chat_upsert_pack(
    *,
    pack_id: Optional[str],
    name: str,
    credits: int,
    price_inr: float,
    price_usd: float,
    validity_days: int = 365,
    badge: str = "",
    active: bool = True,
    sort_order: int = 10,
) -> Dict[str, Any]:
    conn = _open_chat_conn()
    if conn is None:
        raise RuntimeError("Chat database is not accessible on this host.")
    clean_name = (name or "").strip()
    if not clean_name:
        raise ValueError("Pack name is required.")
    pid = (pack_id or "").strip() or f"pack_{re.sub(r'[^a-z0-9]+', '_', clean_name.lower()).strip('_')}_{secrets.token_hex(2)}"
    now = datetime.now().isoformat()
    try:
        conn.execute(
            """
            INSERT INTO platform_packs (id, name, credits, price_inr, price_usd, validity_days, badge, active, sort_order, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name=excluded.name,
                credits=excluded.credits,
                price_inr=excluded.price_inr,
                price_usd=excluded.price_usd,
                validity_days=excluded.validity_days,
                badge=excluded.badge,
                active=excluded.active,
                sort_order=excluded.sort_order
            """,
            (
                pid,
                clean_name,
                max(1, int(credits)),
                max(0.0, float(price_inr)),
                max(0.0, float(price_usd)),
                max(1, int(validity_days)),
                (badge or "").strip(),
                1 if active else 0,
                int(sort_order),
                now,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM platform_packs WHERE id=?", (pid,)).fetchone()
        return {**dict(row), "active": bool(row["active"])}
    finally:
        conn.close()


def chat_delete_pack(pack_id: str) -> bool:
    conn = _open_chat_conn()
    if conn is None:
        raise RuntimeError("Chat database is not accessible on this host.")
    try:
        res = conn.execute("DELETE FROM platform_packs WHERE id=?", ((pack_id or "").strip(),))
        conn.commit()
        return res.rowcount > 0
    finally:
        conn.close()


def chat_update_matrix(items: List[Dict[str, Any]], updated_by: str = "unified-admin") -> List[Dict[str, Any]]:
    conn = _open_chat_conn()
    if conn is None:
        raise RuntimeError("Chat database is not accessible on this host.")
    now = datetime.now().isoformat()
    try:
        for it in items:
            key = (it.get("action_key") or "").strip()
            if not key:
                continue
            cost = max(0, int(it.get("credits_cost", 1)))
            label = (it.get("label") or key).strip()
            conn.execute(
                "UPDATE consumption_matrix SET credits_cost=?, label=?, updated_at=?, updated_by=? WHERE action_key=?",
                (cost, label, now, updated_by, key),
            )
        conn.commit()
        return [dict(r) for r in conn.execute("SELECT * FROM consumption_matrix ORDER BY action_key ASC").fetchall()]
    finally:
        conn.close()


def chat_update_tenant(
    tenant_id: str,
    *,
    credits_delta: Optional[int] = None,
    set_credits: Optional[int] = None,
    credits_expires_at: Optional[str] = None,
    extend_days: Optional[int] = None,
    is_active: Optional[bool] = None,
    kundli_provider: Optional[str] = None,
    note: str = "Unified Admin adjustment",
) -> Dict[str, Any]:
    conn = _open_chat_conn()
    if conn is None:
        raise RuntimeError("Chat database is not accessible on this host.")
    now = datetime.now().isoformat()
    try:
        conn.execute("BEGIN IMMEDIATE")
        t = conn.execute("SELECT * FROM tenants WHERE id=?", (tenant_id,)).fetchone()
        if not t:
            raise ValueError("Chat tenant not found.")

        curr = int(t["cumulative_credits"] or 0)
        new_bal = curr
        delta_applied = 0
        if set_credits is not None:
            new_bal = max(0, int(set_credits))
            delta_applied = new_bal - curr
        elif credits_delta is not None and int(credits_delta) != 0:
            delta_applied = int(credits_delta)
            new_bal = max(0, curr + delta_applied)

        new_exp = t["credits_expires_at"] or ""
        if credits_expires_at is not None:
            new_exp = credits_expires_at.strip()
        elif extend_days is not None and int(extend_days) != 0:
            base_dt = datetime.now()
            if new_exp:
                try:
                    parsed = datetime.fromisoformat(new_exp)
                    if parsed > base_dt:
                        base_dt = parsed
                except ValueError:
                    pass
            new_exp = (base_dt + timedelta(days=int(extend_days))).isoformat()

        new_active = (1 if is_active else 0) if is_active is not None else int(t["is_active"] or 0)
        new_provider = (kundli_provider or t["kundli_provider"] or "astroallapi").strip().lower()
        if new_provider not in ("astroallapi", "vedicastroapi"):
            raise ValueError("kundli_provider must be 'astroallapi' or 'vedicastroapi'.")

        conn.execute(
            """
            UPDATE tenants
            SET cumulative_credits=?, credits_expires_at=?, is_active=?, kundli_provider=?, updated_at=?
            WHERE id=?
            """,
            (new_bal, new_exp, new_active, new_provider, now, tenant_id),
        )
        if delta_applied != 0:
            conn.execute(
                """
                INSERT INTO platform_ledger (
                    id, tenant_id, entry_type, action_key, credits_delta, balance_after,
                    unit_rate_used, note, created_at
                ) VALUES (?, ?, ?, 'admin_adjust', ?, ?, 0, ?, ?)
                """,
                (
                    f"ldg_{secrets.token_hex(8)}",
                    tenant_id,
                    "credit" if delta_applied > 0 else "debit",
                    delta_applied,
                    new_bal,
                    note.strip() or "Unified Admin adjustment",
                    now,
                ),
            )
        conn.commit()
        updated = dict(conn.execute("SELECT * FROM tenants WHERE id=?", (tenant_id,)).fetchone())
        updated["is_active"] = bool(updated["is_active"])
        return updated
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ─── Billing Sequence & MeraRashifal Merge Settings ───────────────────────────

def admin_get_billing_settings() -> Dict[str, str]:
    from core.auth_db import get_billing_settings
    return get_billing_settings()


def admin_update_billing_settings(updates: Dict[str, Any]) -> Dict[str, str]:
    from core.auth_db import get_billing_settings, validate_ga_measurement_id

    allowed = {
        "invoice_prefix",
        "invoice_next_seq",
        "seller_name",
        "seller_subtitle",
        "seller_email",
        "seller_gstin",
        "seller_address",
        "bill_mode_note",
        "ga_measurement_id",
    }
    now = datetime.now().isoformat()
    with get_conn() as conn:
        for k, val in (updates or {}).items():
            if k not in allowed or val is None:
                continue
            v = str(val).strip()
            if k == "invoice_next_seq":
                try:
                    v = str(max(1, int(v)))
                except ValueError:
                    raise ValueError("Next sequence number must be a positive integer.")
            if k == "invoice_prefix" and not v:
                raise ValueError("Invoice prefix cannot be empty.")
            if k == "ga_measurement_id":
                v = validate_ga_measurement_id(v)
            conn.execute(
                """
                INSERT INTO billing_settings (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
                """,
                (k, v, now),
            )
        conn.commit()
    return get_billing_settings()


def admin_set_invoice_external_bill(invoice_id: str, external_bill_no: str) -> Dict[str, Any]:
    with get_conn() as conn:
        res = conn.execute(
            "UPDATE invoices SET external_bill_no=? WHERE id=?",
            ((external_bill_no or "").strip(), invoice_id.strip()),
        )
        conn.commit()
        if res.rowcount == 0:
            raise ValueError("Invoice not found.")
        return dict(conn.execute("SELECT * FROM invoices WHERE id=?", (invoice_id.strip(),)).fetchone())


def admin_export_invoices_rows() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT i.*, u.email AS account_email, u.name AS account_name
            FROM invoices i
            LEFT JOIN users u ON u.id = i.user_id
            ORDER BY i.created_at DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]

