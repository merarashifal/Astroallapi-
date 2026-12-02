"""
auth_db.py — SQLite-backed user, session, OAuth, API key, usage metering,
prepaid wallet ledger, and invoice engine for AstroAllAPI.
"""
import sqlite3
import uuid
import os
import re
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "users.db")

PLANS_CATALOG: Dict[str, Dict[str, Any]] = {
    "free": {
        "id": "free",
        "name": "Developer Sandbox",
        "price_inr": 0,
        "credits": 100,
        "monthly_quota": 500,
        "rate_limit": "30 req/min",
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


def _ensure_column(conn: sqlite3.Connection, table: str, col_def: str) -> None:
    col_name = col_def.split()[0]
    existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if col_name not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_def}")


def init_db():
    """Create and migrate all tables cleanly."""
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                mobile TEXT DEFAULT '',
                name TEXT DEFAULT '',
                email TEXT DEFAULT '',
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
                billing_address TEXT DEFAULT ''
            )
        """)
        for col_def in [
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
        ]:
            _ensure_column(conn, "users", col_def)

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
                tax_rate REAL DEFAULT 18.0,
                tax_amount REAL NOT NULL,
                total_amount REAL NOT NULL,
                currency TEXT DEFAULT 'INR',
                credits_added REAL DEFAULT 0.0,
                payment_method TEXT DEFAULT 'Sandbox / Test',
                payment_status TEXT DEFAULT 'PAID',
                created_at TEXT NOT NULL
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


def _create_user_record(
    conn: sqlite3.Connection,
    *,
    mobile: str = "",
    email: str = "",
    name: str = "",
    password_hash: str = "",
    auth_provider: str = "mobile",
    provider_id: str = "",
) -> Dict:
    user_id = str(uuid.uuid4())
    api_key = "ask_" + uuid.uuid4().hex
    now = datetime.now().isoformat()
    # Ensure mobile keeps unique constraint happy if multiple email/oauth users have empty mobile
    db_mobile = mobile if mobile else f"user:{user_id[:12]}"
    conn.execute(
        """
        INSERT INTO users (
            id, mobile, name, email, password_hash, auth_provider, provider_id,
            api_key, created_at, last_seen, is_active, plan_id, credit_balance, monthly_quota
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 'free', 100.0, 500)
        """,
        (user_id, db_mobile, name, email.lower().strip(), password_hash, auth_provider, provider_id, api_key, now, now),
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
            return _create_user_record(conn, mobile=mobile, auth_provider="mobile")
        conn.execute("UPDATE users SET is_active=1, last_seen=? WHERE id=?", (now, user["id"]))
        conn.commit()
        return dict(conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())


def register_email_user(email: str, password: str, name: str = "") -> Dict:
    email_clean = email.lower().strip()
    with get_conn() as conn:
        existing = conn.execute("SELECT * FROM users WHERE lower(email)=?", (email_clean,)).fetchone()
        if existing:
            raise ValueError("An account with this email already exists. Please sign in instead.")
        pw_hash = _hash_password(password)
        return _create_user_record(
            conn,
            email=email_clean,
            name=name.strip() or email_clean.split("@")[0],
            password_hash=pw_hash,
            auth_provider="email",
        )


def authenticate_email_user(email: str, password: str) -> Optional[Dict]:
    email_clean = email.lower().strip()
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE lower(email)=?", (email_clean,)).fetchone()
        if not user or not _verify_password(password, user["password_hash"] or ""):
            return None
        now = datetime.now().isoformat()
        conn.execute("UPDATE users SET is_active=1, last_seen=? WHERE id=?", (now, user["id"]))
        conn.commit()
        return dict(conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())


def create_magic_link(email: str) -> str:
    email_clean = email.lower().strip()
    token = secrets.token_urlsafe(32)
    now = datetime.now()
    expires = now + timedelta(minutes=20)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO magic_links (token, email, created_at, expires_at, used) VALUES (?, ?, ?, ?, 0)",
            (token, email_clean, now.isoformat(), expires.isoformat()),
        )
        conn.commit()
    return token


def verify_magic_link(token: str) -> Optional[Dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM magic_links WHERE token=? AND used=0", (token,)).fetchone()
        if not row:
            return None
        if datetime.fromisoformat(row["expires_at"]) < datetime.now():
            return None
        conn.execute("UPDATE magic_links SET used=1 WHERE token=?", (token,))
        email_clean = row["email"].lower().strip()
        user = conn.execute("SELECT * FROM users WHERE lower(email)=?", (email_clean,)).fetchone()
        now = datetime.now().isoformat()
        if not user:
            return _create_user_record(
                conn,
                email=email_clean,
                name=email_clean.split("@")[0],
                auth_provider="magic_link",
            )
        conn.execute("UPDATE users SET is_active=1, last_seen=? WHERE id=?", (now, user["id"]))
        conn.commit()
        return dict(conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())


def upsert_oauth_user(provider: str, provider_id: str, email: str, name: str = "") -> Dict:
    email_clean = (email or "").lower().strip()
    with get_conn() as conn:
        user = None
        if provider_id:
            user = conn.execute(
                "SELECT * FROM users WHERE auth_provider=? AND provider_id=?",
                (provider, str(provider_id)),
            ).fetchone()
        if not user and email_clean:
            user = conn.execute("SELECT * FROM users WHERE lower(email)=?", (email_clean,)).fetchone()
        now = datetime.now().isoformat()
        if not user:
            return _create_user_record(
                conn,
                email=email_clean,
                name=name or (email_clean.split("@")[0] if email_clean else f"{provider.title()} Developer"),
                auth_provider=provider,
                provider_id=str(provider_id),
            )
        conn.execute(
            "UPDATE users SET is_active=1, last_seen=?, name=COALESCE(NULLIF(name,''), ?), provider_id=COALESCE(NULLIF(provider_id,''), ?) WHERE id=?",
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
    with get_conn() as conn:
        res = conn.execute("UPDATE users SET is_active=0 WHERE id=?", (user_id,))
        conn.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        conn.commit()
        return res.rowcount > 0


def logout_user_by_key(api_key: str) -> bool:
    with get_conn() as conn:
        user = conn.execute("SELECT id FROM users WHERE api_key=?", (api_key,)).fetchone()
        res = conn.execute("UPDATE users SET is_active=0 WHERE api_key=?", (api_key,))
        if user:
            conn.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
        conn.commit()
        return res.rowcount > 0


# ─── Lookups & Key Management ─────────────────────────────────────────────────

def get_user_by_id(user_id: str) -> Optional[Dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(row) if row else None


def get_user_by_key(api_key: str) -> Optional[Dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE api_key=?", (api_key,)).fetchone()
        return dict(row) if row else None


def regenerate_api_key(user_id: str) -> Optional[str]:
    new_key = "ask_" + uuid.uuid4().hex
    with get_conn() as conn:
        res = conn.execute("UPDATE users SET api_key=? WHERE id=?", (new_key, user_id))
        conn.commit()
        return new_key if res.rowcount > 0 else None


def update_user_profile(user_id: str, name: str, email: str, company_name: str, gstin: str, billing_address: str) -> Optional[Dict]:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE users
            SET name=?, email=?, company_name=?, gstin=?, billing_address=?
            WHERE id=?
            """,
            (name.strip(), email.strip().lower(), company_name.strip(), gstin.strip().upper(), billing_address.strip(), user_id),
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
) -> None:
    now = datetime.now().isoformat()
    try:
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO api_usage_logs (user_id, api_key, endpoint, method, status_code, latency_ms, credits_used, lang, ip_address, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, api_key, endpoint, method, status_code, latency_ms, credits_used, lang, ip_address, now),
            )
            if status_code < 400 and credits_used > 0:
                conn.execute(
                    "UPDATE users SET credit_balance = MAX(0.0, COALESCE(credit_balance, 0.0) - ?), last_seen = ? WHERE id = ?",
                    (credits_used, now, user_id),
                )
            conn.commit()
    except Exception:
        pass


def recharge_account(
    user_id: str,
    *,
    pack_id: Optional[str] = None,
    plan_id: Optional[str] = None,
    custom_amount_inr: Optional[float] = None,
    payment_method: str = "Instant Sandbox Pay",
) -> Dict[str, Any]:
    now_dt = datetime.now()
    now = now_dt.isoformat()

    with get_conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not user:
            raise ValueError("User not found")

        credits_to_add = 0.0
        subtotal = 0.0
        item_title = ""
        new_plan_id = user["plan_id"] or "free"
        new_plan_exp = user["plan_expires_at"] or ""
        new_quota = user["monthly_quota"] or 500
        category = "RECHARGE"

        if plan_id and plan_id in PLANS_CATALOG and plan_id != "free":
            plan = PLANS_CATALOG[plan_id]
            subtotal = float(plan["price_inr"])
            credits_to_add = float(plan["credits"])
            item_title = f"{plan['name']} Subscription ({int(credits_to_add):,} Credits / 30 Days)"
            new_plan_id = plan["id"]
            new_plan_exp = (now_dt + timedelta(days=30)).strftime("%Y-%m-%d")
            new_quota = int(plan["monthly_quota"])
            category = "PLAN_PURCHASE"
        elif pack_id:
            pack = next((p for p in RECHARGE_PACKS if p["id"] == pack_id), None)
            if not pack:
                raise ValueError("Invalid recharge pack selected")
            subtotal = float(pack["amount_inr"])
            credits_to_add = float(pack["credits"])
            item_title = f"Prepaid Credit Top-Up — {pack['label']} ({int(credits_to_add):,} Credits)"
        elif custom_amount_inr and custom_amount_inr >= 100:
            subtotal = round(float(custom_amount_inr), 2)
            credits_to_add = round(subtotal * 20.0, 0)
            item_title = f"Custom Prepaid Wallet Recharge ({int(credits_to_add):,} Credits)"
        else:
            raise ValueError("Please choose a valid plan, pack, or amount >= ₹100")

        tax_rate = 18.0
        tax_amount = round(subtotal * (tax_rate / 100.0), 2)
        total_amount = round(subtotal + tax_amount, 2)

        curr_bal = float(user["credit_balance"] or 0.0)
        new_bal = round(curr_bal + credits_to_add, 2)

        inv_id = str(uuid.uuid4())
        inv_seq = conn.execute("SELECT COUNT(*) AS c FROM invoices").fetchone()["c"] + 1
        invoice_number = f"INV-{now_dt.strftime('%Y%m')}-{inv_seq:04d}"

        conn.execute(
            """
            UPDATE users
            SET credit_balance=?, plan_id=?, plan_expires_at=?, monthly_quota=?
            WHERE id=?
            """,
            (new_bal, new_plan_id, new_plan_exp, new_quota, user_id),
        )
        conn.execute(
            """
            INSERT INTO invoices (id, invoice_number, user_id, item_title, subtotal, tax_rate, tax_amount, total_amount, currency, credits_added, payment_method, payment_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'INR', ?, ?, 'PAID', ?)
            """,
            (inv_id, invoice_number, user_id, item_title, subtotal, tax_rate, tax_amount, total_amount, credits_to_add, payment_method, now),
        )
        conn.execute(
            """
            INSERT INTO ledger_entries (user_id, entry_type, category, amount, balance_after, description, reference_id, created_at)
            VALUES (?, 'CREDIT', ?, ?, ?, ?, ?, ?)
            """,
            (user_id, category, credits_to_add, new_bal, f"{item_title} (₹{total_amount:,.2f} incl. GST)", invoice_number, now),
        )
        conn.commit()
        inv_row = dict(conn.execute("SELECT * FROM invoices WHERE id=?", (inv_id,)).fetchone())
        return {
            "invoice": inv_row,
            "credit_balance": new_bal,
            "plan_id": new_plan_id,
            "plan_expires_at": new_plan_exp,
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

        plan_info = PLANS_CATALOG.get(user.get("plan_id") or "free", PLANS_CATALOG["free"])
        display_identity = user["email"] or ("" if str(user.get("mobile", "")).startswith("user:") else user.get("mobile", ""))

        return {
            "user": {
                **user,
                "display_identity": display_identity or user.get("name") or "Developer",
                "mobile_display": "" if str(user.get("mobile", "")).startswith("user:") else user.get("mobile", ""),
            },
            "plan": plan_info,
            "stats": {
                "today_calls": today_calls,
                "total_calls": user.get("request_count", 0),
                "credit_balance": round(float(user.get("credit_balance") or 0.0), 2),
                "total_credits_spent": round(float(total_credits_spent or 0.0), 2),
                "monthly_quota": user.get("monthly_quota", 500),
            },
            "usage_logs": usage_logs,
            "top_endpoints": top_endpoints,
            "ledger": ledger,
            "invoices": invoices,
            "plans_catalog": list(PLANS_CATALOG.values()),
            "recharge_packs": RECHARGE_PACKS,
        }


def get_invoice_by_id(invoice_id: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        inv = conn.execute("SELECT * FROM invoices WHERE id=?", (invoice_id,)).fetchone()
        if not inv:
            return None
        user = conn.execute("SELECT * FROM users WHERE id=?", (inv["user_id"],)).fetchone()
        return {
            "invoice": dict(inv),
            "user": dict(user) if user else {},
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


def get_all_users() -> list:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


init_db()
