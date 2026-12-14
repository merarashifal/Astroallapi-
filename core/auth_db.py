"""
auth_db.py — SQLite-backed user, session, OAuth, API key, usage metering,
prepaid wallet ledger, and invoice engine for AstroAllAPI.
"""
import sqlite3
import uuid
import os
import re
import json
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any, Tuple

from core.email_service import canonicalize_email, validate_and_standardize_email
from core.phone_validator import split_e164, validate_mobile_number
from core.address_validator import get_country_address_rules, validate_billing_address_fields

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "users.db")
DEFAULT_ADMIN_EMAIL = "rashifalmera@gmail.com"


def get_admin_emails() -> set[str]:
    raw = os.getenv("ADMIN_EMAILS")
    if raw is None or not raw.strip():
        raw = DEFAULT_ADMIN_EMAIL
    return {e.strip().lower() for e in re.split(r"[,;\s]+", raw) if e.strip() and "@" in e}


def is_admin_user(user: Optional[Dict[str, Any]]) -> bool:
    if not user:
        return False
    admins = get_admin_emails()
    if not admins:
        return False
    email = (user.get("email") or "").strip().lower()
    if not email or email not in admins:
        return False
    return bool(user.get("email_verified", 1))

PLANS_CATALOG: Dict[str, Dict[str, Any]] = {
    "free": {
        "id": "free",
        "name": "Developer Sandbox",
        "price_inr": 0,
        "credits": 100,
        "monthly_quota": 500,
        "rate_limit": "30 req/min",
        "rate_limit_rpm": 30,
        "burst_rps": 2,
        "pdf_rpm": 3,
        "features": [
            "100 free starter credits on signup",
            "Access to all 130+ Vedic, Western, Tarot & Panchang endpoints",
            "16 multi-language translations",
            "Interactive sandbox & live API tester",
        ],
    },
    "starter": {
        "id": "starter",
        "name": "Starter Plan",
        "price_inr": 999,
        "credits": 25000,
        "monthly_quota": 25000,
        "rate_limit": "120 req/min",
        "rate_limit_rpm": 120,
        "burst_rps": 5,
        "pdf_rpm": 10,
        "features": [
            "25,000 API credits included",
            "Full Vedic, Kundli, Matchmaking & Panchang suite",
            "SVG charts & 16-language translations",
            "Email & priority WhatsApp developer support",
        ],
    },
    "growth": {
        "id": "growth",
        "name": "Growth Plan",
        "price_inr": 2999,
        "credits": 100000,
        "monthly_quota": 100000,
        "rate_limit": "300 req/min",
        "rate_limit_rpm": 300,
        "burst_rps": 15,
        "pdf_rpm": 25,
        "popular": True,
        "features": [
            "100,000 API credits included",
            "Includes PDF Kundli, Matchmaking & Varshapal reports",
            "AI 12-Month Horoscope & Tarot 1909 Deck",
            "Multi-domain CORS & commercial rights",
        ],
    },
    "enterprise": {
        "id": "enterprise",
        "name": "Enterprise Scale",
        "price_inr": 9999,
        "credits": 500000,
        "monthly_quota": 500000,
        "rate_limit": "1,000 req/min",
        "rate_limit_rpm": 1000,
        "burst_rps": 40,
        "pdf_rpm": 60,
        "features": [
            "500,000 API credits included",
            "Dedicated rate limits & SLA uptime guarantee",
            "Custom white-label PDF branding",
            "Priority engineering onboarding",
        ],
    },
}

RECHARGE_PACKS: List[Dict[str, Any]] = [
    {"id": "pack_499", "label": "Quick Top-Up", "amount_inr": 499, "credits": 10000, "bonus": "20 credits / ₹1"},
    {"id": "pack_1499", "label": "Builder Pack", "amount_inr": 1499, "credits": 40000, "bonus": "+33% bonus credits"},
    {"id": "pack_4999", "label": "Studio Pack", "amount_inr": 4999, "credits": 175000, "bonus": "+75% bonus credits"},
]


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_column(conn: sqlite3.Connection, table: str, col_def: str) -> bool:
    col_name = col_def.split()[0]
    existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if col_name not in existing:
        try:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_def}")
            return True
        except sqlite3.OperationalError as exc:
            if "duplicate column" not in str(exc).lower():
                raise
    return False


def init_db():
    """Create and migrate all tables cleanly."""
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                mobile TEXT DEFAULT '',
                name TEXT DEFAULT '',
                email TEXT DEFAULT '',
                canonical_email TEXT DEFAULT '',
                email_verified INTEGER DEFAULT 0,
                password_hash TEXT DEFAULT '',
                auth_provider TEXT DEFAULT 'mobile',
                provider_id TEXT DEFAULT '',
                api_key TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL,
                is_active INTEGER DEFAULT 1,
                request_count INTEGER DEFAULT 0,
                last_seen TEXT,
                plan_id TEXT DEFAULT 'free',
                plan_expires_at TEXT DEFAULT '',
                credit_balance REAL DEFAULT 100.0,
                monthly_quota INTEGER DEFAULT 500,
                company_name TEXT DEFAULT '',
                gstin TEXT DEFAULT '',
                billing_address TEXT DEFAULT '',
                billing_country TEXT DEFAULT 'IN',
                billing_state TEXT DEFAULT '',
                billing_postal_code TEXT DEFAULT '',
                billing_city TEXT DEFAULT ''
            )
        """)
        added_cols = set()
        for col_def in [
            "canonical_email TEXT DEFAULT ''",
            "email_verified INTEGER DEFAULT 0",
            "password_hash TEXT DEFAULT ''",
            "auth_provider TEXT DEFAULT 'mobile'",
            "provider_id TEXT DEFAULT ''",
            "plan_id TEXT DEFAULT 'free'",
            "plan_expires_at TEXT DEFAULT ''",
            "credit_balance REAL DEFAULT 100.0",
            "monthly_quota INTEGER DEFAULT 500",
            "company_name TEXT DEFAULT ''",
            "gstin TEXT DEFAULT ''",
            "billing_address TEXT DEFAULT ''",
            "billing_country TEXT DEFAULT 'IN'",
            "billing_state TEXT DEFAULT ''",
            "billing_postal_code TEXT DEFAULT ''",
            "billing_city TEXT DEFAULT ''",
            "rate_limit_override_rpm INTEGER DEFAULT NULL",
            "pdf_rpm_override INTEGER DEFAULT NULL",
        ]:
            if _ensure_column(conn, "users", col_def):
                added_cols.add(col_def.split()[0])

        if "email_verified" in added_cols:
            # OAuth, mobile, and magic-link providers are already identity-verified
            conn.execute(
                "UPDATE users SET email_verified=1 WHERE auth_provider IN ('google', 'github', 'mobile', 'magic_link')"
            )
        if "canonical_email" in added_cols:
            rows = conn.execute("SELECT id, email FROM users WHERE COALESCE(email, '') != ''").fetchall()
            for r in rows:
                em = (r["email"] or "").strip().lower()
                if "@" in em:
                    try:
                        conn.execute("UPDATE users SET canonical_email=? WHERE id=?", (canonicalize_email(em), r["id"]))
                    except Exception:
                        pass

        conn.execute("CREATE INDEX IF NOT EXISTS idx_users_canonical_email ON users(canonical_email)")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS otp_sessions (
                mobile TEXT PRIMARY KEY,
                otp TEXT NOT NULL,
                created_at TEXT NOT NULL,
                verified INTEGER DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS magic_links (
                token TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used INTEGER DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS email_verifications (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                email TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used INTEGER DEFAULT 0
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ev_user ON email_verifications(user_id, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS password_resets (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                email TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used INTEGER DEFAULT 0
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_pr_user ON password_resets(user_id, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS api_usage_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                api_key TEXT NOT NULL,
                endpoint TEXT NOT NULL,
                method TEXT NOT NULL,
                status_code INTEGER NOT NULL,
                latency_ms INTEGER DEFAULT 0,
                credits_used REAL DEFAULT 1.0,
                lang TEXT DEFAULT 'en',
                ip_address TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_usage_user_time ON api_usage_logs(user_id, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ledger_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                entry_type TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                balance_after REAL NOT NULL,
                description TEXT NOT NULL,
                reference_id TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ledger_user_time ON ledger_entries(user_id, id DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id TEXT PRIMARY KEY,
                invoice_number TEXT UNIQUE NOT NULL,
                user_id TEXT NOT NULL,
                item_title TEXT NOT NULL,
                subtotal REAL NOT NULL,
                tax_rate REAL DEFAULT 0.0,
                tax_amount REAL NOT NULL,
                total_amount REAL NOT NULL,
                currency TEXT DEFAULT 'INR',
                credits_added REAL DEFAULT 0.0,
                payment_method TEXT DEFAULT 'Razorpay',
                payment_status TEXT DEFAULT 'PAID',
                gateway TEXT DEFAULT '',
                gateway_order_id TEXT DEFAULT '',
                gateway_payment_id TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        for col_def in [
            "gateway TEXT DEFAULT ''",
            "gateway_order_id TEXT DEFAULT ''",
            "gateway_payment_id TEXT DEFAULT ''",
            "coupon_code TEXT DEFAULT ''",
            "discount_amount REAL DEFAULT 0.0",
            "original_subtotal REAL DEFAULT 0.0",
            "external_bill_no TEXT DEFAULT ''",
            "billed_to_name TEXT DEFAULT ''",
            "billed_to_email TEXT DEFAULT ''",
            "billed_to_mobile TEXT DEFAULT ''",
            "billed_to_company TEXT DEFAULT ''",
            "billed_to_gstin TEXT DEFAULT ''",
            "billed_to_address TEXT DEFAULT ''",
            "billed_to_city TEXT DEFAULT ''",
            "billed_to_state TEXT DEFAULT ''",
            "billed_to_postal_code TEXT DEFAULT ''",
            "billed_to_country TEXT DEFAULT ''",
        ]:
            _ensure_column(conn, "invoices", col_def)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS payment_orders (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                gateway TEXT NOT NULL DEFAULT 'razorpay',
                gateway_order_id TEXT UNIQUE NOT NULL,
                gateway_payment_id TEXT DEFAULT '',
                pack_id TEXT DEFAULT '',
                plan_id TEXT DEFAULT '',
                item_title TEXT NOT NULL,
                category TEXT DEFAULT 'RECHARGE',
                subtotal REAL NOT NULL,
                tax_rate REAL DEFAULT 0.0,
                tax_amount REAL NOT NULL,
                total_amount REAL NOT NULL,
                currency TEXT DEFAULT 'INR',
                credits_to_grant REAL NOT NULL,
                new_plan_id TEXT DEFAULT '',
                new_plan_expires_at TEXT DEFAULT '',
                new_monthly_quota INTEGER DEFAULT 0,
                status TEXT DEFAULT 'CREATED',
                return_to TEXT DEFAULT '',
                coupon_code TEXT DEFAULT '',
                discount_amount REAL DEFAULT 0.0,
                original_subtotal REAL DEFAULT 0.0,
                recovery_sent_at TEXT DEFAULT '',
                recovery_count INTEGER DEFAULT 0,
                billed_to_name TEXT DEFAULT '',
                billed_to_email TEXT DEFAULT '',
                billed_to_mobile TEXT DEFAULT '',
                billed_to_company TEXT DEFAULT '',
                billed_to_gstin TEXT DEFAULT '',
                billed_to_address TEXT DEFAULT '',
                billed_to_city TEXT DEFAULT '',
                billed_to_state TEXT DEFAULT '',
                billed_to_postal_code TEXT DEFAULT '',
                billed_to_country TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                paid_at TEXT DEFAULT ''
            )
        """)
        for col_def in [
            "coupon_code TEXT DEFAULT ''",
            "discount_amount REAL DEFAULT 0.0",
            "original_subtotal REAL DEFAULT 0.0",
            "recovery_sent_at TEXT DEFAULT ''",
            "recovery_count INTEGER DEFAULT 0",
            "billed_to_name TEXT DEFAULT ''",
            "billed_to_email TEXT DEFAULT ''",
            "billed_to_mobile TEXT DEFAULT ''",
            "billed_to_company TEXT DEFAULT ''",
            "billed_to_gstin TEXT DEFAULT ''",
            "billed_to_address TEXT DEFAULT ''",
            "billed_to_city TEXT DEFAULT ''",
            "billed_to_state TEXT DEFAULT ''",
            "billed_to_postal_code TEXT DEFAULT ''",
            "billed_to_country TEXT DEFAULT ''",
        ]:
            _ensure_column(conn, "payment_orders", col_def)

        conn.execute("CREATE INDEX IF NOT EXISTS idx_po_user ON payment_orders(user_id, created_at DESC)")
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_po_gw_pay ON payment_orders(gateway_payment_id) WHERE gateway_payment_id != ''"
        )
        conn.execute("""
            CREATE TABLE IF NOT EXISTS billing_catalog (
                id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                name TEXT NOT NULL,
                price_inr REAL NOT NULL DEFAULT 0.0,
                credits INTEGER NOT NULL DEFAULT 0,
                monthly_quota INTEGER NOT NULL DEFAULT 0,
                validity_days INTEGER NOT NULL DEFAULT 30,
                rate_limit TEXT DEFAULT '',
                badge TEXT DEFAULT '',
                features_json TEXT DEFAULT '[]',
                popular INTEGER DEFAULT 0,
                active INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 10,
                updated_at TEXT NOT NULL
            )
        """)
        cat_added_cols = set()
        for col_def in [
            "product_scope TEXT NOT NULL DEFAULT 'api'",
            "chat_credits INTEGER NOT NULL DEFAULT 0",
            "rate_limit_rpm INTEGER NOT NULL DEFAULT 0",
            "burst_rps INTEGER NOT NULL DEFAULT 0",
            "pdf_rpm INTEGER NOT NULL DEFAULT 0",
            "razorpay_plan_id TEXT DEFAULT ''",
        ]:
            if _ensure_column(conn, "billing_catalog", col_def):
                cat_added_cols.add(col_def.split()[0])
        if "rate_limit_rpm" in cat_added_cols:
            from core.rate_limiter import parse_rpm_from_label
            preset_caps = {
                "free": (30, 2, 3),
                "starter": (120, 5, 10),
                "growth": (300, 15, 25),
                "enterprise": (1000, 40, 60),
                "bundle_starter": (120, 5, 10),
                "bundle_scale": (300, 15, 25),
            }
            for crow in conn.execute("SELECT id, kind, rate_limit FROM billing_catalog").fetchall():
                cid = (crow["id"] or "").strip()
                if cid in preset_caps:
                    r_rpm, b_rps, p_rpm = preset_caps[cid]
                else:
                    r_rpm = parse_rpm_from_label(crow["rate_limit"] or "")
                    b_rps = 0
                    p_rpm = 0
                conn.execute(
                    "UPDATE billing_catalog SET rate_limit_rpm=?, burst_rps=?, pdf_rpm=? WHERE id=?",
                    (r_rpm, b_rps, p_rpm, cid),
                )
        for col_def in [
            "product_scope TEXT DEFAULT 'api'",
            "chat_credits_to_grant INTEGER DEFAULT 0",
            "validity_days INTEGER DEFAULT 0",
        ]:
            _ensure_column(conn, "payment_orders", col_def)
        _ensure_column(conn, "invoices", "chat_credits_added INTEGER DEFAULT 0")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_subscriptions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                plan_id TEXT NOT NULL,
                razorpay_plan_id TEXT NOT NULL,
                razorpay_subscription_id TEXT UNIQUE NOT NULL,
                razorpay_customer_id TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'created',
                billing_cycle_count INTEGER DEFAULT 0,
                current_start TEXT DEFAULT '',
                current_end TEXT DEFAULT '',
                next_charge_at TEXT DEFAULT '',
                cancel_at_cycle_end INTEGER DEFAULT 0,
                billed_to_name TEXT DEFAULT '',
                billed_to_email TEXT DEFAULT '',
                billed_to_mobile TEXT DEFAULT '',
                billed_to_company TEXT DEFAULT '',
                billed_to_gstin TEXT DEFAULT '',
                billed_to_address TEXT DEFAULT '',
                billed_to_city TEXT DEFAULT '',
                billed_to_state TEXT DEFAULT '',
                billed_to_postal_code TEXT DEFAULT '',
                billed_to_country TEXT DEFAULT '',
                return_to TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS discount_coupons (
                id TEXT PRIMARY KEY,
                code TEXT UNIQUE NOT NULL,
                description TEXT DEFAULT '',
                scope TEXT NOT NULL DEFAULT 'all',
                discount_type TEXT NOT NULL DEFAULT 'percent',
                discount_value REAL NOT NULL DEFAULT 0.0,
                max_discount_inr REAL DEFAULT 0.0,
                min_order_inr REAL DEFAULT 0.0,
                applicable_items TEXT DEFAULT '',
                max_uses INTEGER DEFAULT 0,
                per_user_limit INTEGER DEFAULT 1,
                times_used INTEGER DEFAULT 0,
                expires_at TEXT DEFAULT '',
                active INTEGER DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS coupon_redemptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                coupon_id TEXT NOT NULL,
                coupon_code TEXT NOT NULL,
                user_id TEXT NOT NULL,
                order_id TEXT DEFAULT '',
                invoice_id TEXT DEFAULT '',
                discount_amount REAL NOT NULL DEFAULT 0.0,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_cr_coupon_user ON coupon_redemptions(coupon_id, user_id)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cart_events (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                product_area TEXT DEFAULT 'api',
                item_id TEXT DEFAULT '',
                item_title TEXT DEFAULT '',
                amount_inr REAL DEFAULT 0.0,
                coupon_code TEXT DEFAULT '',
                status TEXT DEFAULT 'OPEN',
                recovery_sent_at TEXT DEFAULT '',
                recovery_count INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_cart_user_status ON cart_events(user_id, status, updated_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS billing_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS contact_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT DEFAULT '',
                subject TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # Seed default API plans & packs once when billing_catalog is empty
        now_iso = datetime.now().isoformat()
        cat_count = conn.execute("SELECT COUNT(*) AS c FROM billing_catalog").fetchone()["c"]
        if cat_count == 0:
            for idx, p in enumerate(PLANS_CATALOG.values(), start=1):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO billing_catalog (
                        id, kind, name, price_inr, credits, monthly_quota, validity_days,
                        rate_limit, rate_limit_rpm, burst_rps, pdf_rpm, badge, features_json, popular, active, sort_order, updated_at
                    ) VALUES (?, 'plan', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                    """,
                    (
                        p["id"],
                        p["name"],
                        float(p["price_inr"]),
                        int(p["credits"]),
                        int(p["monthly_quota"]),
                        30 if p["price_inr"] > 0 else 0,
                        p.get("rate_limit", ""),
                        int(p.get("rate_limit_rpm", 0) or 0),
                        int(p.get("burst_rps", 0) or 0),
                        int(p.get("pdf_rpm", 0) or 0),
                        "Most Popular" if p.get("popular") else "",
                        json.dumps(p.get("features") or []),
                        1 if p.get("popular") else 0,
                        idx * 10,
                        now_iso,
                    ),
                )
            for idx, pk in enumerate(RECHARGE_PACKS, start=1):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO billing_catalog (
                        id, kind, product_scope, name, price_inr, credits, chat_credits, monthly_quota, validity_days,
                        rate_limit, badge, features_json, popular, active, sort_order, updated_at
                    ) VALUES (?, 'pack', 'api', ?, ?, ?, 0, 0, 0, '', ?, '[]', 0, 1, ?, ?)
                    """,
                    (
                        pk["id"],
                        pk["label"],
                        float(pk["amount_inr"]),
                        int(pk["credits"]),
                        pk.get("bonus", ""),
                        100 + idx * 10,
                        now_iso,
                    ),
                )

        # Seed starter Chat-Only and Combined (API + Chat) packs if missing
        scoped_count = conn.execute(
            "SELECT COUNT(*) AS c FROM billing_catalog WHERE product_scope IN ('chat', 'combined')"
        ).fetchone()["c"]
        if scoped_count == 0:
            merged_seeds = [
                (
                    "bundle_starter", "plan", "combined", "Astro + Chat Starter Bundle",
                    1799.0, 25000, 500, 25000, 90, "120 req/min", "API + Chat Combined",
                    json.dumps([
                        "25,000 Astrology API Credits (130+ endpoints)",
                        "500 Cumulative Chat & Voice Credits (Text + HD Voice)",
                        "Single Unified API Key (ask_...) across both products",
                    ]),
                    1, 25,
                ),
                (
                    "bundle_scale", "pack", "combined", "Astro + Chat Mega Bundle",
                    5999.0, 150000, 3000, 0, 365, "300 req/min", "Best Combined Value",
                    json.dumps([
                        "150,000 Astrology API Credits",
                        "3,000 Cumulative Chat & Voice Credits",
                        "One Key & Unified GST Billing across Web, WP & Mobile",
                    ]),
                    0, 140,
                ),
                (
                    "chat_starter", "pack", "chat", "Chat & Voice Starter Pack",
                    999.0, 0, 500, 0, 180, "", "Chat + Voice Only",
                    json.dumps([
                        "500 Cumulative Text & Voice Consultation Credits",
                        "Multi-Astrologer Studio, HD Voice & JS/WP SDK",
                    ]),
                    0, 150,
                ),
                (
                    "chat_growth", "pack", "chat", "Chat & Voice Growth Pack",
                    3999.0, 0, 2500, 0, 365, "", "Most Popular Chat",
                    json.dumps([
                        "2,500 Cumulative Text & Voice Consultation Credits",
                        "Covers Text Replies, Spoken Audio, Deep-Dives & On-Demand Listen",
                    ]),
                    0, 160,
                ),
            ]
            for (mid, mkind, mscope, mname, mprice, mapicr, mchatcr, mquota, mdays, mrate, mbadge, mfeat, mpop, msort) in merged_seeds:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO billing_catalog (
                        id, kind, product_scope, name, price_inr, credits, chat_credits, monthly_quota, validity_days,
                        rate_limit, badge, features_json, popular, active, sort_order, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                    """,
                    (mid, mkind, mscope, mname, mprice, mapicr, mchatcr, mquota, mdays, mrate, mbadge, mfeat, mpop, msort, now_iso),
                )

        # Seed provisional MeraRashifal Technologies billing settings if missing
        inv_existing = conn.execute("SELECT COUNT(*) AS c FROM invoices").fetchone()["c"]
        default_bsettings = {
            "invoice_prefix": (os.getenv("INVOICE_PREFIX") or "TMP-MRAPI-").strip(),
            "invoice_next_seq": str(max(1, inv_existing + 1)),
            "seller_name": (os.getenv("INVOICE_SELLER_NAME") or "MeraRashifal Technologies").strip(),
            "seller_subtitle": (
                os.getenv("INVOICE_SELLER_SUBTITLE")
                or "AstroAllAPI — Universal Vedic, Western & AI Astrology Infrastructure"
            ).strip(),
            "seller_email": (os.getenv("INVOICE_SELLER_EMAIL") or "support@astroallapi.com").strip(),
            "seller_gstin": (os.getenv("INVOICE_SELLER_GSTIN") or "").strip(),
            "seller_address": (
                os.getenv("INVOICE_SELLER_ADDRESS")
                or "Mall Road, Ashinsa Khand 2, Indirapuram, Ghaziabad, U.P. Pin: 202014."
            ).strip(),
            "bill_mode_note": "Temporary provisional bill numbers until consolidated with MeraRashifal.com billing.",
            "default_api_credits": "3",
            "default_pdf_credits": "10",
        }
        for k, v in default_bsettings.items():
            conn.execute(
                "INSERT OR IGNORE INTO billing_settings (key, value, updated_at) VALUES (?, ?, ?)",
                (k, v, now_iso),
            )

        conn.execute("""
            CREATE TABLE IF NOT EXISTS endpoint_credit_pricing (
                endpoint_path TEXT PRIMARY KEY,
                category TEXT NOT NULL DEFAULT 'API',
                label TEXT DEFAULT '',
                credits_cost REAL NOT NULL DEFAULT 3.0,
                updated_at TEXT NOT NULL,
                updated_by TEXT DEFAULT ''
            )
        """)

        # White-label PDF branding profiles per developer user
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pdf_brand_profiles (
                user_id TEXT PRIMARY KEY,
                company_name TEXT DEFAULT '',
                tagline TEXT DEFAULT '',
                logo_path TEXT DEFAULT '',
                logo_url TEXT DEFAULT '',
                website TEXT DEFAULT '',
                email TEXT DEFAULT '',
                phone TEXT DEFAULT '',
                address TEXT DEFAULT '',
                footer_text TEXT DEFAULT '',
                bg_color TEXT DEFAULT '#FFFFFF',
                card_bg_color TEXT DEFAULT '#F8F9FA',
                header_color TEXT DEFAULT '#1B365D',
                header_text_color TEXT DEFAULT '#FFFFFF',
                accent_color TEXT DEFAULT '#B8860B',
                text_color TEXT DEFAULT '#2C3E50',
                header_font TEXT DEFAULT 'Helvetica',
                text_font TEXT DEFAULT 'Helvetica',
                updated_at TEXT DEFAULT ''
            )
        """)

        # Keep API keys active 24/7 for all email-verified accounts (clears legacy logout deactivations)
        conn.execute("UPDATE users SET is_active=1 WHERE is_active=0 AND email_verified=1")
        conn.commit()


def normalize_mobile(mobile: str) -> str:
    mobile = mobile.strip()
    clean = re.sub(r'[\s\-\(\)]', '', mobile)
    if not clean.startswith('+'):
        if len(clean) == 10 and clean.isdigit():
            clean = '+91' + clean
        elif clean.startswith('91') and len(clean) == 12:
            clean = '+' + clean
    return clean


def _hash_password(password: str, salt: Optional[str] = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000)
    return f"{salt}${dk.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash or "$" not in stored_hash:
        return False
    salt, _ = stored_hash.split("$", 1)
    return hmac.compare_digest(_hash_password(password, salt), stored_hash)


def _grant_signup_bonus(conn: sqlite3.Connection, user_id: str, now: str) -> None:
    conn.execute(
        """
        INSERT INTO ledger_entries (user_id, entry_type, category, amount, balance_after, description, reference_id, created_at)
        VALUES (?, 'CREDIT', 'SIGNUP_BONUS', 100.0, 100.0, 'Welcome Developer Sandbox starter credits', ?, ?)
        """,
        (user_id, f"BONUS-{user_id[:8].upper()}", now),
    )


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _create_user_record(
    conn: sqlite3.Connection,
    *,
    mobile: str = "",
    email: str = "",
    canonical_email: str = "",
    email_verified: int = 0,
    is_active: int = 1,
    name: str = "",
    password_hash: str = "",
    auth_provider: str = "mobile",
    provider_id: str = "",
) -> Dict:
    user_id = str(uuid.uuid4())
    api_key = "ask_" + uuid.uuid4().hex
    now = datetime.now().isoformat()
    email_clean = (email or "").lower().strip()
    canon = canonical_email or (canonicalize_email(email_clean) if "@" in email_clean else "")
    # Ensure mobile keeps unique constraint happy if multiple email/oauth users have empty mobile
    db_mobile = mobile if mobile else f"user:{user_id[:12]}"
    conn.execute(
        """
        INSERT INTO users (
            id, mobile, name, email, canonical_email, email_verified,
            password_hash, auth_provider, provider_id,
            api_key, created_at, last_seen, is_active, plan_id, credit_balance, monthly_quota
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'free', 100.0, 500)
        """,
        (
            user_id, db_mobile, name, email_clean, canon, int(email_verified),
            password_hash, auth_provider, provider_id, api_key, now, now, int(is_active),
        ),
    )
    _grant_signup_bonus(conn, user_id, now)
    conn.commit()
    row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return dict(row)


# ─── Auth Flows ───────────────────────────────────────────────────────────────

def send_otp(mobile: str) -> Dict:
    mobile = normalize_mobile(mobile)
    otp = "1234"
    with get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO otp_sessions (mobile, otp, created_at, verified)
            VALUES (?, ?, ?, 0)
            """,
            (mobile, otp, datetime.now().isoformat()),
        )
        conn.commit()
    return {"status": "sent", "mobile": mobile, "message": "OTP sent successfully"}


def verify_otp_and_login(mobile: str, otp: str) -> Optional[Dict]:
    mobile = normalize_mobile(mobile)
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM otp_sessions WHERE mobile = ?", (mobile,)).fetchone()
        if not row or str(row["otp"]).strip() != str(otp).strip():
            return None
        conn.execute("UPDATE otp_sessions SET verified=1 WHERE mobile=?", (mobile,))
        user = conn.execute("SELECT * FROM users WHERE mobile=?", (mobile,)).fetchone()
        now = datetime.now().isoformat()
        if not user:
            return _create_user_record(conn, mobile=mobile, auth_provider="mobile", email_verified=1, is_active=1)
        conn.execute("UPDATE users SET is_active=1, last_seen=? WHERE id=?", (now, user["id"]))
        conn.commit()
        return dict(conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())


def register_email_user(email: str, password: str, name: str = "") -> Dict:
    email_clean, canonical = validate_and_standardize_email(email)
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT * FROM users WHERE lower(email)=? OR (canonical_email != '' AND canonical_email=?)",
            (email_clean, canonical),
        ).fetchone()
        if existing:
            raise ValueError("An account with this email already exists. Please sign in instead.")
        pw_hash = _hash_password(password)
        return _create_user_record(
            conn,
            email=email_clean,
            canonical_email=canonical,
            email_verified=0,
            is_active=0,
            name=name.strip() or email_clean.split("@")[0],
            password_hash=pw_hash,
            auth_provider="email",
        )


def authenticate_email_user(email: str, password: str) -> Optional[Dict]:
    email_clean = (email or "").lower().strip()
    if "@" not in email_clean:
        return None
    canonical = canonicalize_email(email_clean)
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE lower(email)=?", (email_clean,)).fetchone()
        if not user and canonical:
            user = conn.execute("SELECT * FROM users WHERE canonical_email=?", (canonical,)).fetchone()
        if not user or not _verify_password(password, user["password_hash"] or ""):
            return None
        # Do NOT activate or log in an unverified account
        if int(user["email_verified"] or 0) != 1:
            return dict(user)
        now = datetime.now().isoformat()
        conn.execute("UPDATE users SET is_active=1, last_seen=? WHERE id=?", (now, user["id"]))
        conn.commit()
        return dict(conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())


def get_user_by_email(email: str) -> Optional[Dict]:
    email_clean = (email or "").lower().strip()
    if "@" not in email_clean:
        return None
    canonical = canonicalize_email(email_clean)
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE lower(email)=?", (email_clean,)).fetchone()
        if not row and canonical:
            row = conn.execute("SELECT * FROM users WHERE canonical_email=?", (canonical,)).fetchone()
        return dict(row) if row else None


def can_resend_verification(user_id: str, cooldown_seconds: int = 45) -> bool:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT created_at FROM email_verifications WHERE user_id=? ORDER BY created_at DESC LIMIT 1",
            (user_id,),
        ).fetchone()
        if not row:
            return True
        try:
            elapsed = (datetime.now() - datetime.fromisoformat(row["created_at"])).total_seconds()
            return elapsed >= cooldown_seconds
        except Exception:
            return True


def create_email_verification_token(user_id: str, email: str, hours: int = 24) -> str:
    token = secrets.token_urlsafe(32)
    token_hash = _hash_token(token)
    now = datetime.now()
    expires = now + timedelta(hours=hours)
    with get_conn() as conn:
        conn.execute("UPDATE email_verifications SET used=1 WHERE user_id=? AND used=0", (user_id,))
        conn.execute(
            """
            INSERT INTO email_verifications (token_hash, user_id, email, created_at, expires_at, used)
            VALUES (?, ?, ?, ?, ?, 0)
            """,
            (token_hash, user_id, email.lower().strip(), now.isoformat(), expires.isoformat()),
        )
        conn.commit()
    return token


def verify_email_token(token: str) -> Optional[Dict]:
    if not token:
        return None
    token_hash = _hash_token(token)
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM email_verifications WHERE token_hash=? AND used=0",
            (token_hash,),
        ).fetchone()
        if not row:
            return None
        if datetime.fromisoformat(row["expires_at"]) < datetime.now():
            return None
        conn.execute("UPDATE email_verifications SET used=1 WHERE token_hash=?", (token_hash,))
        now = datetime.now().isoformat()
        conn.execute(
            "UPDATE users SET email_verified=1, is_active=1, last_seen=? WHERE id=?",
            (now, row["user_id"]),
        )
        conn.commit()
        user = conn.execute("SELECT * FROM users WHERE id=?", (row["user_id"],)).fetchone()
        return dict(user) if user else None


def create_password_reset_token(user_id: str, email: str, minutes: int = 30) -> str:
    token = secrets.token_urlsafe(32)
    token_hash = _hash_token(token)
    now = datetime.now()
    expires = now + timedelta(minutes=minutes)
    with get_conn() as conn:
        conn.execute("UPDATE password_resets SET used=1 WHERE user_id=? AND used=0", (user_id,))
        conn.execute(
            """
            INSERT INTO password_resets (token_hash, user_id, email, created_at, expires_at, used)
            VALUES (?, ?, ?, ?, ?, 0)
            """,
            (token_hash, user_id, email.lower().strip(), now.isoformat(), expires.isoformat()),
        )
        conn.commit()
    return token


def validate_password_reset_token(token: str) -> Optional[Dict]:
    if not token:
        return None
    token_hash = _hash_token(token)
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM password_resets WHERE token_hash=? AND used=0",
            (token_hash,),
        ).fetchone()
        if not row:
            return None
        if datetime.fromisoformat(row["expires_at"]) < datetime.now():
            return None
        return dict(row)


def reset_password_with_token(token: str, new_password: str) -> Optional[Dict]:
    if not token:
        return None
    token_hash = _hash_token(token)
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM password_resets WHERE token_hash=? AND used=0",
            (token_hash,),
        ).fetchone()
        if not row:
            return None
        if datetime.fromisoformat(row["expires_at"]) < datetime.now():
            return None
        pw_hash = _hash_password(new_password)
        now = datetime.now().isoformat()
        conn.execute("UPDATE password_resets SET used=1 WHERE token_hash=?", (token_hash,))
        conn.execute(
            "UPDATE users SET password_hash=?, email_verified=1, is_active=1, last_seen=? WHERE id=?",
            (pw_hash, now, row["user_id"]),
        )
        # Invalidate prior sessions for security after password change
        conn.execute("DELETE FROM sessions WHERE user_id=?", (row["user_id"],))
        conn.commit()
        user = conn.execute("SELECT * FROM users WHERE id=?", (row["user_id"],)).fetchone()
        return dict(user) if user else None


def create_magic_link(email: str) -> Tuple[str, str]:
    email_clean, _ = validate_and_standardize_email(email)
    token = secrets.token_urlsafe(32)
    now = datetime.now()
    expires = now + timedelta(minutes=20)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO magic_links (token, email, created_at, expires_at, used) VALUES (?, ?, ?, ?, 0)",
            (token, email_clean, now.isoformat(), expires.isoformat()),
        )
        conn.commit()
    return token, email_clean


def verify_magic_link(token: str) -> Optional[Dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM magic_links WHERE token=? AND used=0", (token,)).fetchone()
        if not row:
            return None
        if datetime.fromisoformat(row["expires_at"]) < datetime.now():
            return None
        conn.execute("UPDATE magic_links SET used=1 WHERE token=?", (token,))
        email_clean = row["email"].lower().strip()
        canonical = canonicalize_email(email_clean) if "@" in email_clean else ""
        user = conn.execute(
            "SELECT * FROM users WHERE lower(email)=? OR (canonical_email != '' AND canonical_email=?)",
            (email_clean, canonical),
        ).fetchone()
        now = datetime.now().isoformat()
        if not user:
            return _create_user_record(
                conn,
                email=email_clean,
                canonical_email=canonical,
                email_verified=1,
                is_active=1,
                name=email_clean.split("@")[0],
                auth_provider="magic_link",
            )
        conn.execute("UPDATE users SET email_verified=1, is_active=1, last_seen=? WHERE id=?", (now, user["id"]))
        conn.commit()
        return dict(conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())


def upsert_oauth_user(provider: str, provider_id: str, email: str, name: str = "") -> Dict:
    email_clean = (email or "").lower().strip()
    canonical = canonicalize_email(email_clean) if "@" in email_clean else ""
    with get_conn() as conn:
        user = None
        if provider_id:
            user = conn.execute(
                "SELECT * FROM users WHERE auth_provider=? AND provider_id=?",
                (provider, str(provider_id)),
            ).fetchone()
        if not user and email_clean:
            user = conn.execute(
                "SELECT * FROM users WHERE lower(email)=? OR (canonical_email != '' AND canonical_email=?)",
                (email_clean, canonical),
            ).fetchone()
        now = datetime.now().isoformat()
        if not user:
            return _create_user_record(
                conn,
                email=email_clean,
                canonical_email=canonical,
                email_verified=1,
                is_active=1,
                name=name or (email_clean.split("@")[0] if email_clean else f"{provider.title()} Developer"),
                auth_provider=provider,
                provider_id=str(provider_id),
            )
        conn.execute(
            "UPDATE users SET email_verified=1, is_active=1, last_seen=?, name=COALESCE(NULLIF(name,''), ?), provider_id=COALESCE(NULLIF(provider_id,''), ?) WHERE id=?",
            (now, name, str(provider_id), user["id"]),
        )
        conn.commit()
        return dict(conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())


# ─── Sessions ─────────────────────────────────────────────────────────────────

def create_session(user_id: str, days: int = 30) -> str:
    token = secrets.token_urlsafe(32)
    now = datetime.now()
    exp = now + timedelta(days=days)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, user_id, now.isoformat(), exp.isoformat()),
        )
        conn.commit()
    return token


def get_user_by_session(token: str) -> Optional[Dict]:
    if not token:
        return None
    with get_conn() as conn:
        sess = conn.execute("SELECT * FROM sessions WHERE token=?", (token,)).fetchone()
        if not sess:
            return None
        if datetime.fromisoformat(sess["expires_at"]) < datetime.now():
            conn.execute("DELETE FROM sessions WHERE token=?", (token,))
            conn.commit()
            return None
        user = conn.execute("SELECT * FROM users WHERE id=?", (sess["user_id"],)).fetchone()
        if not user or not user["is_active"]:
            return None
        return dict(user)


def delete_session(token: str) -> None:
    if not token:
        return
    with get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE token=?", (token,))
        conn.commit()


def logout_user(user_id: str) -> bool:
    """Revoke all browser sessions for a user while keeping their API key active."""
    with get_conn() as conn:
        user = conn.execute("SELECT 1 FROM users WHERE id=?", (user_id,)).fetchone()
        del_res = conn.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        conn.commit()
        return bool(user or del_res.rowcount > 0)


def logout_user_by_key(api_key: str) -> bool:
    """Revoke browser sessions associated with an API key while keeping the key active."""
    with get_conn() as conn:
        user = conn.execute("SELECT id FROM users WHERE api_key=?", (api_key,)).fetchone()
        if user:
            conn.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
        conn.commit()
        return user is not None


# ─── Lookups & Key Management ─────────────────────────────────────────────────

def get_user_by_id(user_id: str) -> Optional[Dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(row) if row else None


def get_user_by_key(api_key: str) -> Optional[Dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE api_key=?", (api_key,)).fetchone()
        return dict(row) if row else None


def _sync_unified_key_to_chat_db(user_id: str, new_key: str) -> None:
    chat_db = os.getenv("CHAT_DB_PATH", "/opt/chat-astro-api/chat_saas.db").strip()
    if not chat_db or not os.path.isfile(chat_db):
        fallback_win = "D:/chat-astro-api/chat_saas.db"
        if os.path.isfile(fallback_win):
            chat_db = fallback_win
        else:
            return
    try:
        c = sqlite3.connect(chat_db, timeout=5.0, check_same_thread=False)
        try:
            c.execute(
                """
                UPDATE tenants
                SET unified_api_key=?,
                    kundli_api_key=CASE WHEN kundli_provider='astroallapi' THEN ? ELSE kundli_api_key END,
                    updated_at=?
                WHERE sso_user_id=?
                """,
                (new_key, new_key, datetime.now().isoformat(), user_id),
            )
            c.commit()
        finally:
            c.close()
    except Exception:
        pass


def _grant_chat_credits_to_saas(
    user: sqlite3.Row,
    chat_credits: int,
    *,
    validity_days: int = 365,
    item_title: str = "",
    invoice_number: str = "",
) -> int:
    """Credit unified Chat & Voice balance inside chat_saas.db during unified AstroAllAPI checkout."""
    if int(chat_credits or 0) <= 0:
        return 0
    chat_db = os.getenv("CHAT_DB_PATH", "/opt/chat-astro-api/chat_saas.db").strip()
    if not chat_db or not os.path.isfile(chat_db):
        fallback_win = "D:/chat-astro-api/chat_saas.db"
        if os.path.isfile(fallback_win):
            chat_db = fallback_win
        else:
            return 0
    now_dt = datetime.now()
    now_iso = now_dt.isoformat()
    v_days = max(30, int(validity_days or 365))
    try:
        c = sqlite3.connect(chat_db, timeout=10.0, check_same_thread=False)
        c.row_factory = sqlite3.Row
        try:
            u_dict = dict(user)
            row = c.execute("SELECT * FROM tenants WHERE sso_user_id=?", (u_dict["id"],)).fetchone()
            if not row and u_dict.get("email"):
                row = c.execute("SELECT * FROM tenants WHERE lower(email)=?", (u_dict["email"].lower().strip(),)).fetchone()
            if not row:
                tid = f"ten_{secrets.token_hex(8)}"
                pk = f"pk_live_{secrets.token_hex(16)}"
                sk = f"sk_live_{secrets.token_hex(24)}"
                new_exp = (now_dt + timedelta(days=v_days)).isoformat()
                c.execute(
                    """
                    INSERT INTO tenants (
                        id, sso_user_id, email, name, company_name, unified_api_key, public_key, secret_key,
                        allowed_domains, kundli_provider, kundli_api_key, cumulative_credits,
                        credits_expires_at, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, '*', 'astroallapi', ?, ?, ?, ?, ?)
                    """,
                    (
                        tid,
                        u_dict["id"],
                        (u_dict.get("email") or "").lower().strip(),
                        u_dict.get("name") or "Astro Partner",
                        u_dict.get("company_name") or "",
                        u_dict["api_key"],
                        pk,
                        sk,
                        u_dict["api_key"],
                        int(chat_credits),
                        new_exp,
                        now_iso,
                        now_iso,
                    ),
                )
                new_bal = int(chat_credits)
            else:
                tid = row["id"]
                curr = int(row["cumulative_credits"] or 0)
                new_bal = curr + int(chat_credits)
                base_dt = now_dt
                if row["credits_expires_at"]:
                    try:
                        parsed = datetime.fromisoformat(row["credits_expires_at"])
                        if parsed > base_dt:
                            base_dt = parsed
                    except ValueError:
                        pass
                new_exp = (base_dt + timedelta(days=v_days)).isoformat()
                c.execute(
                    """
                    UPDATE tenants
                    SET sso_user_id=COALESCE(NULLIF(sso_user_id,''), ?),
                        unified_api_key=?,
                        cumulative_credits=?,
                        credits_expires_at=?,
                        updated_at=?
                    WHERE id=?
                    """,
                    (u_dict["id"], u_dict["api_key"], new_bal, new_exp, now_iso, tid),
                )

            c.execute(
                """
                INSERT INTO platform_ledger (
                    id, tenant_id, entry_type, action_key, credits_delta, balance_after,
                    unit_rate_used, note, created_at
                ) VALUES (?, ?, 'credit', 'unified_pack_purchase', ?, ?, 0, ?, ?)
                """,
                (
                    f"ldg_{secrets.token_hex(8)}",
                    tid,
                    int(chat_credits),
                    new_bal,
                    f"{item_title or 'Unified Recharge'} (+{int(chat_credits)} Chat Credits · Invoice {invoice_number})",
                    now_iso,
                ),
            )
            c.commit()
            return new_bal
        finally:
            c.close()
    except Exception:
        return 0


def _read_chat_balance_for_user(user_id: str) -> Dict[str, Any]:
    chat_db = os.getenv("CHAT_DB_PATH", "/opt/chat-astro-api/chat_saas.db").strip()
    if not chat_db or not os.path.isfile(chat_db):
        fallback_win = "D:/chat-astro-api/chat_saas.db"
        chat_db = fallback_win if os.path.isfile(fallback_win) else ""
    if not chat_db:
        return {"connected": False, "chat_credits": 0, "chat_expires_at": ""}
    try:
        c = sqlite3.connect(f"file:{chat_db}?mode=ro", uri=True, timeout=4.0)
        c.row_factory = sqlite3.Row
        try:
            row = c.execute(
                "SELECT cumulative_credits, credits_expires_at FROM tenants WHERE sso_user_id=?",
                (user_id,),
            ).fetchone()
            if not row:
                return {"connected": True, "chat_credits": 0, "chat_expires_at": ""}
            return {
                "connected": True,
                "chat_credits": int(row["cumulative_credits"] or 0),
                "chat_expires_at": row["credits_expires_at"] or "",
            }
        finally:
            c.close()
    except Exception:
        return {"connected": False, "chat_credits": 0, "chat_expires_at": ""}


def regenerate_api_key(user_id: str) -> Optional[str]:
    new_key = "ask_" + uuid.uuid4().hex
    with get_conn() as conn:
        res = conn.execute("UPDATE users SET api_key=? WHERE id=?", (new_key, user_id))
        conn.commit()
        if res.rowcount > 0:
            _sync_unified_key_to_chat_db(user_id, new_key)
            return new_key
        return None


def update_user_profile(
    user_id: str,
    name: str,
    email: str,
    company_name: str,
    gstin: str,
    billing_address: str,
    mobile: str = "",
    country_iso: str = "IN",
    billing_country: str = "",
    billing_state: str = "",
    billing_postal_code: str = "",
    billing_city: str = "",
    update_login_email: bool = True,
) -> Optional[Dict]:
    email_raw = (email or "").strip()
    email_clean = ""
    canonical = ""
    if email_raw and update_login_email:
        email_clean, canonical = validate_and_standardize_email(email_raw)

    mobile_raw = (mobile or "").strip()
    mobile_e164: Optional[str] = None
    if mobile_raw:
        mobile_e164 = validate_mobile_number(mobile_raw, country_iso=(country_iso or "IN"))["e164"]

    b_country_in = (billing_country or "").strip().upper()
    b_state_in = (billing_state or "").strip()
    b_postal_in = (billing_postal_code or "").strip()
    b_city_in = (billing_city or "").strip()

    validated_loc: Optional[Dict[str, Any]] = None
    if b_state_in or b_postal_in:
        validated_loc = validate_billing_address_fields(
            country_iso=b_country_in or "IN",
            state=b_state_in,
            postal_code=b_postal_in,
            city=b_city_in,
            street_address=billing_address,
            require_street=False,
        )
    elif b_country_in:
        get_country_address_rules(b_country_in)

    with get_conn() as conn:
        current = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not current:
            return None
        if update_login_email:
            if email_clean:
                clash = conn.execute(
                    "SELECT id FROM users WHERE id != ? AND (lower(email)=? OR (canonical_email != '' AND canonical_email=?))",
                    (user_id, email_clean, canonical),
                ).fetchone()
                if clash:
                    raise ValueError("This email address is already linked to another account.")
            email_changed = email_clean and (email_clean != (current["email"] or "").lower().strip())
            new_verified = 0 if email_changed else int(current["email_verified"] or 0)
            final_email = email_clean
            final_canon = canonical
        else:
            final_email = current["email"] or ""
            final_canon = current["canonical_email"] or ""
            new_verified = int(current["email_verified"] or 0)

        final_mobile = mobile_e164 if mobile_e164 is not None else (current["mobile"] or "")
        final_b_country = (
            validated_loc["country_iso"]
            if validated_loc
            else (b_country_in or (current["billing_country"] or "IN"))
        )
        final_b_state = (
            validated_loc["state_name"]
            if validated_loc
            else (current["billing_state"] or "")
        )
        final_b_postal = (
            validated_loc["postal_code"]
            if validated_loc
            else (current["billing_postal_code"] or "")
        )
        final_b_city = (
            validated_loc["city"]
            if validated_loc
            else (b_city_in if b_city_in else (current["billing_city"] or ""))
        )

        conn.execute(
            """
            UPDATE users
            SET name=?, email=?, canonical_email=?, email_verified=?, mobile=?,
                company_name=?, gstin=?, billing_address=?,
                billing_country=?, billing_state=?, billing_postal_code=?, billing_city=?
            WHERE id=?
            """,
            (
                name.strip(),
                final_email,
                final_canon,
                new_verified,
                final_mobile,
                company_name.strip(),
                gstin.strip().upper(),
                billing_address.strip(),
                final_b_country,
                final_b_state,
                final_b_postal,
                final_b_city,
                user_id,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(row) if row else None


# ─── Usage Metering, Ledger & Invoices ────────────────────────────────────────

def increment_request_count(api_key: str):
    try:
        with get_conn() as conn:
            conn.execute(
                "UPDATE users SET request_count = request_count + 1, last_seen = ? WHERE api_key = ?",
                (datetime.now().isoformat(), api_key),
            )
            conn.commit()
    except Exception:
        pass


def log_api_usage_and_deduct(
    user_id: str,
    api_key: str,
    endpoint: str,
    method: str,
    status_code: int,
    latency_ms: int,
    credits_used: float = 1.0,
    lang: str = "en",
    ip_address: str = "",
    is_admin: bool = False,
) -> None:
    now = datetime.now().isoformat()
    try:
        with get_conn() as conn:
            u_row = conn.execute("SELECT email, email_verified FROM users WHERE id = ?", (user_id,)).fetchone()
            admin_exempt = bool(is_admin) or (u_row is not None and is_admin_user(dict(u_row)))
            effective_credits = 0.0 if admin_exempt else credits_used
            conn.execute(
                """
                INSERT INTO api_usage_logs (user_id, api_key, endpoint, method, status_code, latency_ms, credits_used, lang, ip_address, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, api_key, endpoint, method, status_code, latency_ms, effective_credits, lang, ip_address, now),
            )
            if admin_exempt:
                conn.execute("UPDATE users SET last_seen = ? WHERE id = ?", (now, user_id))
            elif status_code < 400 and credits_used > 0:
                conn.execute(
                    "UPDATE users SET credit_balance = MAX(0.0, COALESCE(credit_balance, 0.0) - ?), last_seen = ? WHERE id = ?",
                    (credits_used, now, user_id),
                )
            conn.commit()
    except Exception:
        pass


def get_invoice_tax_rate() -> float:
    try:
        return max(0.0, float(os.getenv("INVOICE_TAX_RATE", "0.0") or "0.0"))
    except Exception:
        return 0.0


def _format_catalog_row(row: sqlite3.Row) -> Dict[str, Any]:
    try:
        features = json.loads(row["features_json"] or "[]")
    except Exception:
        features = []
    badge = row["badge"] or ""
    price_val = float(row["price_inr"] or 0.0)
    price_clean = int(price_val) if price_val.is_integer() else round(price_val, 2)
    keys = row.keys()
    scope = ((row["product_scope"] if "product_scope" in keys else "api") or "api").strip().lower()
    chat_cr = int(row["chat_credits"] or 0) if "chat_credits" in keys else 0
    rpm_val = int(row["rate_limit_rpm"] or 0) if "rate_limit_rpm" in keys else 0
    burst_val = int(row["burst_rps"] or 0) if "burst_rps" in keys else 0
    pdf_rpm_val = int(row["pdf_rpm"] or 0) if "pdf_rpm" in keys else 0
    rzp_plan_id = (row["razorpay_plan_id"] or "").strip() if "razorpay_plan_id" in keys else ""
    rate_label = (row["rate_limit"] or "").strip()
    if not rate_label and rpm_val > 0:
        rate_label = f"{rpm_val:,} req/min"
    elif not rate_label and (row["kind"] or "") == "plan" and "rate_limit_rpm" in keys:
        rate_label = "Unlimited req/min"
    scope_labels = {
        "api": "API Data Only",
        "chat": "Chat & Voice Only",
        "combined": "Combined (API + Chat)",
    }
    return {
        "id": row["id"],
        "kind": row["kind"],
        "product_scope": scope,
        "scope_label": scope_labels.get(scope, "API Data Only"),
        "name": row["name"],
        "label": row["name"],
        "price_inr": price_clean,
        "amount_inr": price_clean,
        "credits": int(row["credits"] or 0),
        "chat_credits": chat_cr,
        "monthly_quota": int(row["monthly_quota"] or 0),
        "validity_days": int(row["validity_days"] or 0),
        "rate_limit": rate_label,
        "rate_limit_rpm": rpm_val,
        "burst_rps": burst_val,
        "pdf_rpm": pdf_rpm_val,
        "razorpay_plan_id": rzp_plan_id,
        "supports_autopay": bool(rzp_plan_id and (row["kind"] or "") == "plan"),
        "badge": badge,
        "bonus": badge,
        "features": features if isinstance(features, list) else [],
        "popular": bool(row["popular"]),
        "active": bool(row["active"]),
        "sort_order": int(row["sort_order"] or 0),
        "updated_at": row["updated_at"],
    }


def list_billing_catalog(kind: Optional[str] = None, active_only: bool = True) -> List[Dict[str, Any]]:
    clauses: List[str] = []
    params: List[Any] = []
    if kind:
        clauses.append("kind=?")
        params.append(kind)
    if active_only:
        clauses.append("active=1")
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM billing_catalog {where} ORDER BY sort_order ASC, price_inr ASC, id ASC",
            tuple(params),
        ).fetchall()
    return [_format_catalog_row(r) for r in rows]


def get_active_plans_list() -> List[Dict[str, Any]]:
    items = list_billing_catalog(kind="plan", active_only=True)
    return items if items else list(PLANS_CATALOG.values())


def get_active_packs_list() -> List[Dict[str, Any]]:
    items = list_billing_catalog(kind="pack", active_only=True)
    return items if items else list(RECHARGE_PACKS)


def validate_and_apply_coupon(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    coupon_code: Optional[str],
    original_subtotal: float,
    item_id: str = "",
    scope: str = "api",
) -> Dict[str, Any]:
    clean_code = (coupon_code or "").strip().upper()
    if not clean_code:
        return {"coupon_id": "", "coupon_code": "", "discount_amount": 0.0, "description": ""}

    row = conn.execute("SELECT * FROM discount_coupons WHERE code=?", (clean_code,)).fetchone()
    if not row or not int(row["active"] or 0):
        raise ValueError(f"Coupon '{clean_code}' is invalid or inactive.")

    c_scope = (row["scope"] or "all").lower()
    req_scope = scope.lower()
    if c_scope not in ("all", req_scope) and not (req_scope == "combined" and c_scope in ("api", "chat", "combined")):
        raise ValueError(f"Coupon '{clean_code}' is not valid for {req_scope.upper()} purchases.")

    exp = (row["expires_at"] or "").strip()
    if exp:
        try:
            exp_dt = datetime.fromisoformat(exp if len(exp) > 10 else f"{exp}T23:59:59")
            if exp_dt < datetime.now():
                raise ValueError(f"Coupon '{clean_code}' has expired.")
        except ValueError as exc:
            if "expired" in str(exc).lower():
                raise

    min_order = float(row["min_order_inr"] or 0.0)
    if original_subtotal < min_order:
        raise ValueError(f"Coupon '{clean_code}' requires a minimum order of ₹{min_order:,.0f}.")

    app_items = [x.strip() for x in (row["applicable_items"] or "").split(",") if x.strip()]
    if app_items and item_id not in app_items:
        raise ValueError(f"Coupon '{clean_code}' does not apply to the selected plan or pack.")

    max_uses = int(row["max_uses"] or 0)
    times_used = int(row["times_used"] or 0)
    if max_uses > 0 and times_used >= max_uses:
        raise ValueError(f"Coupon '{clean_code}' usage limit has been reached.")

    per_user = int(row["per_user_limit"] or 0)
    if per_user > 0 and user_id:
        user_uses = conn.execute(
            "SELECT COUNT(*) AS c FROM coupon_redemptions WHERE coupon_id=? AND user_id=?",
            (row["id"], user_id),
        ).fetchone()["c"]
        if user_uses >= per_user:
            raise ValueError(f"You have already used coupon '{clean_code}'.")

    dtype = (row["discount_type"] or "percent").lower()
    dval = float(row["discount_value"] or 0.0)
    if dtype == "flat":
        disc = dval
    else:
        disc = original_subtotal * (dval / 100.0)
        cap = float(row["max_discount_inr"] or 0.0)
        if cap > 0:
            disc = min(disc, cap)

    # Keep at least ₹1.00 payable (Razorpay minimum INR charge is 100 paise)
    max_allowed_disc = max(0.0, round(original_subtotal - 1.0, 2))
    disc = round(min(max(0.0, disc), max_allowed_disc), 2)
    return {
        "coupon_id": row["id"],
        "coupon_code": clean_code,
        "discount_amount": disc,
        "description": row["description"] or "",
    }


def record_cart_intent(
    user_id: str,
    *,
    product_area: str = "api",
    item_id: str = "",
    item_title: str = "",
    amount_inr: float = 0.0,
    coupon_code: str = "",
) -> Dict[str, Any]:
    now = datetime.now().isoformat()
    clean_area = (product_area or "api").strip().lower()
    clean_item = (item_id or "").strip()
    clean_coupon = (coupon_code or "").strip().upper()
    with get_conn() as conn:
        existing = conn.execute(
            """
            SELECT id FROM cart_events
            WHERE user_id=? AND product_area=? AND item_id=? AND status IN ('OPEN', 'RECOVERED_SENT')
            ORDER BY updated_at DESC LIMIT 1
            """,
            (user_id, clean_area, clean_item),
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE cart_events
                SET item_title=?, amount_inr=?, coupon_code=?, updated_at=?
                WHERE id=?
                """,
                (item_title, float(amount_inr or 0.0), clean_coupon, now, existing["id"]),
            )
            cid = existing["id"]
        else:
            cid = f"cart_{uuid.uuid4().hex[:16]}"
            conn.execute(
                """
                INSERT INTO cart_events (
                    id, user_id, product_area, item_id, item_title, amount_inr, coupon_code, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'OPEN', ?, ?)
                """,
                (cid, user_id, clean_area, clean_item, item_title, float(amount_inr or 0.0), clean_coupon, now, now),
            )
        conn.commit()
        return dict(conn.execute("SELECT * FROM cart_events WHERE id=?", (cid,)).fetchone())


def _compute_purchase_quote(
    conn: sqlite3.Connection,
    user_row: sqlite3.Row,
    *,
    pack_id: Optional[str] = None,
    plan_id: Optional[str] = None,
    custom_amount_inr: Optional[float] = None,
    coupon_code: Optional[str] = None,
) -> Dict[str, Any]:
    now_dt = datetime.now()
    credits_to_add = 0.0
    chat_credits_to_add = 0
    original_subtotal = 0.0
    item_title = ""
    item_id = ""
    product_scope = "api"
    validity_days = 0
    new_plan_id = user_row["plan_id"] or "free"
    new_plan_exp = user_row["plan_expires_at"] or ""
    new_quota = int(user_row["monthly_quota"] or 500)
    category = "RECHARGE"

    def _credit_summary(api_cr: float, c_cr: int, v_days: int) -> str:
        parts = []
        if int(api_cr) > 0:
            parts.append(f"{int(api_cr):,} API")
        if int(c_cr) > 0:
            parts.append(f"{int(c_cr):,} Chat & Voice")
        core_txt = " + ".join(parts) if parts else "0"
        return f"{core_txt} Credits / {v_days} Days" if v_days > 0 else f"{core_txt} Credits"

    if plan_id and plan_id != "free":
        row = conn.execute(
            "SELECT * FROM billing_catalog WHERE id=? AND kind='plan' AND active=1",
            (plan_id,),
        ).fetchone()
        plan = _format_catalog_row(row) if row else PLANS_CATALOG.get(plan_id)
        if not plan or float(plan["price_inr"]) <= 0:
            raise ValueError("Invalid or inactive subscription plan selected")
        val_days = int(plan.get("validity_days") or 30)
        validity_days = val_days
        product_scope = (plan.get("product_scope") or "api").lower()
        original_subtotal = float(plan["price_inr"])
        credits_to_add = float(plan.get("credits") or 0)
        chat_credits_to_add = int(plan.get("chat_credits") or 0)
        item_id = plan["id"]
        item_title = f"{plan['name']} ({_credit_summary(credits_to_add, chat_credits_to_add, val_days)})"
        if product_scope in ("api", "combined"):
            new_plan_id = plan["id"]
            new_plan_exp = (now_dt + timedelta(days=val_days)).strftime("%Y-%m-%d")
            new_quota = int(plan.get("monthly_quota") or credits_to_add or new_quota)
        category = "PLAN_PURCHASE"
    elif pack_id:
        row = conn.execute(
            "SELECT * FROM billing_catalog WHERE id=? AND kind='pack' AND active=1",
            (pack_id,),
        ).fetchone()
        pack = _format_catalog_row(row) if row else next((p for p in RECHARGE_PACKS if p["id"] == pack_id), None)
        if not pack:
            raise ValueError("Invalid or inactive recharge pack selected")
        product_scope = (pack.get("product_scope") or "api").lower()
        validity_days = int(pack.get("validity_days") or (365 if product_scope in ("chat", "combined") else 0))
        original_subtotal = float(pack["amount_inr"])
        credits_to_add = float(pack.get("credits") or 0)
        chat_credits_to_add = int(pack.get("chat_credits") or 0)
        item_id = pack["id"]
        item_title = f"{pack['label']} ({_credit_summary(credits_to_add, chat_credits_to_add, validity_days)})"
    elif custom_amount_inr and custom_amount_inr >= 100:
        original_subtotal = round(float(custom_amount_inr), 2)
        credits_to_add = round(original_subtotal * 20.0, 0)
        item_id = "custom_recharge"
        item_title = f"Custom Prepaid Wallet Recharge ({int(credits_to_add):,} API Credits)"
    else:
        raise ValueError("Please choose a valid plan, pack, or amount >= ₹100")

    coupon_res = validate_and_apply_coupon(
        conn,
        user_id=user_row["id"],
        coupon_code=coupon_code,
        original_subtotal=original_subtotal,
        item_id=item_id,
        scope=product_scope,
    )
    discount_amount = float(coupon_res["discount_amount"])
    subtotal = round(original_subtotal - discount_amount, 2)
    if coupon_res["coupon_code"] and discount_amount > 0:
        item_title = f"{item_title} [Coupon {coupon_res['coupon_code']}: -₹{discount_amount:,.2f}]"

    tax_rate = get_invoice_tax_rate()
    tax_amount = round(subtotal * (tax_rate / 100.0), 2)
    total_amount = round(subtotal + tax_amount, 2)
    return {
        "pack_id": pack_id or "",
        "plan_id": plan_id or "",
        "product_scope": product_scope,
        "item_id": item_id,
        "item_title": item_title,
        "category": category,
        "original_subtotal": original_subtotal,
        "coupon_id": coupon_res["coupon_id"],
        "coupon_code": coupon_res["coupon_code"],
        "discount_amount": discount_amount,
        "subtotal": subtotal,
        "tax_rate": tax_rate,
        "tax_amount": tax_amount,
        "total_amount": total_amount,
        "credits_to_grant": credits_to_add,
        "chat_credits_to_grant": chat_credits_to_add,
        "validity_days": validity_days,
        "new_plan_id": new_plan_id,
        "new_plan_expires_at": new_plan_exp,
        "new_monthly_quota": new_quota,
    }


def validate_ga_measurement_id(raw_id: str) -> str:
    val = (raw_id or "").strip().upper()
    if not val:
        return ""
    if not re.match(r"^(G|GT)-[A-Z0-9]{4,20}$", val):
        raise ValueError("Invalid GA4 Measurement ID. Expected format like G-XXXXXXXXXX or GT-XXXXXXXXX.")
    return val


def get_ga_measurement_id() -> str:
    try:
        bset = get_billing_settings()
        db_val = (bset.get("ga_measurement_id") or "").strip().upper()
        if db_val and re.match(r"^(G|GT)-[A-Z0-9]{4,20}$", db_val):
            return db_val
    except Exception:
        pass
    env_val = (os.getenv("GA_MEASUREMENT_ID") or "").strip().upper()
    if env_val and re.match(r"^(G|GT)-[A-Z0-9]{4,20}$", env_val):
        return env_val
    return ""


def get_billing_settings(conn: Optional[sqlite3.Connection] = None) -> Dict[str, str]:
    defaults = {
        "invoice_prefix": (os.getenv("INVOICE_PREFIX") or "TMP-MRAPI-").strip(),
        "invoice_next_seq": "1",
        "seller_name": (os.getenv("INVOICE_SELLER_NAME") or "MeraRashifal Technologies").strip(),
        "seller_subtitle": (
            os.getenv("INVOICE_SELLER_SUBTITLE")
            or "AstroAllAPI — Universal Vedic, Western & AI Astrology Infrastructure"
        ).strip(),
        "seller_email": (os.getenv("INVOICE_SELLER_EMAIL") or "support@astroallapi.com").strip(),
        "seller_gstin": (os.getenv("INVOICE_SELLER_GSTIN") or "").strip(),
        "seller_address": (
            os.getenv("INVOICE_SELLER_ADDRESS")
            or "Mall Road, Ashinsa Khand 2, Indirapuram, Ghaziabad, U.P. Pin: 202014."
        ).strip(),
        "bill_mode_note": "Temporary provisional bill numbers until consolidated with MeraRashifal.com billing.",
        "ga_measurement_id": (os.getenv("GA_MEASUREMENT_ID") or "").strip().upper(),
    }
    own_conn = conn is None
    c = conn or get_conn()
    try:
        rows = c.execute("SELECT key, value FROM billing_settings").fetchall()
        for r in rows:
            defaults[r["key"]] = r["value"]
    except Exception:
        pass
    finally:
        if own_conn:
            c.close()
    return defaults


def _next_invoice_number(conn: sqlite3.Connection, now_dt: datetime) -> str:
    bset = get_billing_settings(conn)
    prefix = (bset.get("invoice_prefix") or "TMP-MRAPI-").strip()
    try:
        seq = max(1, int(bset.get("invoice_next_seq") or "1"))
    except ValueError:
        seq = conn.execute("SELECT COUNT(*) AS c FROM invoices").fetchone()["c"] + 1

    ym = now_dt.strftime("%Y%m")
    while True:
        candidate = f"{prefix}{ym}-{seq:04d}"
        exists = conn.execute("SELECT 1 FROM invoices WHERE invoice_number=?", (candidate,)).fetchone()
        if not exists:
            break
        seq += 1

    conn.execute(
        """
        INSERT INTO billing_settings (key, value, updated_at)
        VALUES ('invoice_next_seq', ?, ?)
        ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
        """,
        (str(seq + 1), now_dt.isoformat()),
    )
    return candidate


def _apply_credit_and_invoice(
    conn: sqlite3.Connection,
    user: sqlite3.Row,
    *,
    quote: Dict[str, Any],
    payment_method: str,
    gateway: str = "",
    gateway_order_id: str = "",
    gateway_payment_id: str = "",
    order_id: str = "",
    billing_snapshot: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    now_dt = datetime.now()
    now = now_dt.isoformat()
    curr_bal = float(user["credit_balance"] or 0.0)
    credits_to_add = float(quote.get("credits_to_grant") or 0.0)
    chat_credits_to_add = int(quote.get("chat_credits_to_grant") or 0)
    validity_days = int(quote.get("validity_days") or 365)
    new_bal = round(curr_bal + credits_to_add, 2)

    inv_id = str(uuid.uuid4())
    invoice_number = _next_invoice_number(conn, now_dt)

    snap = billing_snapshot or {}
    b_name = (snap.get("name") or user["name"] or "").strip()
    b_email = (snap.get("email") or user["email"] or "").strip()
    raw_u_mob = "" if str(user["mobile"] or "").startswith("user:") else (user["mobile"] or "")
    b_mobile = (snap.get("mobile") or raw_u_mob or "").strip()
    b_company = (snap.get("company_name") or user["company_name"] or "").strip()
    b_gstin = (snap.get("gstin") or user["gstin"] or "").strip()
    b_addr = (snap.get("billing_address") or user["billing_address"] or "").strip()
    b_city = (snap.get("city") or user["billing_city"] or "").strip()
    b_state = (snap.get("state") or user["billing_state"] or "").strip()
    b_postal = (snap.get("postal_code") or user["billing_postal_code"] or "").strip()
    u_c_iso = (user["billing_country"] or "IN").strip().upper()
    if snap.get("country"):
        b_country = snap["country"].strip()
    elif u_c_iso:
        try:
            b_country = get_country_address_rules(u_c_iso)["country_name"]
        except ValueError:
            b_country = u_c_iso
    else:
        b_country = ""

    conn.execute(
        """
        UPDATE users
        SET credit_balance=?, plan_id=?, plan_expires_at=?, monthly_quota=?
        WHERE id=?
        """,
        (new_bal, quote["new_plan_id"], quote["new_plan_expires_at"], quote["new_monthly_quota"], user["id"]),
    )
    conn.execute(
        """
        INSERT INTO invoices (
            id, invoice_number, user_id, item_title, subtotal, tax_rate, tax_amount,
            total_amount, currency, credits_added, chat_credits_added, payment_method, payment_status,
            gateway, gateway_order_id, gateway_payment_id, coupon_code, discount_amount, original_subtotal,
            billed_to_name, billed_to_email, billed_to_mobile, billed_to_company, billed_to_gstin,
            billed_to_address, billed_to_city, billed_to_state, billed_to_postal_code, billed_to_country, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'INR', ?, ?, ?, 'PAID', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            inv_id,
            invoice_number,
            user["id"],
            quote["item_title"],
            quote["subtotal"],
            quote["tax_rate"],
            quote["tax_amount"],
            quote["total_amount"],
            credits_to_add,
            chat_credits_to_add,
            payment_method,
            gateway,
            gateway_order_id,
            gateway_payment_id,
            quote.get("coupon_code") or "",
            float(quote.get("discount_amount") or 0.0),
            float(quote.get("original_subtotal") or quote["subtotal"]),
            b_name,
            b_email,
            b_mobile,
            b_company,
            b_gstin,
            b_addr,
            b_city,
            b_state,
            b_postal,
            b_country,
            now,
        ),
    )
    tax_note = f"incl. {int(quote['tax_rate'])}% GST" if quote["tax_rate"] > 0 else "No GST"
    conn.execute(
        """
        INSERT INTO ledger_entries (user_id, entry_type, category, amount, balance_after, description, reference_id, created_at)
        VALUES (?, 'CREDIT', ?, ?, ?, ?, ?, ?)
        """,
        (
            user["id"],
            quote["category"],
            credits_to_add,
            new_bal,
            f"{quote['item_title']} (₹{quote['total_amount']:,.2f} · {tax_note})",
            invoice_number,
            now,
        ),
    )

    c_code = (quote.get("coupon_code") or "").strip().upper()
    if c_code:
        c_row = conn.execute("SELECT id FROM discount_coupons WHERE code=?", (c_code,)).fetchone()
        if c_row:
            conn.execute(
                "UPDATE discount_coupons SET times_used = COALESCE(times_used, 0) + 1, updated_at=? WHERE id=?",
                (now, c_row["id"]),
            )
            conn.execute(
                """
                INSERT INTO coupon_redemptions (coupon_id, coupon_code, user_id, order_id, invoice_id, discount_amount, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (c_row["id"], c_code, user["id"], order_id or gateway_order_id, inv_id, float(quote.get("discount_amount") or 0.0), now),
            )

    conn.execute(
        "UPDATE cart_events SET status='CONVERTED', updated_at=? WHERE user_id=? AND status IN ('OPEN', 'RECOVERED_SENT')",
        (now, user["id"]),
    )

    chat_bal = 0
    if chat_credits_to_add > 0:
        chat_bal = _grant_chat_credits_to_saas(
            user,
            chat_credits_to_add,
            validity_days=validity_days,
            item_title=quote["item_title"],
            invoice_number=invoice_number,
        )

    return {
        "invoice_id": inv_id,
        "new_bal": new_bal,
        "chat_credits_added": chat_credits_to_add,
        "chat_bal": chat_bal,
    }


def prepare_payment_quote(
    user_id: str,
    *,
    pack_id: Optional[str] = None,
    plan_id: Optional[str] = None,
    custom_amount_inr: Optional[float] = None,
    coupon_code: Optional[str] = None,
) -> Dict[str, Any]:
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not user:
            raise ValueError("User not found")
        return _compute_purchase_quote(
            conn,
            user,
            pack_id=pack_id,
            plan_id=plan_id,
            custom_amount_inr=custom_amount_inr,
            coupon_code=coupon_code,
        )


def save_payment_order(
    user_id: str,
    *,
    gateway: str,
    gateway_order_id: str,
    quote: Dict[str, Any],
    return_to: str = "",
    billing_snapshot: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    po_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    snap = billing_snapshot or {}
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO payment_orders (
                id, user_id, gateway, gateway_order_id, pack_id, plan_id, product_scope,
                item_title, category, subtotal, tax_rate, tax_amount, total_amount,
                currency, credits_to_grant, chat_credits_to_grant, validity_days, new_plan_id, new_plan_expires_at,
                new_monthly_quota, status, return_to, coupon_code, discount_amount, original_subtotal,
                billed_to_name, billed_to_email, billed_to_mobile, billed_to_company, billed_to_gstin,
                billed_to_address, billed_to_city, billed_to_state, billed_to_postal_code, billed_to_country, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'INR', ?, ?, ?, ?, ?, ?, 'CREATED', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                po_id,
                user_id,
                gateway,
                gateway_order_id,
                quote["pack_id"],
                quote["plan_id"],
                quote.get("product_scope") or "api",
                quote["item_title"],
                quote["category"],
                quote["subtotal"],
                quote["tax_rate"],
                quote["tax_amount"],
                quote["total_amount"],
                quote["credits_to_grant"],
                int(quote.get("chat_credits_to_grant") or 0),
                int(quote.get("validity_days") or 0),
                quote["new_plan_id"],
                quote["new_plan_expires_at"],
                quote["new_monthly_quota"],
                return_to,
                quote.get("coupon_code") or "",
                float(quote.get("discount_amount") or 0.0),
                float(quote.get("original_subtotal") or quote["subtotal"]),
                (snap.get("name") or "").strip(),
                (snap.get("email") or "").strip(),
                (snap.get("mobile") or "").strip(),
                (snap.get("company_name") or "").strip(),
                (snap.get("gstin") or "").strip(),
                (snap.get("billing_address") or "").strip(),
                (snap.get("city") or "").strip(),
                (snap.get("state") or "").strip(),
                (snap.get("postal_code") or "").strip(),
                (snap.get("country") or "").strip(),
                now,
            ),
        )
        conn.commit()
        return dict(conn.execute("SELECT * FROM payment_orders WHERE id=?", (po_id,)).fetchone())


def get_payment_order_by_gateway_order_id(gateway_order_id: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM payment_orders WHERE gateway_order_id=?", (gateway_order_id,)).fetchone()
        return dict(row) if row else None


def finalize_paid_order(
    *,
    gateway_order_id: str,
    gateway_payment_id: str,
    payment_method: str = "Razorpay",
    expected_user_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Atomically & idempotently mark a payment_order PAID, credit the wallet,
    and generate an invoice + ledger entry. Safe against duplicate verify + webhook calls.
    """
    now = datetime.now().isoformat()
    conn = get_conn()
    try:
        conn.execute("BEGIN IMMEDIATE")
        order = conn.execute(
            "SELECT * FROM payment_orders WHERE gateway_order_id=?",
            (gateway_order_id,),
        ).fetchone()
        if not order:
            raise ValueError("Payment order not found.")
        if expected_user_id and order["user_id"] != expected_user_id:
            raise ValueError("Payment order does not belong to the signed-in user.")

        user = conn.execute("SELECT * FROM users WHERE id=?", (order["user_id"],)).fetchone()
        if not user:
            raise ValueError("Account no longer exists.")

        bset = get_billing_settings(conn)

        # Idempotent return if already finalized
        if order["status"] == "PAID":
            inv = conn.execute(
                "SELECT * FROM invoices WHERE gateway_order_id=? ORDER BY created_at DESC LIMIT 1",
                (gateway_order_id,),
            ).fetchone()
            inv_d = dict(inv) if inv else None
            if inv_d is not None:
                inv_d.update({k: bset[k] for k in ("seller_name", "seller_subtitle", "seller_email", "seller_gstin", "seller_address") if k in bset})
            conn.commit()
            return {
                "already_processed": True,
                "invoice": inv_d,
                "user": dict(user),
                "credit_balance": round(float(user["credit_balance"] or 0.0), 2),
                "plan_id": user["plan_id"],
                "plan_expires_at": user["plan_expires_at"],
                "return_to": order["return_to"] or "",
            }

        # Guard if payment_id already recorded elsewhere
        dup_pay = conn.execute(
            "SELECT id FROM payment_orders WHERE gateway_payment_id=? AND gateway_order_id != ?",
            (gateway_payment_id, gateway_order_id),
        ).fetchone()
        if dup_pay:
            raise ValueError("Duplicate payment ID detected.")

        quote = {
            "item_title": order["item_title"],
            "category": order["category"],
            "product_scope": (order["product_scope"] if "product_scope" in order.keys() else "api") or "api",
            "original_subtotal": float(order["original_subtotal"] or order["subtotal"]),
            "coupon_code": order["coupon_code"] or "",
            "discount_amount": float(order["discount_amount"] or 0.0),
            "subtotal": float(order["subtotal"]),
            "tax_rate": float(order["tax_rate"]),
            "tax_amount": float(order["tax_amount"]),
            "total_amount": float(order["total_amount"]),
            "credits_to_grant": float(order["credits_to_grant"]),
            "chat_credits_to_grant": int(order["chat_credits_to_grant"] or 0) if "chat_credits_to_grant" in order.keys() else 0,
            "validity_days": int(order["validity_days"] or 365) if "validity_days" in order.keys() else 365,
            "new_plan_id": order["new_plan_id"] or user["plan_id"] or "free",
            "new_plan_expires_at": order["new_plan_expires_at"] or user["plan_expires_at"] or "",
            "new_monthly_quota": int(order["new_monthly_quota"] or user["monthly_quota"] or 500),
        }
        raw_u_mob = "" if str(user["mobile"] or "").startswith("user:") else (user["mobile"] or "")
        u_c_iso = (user["billing_country"] or "IN").strip().upper()
        try:
            u_c_name = get_country_address_rules(u_c_iso)["country_name"] if u_c_iso else ""
        except ValueError:
            u_c_name = u_c_iso
        snap = {
            "name": order["billed_to_name"] or user["name"] or "",
            "email": order["billed_to_email"] or user["email"] or "",
            "mobile": order["billed_to_mobile"] or raw_u_mob or "",
            "company_name": order["billed_to_company"] or user["company_name"] or "",
            "gstin": order["billed_to_gstin"] or user["gstin"] or "",
            "billing_address": order["billed_to_address"] or user["billing_address"] or "",
            "city": order["billed_to_city"] or user["billing_city"] or "",
            "state": order["billed_to_state"] or user["billing_state"] or "",
            "postal_code": order["billed_to_postal_code"] or user["billing_postal_code"] or "",
            "country": order["billed_to_country"] or u_c_name,
        }
        applied = _apply_credit_and_invoice(
            conn,
            user,
            quote=quote,
            payment_method=payment_method,
            gateway=order["gateway"],
            gateway_order_id=gateway_order_id,
            gateway_payment_id=gateway_payment_id,
            order_id=order["id"],
            billing_snapshot=snap,
        )
        conn.execute(
            "UPDATE payment_orders SET status='PAID', gateway_payment_id=?, paid_at=? WHERE id=?",
            (gateway_payment_id, now, order["id"]),
        )
        conn.commit()

        inv_row = dict(conn.execute("SELECT * FROM invoices WHERE id=?", (applied["invoice_id"],)).fetchone())
        updated_user = dict(conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())
        updated_user.pop("password_hash", None)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    # Allocate official MT/{FY}/{MM}/{SEQ} bill number from central MeraRashifal.com billing
    inv_row = sync_invoice_with_central_billing(inv_row) or inv_row
    inv_row.update({k: bset[k] for k in ("seller_name", "seller_subtitle", "seller_email", "seller_gstin", "seller_address") if k in bset})
    return {
        "already_processed": False,
        "invoice": inv_row,
        "user": updated_user,
        "credit_balance": applied["new_bal"],
        "chat_credits_added": applied.get("chat_credits_added", 0),
        "chat_credit_balance": applied.get("chat_bal", 0),
        "plan_id": quote["new_plan_id"],
        "plan_expires_at": quote["new_plan_expires_at"],
        "return_to": order["return_to"] or "",
    }


def save_user_subscription(
    user_id: str,
    *,
    plan_id: str,
    razorpay_plan_id: str,
    razorpay_subscription_id: str,
    status: str = "created",
    return_to: str = "",
    billing_snapshot: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    sid = str(uuid.uuid4())
    now = datetime.now().isoformat()
    snap = billing_snapshot or {}
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO user_subscriptions (
                id, user_id, plan_id, razorpay_plan_id, razorpay_subscription_id, status,
                billed_to_name, billed_to_email, billed_to_mobile, billed_to_company, billed_to_gstin,
                billed_to_address, billed_to_city, billed_to_state, billed_to_postal_code, billed_to_country,
                return_to, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                user_id,
                plan_id,
                razorpay_plan_id,
                razorpay_subscription_id,
                (status or "created").lower(),
                (snap.get("name") or "").strip(),
                (snap.get("email") or "").strip(),
                (snap.get("mobile") or "").strip(),
                (snap.get("company_name") or "").strip(),
                (snap.get("gstin") or "").strip(),
                (snap.get("billing_address") or "").strip(),
                (snap.get("city") or "").strip(),
                (snap.get("state") or "").strip(),
                (snap.get("postal_code") or "").strip(),
                (snap.get("country") or "").strip(),
                return_to,
                now,
                now,
            ),
        )
        conn.commit()
        return dict(conn.execute("SELECT * FROM user_subscriptions WHERE id=?", (sid,)).fetchone())


def get_user_subscription_by_rzp_id(razorpay_subscription_id: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM user_subscriptions WHERE razorpay_subscription_id=?",
            ((razorpay_subscription_id or "").strip(),),
        ).fetchone()
        return dict(row) if row else None


def get_latest_user_subscription(user_id: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT s.*, c.name AS plan_name, c.price_inr AS plan_price_inr
            FROM user_subscriptions s
            LEFT JOIN billing_catalog c ON c.id = s.plan_id
            WHERE s.user_id=?
            ORDER BY CASE WHEN s.status IN ('active', 'authenticated', 'pending') THEN 0 ELSE 1 END ASC,
                     s.created_at DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def update_user_subscription_status(
    razorpay_subscription_id: str,
    *,
    status: str,
    cancel_at_cycle_end: Optional[bool] = None,
    current_start: Optional[str] = None,
    current_end: Optional[str] = None,
    next_charge_at: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    now = datetime.now().isoformat()
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM user_subscriptions WHERE razorpay_subscription_id=?",
            (razorpay_subscription_id,),
        ).fetchone()
        if not row:
            return None
        new_cancel = (1 if cancel_at_cycle_end else 0) if cancel_at_cycle_end is not None else int(row["cancel_at_cycle_end"] or 0)
        new_start = current_start if current_start is not None else (row["current_start"] or "")
        new_end = current_end if current_end is not None else (row["current_end"] or "")
        new_next = next_charge_at if next_charge_at is not None else (row["next_charge_at"] or "")
        conn.execute(
            """
            UPDATE user_subscriptions
            SET status=?, cancel_at_cycle_end=?, current_start=?, current_end=?, next_charge_at=?, updated_at=?
            WHERE id=?
            """,
            ((status or row["status"]).lower(), new_cancel, new_start, new_end, new_next, now, row["id"]),
        )
        conn.commit()
        return dict(conn.execute("SELECT * FROM user_subscriptions WHERE id=?", (row["id"],)).fetchone())


def finalize_subscription_charge(
    *,
    razorpay_subscription_id: str,
    gateway_payment_id: str,
    payment_method: str = "Razorpay AutoPay",
    expected_user_id: Optional[str] = None,
    cycle_start: Optional[str] = None,
    cycle_end: Optional[str] = None,
    next_charge_at: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Atomically & idempotently records a subscription mandate / monthly renewal charge,
    provisions plan credits + validity extension, generates invoice, and updates subscription state.
    """
    now_dt = datetime.now()
    now = now_dt.isoformat()
    conn = get_conn()
    try:
        conn.execute("BEGIN IMMEDIATE")
        sub = conn.execute(
            "SELECT * FROM user_subscriptions WHERE razorpay_subscription_id=?",
            ((razorpay_subscription_id or "").strip(),),
        ).fetchone()
        if not sub:
            raise ValueError("Subscription record not found.")
        if expected_user_id and sub["user_id"] != expected_user_id:
            raise ValueError("Subscription does not belong to the signed-in user.")

        user = conn.execute("SELECT * FROM users WHERE id=?", (sub["user_id"],)).fetchone()
        if not user:
            raise ValueError("Account no longer exists.")

        bset = get_billing_settings(conn)

        # Idempotent check by gateway_payment_id (safe against both checkout callback + webhook firing)
        existing_inv = conn.execute(
            "SELECT * FROM invoices WHERE gateway_payment_id=? LIMIT 1",
            (gateway_payment_id,),
        ).fetchone()
        if existing_inv:
            inv_d = dict(existing_inv)
            inv_d.update({k: bset[k] for k in ("seller_name", "seller_subtitle", "seller_email", "seller_gstin", "seller_address") if k in bset})
            conn.commit()
            return {
                "already_processed": True,
                "invoice": inv_d,
                "user": dict(user),
                "subscription": dict(sub),
                "credit_balance": round(float(user["credit_balance"] or 0.0), 2),
                "plan_id": user["plan_id"],
                "plan_expires_at": user["plan_expires_at"],
                "return_to": sub["return_to"] or "",
            }

        cat_row = conn.execute("SELECT * FROM billing_catalog WHERE id=? AND kind='plan'", (sub["plan_id"],)).fetchone()
        plan = _format_catalog_row(cat_row) if cat_row else PLANS_CATALOG.get(sub["plan_id"])
        if not plan:
            raise ValueError("Linked catalog plan not found.")

        val_days = int(plan.get("validity_days") or 30)
        subtotal = float(plan["price_inr"])
        tax_rate = get_invoice_tax_rate()
        tax_amount = round(subtotal * (tax_rate / 100.0), 2)
        total_amount = round(subtotal + tax_amount, 2)
        api_cr = float(plan.get("credits") or 0)
        chat_cr = int(plan.get("chat_credits") or 0)
        cycle_num = int(sub["billing_cycle_count"] or 0) + 1

        if cycle_end:
            new_exp = cycle_end[:10]
        else:
            base_dt = now_dt
            cur_exp = (user["plan_expires_at"] or "").strip()
            if cur_exp and (user["plan_id"] or "") == sub["plan_id"]:
                try:
                    parsed = datetime.strptime(cur_exp[:10], "%Y-%m-%d")
                    if parsed > base_dt:
                        base_dt = parsed
                except ValueError:
                    pass
            new_exp = (base_dt + timedelta(days=val_days)).strftime("%Y-%m-%d")

        scope = (plan.get("product_scope") or "api").lower()
        new_plan_id = sub["plan_id"] if scope in ("api", "combined") else (user["plan_id"] or "free")
        new_quota = int(plan.get("monthly_quota") or api_cr or user["monthly_quota"] or 500)
        cycle_tag = "Auto-Pay Subscription" if cycle_num == 1 else f"Auto-Pay Renewal #{cycle_num}"
        quote = {
            "item_title": f"{plan['name']} — {cycle_tag} ({val_days}d)",
            "category": "PLAN_PURCHASE" if cycle_num == 1 else "SUBSCRIPTION_RENEWAL",
            "product_scope": scope,
            "original_subtotal": subtotal,
            "coupon_code": "",
            "discount_amount": 0.0,
            "subtotal": subtotal,
            "tax_rate": tax_rate,
            "tax_amount": tax_amount,
            "total_amount": total_amount,
            "credits_to_grant": api_cr,
            "chat_credits_to_grant": chat_cr,
            "validity_days": val_days,
            "new_plan_id": new_plan_id,
            "new_plan_expires_at": new_exp,
            "new_monthly_quota": new_quota,
        }
        snap = {
            "name": sub["billed_to_name"] or user["name"] or "",
            "email": sub["billed_to_email"] or user["email"] or "",
            "mobile": sub["billed_to_mobile"] or "",
            "company_name": sub["billed_to_company"] or user["company_name"] or "",
            "gstin": sub["billed_to_gstin"] or user["gstin"] or "",
            "billing_address": sub["billed_to_address"] or user["billing_address"] or "",
            "city": sub["billed_to_city"] or user["billing_city"] or "",
            "state": sub["billed_to_state"] or user["billing_state"] or "",
            "postal_code": sub["billed_to_postal_code"] or user["billing_postal_code"] or "",
            "country": sub["billed_to_country"] or "",
        }
        applied = _apply_credit_and_invoice(
            conn,
            user,
            quote=quote,
            payment_method=payment_method,
            gateway="razorpay_subscription",
            gateway_order_id=razorpay_subscription_id,
            gateway_payment_id=gateway_payment_id,
            order_id=sub["id"],
            billing_snapshot=snap,
        )
        conn.execute(
            """
            UPDATE user_subscriptions
            SET status='active', billing_cycle_count=?, current_start=?, current_end=?, next_charge_at=?, updated_at=?
            WHERE id=?
            """,
            (
                cycle_num,
                cycle_start or now[:10],
                cycle_end or new_exp,
                next_charge_at or new_exp,
                now,
                sub["id"],
            ),
        )
        conn.commit()
        inv_row = dict(conn.execute("SELECT * FROM invoices WHERE id=?", (applied["invoice_id"],)).fetchone())
        updated_user = dict(conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())
        updated_user.pop("password_hash", None)
        updated_sub = dict(conn.execute("SELECT * FROM user_subscriptions WHERE id=?", (sub["id"],)).fetchone())
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    inv_row = sync_invoice_with_central_billing(inv_row) or inv_row
    inv_row.update({k: bset[k] for k in ("seller_name", "seller_subtitle", "seller_email", "seller_gstin", "seller_address") if k in bset})
    return {
        "already_processed": False,
        "invoice": inv_row,
        "user": updated_user,
        "subscription": updated_sub,
        "credit_balance": applied["new_bal"],
        "chat_credits_added": applied.get("chat_credits_added", 0),
        "chat_credit_balance": applied.get("chat_bal", 0),
        "plan_id": quote["new_plan_id"],
        "plan_expires_at": quote["new_plan_expires_at"],
        "return_to": sub["return_to"] or "",
    }


def sync_invoice_with_central_billing(inv_row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Request an official MT/{FY}/{MM}/{SEQ} bill number from central MeraRashifal.com
    for live paid invoices and update the local invoice + ledger reference.
    """
    if not inv_row or (inv_row.get("gateway") or "").lower() == "sandbox":
        return inv_row
    if (inv_row.get("payment_status") or "").upper() != "PAID":
        return inv_row
    cur_num = str(inv_row.get("invoice_number") or "")
    cur_ext = str(inv_row.get("external_bill_no") or "").strip()
    if cur_ext and not cur_num.upper().startswith("TMP-"):
        return inv_row

    from core.payments import request_central_invoice_number
    res = request_central_invoice_number(inv_row)
    if not res.get("ok") or not res.get("invoice_number"):
        return inv_row

    official_no = res["invoice_number"]
    with get_conn() as conn:
        conn.execute(
            "UPDATE invoices SET invoice_number=?, external_bill_no=? WHERE id=?",
            (official_no, official_no, inv_row["id"]),
        )
        if cur_num:
            conn.execute(
                "UPDATE ledger_entries SET reference_id=? WHERE user_id=? AND reference_id=?",
                (official_no, inv_row["user_id"], cur_num),
            )
        conn.commit()
        updated = conn.execute("SELECT * FROM invoices WHERE id=?", (inv_row["id"],)).fetchone()
        return dict(updated) if updated else dict(inv_row, invoice_number=official_no, external_bill_no=official_no)


def sync_pending_central_invoices(limit: int = 50) -> Dict[str, Any]:
    """Retry central MeraRashifal.com invoice allocation for any unsynced live paid invoices."""
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT * FROM invoices
            WHERE payment_status='PAID'
              AND LOWER(COALESCE(gateway, '')) != 'sandbox'
              AND (invoice_number LIKE 'TMP-%' OR COALESCE(external_bill_no, '') = '')
            ORDER BY created_at ASC
            LIMIT ?
            """,
            (max(1, min(200, int(limit))),),
        ).fetchall()

    synced = 0
    failed = 0
    items: List[Dict[str, Any]] = []
    for r in rows:
        inv_dict = dict(r)
        old_num = inv_dict.get("invoice_number")
        after = sync_invoice_with_central_billing(inv_dict)
        if after and after.get("external_bill_no"):
            synced += 1
            items.append({"id": inv_dict["id"], "old": old_num, "official": after["external_bill_no"], "status": "synced"})
        else:
            failed += 1
            items.append({"id": inv_dict["id"], "old": old_num, "official": "", "status": "pending"})
    return {"checked": len(rows), "synced": synced, "failed": failed, "items": items}


def recharge_account(
    user_id: str,
    *,
    pack_id: Optional[str] = None,
    plan_id: Optional[str] = None,
    custom_amount_inr: Optional[float] = None,
    coupon_code: Optional[str] = None,
    payment_method: str = "Instant Sandbox Pay",
    billing_snapshot: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not user:
            raise ValueError("User not found")
        bset = get_billing_settings(conn)
        quote = _compute_purchase_quote(
            conn,
            user,
            pack_id=pack_id,
            plan_id=plan_id,
            custom_amount_inr=custom_amount_inr,
            coupon_code=coupon_code,
        )
        applied = _apply_credit_and_invoice(
            conn,
            user,
            quote=quote,
            payment_method=payment_method,
            gateway="sandbox",
            billing_snapshot=billing_snapshot,
        )
        conn.commit()
        inv_row = dict(conn.execute("SELECT * FROM invoices WHERE id=?", (applied["invoice_id"],)).fetchone())
        inv_row.update({k: bset[k] for k in ("seller_name", "seller_subtitle", "seller_email", "seller_gstin", "seller_address") if k in bset})
        return {
            "invoice": inv_row,
            "credit_balance": applied["new_bal"],
            "chat_credits_added": applied.get("chat_credits_added", 0),
            "chat_credit_balance": applied.get("chat_bal", 0),
            "plan_id": quote["new_plan_id"],
            "plan_expires_at": quote["new_plan_expires_at"],
        }


def get_account_summary(user_id: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        user_row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not user_row:
            return None
        user = dict(user_row)
        user.pop("password_hash", None)

        today_prefix = datetime.now().strftime("%Y-%m-%d")
        today_calls = conn.execute(
            "SELECT COUNT(*) AS c FROM api_usage_logs WHERE user_id=? AND created_at LIKE ?",
            (user_id, f"{today_prefix}%"),
        ).fetchone()["c"]
        total_credits_spent = conn.execute(
            "SELECT COALESCE(SUM(credits_used), 0) AS s FROM api_usage_logs WHERE user_id=? AND status_code < 400",
            (user_id,),
        ).fetchone()["s"]

        usage_logs = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM api_usage_logs WHERE user_id=? ORDER BY id DESC LIMIT 50",
                (user_id,),
            ).fetchall()
        ]
        ledger = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM ledger_entries WHERE user_id=? ORDER BY id DESC LIMIT 50",
                (user_id,),
            ).fetchall()
        ]
        invoices = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM invoices WHERE user_id=? ORDER BY created_at DESC LIMIT 50",
                (user_id,),
            ).fetchall()
        ]
        # Compute aggregated endpoint breakdown
        top_endpoints = [
            dict(r)
            for r in conn.execute(
                """
                SELECT endpoint, COUNT(*) AS hits, ROUND(AVG(latency_ms), 0) AS avg_ms, COALESCE(SUM(credits_used), 0) AS credits
                FROM api_usage_logs
                WHERE user_id=?
                GROUP BY endpoint
                ORDER BY hits DESC
                LIMIT 10
                """,
                (user_id,),
            ).fetchall()
        ]

        plan_rows = conn.execute(
            "SELECT * FROM billing_catalog WHERE kind='plan' AND active=1 ORDER BY sort_order ASC, price_inr ASC"
        ).fetchall()
        pack_rows = conn.execute(
            "SELECT * FROM billing_catalog WHERE kind='pack' AND active=1 ORDER BY sort_order ASC, price_inr ASC"
        ).fetchall()
        plans_list = [_format_catalog_row(r) for r in plan_rows] or list(PLANS_CATALOG.values())
        packs_list = [_format_catalog_row(r) for r in pack_rows] or list(RECHARGE_PACKS)

        admin_exempt = is_admin_user(user)
        user_plan_row = conn.execute(
            "SELECT * FROM billing_catalog WHERE id=? AND kind='plan'",
            (user.get("plan_id") or "free",),
        ).fetchone()
        plan_info = dict(
            _format_catalog_row(user_plan_row)
            if user_plan_row
            else PLANS_CATALOG.get(user.get("plan_id") or "free", PLANS_CATALOG["free"])
        )
        if admin_exempt:
            plan_info["name"] = "Super Admin (Unlimited)"
            plan_info["rate_limit"] = "Unlimited API hits · No credit deduction"
            plan_info["rate_limit_rpm"] = 0
            plan_info["burst_rps"] = 0
            plan_info["pdf_rpm"] = 0
            plan_info["unlimited"] = True
        else:
            from core.rate_limiter import resolve_user_rate_limits
            eff_lim = resolve_user_rate_limits(user)
            plan_info["effective_plan_id"] = eff_lim["plan_id"]
            plan_info["plan_expired"] = eff_lim["plan_expired"]
            plan_info["rate_limit_rpm"] = eff_lim["rate_limit_rpm"]
            plan_info["burst_rps"] = eff_lim["burst_rps"]
            plan_info["pdf_rpm"] = eff_lim["pdf_rpm"]
            plan_info["rate_limit"] = "Unlimited req/min" if eff_lim["rate_limit_rpm"] <= 0 else f"{eff_lim['rate_limit_rpm']:,} req/min"
        mobile_display = "" if str(user.get("mobile", "")).startswith("user:") else user.get("mobile", "")
        phone_parts = split_e164(mobile_display)
        display_identity = user["email"] or mobile_display

        chat_wallet = _read_chat_balance_for_user(user_id)
        return {
            "user": {
                **user,
                "billing_country": (user.get("billing_country") or "IN"),
                "display_identity": display_identity or user.get("name") or "Developer",
                "mobile_display": mobile_display,
                "phone_country_iso": phone_parts["country_iso"],
                "phone_national": phone_parts["national"],
                "is_admin": admin_exempt,
                "unlimited_hits": admin_exempt,
            },
            "plan": plan_info,
            "stats": {
                "today_calls": today_calls,
                "total_calls": user.get("request_count", 0),
                "credit_balance": round(float(user.get("credit_balance") or 0.0), 2),
                "chat_credit_balance": int(chat_wallet.get("chat_credits") or 0),
                "chat_expires_at": chat_wallet.get("chat_expires_at") or "",
                "chat_connected": bool(chat_wallet.get("connected")),
                "total_credits_spent": round(float(total_credits_spent or 0.0), 2),
                "monthly_quota": user.get("monthly_quota", 500),
                "monthly_quota_display": "Unlimited" if admin_exempt else str(user.get("monthly_quota", 500)),
                "unlimited_hits": admin_exempt,
            },
            "usage_logs": usage_logs,
            "top_endpoints": top_endpoints,
            "ledger": ledger,
            "invoices": invoices,
            "plans_catalog": plans_list,
            "recharge_packs": packs_list,
            "active_subscription": get_latest_user_subscription(user_id),
            "billing_config": {
                "tax_rate": get_invoice_tax_rate(),
                "razorpay_enabled": bool((os.getenv("RAZORPAY_KEY_ID") or "").strip() and (os.getenv("RAZORPAY_KEY_SECRET") or "").strip()),
                "payment_mode": (os.getenv("PAYMENT_MODE") or "").strip().lower() or ("live" if ((os.getenv("RAZORPAY_KEY_ID") or "").strip() and (os.getenv("RAZORPAY_KEY_SECRET") or "").strip()) else "sandbox"),
            },
        }


def get_invoice_by_id(invoice_id: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        inv = conn.execute("SELECT * FROM invoices WHERE id=?", (invoice_id,)).fetchone()
        if not inv:
            return None
        user = conn.execute("SELECT * FROM users WHERE id=?", (inv["user_id"],)).fetchone()
        bset = get_billing_settings(conn)
        inv_d = dict(inv)
        for k in ("seller_name", "seller_subtitle", "seller_email", "seller_gstin", "seller_address"):
            if k in bset:
                inv_d[k] = bset[k]
        return {
            "invoice": inv_d,
            "user": dict(user) if user else {},
            "seller": bset,
        }


def save_contact_message(name: str, email: str, phone: str, subject: str, message: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO contact_messages (name, email, phone, subject, message, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name.strip(), email.strip(), phone.strip(), subject.strip(), message.strip(), datetime.now().isoformat()),
        )
        conn.commit()
        return cur.lastrowid


def get_user_pdf_branding(user_id: Optional[str]) -> Dict[str, Any]:
    from core.pdf_branding import sanitize_pdf_branding

    if not user_id:
        return sanitize_pdf_branding(None)
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM pdf_brand_profiles WHERE user_id=?", (str(user_id),)).fetchone()
    return sanitize_pdf_branding(dict(row) if row else None)


def save_user_pdf_branding(user_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    from core.pdf_branding import sanitize_pdf_branding

    current = get_user_pdf_branding(user_id)
    cleaned = sanitize_pdf_branding(payload, base=current)
    now = datetime.now().isoformat()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO pdf_brand_profiles (
                user_id, company_name, tagline, logo_path, logo_url, website, email, phone, address,
                footer_text, bg_color, card_bg_color, header_color, header_text_color,
                accent_color, text_color, header_font, text_font, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                company_name=excluded.company_name,
                tagline=excluded.tagline,
                logo_path=excluded.logo_path,
                logo_url=excluded.logo_url,
                website=excluded.website,
                email=excluded.email,
                phone=excluded.phone,
                address=excluded.address,
                footer_text=excluded.footer_text,
                bg_color=excluded.bg_color,
                card_bg_color=excluded.card_bg_color,
                header_color=excluded.header_color,
                header_text_color=excluded.header_text_color,
                accent_color=excluded.accent_color,
                text_color=excluded.text_color,
                header_font=excluded.header_font,
                text_font=excluded.text_font,
                updated_at=excluded.updated_at
            """,
            (
                str(user_id),
                cleaned["company_name"],
                cleaned["tagline"],
                cleaned["logo_path"],
                cleaned["logo_url"],
                cleaned["website"],
                cleaned["email"],
                cleaned["phone"],
                cleaned["address"],
                cleaned["footer_text"],
                cleaned["bg_color"],
                cleaned["card_bg_color"],
                cleaned["header_color"],
                cleaned["header_text_color"],
                cleaned["accent_color"],
                cleaned["text_color"],
                cleaned["header_font"],
                cleaned["text_font"],
                now,
            ),
        )
        conn.commit()
    return get_user_pdf_branding(user_id)


def get_all_users() -> list:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


init_db()
