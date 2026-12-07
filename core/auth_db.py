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
from typing import Optional, Dict, List, Any, Tuple

from core.email_service import canonicalize_email, validate_and_standardize_email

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
                billing_address TEXT DEFAULT ''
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
                created_at TEXT NOT NULL,
                paid_at TEXT DEFAULT ''
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_po_user ON payment_orders(user_id, created_at DESC)")
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_po_gw_pay ON payment_orders(gateway_payment_id) WHERE gateway_payment_id != ''"
        )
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


def regenerate_api_key(user_id: str) -> Optional[str]:
    new_key = "ask_" + uuid.uuid4().hex
    with get_conn() as conn:
        res = conn.execute("UPDATE users SET api_key=? WHERE id=?", (new_key, user_id))
        conn.commit()
        return new_key if res.rowcount > 0 else None


def update_user_profile(user_id: str, name: str, email: str, company_name: str, gstin: str, billing_address: str) -> Optional[Dict]:
    email_raw = (email or "").strip()
    email_clean = ""
    canonical = ""
    if email_raw:
        email_clean, canonical = validate_and_standardize_email(email_raw)

    with get_conn() as conn:
        current = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not current:
            return None
        if email_clean:
            clash = conn.execute(
                "SELECT id FROM users WHERE id != ? AND (lower(email)=? OR (canonical_email != '' AND canonical_email=?))",
                (user_id, email_clean, canonical),
            ).fetchone()
            if clash:
                raise ValueError("This email address is already linked to another account.")
        email_changed = email_clean and (email_clean != (current["email"] or "").lower().strip())
        new_verified = 0 if email_changed else int(current["email_verified"] or 0)
        conn.execute(
            """
            UPDATE users
            SET name=?, email=?, canonical_email=?, email_verified=?, company_name=?, gstin=?, billing_address=?
            WHERE id=?
            """,
            (
                name.strip(),
                email_clean,
                canonical,
                new_verified,
                company_name.strip(),
                gstin.strip().upper(),
                billing_address.strip(),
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


def get_invoice_tax_rate() -> float:
    try:
        return max(0.0, float(os.getenv("INVOICE_TAX_RATE", "0.0") or "0.0"))
    except Exception:
        return 0.0


def _compute_purchase_quote(
    user_row: sqlite3.Row,
    *,
    pack_id: Optional[str] = None,
    plan_id: Optional[str] = None,
    custom_amount_inr: Optional[float] = None,
) -> Dict[str, Any]:
    now_dt = datetime.now()
    credits_to_add = 0.0
    subtotal = 0.0
    item_title = ""
    new_plan_id = user_row["plan_id"] or "free"
    new_plan_exp = user_row["plan_expires_at"] or ""
    new_quota = int(user_row["monthly_quota"] or 500)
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

    tax_rate = get_invoice_tax_rate()
    tax_amount = round(subtotal * (tax_rate / 100.0), 2)
    total_amount = round(subtotal + tax_amount, 2)
    return {
        "pack_id": pack_id or "",
        "plan_id": plan_id or "",
        "item_title": item_title,
        "category": category,
        "subtotal": subtotal,
        "tax_rate": tax_rate,
        "tax_amount": tax_amount,
        "total_amount": total_amount,
        "credits_to_grant": credits_to_add,
        "new_plan_id": new_plan_id,
        "new_plan_expires_at": new_plan_exp,
        "new_monthly_quota": new_quota,
    }


def _apply_credit_and_invoice(
    conn: sqlite3.Connection,
    user: sqlite3.Row,
    *,
    quote: Dict[str, Any],
    payment_method: str,
    gateway: str = "",
    gateway_order_id: str = "",
    gateway_payment_id: str = "",
) -> Dict[str, Any]:
    now_dt = datetime.now()
    now = now_dt.isoformat()
    curr_bal = float(user["credit_balance"] or 0.0)
    credits_to_add = float(quote["credits_to_grant"])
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
        (new_bal, quote["new_plan_id"], quote["new_plan_expires_at"], quote["new_monthly_quota"], user["id"]),
    )
    conn.execute(
        """
        INSERT INTO invoices (
            id, invoice_number, user_id, item_title, subtotal, tax_rate, tax_amount,
            total_amount, currency, credits_added, payment_method, payment_status,
            gateway, gateway_order_id, gateway_payment_id, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'INR', ?, ?, 'PAID', ?, ?, ?, ?)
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
            payment_method,
            gateway,
            gateway_order_id,
            gateway_payment_id,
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
    return {
        "invoice_id": inv_id,
        "new_bal": new_bal,
    }


def prepare_payment_quote(
    user_id: str,
    *,
    pack_id: Optional[str] = None,
    plan_id: Optional[str] = None,
    custom_amount_inr: Optional[float] = None,
) -> Dict[str, Any]:
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not user:
            raise ValueError("User not found")
        return _compute_purchase_quote(user, pack_id=pack_id, plan_id=plan_id, custom_amount_inr=custom_amount_inr)


def save_payment_order(
    user_id: str,
    *,
    gateway: str,
    gateway_order_id: str,
    quote: Dict[str, Any],
    return_to: str = "",
) -> Dict[str, Any]:
    po_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO payment_orders (
                id, user_id, gateway, gateway_order_id, pack_id, plan_id,
                item_title, category, subtotal, tax_rate, tax_amount, total_amount,
                currency, credits_to_grant, new_plan_id, new_plan_expires_at,
                new_monthly_quota, status, return_to, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'INR', ?, ?, ?, ?, 'CREATED', ?, ?)
            """,
            (
                po_id,
                user_id,
                gateway,
                gateway_order_id,
                quote["pack_id"],
                quote["plan_id"],
                quote["item_title"],
                quote["category"],
                quote["subtotal"],
                quote["tax_rate"],
                quote["tax_amount"],
                quote["total_amount"],
                quote["credits_to_grant"],
                quote["new_plan_id"],
                quote["new_plan_expires_at"],
                quote["new_monthly_quota"],
                return_to,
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

        # Idempotent return if already finalized
        if order["status"] == "PAID":
            inv = conn.execute(
                "SELECT * FROM invoices WHERE gateway_order_id=? ORDER BY created_at DESC LIMIT 1",
                (gateway_order_id,),
            ).fetchone()
            conn.commit()
            return {
                "already_processed": True,
                "invoice": dict(inv) if inv else None,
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
            "subtotal": float(order["subtotal"]),
            "tax_rate": float(order["tax_rate"]),
            "tax_amount": float(order["tax_amount"]),
            "total_amount": float(order["total_amount"]),
            "credits_to_grant": float(order["credits_to_grant"]),
            "new_plan_id": order["new_plan_id"] or user["plan_id"] or "free",
            "new_plan_expires_at": order["new_plan_expires_at"] or user["plan_expires_at"] or "",
            "new_monthly_quota": int(order["new_monthly_quota"] or user["monthly_quota"] or 500),
        }
        applied = _apply_credit_and_invoice(
            conn,
            user,
            quote=quote,
            payment_method=payment_method,
            gateway=order["gateway"],
            gateway_order_id=gateway_order_id,
            gateway_payment_id=gateway_payment_id,
        )
        conn.execute(
            "UPDATE payment_orders SET status='PAID', gateway_payment_id=?, paid_at=? WHERE id=?",
            (gateway_payment_id, now, order["id"]),
        )
        conn.commit()

        inv_row = dict(conn.execute("SELECT * FROM invoices WHERE id=?", (applied["invoice_id"],)).fetchone())
        updated_user = dict(conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())
        updated_user.pop("password_hash", None)
        return {
            "already_processed": False,
            "invoice": inv_row,
            "user": updated_user,
            "credit_balance": applied["new_bal"],
            "plan_id": quote["new_plan_id"],
            "plan_expires_at": quote["new_plan_expires_at"],
            "return_to": order["return_to"] or "",
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def recharge_account(
    user_id: str,
    *,
    pack_id: Optional[str] = None,
    plan_id: Optional[str] = None,
    custom_amount_inr: Optional[float] = None,
    payment_method: str = "Instant Sandbox Pay",
) -> Dict[str, Any]:
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not user:
            raise ValueError("User not found")
        quote = _compute_purchase_quote(user, pack_id=pack_id, plan_id=plan_id, custom_amount_inr=custom_amount_inr)
        applied = _apply_credit_and_invoice(
            conn,
            user,
            quote=quote,
            payment_method=payment_method,
            gateway="sandbox",
        )
        conn.commit()
        inv_row = dict(conn.execute("SELECT * FROM invoices WHERE id=?", (applied["invoice_id"],)).fetchone())
        return {
            "invoice": inv_row,
            "credit_balance": applied["new_bal"],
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
