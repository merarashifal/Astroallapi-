"""
auth_db.py — SQLite-backed user/API key management for AstroAllAPI.
Users register via mobile number. Default OTP is '1234'.
Each registered user receives a unique API secret key.
Keys are ACTIVE only while the user is logged in.
"""
import sqlite3
import uuid
import os
import re
from datetime import datetime
from typing import Optional, Dict

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "users.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                mobile TEXT UNIQUE NOT NULL,
                name TEXT DEFAULT '',
                email TEXT DEFAULT '',
                api_key TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL,
                is_active INTEGER DEFAULT 1,
                request_count INTEGER DEFAULT 0,
                last_seen TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS otp_sessions (
                mobile TEXT PRIMARY KEY,
                otp TEXT NOT NULL,
                created_at TEXT NOT NULL,
                verified INTEGER DEFAULT 0
            )
        """)
        conn.commit()


def normalize_mobile(mobile: str) -> str:
    """Normalize mobile number: strip non-digits, keep leading + if international."""
    mobile = mobile.strip()
    clean = re.sub(r'[\s\-\(\)]', '', mobile)
    if not clean.startswith('+'):
        # If standard 10 digit Indian number
        if len(clean) == 10 and clean.isdigit():
            clean = '+91' + clean
        elif clean.startswith('91') and len(clean) == 12:
            clean = '+' + clean
    return clean


def send_otp(mobile: str) -> Dict:
    """Record OTP for mobile. Default OTP is 1234."""
    mobile = normalize_mobile(mobile)
    otp = "1234"
    with get_conn() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO otp_sessions (mobile, otp, created_at, verified)
            VALUES (?, ?, ?, 0)
        """, (mobile, otp, datetime.now().isoformat()))
        conn.commit()
    return {"status": "sent", "mobile": mobile, "message": "OTP sent successfully"}


def verify_otp_and_login(mobile: str, otp: str) -> Optional[Dict]:
    """Verify OTP. If valid, register or login user (activate key) and return user dict."""
    mobile = normalize_mobile(mobile)
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM otp_sessions WHERE mobile = ?", (mobile,)
        ).fetchone()
        if not row or str(row['otp']).strip() != str(otp).strip():
            return None
        
        # Mark OTP as verified
        conn.execute("UPDATE otp_sessions SET verified=1 WHERE mobile=?", (mobile,))
        
        # Retrieve or create user
        user = conn.execute("SELECT * FROM users WHERE mobile=?", (mobile,)).fetchone()
        now = datetime.now().isoformat()
        if not user:
            user_id = str(uuid.uuid4())
            api_key = "ask_" + uuid.uuid4().hex
            conn.execute("""
                INSERT INTO users (id, mobile, api_key, created_at, last_seen, is_active)
                VALUES (?, ?, ?, ?, ?, 1)
            """, (user_id, mobile, api_key, now, now))
            conn.commit()
            user = conn.execute("SELECT * FROM users WHERE mobile=?", (mobile,)).fetchone()
        else:
            # Re-activating user on login so their API key works!
            conn.execute("UPDATE users SET is_active=1, last_seen=? WHERE mobile=?",
                         (now, mobile))
            conn.commit()
            user = conn.execute("SELECT * FROM users WHERE mobile=?", (mobile,)).fetchone()
            
        return dict(user)


def logout_user(user_id: str) -> bool:
    """Deactivate user session and their API key."""
    with get_conn() as conn:
        res = conn.execute("UPDATE users SET is_active=0 WHERE id=?", (user_id,))
        conn.commit()
        return res.rowcount > 0


def logout_user_by_key(api_key: str) -> bool:
    """Deactivate user session and API key by key string."""
    with get_conn() as conn:
        res = conn.execute("UPDATE users SET is_active=0 WHERE api_key=?", (api_key,))
        conn.commit()
        return res.rowcount > 0


def get_user_by_id(user_id: str) -> Optional[Dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(row) if row else None


def get_user_by_key(api_key: str) -> Optional[Dict]:
    """Fetch user record by API key (caller checks is_active)."""
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE api_key=?", (api_key,)).fetchone()
        return dict(row) if row else None


def increment_request_count(api_key: str):
    try:
        with get_conn() as conn:
            conn.execute("""
                UPDATE users 
                SET request_count = request_count + 1, last_seen = ? 
                WHERE api_key = ?
            """, (datetime.now().isoformat(), api_key))
            conn.commit()
    except Exception:
        pass


def get_all_users() -> list:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


# Auto-initialize database tables on module load
init_db()
