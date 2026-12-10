"""
dpdp.py — Digital Personal Data Protection (DPDP Act, 2023 — India) compliance
module for AstroAllAPI (MeraRashifal Technologies).

Provides:
- Itemized consent ledger (`dpdp_consents`) per DPDP Section 5 & Section 6
- Section 13 Grievance Redressal store (`dpdp_grievances`)
- Section 14 Nominee registration columns on `users`
- Section 11 Data Access & Portability export bundle
- Section 12 Right to Erasure / Account Anonymization (preserving statutory
  tax/GST invoice obligations while purging personal identifiers & keys)
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import os
import secrets
from typing import Any, Dict, List, Optional

from core.auth_db import DB_PATH, _ensure_column, get_conn

DPDP_NOTICE_VERSION = "2026-12-v1"

GRIEVANCE_OFFICER = {
    "name": "Tushar Singhal",
    "designation": "Grievance Officer",
    "organization": "MeraRashifal Technologies",
    "email": "support@astroallapi.com",
    "response_sla": "Acknowledgement within 48 hours; statutory resolution within 90 days (DPDP Act Section 13).",
    "escalation_authority": "Data Protection Board of India (upon exhaustion of Grievance Officer redressal).",
}

DPDP_PURPOSES: Dict[str, Dict[str, Any]] = {
    "core_account_billing": {
        "label": "Account Authentication, API Keys & Statutory Billing",
        "required": True,
        "description": "Email/OAuth verification, ask_ API key issuance, Razorpay checkout, and MeraRashifal Technologies billing invoices.",
        "data_categories": ["Name", "Email address", "Mobile number (E.164)", "Country/State/Postal billing address", "Company/GSTIN (optional)"],
        "retention": "Active account lifetime; tax invoices retained up to 8 years under Indian tax law.",
    },
    "ephemeral_astrology_api": {
        "label": "Astronomical Calculation Processing",
        "required": True,
        "description": "In-memory calculation of birth date, time, and coordinates passed in /v3-json API queries.",
        "data_categories": ["Query parameters (dob, tob, lat, lon, tz, lang)"],
        "retention": "Processed transiently in RAM; only aggregate endpoint telemetry (status, latency, credit delta) is logged.",
    },
    "terms_and_privacy_acceptance": {
        "label": "Terms & Conditions and Privacy Policy Agreement",
        "required": True,
        "description": "Explicit acceptance of AstroAllAPI / MeraRashifal Technologies Terms & Conditions (/terms) and Privacy Policy (/privacy) at sign-in or sign-up.",
        "data_categories": ["Consent timestamp", "Notice version", "Source channel", "IP & User-Agent audit trail"],
        "retention": "Active account lifetime + statutory compliance audit log.",
    },
    "age_18_plus_confirmation": {
        "label": "Adult Eligibility Confirmation (18+ Years)",
        "required": True,
        "description": "Confirmation that the registering account holder is 18 years or older (DPDP Act Section 9 compliance).",
        "data_categories": ["Account holder declaration timestamp"],
        "retention": "Account lifetime + anonymized compliance proof.",
    },
    "recovery_and_product_updates": {
        "label": "Checkout Recovery Reminders & Platform Notices",
        "required": False,
        "description": "Optional reminders for incomplete checkouts and API changelog notices (withdrawable anytime).",
        "data_categories": ["Email address", "Unpaid cart reference"],
        "retention": "Until consent is withdrawn or account is erased.",
    },
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def init_dpdp_tables() -> None:
    """Create DPDP compliance tables and nominee columns cleanly."""
    with get_conn() as conn:
        _ensure_column(conn, "users", "dpdp_consent_version TEXT DEFAULT ''")
        _ensure_column(conn, "users", "dpdp_consented_at TEXT DEFAULT ''")
        _ensure_column(conn, "users", "marketing_opt_in INTEGER DEFAULT 0")
        _ensure_column(conn, "users", "nominee_name TEXT DEFAULT ''")
        _ensure_column(conn, "users", "nominee_email TEXT DEFAULT ''")
        _ensure_column(conn, "users", "nominee_relation TEXT DEFAULT ''")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS dpdp_consents (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                email TEXT DEFAULT '',
                purpose_key TEXT NOT NULL,
                purpose_label TEXT NOT NULL,
                notice_version TEXT NOT NULL,
                action TEXT NOT NULL CHECK(action IN ('GIVEN', 'WITHDRAWN')),
                source TEXT DEFAULT 'web',
                ip_address TEXT DEFAULT '',
                user_agent TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_dpdp_consents_user ON dpdp_consents(user_id, created_at DESC)")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS dpdp_grievances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_no TEXT UNIQUE NOT NULL,
                user_id TEXT DEFAULT '',
                requester_name TEXT NOT NULL,
                requester_email TEXT NOT NULL,
                category TEXT NOT NULL,
                subject TEXT NOT NULL,
                details TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'OPEN',
                resolution_note TEXT DEFAULT '',
                resolved_by TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_dpdp_griev_status ON dpdp_grievances(status, created_at DESC)")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS dpdp_erasure_log (
                id TEXT PRIMARY KEY,
                anonymized_user_ref TEXT NOT NULL,
                invoices_retained INTEGER NOT NULL DEFAULT 0,
                usage_logs_purged INTEGER NOT NULL DEFAULT 0,
                carts_purged INTEGER NOT NULL DEFAULT 0,
                requested_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()


init_dpdp_tables()


def record_dpdp_consent(
    user_id: str,
    email: str,
    purpose_key: str,
    action: str = "GIVEN",
    source: str = "web",
    ip_address: str = "",
    user_agent: str = "",
) -> Dict[str, Any]:
    init_dpdp_tables()
    action_clean = "WITHDRAWN" if str(action).upper() == "WITHDRAWN" else "GIVEN"
    meta = DPDP_PURPOSES.get(purpose_key)
    if not meta:
        raise ValueError(f"Unknown DPDP consent purpose: {purpose_key}")
    now = _now_iso()
    row_id = f"dpc_{secrets.token_hex(10)}"
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO dpdp_consents (
                id, user_id, email, purpose_key, purpose_label, notice_version,
                action, source, ip_address, user_agent, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row_id,
                user_id,
                (email or "").strip().lower(),
                purpose_key,
                meta["label"],
                DPDP_NOTICE_VERSION,
                action_clean,
                source[:40],
                (ip_address or "")[:64],
                (user_agent or "")[:200],
                now,
            ),
        )
        if purpose_key == "recovery_and_product_updates":
            conn.execute(
                "UPDATE users SET marketing_opt_in=? WHERE id=?",
                (1 if action_clean == "GIVEN" else 0, user_id),
            )
        elif action_clean == "GIVEN":
            conn.execute(
                "UPDATE users SET dpdp_consent_version=?, dpdp_consented_at=? WHERE id=?",
                (DPDP_NOTICE_VERSION, now, user_id),
            )
        conn.commit()
    return {
        "id": row_id,
        "purpose_key": purpose_key,
        "purpose_label": meta["label"],
        "action": action_clean,
        "notice_version": DPDP_NOTICE_VERSION,
        "created_at": now,
    }


def record_signup_consents(
    user_id: str,
    email: str,
    marketing_opt_in: bool = False,
    source: str = "signup_web",
    ip_address: str = "",
    user_agent: str = "",
) -> None:
    for pkey in ("terms_and_privacy_acceptance", "core_account_billing", "ephemeral_astrology_api", "age_18_plus_confirmation"):
        record_dpdp_consent(user_id, email, pkey, "GIVEN", source=source, ip_address=ip_address, user_agent=user_agent)
    record_dpdp_consent(
        user_id,
        email,
        "recovery_and_product_updates",
        "GIVEN" if marketing_opt_in else "WITHDRAWN",
        source=source,
        ip_address=ip_address,
        user_agent=user_agent,
    )


def record_login_consents(
    user_id: str,
    email: str,
    marketing_opt_in: Optional[bool] = None,
    source: str = "login_web",
    ip_address: str = "",
    user_agent: str = "",
) -> None:
    """Records Terms, Privacy & DPDP consent at sign-in without overwriting existing marketing preference unless chosen."""
    for pkey in ("terms_and_privacy_acceptance", "core_account_billing", "ephemeral_astrology_api", "age_18_plus_confirmation"):
        record_dpdp_consent(user_id, email, pkey, "GIVEN", source=source, ip_address=ip_address, user_agent=user_agent)
    if marketing_opt_in is True:
        record_dpdp_consent(
            user_id, email, "recovery_and_product_updates", "GIVEN",
            source=source, ip_address=ip_address, user_agent=user_agent,
        )


def has_marketing_consent(user_id: str) -> bool:
    init_dpdp_tables()
    with get_conn() as conn:
        latest = conn.execute(
            "SELECT action FROM dpdp_consents WHERE user_id=? AND purpose_key='recovery_and_product_updates' ORDER BY created_at DESC, rowid DESC LIMIT 1",
            (user_id,),
        ).fetchone()
        if latest:
            return latest["action"] == "GIVEN"
        row = conn.execute("SELECT marketing_opt_in FROM users WHERE id=?", (user_id,)).fetchone()
        return bool(row["marketing_opt_in"]) if row else False


def get_user_consent_state(user_id: str) -> Dict[str, Any]:
    init_dpdp_tables()
    with get_conn() as conn:
        user = conn.execute(
            "SELECT id, email, dpdp_consent_version, dpdp_consented_at, marketing_opt_in, nominee_name, nominee_email, nominee_relation FROM users WHERE id=?",
            (user_id,),
        ).fetchone()
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT id, purpose_key, purpose_label, notice_version, action, source, created_at FROM dpdp_consents WHERE user_id=? ORDER BY created_at DESC, rowid DESC LIMIT 60",
                (user_id,),
            ).fetchall()
        ]
    latest_by_purpose: Dict[str, str] = {}
    for r in rows:
        latest_by_purpose.setdefault(r["purpose_key"], r["action"])

    purposes_out = []
    for k, meta in DPDP_PURPOSES.items():
        status = latest_by_purpose.get(k)
        if status is None:
            status = "GIVEN" if (k != "recovery_and_product_updates" or (user and user["marketing_opt_in"])) else "WITHDRAWN"
        purposes_out.append({
            "purpose_key": k,
            **meta,
            "status": status,
        })

    return {
        "notice_version": DPDP_NOTICE_VERSION,
        "consented_at": (user["dpdp_consented_at"] if user else "") or "",
        "grievance_officer": GRIEVANCE_OFFICER,
        "nominee": {
            "name": (user["nominee_name"] if user else "") or "",
            "email": (user["nominee_email"] if user else "") or "",
            "relation": (user["nominee_relation"] if user else "") or "",
        },
        "purposes": purposes_out,
        "consent_history": rows,
    }


def update_user_nominee(user_id: str, name: str, email: str, relation: str = "") -> Dict[str, str]:
    init_dpdp_tables()
    n = (name or "").strip()
    e = (email or "").strip().lower()
    rel = (relation or "").strip()
    if n and "@" not in e:
        raise ValueError("Please provide a valid email address for your Section 14 nominee.")
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET nominee_name=?, nominee_email=?, nominee_relation=? WHERE id=?",
            (n[:120], e[:160], rel[:80], user_id),
        )
        conn.commit()
    return {"name": n, "email": e, "relation": rel}


def submit_grievance(
    requester_name: str,
    requester_email: str,
    category: str,
    subject: str,
    details: str,
    user_id: str = "",
) -> Dict[str, Any]:
    init_dpdp_tables()
    allowed_cats = {"access", "correction", "erasure", "consent_withdrawal", "nomination", "breach_report", "general"}
    cat = (category or "general").strip().lower()
    if cat not in allowed_cats:
        cat = "general"
    name = (requester_name or "").strip()
    email = (requester_email or "").strip().lower()
    subj = (subject or "").strip()
    body = (details or "").strip()
    if not name or "@" not in email or not subj or not body:
        raise ValueError("Name, valid email, subject, and grievance details are required.")

    now = _now_iso()
    temp_ticket = f"DPDP-TMP-{secrets.token_hex(4)}"
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO dpdp_grievances (
                ticket_no, user_id, requester_name, requester_email,
                category, subject, details, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'OPEN', ?, ?)
            """,
            (temp_ticket, user_id or "", name[:120], email[:160], cat, subj[:200], body[:4000], now, now),
        )
        gid = cur.lastrowid
        ticket_no = f"DPDP-{gid:05d}"
        conn.execute("UPDATE dpdp_grievances SET ticket_no=? WHERE id=?", (ticket_no, gid))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM dpdp_grievances WHERE id=?", (gid,)).fetchone())
    return row


def list_user_grievances(user_id: str) -> List[Dict[str, Any]]:
    init_dpdp_tables()
    with get_conn() as conn:
        return [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM dpdp_grievances WHERE user_id=? ORDER BY id DESC LIMIT 30",
                (user_id,),
            ).fetchall()
        ]


def export_user_dpdp_bundle(user_id: str) -> Dict[str, Any]:
    """DPDP Section 11: Complete summary & portable JSON export for Data Principal."""
    init_dpdp_tables()
    with get_conn() as conn:
        user_row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not user_row:
            raise ValueError("User not found")
        user_dict = dict(user_row)
        user_dict.pop("password_hash", None)
        api_key = user_dict.get("api_key", "")
        if api_key and len(api_key) > 10:
            user_dict["api_key_masked"] = f"{api_key[:8]}...{api_key[-4:]}"
        user_dict.pop("api_key", None)

        usage_logs = [
            dict(r)
            for r in conn.execute(
                "SELECT endpoint, method, status_code, latency_ms, credits_used, lang, created_at FROM api_usage_logs WHERE user_id=? ORDER BY id DESC LIMIT 200",
                (user_id,),
            ).fetchall()
        ]
        ledger = [
            dict(r)
            for r in conn.execute(
                "SELECT id, entry_type, amount, balance_after, category, description, created_at FROM ledger_entries WHERE user_id=? ORDER BY id DESC LIMIT 200",
                (user_id,),
            ).fetchall()
        ]
        invoices = [
            dict(r)
            for r in conn.execute(
                "SELECT invoice_number, item_title, original_subtotal, coupon_code, discount_amount, total_amount, tax_amount, credits_added, billed_to_email, billed_to_mobile, billed_to_country, billed_to_state, billed_to_postal_code, created_at FROM invoices WHERE user_id=? ORDER BY id DESC",
                (user_id,),
            ).fetchall()
        ]
        carts = [
            dict(r)
            for r in conn.execute(
                "SELECT id, item_id, item_title, amount_inr, coupon_code, status, created_at FROM cart_events WHERE user_id=? ORDER BY id DESC LIMIT 50",
                (user_id,),
            ).fetchall()
        ]

    consent_state = get_user_consent_state(user_id)
    grievances = list_user_grievances(user_id)

    return {
        "dpdp_export_metadata": {
            "act": "Digital Personal Data Protection Act, 2023 (India)",
            "data_fiduciary": "MeraRashifal Technologies (AstroAllAPI)",
            "notice_version": DPDP_NOTICE_VERSION,
            "exported_at": _now_iso(),
            "grievance_officer": GRIEVANCE_OFFICER,
        },
        "profile": user_dict,
        "consents": consent_state,
        "invoices": invoices,
        "credit_ledger": ledger,
        "recent_api_usage": usage_logs,
        "checkout_intents": carts,
        "dpdp_grievances": grievances,
    }


def erase_user_account_dpdp(user_id: str, requested_by: str = "self") -> Dict[str, Any]:
    """
    DPDP Section 12 Right to Erasure:
    - Terminates sessions, reset tokens, magic links, verification tokens, and cart intents
    - Revokes API key & disables login
    - Scrubs PII from `users` & de-identifies `usage_logs` / `invoices` buyer PII
      while retaining statutory invoice numbers, amounts, tax, and state codes as required
      by Indian GST/Income Tax regulations (DPDP Section 17 statutory retention exemption).
    """
    init_dpdp_tables()
    now = _now_iso()
    anon_hash = hashlib.sha256(f"{user_id}:{now}:{secrets.token_hex(8)}".encode()).hexdigest()[:16]
    erased_key = f"erased_{anon_hash}_{secrets.token_hex(6)}"

    with get_conn() as conn:
        user_row = conn.execute("SELECT id, email FROM users WHERE id=?", (user_id,)).fetchone()
        if not user_row:
            raise ValueError("Account not found.")
        orig_email = (user_row["email"] or "").strip().lower()

        conn.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        conn.execute("DELETE FROM email_verifications WHERE user_id=?", (user_id,))
        conn.execute("DELETE FROM password_resets WHERE user_id=?", (user_id,))
        if orig_email:
            conn.execute("DELETE FROM magic_links WHERE LOWER(email)=?", (orig_email,))

        cur_carts = conn.execute("DELETE FROM cart_events WHERE user_id=?", (user_id,))
        carts_purged = cur_carts.rowcount or 0

        cur_logs = conn.execute("DELETE FROM api_usage_logs WHERE user_id=?", (user_id,))
        logs_purged = cur_logs.rowcount or 0

        # De-identify PII on retained tax/billing records while keeping statutory amounts & invoice #s
        inv_cnt = conn.execute("SELECT COUNT(*) AS c FROM invoices WHERE user_id=?", (user_id,)).fetchone()["c"]
        anon_mail = f"erased+{anon_hash}@redacted.invalid"
        conn.execute(
            """
            UPDATE invoices
            SET billed_to_name='[Erased per DPDP Section 12]',
                billed_to_email=?,
                billed_to_mobile='',
                billed_to_company='',
                billed_to_gstin='',
                billed_to_address='[Erased per DPDP Section 12]',
                billed_to_city='',
                billed_to_postal_code=''
            WHERE user_id=?
            """,
            (anon_mail, user_id),
        )
        conn.execute(
            """
            UPDATE payment_orders
            SET billed_to_name='[Erased per DPDP Section 12]',
                billed_to_email=?,
                billed_to_mobile='',
                billed_to_company='',
                billed_to_gstin='',
                billed_to_address='[Erased per DPDP Section 12]',
                billed_to_city='',
                billed_to_postal_code=''
            WHERE user_id=?
            """,
            (anon_mail, user_id),
        )
        conn.execute("UPDATE dpdp_consents SET email=? WHERE user_id=?", (anon_mail, user_id))

        # Scrub account PII & revoke API key
        conn.execute(
            """
            UPDATE users
            SET name='[Erased Account]',
                email=?,
                canonical_email='',
                mobile='',
                email_verified=0,
                password_hash='',
                provider_id='',
                api_key=?,
                is_active=0,
                company_name='',
                gstin='',
                billing_address='',
                billing_city='',
                billing_postal_code='',
                marketing_opt_in=0,
                nominee_name='',
                nominee_email='',
                nominee_relation=''
            WHERE id=?
            """,
            (anon_mail, erased_key, user_id),
        )

        # Record erasure audit proof
        log_id = f"dpe_{secrets.token_hex(8)}"
        conn.execute(
            """
            INSERT INTO dpdp_erasure_log (
                id, anonymized_user_ref, invoices_retained, usage_logs_purged, carts_purged, requested_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (log_id, f"usr_anon_{anon_hash}", int(inv_cnt), int(logs_purged), int(carts_purged), requested_by[:40], now),
        )
        conn.commit()

    return {
        "erased": True,
        "audit_ref": log_id,
        "anonymized_user_ref": f"usr_anon_{anon_hash}",
        "usage_logs_purged": int(logs_purged),
        "carts_purged": int(carts_purged),
        "invoices_retained_anonymized": int(inv_cnt),
        "erased_at": now,
    }


def admin_list_dpdp_overview(limit: int = 80) -> Dict[str, Any]:
    init_dpdp_tables()
    with get_conn() as conn:
        grievances = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM dpdp_grievances ORDER BY CASE WHEN status='OPEN' THEN 0 WHEN status='IN_REVIEW' THEN 1 ELSE 2 END, id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        ]
        consents = [
            dict(r)
            for r in conn.execute(
                "SELECT id, user_id, email, purpose_key, action, notice_version, source, created_at FROM dpdp_consents ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (limit,),
            ).fetchall()
        ]
        erasures = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM dpdp_erasure_log ORDER BY created_at DESC LIMIT 50"
            ).fetchall()
        ]
        open_count = conn.execute("SELECT COUNT(*) AS c FROM dpdp_grievances WHERE status IN ('OPEN', 'IN_REVIEW')").fetchone()["c"]
        withdrawn_cnt = conn.execute("SELECT COUNT(*) AS c FROM dpdp_consents WHERE action='WITHDRAWN'").fetchone()["c"]
    return {
        "open_grievances": open_count,
        "withdrawn_consents_count": withdrawn_cnt,
        "erasures_count": len(erasures),
        "grievances": grievances,
        "recent_consents": consents,
        "erasure_log": erasures,
    }


def admin_resolve_dpdp_grievance(
    grievance_id: int,
    status_val: str,
    resolution_note: str,
    resolved_by: str,
) -> Dict[str, Any]:
    init_dpdp_tables()
    st = (status_val or "RESOLVED").strip().upper()
    if st not in {"OPEN", "IN_REVIEW", "RESOLVED", "REJECTED"}:
        raise ValueError("Invalid grievance status.")
    now = _now_iso()
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM dpdp_grievances WHERE id=?", (grievance_id,)).fetchone()
        if not row:
            raise ValueError("Grievance ticket not found.")
        conn.execute(
            "UPDATE dpdp_grievances SET status=?, resolution_note=?, resolved_by=?, updated_at=? WHERE id=?",
            (st, (resolution_note or "").strip()[:2000], (resolved_by or "")[:120], now, grievance_id),
        )
        conn.commit()
        return dict(conn.execute("SELECT * FROM dpdp_grievances WHERE id=?", (grievance_id,)).fetchone())
