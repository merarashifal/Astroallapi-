"""
pricing_engine.py — Master Pricing Variables, Unified Bucket Wallet, Cap Enforcer,
Pause-Safe Rollover Vault, Sheet Catalog Seeder, and Scheduled Change Engine.

All default constants & SKUs match AstroAllAPI_Master_Pricing_Model_v2.xlsx verbatim.
"""
from __future__ import annotations

import json
import os
import secrets
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

IST_TZ = timezone(timedelta(hours=5, minutes=30))

# Exact Sheet 1 ("Matrix & Assumptions") default parameters (INR)
DEFAULT_PRICING_VARIABLES: Dict[str, Any] = {
    "usd_to_inr": 100.0,
    "razorpay_fee_pct": 3.0,
    "chirp3_hd_usd_per_1m": 30.0,
    "gemini_in_usd_per_1m": 0.10,
    "gemini_out_usd_per_1m": 0.40,
    "avg_chars_read_tts": 650,
    "avg_chars_full_tts": 500,
    "gemini_audio_overhead_inr": 0.07,
    "rollover_balance_pct": 50.0,
    "rollover_cap_new_pct": 25.0,
    "pause_keeps_rollover_safe": 1,
    "subscriptions_enabled": 0,  # Prepaid Only by default ("not doing subscriptions for time being")
    "free_signup_credits": 2000,
    "custom_recharge_rate_per_inr": 33.3,  # ₹0.030/credit fallback for custom top-ups >= ₹100
    # Consumption matrix credits/hit
    "credit_cost_other_api": 2.0,
    "credit_cost_pdf": 100.0,
    "credit_cost_chat_text": 5.0,
    "credit_cost_chat_detail": 20.0,
    "credit_cost_chat_read_tts": 50.0,
    "credit_cost_chat_full_tts": 70.0,
    # Usage caps (%) on Plans & All-In-One wallets
    "cap_pct_other_api": 100.0,
    "cap_pct_pdf": 20.0,
    "cap_pct_chat_text": 50.0,
    "cap_pct_chat_detail": 50.0,
    "cap_pct_chat_tts_combined": 12.0,
    # Direct unit costs (USD) for live Admin P&L calculation
    "usd_cost_other_api": 0.00004,
    "usd_cost_pdf": 0.00060,
    "usd_cost_chat_text": 0.00018,
    "usd_cost_chat_detail": 0.00028,
    # Server-Wide Aggregate Capacity Hard-Stops (0 = unlimited)
    "global_max_api_rpm": 1500,
    "global_max_burst_rps": 50,
    "global_max_pdf_rpm": 24,
    "global_max_pdf_inflight": 6,
}

INT_VAR_KEYS = {
    "avg_chars_read_tts",
    "avg_chars_full_tts",
    "pause_keeps_rollover_safe",
    "subscriptions_enabled",
    "free_signup_credits",
    "global_max_api_rpm",
    "global_max_burst_rps",
    "global_max_pdf_rpm",
    "global_max_pdf_inflight",
}

FLOAT_VAR_KEYS = set(DEFAULT_PRICING_VARIABLES.keys()) - INT_VAR_KEYS

# Exact 25 Active SKUs from Tab 2 ("Monthly & Yearly Plans") & Tab 3 ("Top-Up Packs")
SHEET_CATALOG_ITEMS: List[Dict[str, Any]] = [
    # ─── Free Sandbox ────────────────────────────────────────────────────────
    {
        "id": "free",
        "kind": "plan",
        "product_scope": "combined",
        "name": "Developer Sandbox",
        "price_inr": 0.0,
        "credits": 2000,
        "chat_credits": 0,
        "monthly_quota": 2000,
        "validity_days": 30,
        "rate_limit": "20 req/min",
        "rate_limit_rpm": 20,
        "burst_rps": 2,
        "pdf_rpm": 2,
        "badge": "Free Tier · 30d · No Rollover",
        "popular": 0,
        "sort_order": 5,
        "features": [
            "2,000 free unified credits once per User ID",
            "Strict 30-day validity · Zero rollover on expiry",
            "Usage caps: 100% API, 20% PDF, 50% Text/Detail, 12% TTS",
            "20 req/min interactive test suite",
        ],
    },
    # ─── Monthly Prepaid Packs (30 Days Validity, Pause-Safe Rollover) ───────
    {
        "id": "starter_monthly",
        "kind": "plan",
        "product_scope": "combined",
        "name": "Starter Monthly",
        "price_inr": 999.0,
        "credits": 33300,
        "chat_credits": 0,
        "monthly_quota": 33300,
        "validity_days": 30,
        "rate_limit": "120 req/min",
        "rate_limit_rpm": 120,
        "burst_rps": 5,
        "pdf_rpm": 6,
        "badge": "₹0.030/cr · 30d Prepaid",
        "popular": 0,
        "sort_order": 10,
        "features": [
            "33,300 unified prepaid credits (₹0.030/credit)",
            "Valid 30 days · 50% Pause-Safe Rollover Vault (max 25% of next pack)",
            "Up to 16,650 Data API calls · 66 PDFs · 3,330 Chat · 79 Voice TTS",
            "120 req/min · Custom white-label PDF branding included",
        ],
    },
    {
        "id": "growth_monthly",
        "kind": "plan",
        "product_scope": "combined",
        "name": "Growth Monthly",
        "price_inr": 1499.0,
        "credits": 51690,
        "chat_credits": 0,
        "monthly_quota": 51690,
        "validity_days": 30,
        "rate_limit": "250 req/min",
        "rate_limit_rpm": 250,
        "burst_rps": 12,
        "pdf_rpm": 10,
        "badge": "Most Popular · ₹0.029/cr",
        "popular": 1,
        "sort_order": 20,
        "features": [
            "51,690 unified prepaid credits (₹0.029/credit)",
            "Valid 30 days · 50% Pause-Safe Rollover Vault (max 25% of next pack)",
            "Up to 25,845 Data API calls · 103 PDFs · 5,169 Chat · 124 Voice TTS",
            "250 req/min · 16-language localized JSON & AI Chat Studio",
        ],
    },
    {
        "id": "pro_monthly",
        "kind": "plan",
        "product_scope": "combined",
        "name": "Pro Monthly",
        "price_inr": 2499.0,
        "credits": 89250,
        "chat_credits": 0,
        "monthly_quota": 89250,
        "validity_days": 30,
        "rate_limit": "500 req/min",
        "rate_limit_rpm": 500,
        "burst_rps": 20,
        "pdf_rpm": 15,
        "badge": "₹0.028/cr · 30d Prepaid",
        "popular": 0,
        "sort_order": 30,
        "features": [
            "89,250 unified prepaid credits (₹0.028/credit)",
            "Valid 30 days · 50% Pause-Safe Rollover Vault (max 25% of next pack)",
            "Up to 44,625 Data API calls · 178 PDFs · 8,925 Chat · 214 Voice TTS",
            "500 req/min · Full commercial & multi-app rights",
        ],
    },
    {
        "id": "scale_monthly",
        "kind": "plan",
        "product_scope": "combined",
        "name": "Scale Monthly",
        "price_inr": 2999.0,
        "credits": 111074,
        "chat_credits": 0,
        "monthly_quota": 111074,
        "validity_days": 30,
        "rate_limit": "1,000 req/min",
        "rate_limit_rpm": 1000,
        "burst_rps": 40,
        "pdf_rpm": 22,
        "badge": "₹0.027/cr · 30d Prepaid",
        "popular": 0,
        "sort_order": 40,
        "features": [
            "111,074 unified prepaid credits (₹0.027/credit)",
            "Valid 30 days · 50% Pause-Safe Rollover Vault (max 25% of next pack)",
            "Up to 55,537 Data API calls · 222 PDFs · 11,107 Chat · 266 Voice TTS",
            "1,000 req/min · Priority engineering support",
        ],
    },
    # ─── Yearly Prepaid Packs (365 Days Validity, 11+1 Bonus Month Free, Released Monthly) ──
    {
        "id": "starter_yearly",
        "kind": "plan",
        "product_scope": "combined",
        "name": "Starter Yearly (11+1)",
        "price_inr": 10989.0,
        "credits": 399600,
        "chat_credits": 0,
        "monthly_quota": 33300,
        "validity_days": 365,
        "rate_limit": "120 req/min",
        "rate_limit_rpm": 120,
        "burst_rps": 5,
        "pdf_rpm": 6,
        "badge": "33,300/mo × 12 · 11+1 Free",
        "popular": 0,
        "sort_order": 50,
        "features": [
            "33,300 credits / month for 12 months (399,600/yr total)",
            "Released monthly (1/12th every 30 days — not all at once)",
            "50% Pause-Safe Rollover Vault month-to-month (max 25%)",
            "Per month: 16,650 API · 66 PDF · 3,330 Chat Text · 79 Voice TTS",
        ],
    },
    {
        "id": "growth_yearly",
        "kind": "plan",
        "product_scope": "combined",
        "name": "Growth Yearly (11+1)",
        "price_inr": 16489.0,
        "credits": 620276,
        "chat_credits": 0,
        "monthly_quota": 51690,
        "validity_days": 365,
        "rate_limit": "250 req/min",
        "rate_limit_rpm": 250,
        "burst_rps": 12,
        "pdf_rpm": 10,
        "badge": "51,690/mo × 12 · Best Yearly",
        "popular": 1,
        "sort_order": 60,
        "features": [
            "51,690 credits / month for 12 months (620,276/yr total)",
            "Released monthly (1/12th every 30 days — not all at once)",
            "50% Pause-Safe Rollover Vault month-to-month (max 25%)",
            "Per month: 25,845 API · 103 PDF · 5,169 Chat Text · 124 Voice TTS",
        ],
    },
    {
        "id": "pro_yearly",
        "kind": "plan",
        "product_scope": "combined",
        "name": "Pro Yearly (11+1)",
        "price_inr": 27489.0,
        "credits": 1071000,
        "chat_credits": 0,
        "monthly_quota": 89250,
        "validity_days": 365,
        "rate_limit": "500 req/min",
        "rate_limit_rpm": 500,
        "burst_rps": 20,
        "pdf_rpm": 15,
        "badge": "89,250/mo × 12 · 11+1 Free",
        "popular": 0,
        "sort_order": 70,
        "features": [
            "89,250 credits / month for 12 months (1,071,000/yr total)",
            "Released monthly (1/12th every 30 days — not all at once)",
            "50% Pause-Safe Rollover Vault month-to-month (max 25%)",
            "Per month: 44,625 API · 178 PDF · 8,925 Chat Text · 214 Voice TTS",
        ],
    },
    {
        "id": "scale_yearly",
        "kind": "plan",
        "product_scope": "combined",
        "name": "Scale Yearly (11+1)",
        "price_inr": 32989.0,
        "credits": 1332889,
        "chat_credits": 0,
        "monthly_quota": 111074,
        "validity_days": 365,
        "rate_limit": "1,000 req/min",
        "rate_limit_rpm": 1000,
        "burst_rps": 40,
        "pdf_rpm": 22,
        "badge": "111,074/mo × 12 · 11+1 Free",
        "popular": 0,
        "sort_order": 80,
        "features": [
            "111,074 credits / month for 12 months (1,332,889/yr total)",
            "Released monthly (1/12th every 30 days — not all at once)",
            "50% Pause-Safe Rollover Vault month-to-month (max 25%)",
            "Per month: 55,537 API · 222 PDF · 11,107 Chat Text · 266 Voice TTS",
        ],
    },
    # ─── Top-Up Group 1: All In One Top Up (No Validity, Capped 12% TTS) ──────
    {
        "id": "topup_aio_499",
        "kind": "pack",
        "product_scope": "combined",
        "name": "All In One Top Up — ₹499",
        "price_inr": 499.0,
        "credits": 16633,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "120 req/min",
        "rate_limit_rpm": 120,
        "burst_rps": 5,
        "pdf_rpm": 6,
        "badge": "₹0.030/cr · No Validity",
        "popular": 0,
        "sort_order": 110,
        "features": ["16,633 All-In-One credits", "No expiry (valid until used)", "Capped: 20% PDF · 50% Text/Detail · 12% TTS · 100% API"],
    },
    {
        "id": "topup_aio_999",
        "kind": "pack",
        "product_scope": "combined",
        "name": "All In One Top Up — ₹999",
        "price_inr": 999.0,
        "credits": 34448,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "250 req/min",
        "rate_limit_rpm": 250,
        "burst_rps": 12,
        "pdf_rpm": 10,
        "badge": "₹0.029/cr · No Validity",
        "popular": 1,
        "sort_order": 120,
        "features": ["34,448 All-In-One credits", "No expiry (valid until used)", "Capped: 20% PDF · 50% Text/Detail · 12% TTS · 100% API"],
    },
    {
        "id": "topup_aio_1499",
        "kind": "pack",
        "product_scope": "combined",
        "name": "All In One Top Up — ₹1,499",
        "price_inr": 1499.0,
        "credits": 53536,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "350 req/min",
        "rate_limit_rpm": 350,
        "burst_rps": 15,
        "pdf_rpm": 14,
        "badge": "₹0.028/cr · No Validity",
        "popular": 0,
        "sort_order": 130,
        "features": ["53,536 All-In-One credits", "No expiry (valid until used)", "Capped: 20% PDF · 50% Text/Detail · 12% TTS · 100% API"],
    },
    {
        "id": "topup_aio_1999",
        "kind": "pack",
        "product_scope": "combined",
        "name": "All In One Top Up — ₹1,999",
        "price_inr": 1999.0,
        "credits": 74037,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "500 req/min",
        "rate_limit_rpm": 500,
        "burst_rps": 20,
        "pdf_rpm": 18,
        "badge": "₹0.027/cr · No Validity",
        "popular": 0,
        "sort_order": 140,
        "features": ["74,037 All-In-One credits", "No expiry (valid until used)", "Capped: 20% PDF · 50% Text/Detail · 12% TTS · 100% API"],
    },
    # ─── Top-Up Group 2: Only Other API Top Up (Scope-Locked to Data APIs) ──
    {
        "id": "topup_api_299",
        "kind": "pack",
        "product_scope": "api_only",
        "name": "Only Other API Top Up — ₹299",
        "price_inr": 299.0,
        "credits": 14950,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "90 req/min",
        "rate_limit_rpm": 90,
        "burst_rps": 4,
        "pdf_rpm": 0,
        "badge": "₹0.020/cr · 7,475 Calls",
        "popular": 0,
        "sort_order": 210,
        "features": ["14,950 Data API credits (₹0.040/API hit)", "No expiry · Dedicated to JSON Data APIs"],
    },
    {
        "id": "topup_api_499",
        "kind": "pack",
        "product_scope": "api_only",
        "name": "Only Other API Top Up — ₹499",
        "price_inr": 499.0,
        "credits": 26263,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "150 req/min",
        "rate_limit_rpm": 150,
        "burst_rps": 6,
        "pdf_rpm": 0,
        "badge": "₹0.019/cr · 13,131 Calls",
        "popular": 0,
        "sort_order": 220,
        "features": ["26,263 Data API credits (₹0.038/API hit)", "No expiry · Dedicated to JSON Data APIs"],
    },
    {
        "id": "topup_api_999",
        "kind": "pack",
        "product_scope": "api_only",
        "name": "Only Other API Top Up — ₹999",
        "price_inr": 999.0,
        "credits": 55500,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "300 req/min",
        "rate_limit_rpm": 300,
        "burst_rps": 15,
        "pdf_rpm": 0,
        "badge": "₹0.018/cr · 27,750 Calls",
        "popular": 1,
        "sort_order": 230,
        "features": ["55,500 Data API credits (₹0.036/API hit)", "No expiry · Dedicated to JSON Data APIs"],
    },
    {
        "id": "topup_api_1499",
        "kind": "pack",
        "product_scope": "api_only",
        "name": "Only Other API Top Up — ₹1,499",
        "price_inr": 1499.0,
        "credits": 88176,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "500 req/min",
        "rate_limit_rpm": 500,
        "burst_rps": 20,
        "pdf_rpm": 0,
        "badge": "₹0.017/cr · 44,088 Calls",
        "popular": 0,
        "sort_order": 240,
        "features": ["88,176 Data API credits (₹0.034/API hit)", "No expiry · Dedicated to JSON Data APIs"],
    },
    # ─── Top-Up Group 3: Only Chat API Top Up (100% UNCAPPED Voice & TTS!) ──
    {
        "id": "topup_chat_499",
        "kind": "pack",
        "product_scope": "chat_only",
        "name": "Only Chat API Top Up — ₹499",
        "price_inr": 499.0,
        "credits": 4990,
        "chat_credits": 4990,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "120 req/min",
        "rate_limit_rpm": 120,
        "burst_rps": 5,
        "pdf_rpm": 0,
        "badge": "100% Uncapped TTS · ₹0.100/cr",
        "popular": 0,
        "sort_order": 310,
        "features": ["4,990 Chat & Voice credits (No expiry)", "100% UNCAPPED on Chirp3-HD Voice & TTS", "99 Read TTS or 71 Full Voice or 998 Text turns"],
    },
    {
        "id": "topup_chat_999",
        "kind": "pack",
        "product_scope": "chat_only",
        "name": "Only Chat API Top Up — ₹999",
        "price_inr": 999.0,
        "credits": 10091,
        "chat_credits": 10091,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "250 req/min",
        "rate_limit_rpm": 250,
        "burst_rps": 12,
        "pdf_rpm": 0,
        "badge": "100% Uncapped TTS · ₹0.099/cr",
        "popular": 1,
        "sort_order": 320,
        "features": ["10,091 Chat & Voice credits (No expiry)", "100% UNCAPPED on Chirp3-HD Voice & TTS", "201 Read TTS or 144 Full Voice or 2,018 Text turns"],
    },
    {
        "id": "topup_chat_1499",
        "kind": "pack",
        "product_scope": "chat_only",
        "name": "Only Chat API Top Up — ₹1,499",
        "price_inr": 1499.0,
        "credits": 16843,
        "chat_credits": 16843,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "350 req/min",
        "rate_limit_rpm": 350,
        "burst_rps": 15,
        "pdf_rpm": 0,
        "badge": "100% Uncapped TTS · ₹0.089/cr",
        "popular": 0,
        "sort_order": 330,
        "features": ["16,843 Chat & Voice credits (No expiry)", "100% UNCAPPED on Chirp3-HD Voice & TTS", "336 Read TTS or 240 Full Voice or 3,368 Text turns"],
    },
    {
        "id": "topup_chat_1999",
        "kind": "pack",
        "product_scope": "chat_only",
        "name": "Only Chat API Top Up — ₹1,999",
        "price_inr": 1999.0,
        "credits": 25304,
        "chat_credits": 25304,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "500 req/min",
        "rate_limit_rpm": 500,
        "burst_rps": 20,
        "pdf_rpm": 0,
        "badge": "100% Uncapped TTS · ₹0.079/cr",
        "popular": 0,
        "sort_order": 340,
        "features": ["25,304 Chat & Voice credits (No expiry)", "100% UNCAPPED on Chirp3-HD Voice & TTS", "506 Read TTS or 361 Full Voice or 5,060 Text turns"],
    },
    # ─── Top-Up Group 4: Only PDF API Top Up (Scope-Locked to PDF Reports) ───
    {
        "id": "topup_pdf_499",
        "kind": "pack",
        "product_scope": "pdf_only",
        "name": "Only PDF API Top Up — ₹499",
        "price_inr": 499.0,
        "credits": 24950,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "60 req/min",
        "rate_limit_rpm": 60,
        "burst_rps": 4,
        "pdf_rpm": 8,
        "badge": "₹0.020/cr · ₹2.00/PDF",
        "popular": 0,
        "sort_order": 410,
        "features": ["24,950 PDF credits (249 Branded PDFs)", "No expiry · Dedicated to White-Label PDF API"],
    },
    {
        "id": "topup_pdf_999",
        "kind": "pack",
        "product_scope": "pdf_only",
        "name": "Only PDF API Top Up — ₹999",
        "price_inr": 999.0,
        "credits": 52579,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "120 req/min",
        "rate_limit_rpm": 120,
        "burst_rps": 6,
        "pdf_rpm": 12,
        "badge": "₹0.019/cr · ₹1.90/PDF",
        "popular": 1,
        "sort_order": 420,
        "features": ["52,579 PDF credits (525 Branded PDFs)", "No expiry · Dedicated to White-Label PDF API"],
    },
    {
        "id": "topup_pdf_1499",
        "kind": "pack",
        "product_scope": "pdf_only",
        "name": "Only PDF API Top Up — ₹1,499",
        "price_inr": 1499.0,
        "credits": 83278,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "200 req/min",
        "rate_limit_rpm": 200,
        "burst_rps": 10,
        "pdf_rpm": 16,
        "badge": "₹0.018/cr · ₹1.80/PDF",
        "popular": 0,
        "sort_order": 430,
        "features": ["83,278 PDF credits (832 Branded PDFs)", "No expiry · Dedicated to White-Label PDF API"],
    },
    {
        "id": "topup_pdf_1999",
        "kind": "pack",
        "product_scope": "pdf_only",
        "name": "Only PDF API Top Up — ₹1,999",
        "price_inr": 1999.0,
        "credits": 117588,
        "chat_credits": 0,
        "monthly_quota": 0,
        "validity_days": 0,
        "rate_limit": "300 req/min",
        "rate_limit_rpm": 300,
        "burst_rps": 15,
        "pdf_rpm": 22,
        "badge": "₹0.017/cr · ₹1.70/PDF",
        "popular": 0,
        "sort_order": 440,
        "features": ["117,588 PDF credits (1,175 Branded PDFs)", "No expiry · Dedicated to White-Label PDF API"],
    },
]

_VARS_LOCK = threading.Lock()
_VARS_CACHE: Optional[Dict[str, Any]] = None
_VARS_CACHE_AT = 0.0
_VARS_CACHE_VER = -1
_LAST_SCHED_CHECK = 0.0


def now_ist() -> datetime:
    return datetime.now(IST_TZ)


def normalize_effective_at_ist(raw_ts: str) -> str:
    txt = (raw_ts or "").strip()
    if not txt:
        return ""
    if len(txt) == 10:
        txt = f"{txt}T00:00:00"
    elif len(txt) == 16 and "T" in txt:
        txt = f"{txt}:00"
    dt = datetime.fromisoformat(txt)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST_TZ)
    else:
        dt = dt.astimezone(IST_TZ)
    return dt.isoformat()


def invalidate_pricing_cache() -> None:
    global _VARS_CACHE, _VARS_CACHE_AT, _VARS_CACHE_VER, _LAST_SCHED_CHECK
    with _VARS_LOCK:
        _VARS_CACHE = None
        _VARS_CACHE_AT = 0.0
        _VARS_CACHE_VER = -1
        _LAST_SCHED_CHECK = 0.0
    try:
        from core.rate_limiter import bump_meta_version
        bump_meta_version("credit_ver")
        bump_meta_version("catalog_ver")
    except Exception:
        pass


def get_pricing_variables(conn: Optional[sqlite3.Connection] = None, *, apply_due: bool = True) -> Dict[str, Any]:
    global _VARS_CACHE, _VARS_CACHE_AT, _VARS_CACHE_VER
    if apply_due and conn is None:
        maybe_apply_due_schedules()

    cur_ver = 1
    try:
        from core.rate_limiter import get_meta_version
        cur_ver = get_meta_version("credit_ver")
    except Exception:
        pass

    now_m = time.monotonic()
    if conn is None:
        with _VARS_LOCK:
            if _VARS_CACHE is not None and _VARS_CACHE_VER == cur_ver and (now_m - _VARS_CACHE_AT) < 10.0:
                return dict(_VARS_CACHE)

    result = dict(DEFAULT_PRICING_VARIABLES)
    try:
        own = conn is None
        c = conn
        if c is None:
            from core.auth_db import get_conn
            c = get_conn()
        try:
            rows = c.execute("SELECT key, value FROM billing_settings").fetchall()
            row_map = {r["key"]: r["value"] for r in rows}
            for k, default_val in DEFAULT_PRICING_VARIABLES.items():
                raw = row_map.get(k)
                if raw is None or str(raw).strip() == "":
                    continue
                try:
                    if k in INT_VAR_KEYS:
                        result[k] = int(float(raw))
                    else:
                        result[k] = float(raw)
                except (TypeError, ValueError):
                    pass
        finally:
            if own:
                c.close()
    except Exception:
        pass

    if conn is None:
        with _VARS_LOCK:
            _VARS_CACHE = dict(result)
            _VARS_CACHE_AT = now_m
            _VARS_CACHE_VER = cur_ver
    return result


def compute_model_economics(v: Dict[str, Any]) -> Dict[str, Any]:
    """Computes live Sheet 1 direct unit costs, cost/credit ratios, and worst-case blended costs in INR."""
    fx = max(1.0, float(v.get("usd_to_inr", 100.0)))
    pg_fee_pct = max(0.0, float(v.get("razorpay_fee_pct", 3.0)))
    chirp_usd = max(0.0, float(v.get("chirp3_hd_usd_per_1m", 30.0)))
    ch_read = max(1, int(v.get("avg_chars_read_tts", 650)))
    ch_full = max(1, int(v.get("avg_chars_full_tts", 500)))
    asr_inr = max(0.0, float(v.get("gemini_audio_overhead_inr", 0.07)))

    usd_read_tts = chirp_usd * ch_read / 1_000_000.0
    usd_full_tts = (chirp_usd * ch_full / 1_000_000.0) + (asr_inr / fx)

    services_meta = [
        ("other_api", "All Other API (JSON)", float(v["credit_cost_other_api"]), float(v["usd_cost_other_api"]), float(v["cap_pct_other_api"]), 100.0),
        ("pdf", "PDF Reports", float(v["credit_cost_pdf"]), float(v["usd_cost_pdf"]), float(v["cap_pct_pdf"]), 0.0),
        ("chat_text", "Chat Text (Short AI)", float(v["credit_cost_chat_text"]), float(v["usd_cost_chat_text"]), float(v["cap_pct_chat_text"]), 100.0),
        ("chat_detail", "Chat Detail (Deep AI)", float(v["credit_cost_chat_detail"]), float(v["usd_cost_chat_detail"]), float(v["cap_pct_chat_detail"]), 100.0),
        ("chat_read_tts", "Chat Read TTS", float(v["credit_cost_chat_read_tts"]), usd_read_tts, float(v["cap_pct_chat_tts_combined"]), 100.0),
        ("chat_full_tts", "Chat Full Voice TTS", float(v["credit_cost_chat_full_tts"]), usd_full_tts, float(v["cap_pct_chat_tts_combined"]), 100.0),
    ]

    services: List[Dict[str, Any]] = []
    cost_per_cr: Dict[str, float] = {}
    for skey, sname, cr_hit, usd_hit, mix_cap, chat_cap in services_meta:
        inr_hit = usd_hit * fx
        c_cr = (inr_hit / cr_hit) if cr_hit > 0 else 0.0
        cost_per_cr[skey] = c_cr
        services.append({
            "key": skey,
            "name": sname,
            "credits_per_hit": int(cr_hit) if cr_hit.is_integer() else round(cr_hit, 2),
            "usd_per_hit": round(usd_hit, 5),
            "inr_per_hit": round(inr_hit, 4),
            "inr_per_credit": round(c_cr, 5),
            "mixed_cap_pct": round(mix_cap, 1),
            "chat_only_cap_pct": round(chat_cap, 1),
        })

    tts_share = min(1.0, max(0.0, float(v["cap_pct_chat_tts_combined"]) / 100.0))
    txt_share = min(1.0 - tts_share, max(0.0, float(v["cap_pct_chat_text"]) / 100.0))
    rem_share = max(0.0, 1.0 - tts_share - txt_share)

    worst_mixed_c_per_cr = (
        tts_share * max(cost_per_cr["chat_read_tts"], cost_per_cr["chat_full_tts"])
        + txt_share * cost_per_cr["chat_text"]
        + rem_share * cost_per_cr["other_api"]
    )
    worst_chat_uncapped_c_per_cr = max(cost_per_cr["chat_read_tts"], cost_per_cr["chat_full_tts"])

    return {
        "fx_rate": fx,
        "razorpay_fee_pct": pg_fee_pct,
        "services": services,
        "worst_mixed_cost_per_credit": round(worst_mixed_c_per_cr, 5),
        "worst_chat_uncapped_cost_per_credit": round(worst_chat_uncapped_c_per_cr, 5),
        "worst_api_cost_per_credit": round(cost_per_cr["other_api"], 5),
        "worst_pdf_cost_per_credit": round(cost_per_cr["pdf"], 5),
    }


def _sync_chat_consumption_matrix(v: Dict[str, Any], updated_by: str = "system") -> None:
    chat_db = (os.getenv("CHAT_DB_PATH") or "/opt/chat-astro-api/chat_saas.db").strip()
    if not chat_db or not os.path.isfile(chat_db):
        fallback_win = "D:/chat-astro-api/chat_saas.db"
        chat_db = fallback_win if os.path.isfile(fallback_win) else ""
    if not chat_db:
        return

    mapping = [
        ("text_chat", int(round(float(v["credit_cost_chat_text"])))),
        ("deep_dive", int(round(float(v["credit_cost_chat_detail"])))),
        ("tts_read", int(round(float(v["credit_cost_chat_read_tts"])))),
        ("voice_chat", int(round(float(v["credit_cost_chat_full_tts"])))),
        ("chart_fetch", int(round(float(v["credit_cost_other_api"])))),
    ]
    now_iso = datetime.now().isoformat()
    try:
        c = sqlite3.connect(chat_db, timeout=5.0)
        try:
            exists = c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='consumption_matrix'").fetchone()
            if not exists:
                return
            for ak, cost in mapping:
                c.execute(
                    "UPDATE consumption_matrix SET credits_cost=?, updated_at=?, updated_by=? WHERE action_key=?",
                    (max(0, cost), now_iso, updated_by[:80], ak),
                )
            c.commit()
        finally:
            c.close()
    except Exception:
        pass


def save_pricing_variables(updates: Dict[str, Any], *, updated_by: str = "admin", conn: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    """Persist updated pricing variables and keep legacy credit defaults + chat matrix in sync."""
    clean_updates: Dict[str, Any] = {}
    for k, raw in updates.items():
        if k not in DEFAULT_PRICING_VARIABLES or raw is None:
            continue
        if k in INT_VAR_KEYS:
            val = max(0, int(round(float(raw))))
            if k in ("pause_keeps_rollover_safe", "subscriptions_enabled"):
                val = 1 if val else 0
            clean_updates[k] = val
        else:
            val_f = max(0.0, float(raw))
            if k.startswith("cap_pct_") or k in ("rollover_balance_pct", "rollover_cap_new_pct"):
                val_f = min(100.0, val_f)
            clean_updates[k] = round(val_f, 5)

    now_iso = datetime.now().isoformat()
    own = conn is None
    c = conn
    if c is None:
        from core.auth_db import get_conn
        c = get_conn()
    try:
        for k, val in clean_updates.items():
            sval = str(int(val)) if isinstance(val, int) or (isinstance(val, float) and val.is_integer()) else str(val)
            c.execute(
                """
                INSERT INTO billing_settings (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
                """,
                (k, sval, now_iso),
            )
        # Keep credit_pricing.py defaults synchronized
        if "credit_cost_other_api" in clean_updates:
            v = clean_updates["credit_cost_other_api"]
            c.execute(
                "INSERT INTO billing_settings (key, value, updated_at) VALUES ('default_api_credits', ?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                (str(int(v) if float(v).is_integer() else v), now_iso),
            )
        if "credit_cost_pdf" in clean_updates:
            v = clean_updates["credit_cost_pdf"]
            c.execute(
                "INSERT INTO billing_settings (key, value, updated_at) VALUES ('default_pdf_credits', ?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                (str(int(v) if float(v).is_integer() else v), now_iso),
            )
        if own:
            c.commit()
    finally:
        if own:
            c.close()

    invalidate_pricing_cache()
    merged = get_pricing_variables(apply_due=False)
    _sync_chat_consumption_matrix(merged, updated_by=updated_by)
    return merged


def compute_default_product_quotas(
    total_credits: int,
    product_scope: str = "combined",
    vars_map: Optional[Dict[str, Any]] = None,
) -> Dict[str, int]:
    """Computes separate per-product credit budgets (API, PDF, Chat Text, Chat Voice TTS) from matrix caps."""
    c = max(0, int(round(float(total_credits or 0))))
    sc = (product_scope or "combined").strip().lower()
    v = vars_map or DEFAULT_PRICING_VARIABLES
    if sc in ("api_only", "api"):
        return {"quota_api_credits": c, "quota_pdf_credits": 0, "quota_chat_text_credits": 0, "quota_chat_voice_credits": 0}
    if sc == "pdf_only":
        return {"quota_api_credits": 0, "quota_pdf_credits": c, "quota_chat_text_credits": 0, "quota_chat_voice_credits": 0}
    if sc in ("chat_only", "chat"):
        return {"quota_api_credits": 0, "quota_pdf_credits": 0, "quota_chat_text_credits": c, "quota_chat_voice_credits": c}
    p_api = max(0.0, min(100.0, float(v.get("cap_pct_other_api", 100.0))))
    p_pdf = max(0.0, min(100.0, float(v.get("cap_pct_pdf", 20.0))))
    p_txt = max(0.0, min(100.0, float(v.get("cap_pct_chat_text", 50.0))))
    p_tts = max(0.0, min(100.0, float(v.get("cap_pct_chat_tts_combined", 12.0))))
    return {
        "quota_api_credits": int(round(c * (p_api / 100.0))),
        "quota_pdf_credits": int(round(c * (p_pdf / 100.0))),
        "quota_chat_text_credits": int(round(c * (p_txt / 100.0))),
        "quota_chat_voice_credits": int(round(c * (p_tts / 100.0))),
    }


def compute_item_call_estimates(quotas: Dict[str, int], vars_map: Optional[Dict[str, Any]] = None) -> Dict[str, int]:
    """Calculates max calls/turns per product quota given the live consumption matrix."""
    v = vars_map or DEFAULT_PRICING_VARIABLES
    c_api = max(0.1, float(v.get("credit_cost_other_api", 2.0)))
    c_pdf = max(0.1, float(v.get("credit_cost_pdf", 100.0)))
    c_txt = max(0.1, float(v.get("credit_cost_chat_text", 5.0)))
    c_det = max(0.1, float(v.get("credit_cost_chat_detail", 20.0)))
    c_rtts = max(0.1, float(v.get("credit_cost_chat_read_tts", 50.0)))
    c_ftts = max(0.1, float(v.get("credit_cost_chat_full_tts", 70.0)))
    q_api = max(0, int(quotas.get("quota_api_credits") or 0))
    q_pdf = max(0, int(quotas.get("quota_pdf_credits") or 0))
    q_txt = max(0, int(quotas.get("quota_chat_text_credits") or 0))
    q_tts = max(0, int(quotas.get("quota_chat_voice_credits") or 0))
    return {
        "api_hits": int(q_api // c_api) if q_api else 0,
        "pdf_reports": int(q_pdf // c_pdf) if q_pdf else 0,
        "chat_text": int(q_txt // c_txt) if q_txt else 0,
        "chat_detail": int(q_txt // c_det) if q_txt else 0,
        "chat_read_tts": int(q_tts // c_rtts) if q_tts else 0,
        "chat_full_voice": int(q_tts // c_ftts) if q_tts else 0,
    }


def _ensure_catalog_quota_columns(conn: sqlite3.Connection) -> None:
    from core.auth_db import _ensure_column
    for col_def in [
        "quota_api_credits INTEGER NOT NULL DEFAULT 0",
        "quota_pdf_credits INTEGER NOT NULL DEFAULT 0",
        "quota_chat_text_credits INTEGER NOT NULL DEFAULT 0",
        "quota_chat_voice_credits INTEGER NOT NULL DEFAULT 0",
    ]:
        _ensure_column(conn, "billing_catalog", col_def)


def _seed_limits_and_product_quotas_if_needed(conn: sqlite3.Connection) -> None:
    """Seeds rate limits (RPM/Burst/PDF) on all packs/plans and populates explicit per-product quotas."""
    _ensure_catalog_quota_columns(conn)
    done = conn.execute("SELECT value FROM billing_settings WHERE key='sheet_limits_quotas_v1_seeded'").fetchone()
    if done and str(done["value"]) == "1":
        return

    now_iso = datetime.now().isoformat()
    v = get_pricing_variables(conn, apply_due=False)
    sheet_map = {item["id"]: item for item in SHEET_CATALOG_ITEMS}

    for crow in conn.execute("SELECT * FROM billing_catalog").fetchall():
        cid = crow["id"]
        c_total = int(crow["credits"] or 0) or int(crow["chat_credits"] or 0)
        scope = (crow["product_scope"] or "combined").strip().lower()
        qmap = compute_default_product_quotas(c_total, scope, v)
        ref = sheet_map.get(cid)
        cur_rpm = int(crow["rate_limit_rpm"] or 0) if "rate_limit_rpm" in crow.keys() else 0
        cur_burst = int(crow["burst_rps"] or 0) if "burst_rps" in crow.keys() else 0
        cur_pdf = int(crow["pdf_rpm"] or 0) if "pdf_rpm" in crow.keys() else 0
        cur_lbl = (crow["rate_limit"] or "").strip()
        if ref:
            new_rpm = cur_rpm if cur_rpm > 0 else int(ref.get("rate_limit_rpm") or 0)
            new_burst = cur_burst if cur_burst > 0 else int(ref.get("burst_rps") or 0)
            new_pdf = cur_pdf if cur_pdf > 0 else int(ref.get("pdf_rpm") or 0)
            new_lbl = cur_lbl or (ref.get("rate_limit") or (f"{new_rpm:,} req/min" if new_rpm > 0 else ""))
        else:
            new_rpm, new_burst, new_pdf, new_lbl = cur_rpm, cur_burst, cur_pdf, cur_lbl

        conn.execute(
            """
            UPDATE billing_catalog
            SET rate_limit=?,
                rate_limit_rpm=?,
                burst_rps=?,
                pdf_rpm=?,
                quota_api_credits=?,
                quota_pdf_credits=?,
                quota_chat_text_credits=?,
                quota_chat_voice_credits=?,
                updated_at=?
            WHERE id=?
            """,
            (
                new_lbl,
                new_rpm,
                new_burst,
                new_pdf,
                qmap["quota_api_credits"],
                qmap["quota_pdf_credits"],
                qmap["quota_chat_text_credits"],
                qmap["quota_chat_voice_credits"],
                now_iso,
                cid,
            ),
        )

    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('sheet_limits_quotas_v1_seeded', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )
    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('free_plan_30d_v1_seeded', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )
    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('yearly_tranche_v1_seeded', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )


def _prune_hidden_catalog_plans_if_needed(conn: sqlite3.Connection) -> None:
    """One-time cleanup to permanently delete hidden/legacy billing_catalog rows (`active=0`)."""
    pruned = conn.execute("SELECT value FROM billing_settings WHERE key='sheet_pricing_v2_hidden_deleted'").fetchone()
    if pruned and str(pruned["value"]) == "1":
        return

    now_iso = datetime.now().isoformat()
    legacy_map = {
        "starter": "starter_monthly",
        "bundle_starter": "starter_monthly",
        "growth": "growth_monthly",
        "enterprise": "scale_monthly",
    }
    for old_id, new_id in legacy_map.items():
        exists_new = conn.execute("SELECT 1 FROM billing_catalog WHERE id=? AND active=1", (new_id,)).fetchone()
        target_id = new_id if exists_new else "free"
        conn.execute("UPDATE users SET plan_id=? WHERE plan_id=?", (target_id, old_id))

    # Permanently remove all hidden plans/packs (`active=0`)
    conn.execute("DELETE FROM billing_catalog WHERE active=0")
    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('sheet_pricing_v2_hidden_deleted', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )


def _seed_free_plan_30d_if_needed(conn: sqlite3.Connection) -> None:
    """One-time migration enforcing Free plan strict 30-day validity, zero rollover, and 1x claim."""
    done = conn.execute("SELECT value FROM billing_settings WHERE key='free_plan_30d_v1_seeded'").fetchone()
    if done and str(done["value"]) == "1":
        return

    now_iso = datetime.now().isoformat()
    free_item = next((x for x in SHEET_CATALOG_ITEMS if x["id"] == "free"), None)
    if free_item:
        conn.execute(
            "UPDATE billing_catalog SET validity_days=30, badge=?, features_json=?, updated_at=? WHERE id='free'",
            (free_item["badge"], json.dumps(free_item["features"]), now_iso),
        )
    # Mark existing users as having already used their 1x free plan eligibility
    try:
        conn.execute("UPDATE users SET free_plan_claimed=1 WHERE COALESCE(free_plan_claimed, 0)=0")
    except Exception:
        pass
    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('free_plan_30d_v1_seeded', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )
    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('yearly_tranche_v1_seeded', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )


def ensure_yearly_tranches_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_tranches (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            plan_id TEXT NOT NULL,
            order_ref TEXT DEFAULT '',
            total_credits REAL NOT NULL,
            monthly_credits REAL NOT NULL,
            months_total INTEGER NOT NULL DEFAULT 12,
            months_granted INTEGER NOT NULL DEFAULT 1,
            credits_granted_so_far REAL NOT NULL DEFAULT 0.0,
            next_release_at TEXT NOT NULL,
            final_expires_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'ACTIVE',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_yt_user_status ON yearly_tranches(user_id, status, next_release_at)")


def _seed_yearly_tranche_v1_if_needed(conn: sqlite3.Connection) -> None:
    """One-time update setting Yearly plan `monthly_quota` to 1/12th monthly release and clear copy."""
    ensure_yearly_tranches_table(conn)
    done = conn.execute("SELECT value FROM billing_settings WHERE key='yearly_tranche_v1_seeded'").fetchone()
    if done and str(done["value"]) == "1":
        return

    now_iso = datetime.now().isoformat()
    for item in SHEET_CATALOG_ITEMS:
        if int(item.get("validity_days") or 0) > 60:
            conn.execute(
                "UPDATE billing_catalog SET monthly_quota=?, badge=?, features_json=?, updated_at=? WHERE id=?",
                (
                    int(item["monthly_quota"]),
                    item["badge"],
                    json.dumps(item["features"]),
                    now_iso,
                    item["id"],
                ),
            )
    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('yearly_tranche_v1_seeded', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )


def _seed_optimum_limits_v1_if_needed(conn: sqlite3.Connection) -> None:
    """One-time calibration of pdf_rpm & global hardware guardrails matching measured 4-vCPU limits."""
    done = conn.execute("SELECT value FROM billing_settings WHERE key='optimum_limits_v1_seeded'").fetchone()
    if done and str(done["value"]) == "1":
        return

    now_iso = datetime.now().isoformat()
    for item in SHEET_CATALOG_ITEMS:
        if item["id"] == "free":
            conn.execute(
                "UPDATE billing_catalog SET rate_limit=?, rate_limit_rpm=?, burst_rps=?, pdf_rpm=?, features_json=?, updated_at=? WHERE id=?",
                (
                    item["rate_limit"],
                    int(item["rate_limit_rpm"]),
                    int(item["burst_rps"]),
                    int(item["pdf_rpm"]),
                    json.dumps(item["features"]),
                    now_iso,
                    "free",
                ),
            )
        else:
            conn.execute(
                "UPDATE billing_catalog SET pdf_rpm=?, updated_at=? WHERE id=?",
                (int(item["pdf_rpm"]), now_iso, item["id"]),
            )

    for gkey in ("global_max_api_rpm", "global_max_burst_rps", "global_max_pdf_rpm", "global_max_pdf_inflight"):
        conn.execute(
            "INSERT OR IGNORE INTO billing_settings (key, value, updated_at) VALUES (?, ?, ?)",
            (gkey, str(int(DEFAULT_PRICING_VARIABLES[gkey])), now_iso),
        )
    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('optimum_limits_v1_seeded', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )


def seed_sheet_pricing_if_needed(conn: sqlite3.Connection) -> None:
    """One-time non-destructive migration to seed exact Sheet 1/2/3 pricing & remove legacy hidden plans."""
    _ensure_catalog_quota_columns(conn)
    ensure_yearly_tranches_table(conn)
    done = conn.execute("SELECT value FROM billing_settings WHERE key='sheet_pricing_v2_seeded'").fetchone()
    if done and str(done["value"]) == "1":
        _prune_hidden_catalog_plans_if_needed(conn)
        _seed_limits_and_product_quotas_if_needed(conn)
        _seed_free_plan_30d_if_needed(conn)
        _seed_yearly_tranche_v1_if_needed(conn)
        _seed_optimum_limits_v1_if_needed(conn)
        return

    now_iso = datetime.now().isoformat()

    # 1. Seed Sheet 1 variables (preserve existing non-conflicting settings like invoice prefix / GA4)
    for k, val in DEFAULT_PRICING_VARIABLES.items():
        sval = str(int(val)) if isinstance(val, int) or (isinstance(val, float) and val.is_integer()) else str(val)
        conn.execute(
            """
            INSERT INTO billing_settings (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
            """,
            (k, sval, now_iso),
        )
    for legacy_k, legacy_v in [("default_api_credits", "2"), ("default_pdf_credits", "100")]:
        conn.execute(
            "INSERT INTO billing_settings (key, value, updated_at) VALUES (?, ?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (legacy_k, legacy_v, now_iso),
        )

    # 2. Remap any user on legacy plan IDs, then delete legacy non-sheet rows completely
    sheet_ids = {item["id"] for item in SHEET_CATALOG_ITEMS}
    placeholders = ",".join(["?"] * len(sheet_ids))
    conn.execute("UPDATE users SET plan_id='starter_monthly' WHERE plan_id IN ('starter','bundle_starter')")
    conn.execute("UPDATE users SET plan_id='growth_monthly' WHERE plan_id='growth'")
    conn.execute("UPDATE users SET plan_id='scale_monthly' WHERE plan_id='enterprise'")
    conn.execute(f"DELETE FROM billing_catalog WHERE id NOT IN ({placeholders})", (*sheet_ids,))

    # 3. Upsert all 25 exact Sheet SKUs
    for item in SHEET_CATALOG_ITEMS:
        qmap = compute_default_product_quotas(int(item["credits"]), item["product_scope"], DEFAULT_PRICING_VARIABLES)
        conn.execute(
            """
            INSERT INTO billing_catalog (
                id, kind, product_scope, name, price_inr, credits, chat_credits,
                monthly_quota, validity_days, rate_limit, rate_limit_rpm, burst_rps, pdf_rpm,
                quota_api_credits, quota_pdf_credits, quota_chat_text_credits, quota_chat_voice_credits,
                razorpay_plan_id, badge, features_json, popular, active, sort_order, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, 1, ?, ?)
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
                badge=excluded.badge,
                features_json=excluded.features_json,
                popular=excluded.popular,
                active=1,
                sort_order=excluded.sort_order,
                updated_at=excluded.updated_at
            """,
            (
                item["id"],
                item["kind"],
                item["product_scope"],
                item["name"],
                float(item["price_inr"]),
                int(item["credits"]),
                int(item.get("chat_credits") or 0),
                int(item.get("monthly_quota") or 0),
                int(item.get("validity_days") or 0),
                item.get("rate_limit", ""),
                int(item.get("rate_limit_rpm") or 0),
                int(item.get("burst_rps") or 0),
                int(item.get("pdf_rpm") or 0),
                qmap["quota_api_credits"],
                qmap["quota_pdf_credits"],
                qmap["quota_chat_text_credits"],
                qmap["quota_chat_voice_credits"],
                item.get("badge", ""),
                json.dumps(item.get("features") or []),
                int(item.get("popular") or 0),
                int(item.get("sort_order") or 50),
                now_iso,
            ),
        )

    # Sync chat matrix defaults immediately
    _sync_chat_consumption_matrix(DEFAULT_PRICING_VARIABLES, updated_by="sheet_v2_seed")

    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('sheet_pricing_v2_seeded', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )
    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('sheet_pricing_v2_hidden_deleted', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )
    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('sheet_limits_quotas_v1_seeded', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )
    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('free_plan_30d_v1_seeded', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )
    conn.execute(
        "INSERT INTO billing_settings (key, value, updated_at) VALUES ('yearly_tranche_v1_seeded', '1', ?) ON CONFLICT(key) DO UPDATE SET value='1', updated_at=excluded.updated_at",
        (now_iso,),
    )


# ─── Unified Wallet, Cap Enforcer & Pause-Safe Rollover Vault ─────────────────

SERVICE_TO_SCOPED_COL = {
    "other_api": "wallet_api_only",
    "pdf": "wallet_pdf_only",
    "chat_text": "wallet_chat_only",
    "chat_detail": "wallet_chat_only",
    "chat_read_tts": "wallet_chat_only",
    "chat_full_tts": "wallet_chat_only",
}

SERVICE_TO_CAP_COL = {
    "other_api": ("cap_used_api", "cap_pct_other_api", "Data API (100%)"),
    "pdf": ("cap_used_pdf", "cap_pct_pdf", "PDF Reports (20%)"),
    "chat_text": ("cap_used_chat_text", "cap_pct_chat_text", "Chat Text (50%)"),
    "chat_detail": ("cap_used_chat_detail", "cap_pct_chat_detail", "Chat Detail (50%)"),
    "chat_read_tts": ("cap_used_chat_tts", "cap_pct_chat_tts_combined", "Voice & TTS (12% Combined)"),
    "chat_full_tts": ("cap_used_chat_tts", "cap_pct_chat_tts_combined", "Voice & TTS (12% Combined)"),
}


def init_user_wallet_columns_and_migrate(conn: sqlite3.Connection) -> None:
    """Safely adds multi-bucket wallet columns and preserves existing credit_balance."""
    from core.auth_db import _ensure_column

    added = False
    for col_def in [
        "wallet_rollover REAL DEFAULT 0.0",
        "wallet_cycle REAL DEFAULT 0.0",
        "wallet_aio REAL DEFAULT 0.0",
        "wallet_api_only REAL DEFAULT 0.0",
        "wallet_pdf_only REAL DEFAULT 0.0",
        "wallet_chat_only REAL DEFAULT 0.0",
        "rollover_vault REAL DEFAULT 0.0",
        "cap_budget_base REAL DEFAULT 0.0",
        "cap_used_api REAL DEFAULT 0.0",
        "cap_used_pdf REAL DEFAULT 0.0",
        "cap_used_chat_text REAL DEFAULT 0.0",
        "cap_used_chat_detail REAL DEFAULT 0.0",
        "cap_used_chat_tts REAL DEFAULT 0.0",
        "cycle_settled_exp TEXT DEFAULT ''",
        "active_topup_pack_id TEXT DEFAULT ''",
        "wallet_free REAL DEFAULT 0.0",
        "free_plan_expires_at TEXT DEFAULT ''",
        "free_plan_claimed INTEGER DEFAULT 0",
        "free_settled_exp TEXT DEFAULT ''",
        "wallet_migrated INTEGER DEFAULT 0",
    ]:
        if _ensure_column(conn, "users", col_def):
            added = True

    rows = conn.execute(
        "SELECT id, credit_balance, plan_id, plan_expires_at, wallet_migrated FROM users WHERE COALESCE(wallet_migrated, 0) = 0"
    ).fetchall()
    for r in rows:
        bal = max(0.0, round(float(r["credit_balance"] or 0.0), 2))
        has_exp = bool((r["plan_expires_at"] or "").strip())
        if has_exp and (r["plan_id"] or "free") != "free":
            conn.execute(
                "UPDATE users SET wallet_cycle=?, cap_budget_base=?, free_plan_claimed=1, wallet_migrated=1 WHERE id=?",
                (bal, bal, r["id"]),
            )
        else:
            conn.execute(
                "UPDATE users SET wallet_aio=?, cap_budget_base=?, free_plan_claimed=1, wallet_migrated=1 WHERE id=?",
                (bal, bal, r["id"]),
            )
    cur_fc = conn.execute(
        "UPDATE users SET free_plan_claimed=1 WHERE COALESCE(free_plan_claimed, 0) = 0"
    )
    if added or rows or cur_fc.rowcount > 0:
        conn.commit()


SERVICE_TO_QUOTA_COL = {
    "other_api": "quota_api_credits",
    "pdf": "quota_pdf_credits",
    "chat_text": "quota_chat_text_credits",
    "chat_detail": "quota_chat_text_credits",
    "chat_read_tts": "quota_chat_voice_credits",
    "chat_full_tts": "quota_chat_voice_credits",
}


def _resolve_plan_cap_pct(plan_id: str, service_key: str, vars_map: Dict[str, Any], conn: Optional[sqlite3.Connection] = None) -> float:
    _, cap_pct_key, _ = SERVICE_TO_CAP_COL[service_key]
    default_pct = float(vars_map.get(cap_pct_key, 100.0))
    pid = (plan_id or "free").strip() or "free"
    q_col = SERVICE_TO_QUOTA_COL.get(service_key)
    if not q_col or pid == "free":
        return default_pct
    own = conn is None
    c = conn
    if c is None:
        try:
            from core.auth_db import get_conn
            c = get_conn()
        except Exception:
            return default_pct
    try:
        row = c.execute(f"SELECT credits, product_scope, {q_col} AS qv FROM billing_catalog WHERE id=? AND kind='plan'", (pid,)).fetchone()
        if row and int(row["credits"] or 0) > 0:
            sc = (row["product_scope"] or "combined").strip().lower()
            if sc in ("combined", "all_in_one"):
                qv = int(row["qv"] or 0)
                if qv > 0:
                    return round(min(100.0, (float(qv) / float(row["credits"])) * 100.0), 4)
    except Exception:
        pass
    finally:
        if own and c is not None:
            c.close()
    return default_pct


def wallet_snapshot(user_row: Any, conn: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    """Returns structured multi-bucket balances + service cap headroom for UI/API."""
    d = dict(user_row)
    w_free = max(0.0, round(float(d.get("wallet_free") or 0.0), 2))
    w_roll = max(0.0, round(float(d.get("wallet_rollover") or 0.0), 2))
    w_cyc = max(0.0, round(float(d.get("wallet_cycle") or 0.0), 2))
    w_aio = max(0.0, round(float(d.get("wallet_aio") or 0.0), 2))
    w_api = max(0.0, round(float(d.get("wallet_api_only") or 0.0), 2))
    w_pdf = max(0.0, round(float(d.get("wallet_pdf_only") or 0.0), 2))
    w_chat = max(0.0, round(float(d.get("wallet_chat_only") or 0.0), 2))
    vault = max(0.0, round(float(d.get("rollover_vault") or 0.0), 2))

    spendable_total = round(w_free + w_roll + w_cyc + w_aio + w_api + w_pdf + w_chat, 2)
    # Fallback before migration completes
    if spendable_total == 0.0 and not int(d.get("wallet_migrated") or 0):
        spendable_total = round(float(d.get("credit_balance") or 0.0), 2)

    v = get_pricing_variables(conn, apply_due=False) if conn is not None else get_pricing_variables()
    cap_base = max(float(d.get("cap_budget_base") or 0.0), w_free + w_roll + w_cyc + w_aio)
    pid = (d.get("plan_id") or "free").strip() or "free"

    def _cap_info(used_key: str, service_key: str) -> Dict[str, Any]:
        used = round(float(d.get(used_key) or 0.0), 2)
        pct = _resolve_plan_cap_pct(pid, service_key, v, conn=conn)
        limit = round(cap_base * (pct / 100.0), 2)
        rem = max(0.0, round(limit - used, 2))
        return {"pct": round(pct, 2), "used": used, "limit": limit, "remaining": rem}

    return {
        "spendable_total": spendable_total,
        "general_pool": round(w_free + w_roll + w_cyc + w_aio, 2),
        "wallet_free": w_free,
        "free_plan_expires_at": (d.get("free_plan_expires_at") or "").strip(),
        "free_plan_claimed": bool(int(d.get("free_plan_claimed") or 0)),
        "wallet_rollover": w_roll,
        "wallet_cycle": w_cyc,
        "wallet_aio": w_aio,
        "wallet_api_only": w_api,
        "wallet_pdf_only": w_pdf,
        "wallet_chat_only": w_chat,
        "rollover_vault": vault,
        "cap_budget_base": round(cap_base, 2),
        "caps": {
            "other_api": _cap_info("cap_used_api", "other_api"),
            "pdf": _cap_info("cap_used_pdf", "pdf"),
            "chat_text": _cap_info("cap_used_chat_text", "chat_text"),
            "chat_detail": _cap_info("cap_used_chat_detail", "chat_detail"),
            "chat_tts": _cap_info("cap_used_chat_tts", "chat_full_tts"),
        },
        "chat_spendable_est": round(
            min(w_free + w_roll + w_cyc + w_aio, _cap_info("cap_used_chat_text", "chat_text")["remaining"] + _cap_info("cap_used_chat_tts", "chat_full_tts")["remaining"] + _cap_info("cap_used_chat_detail", "chat_detail")["remaining"]) + w_chat,
            2,
        ),
    }


def _parse_exp_dt(exp_str: str) -> Optional[datetime]:
    s = (exp_str or "").strip()
    if not s:
        return None
    try:
        if len(s) == 10:
            return datetime.strptime(s, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
        return datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception:
        return None


def get_active_yearly_tranche(conn: sqlite3.Connection, user_id: str) -> Optional[Dict[str, Any]]:
    ensure_yearly_tranches_table(conn)
    row = conn.execute(
        "SELECT * FROM yearly_tranches WHERE user_id=? AND status='ACTIVE' ORDER BY created_at DESC LIMIT 1",
        (user_id,),
    ).fetchone()
    if not row:
        return None
    d = dict(row)
    d["remaining_credits"] = round(max(0.0, float(d["total_credits"]) - float(d["credits_granted_so_far"])), 2)
    return d


def _settle_paid_cycle_once(conn: sqlite3.Connection, user_row: sqlite3.Row, vars_map: Dict[str, Any]) -> sqlite3.Row:
    exp_str = (user_row["plan_expires_at"] or "").strip()
    if not exp_str or (user_row["cycle_settled_exp"] or "").strip() == exp_str:
        return user_row
    exp_dt = _parse_exp_dt(exp_str)
    if not exp_dt or exp_dt >= datetime.now():
        return user_row

    row_keys = user_row.keys()
    now_iso = datetime.now().isoformat()
    roll_pct = max(0.0, min(100.0, float(vars_map.get("rollover_balance_pct", 50.0))))
    keep_safe = bool(int(vars_map.get("pause_keeps_rollover_safe", 1)))

    w_free = max(0.0, float(user_row["wallet_free"] or 0.0)) if "wallet_free" in row_keys else 0.0
    w_roll = max(0.0, float(user_row["wallet_rollover"] or 0.0))
    w_cyc = max(0.0, float(user_row["wallet_cycle"] or 0.0))
    w_aio = max(0.0, float(user_row["wallet_aio"] or 0.0))
    w_api = max(0.0, float(user_row["wallet_api_only"] or 0.0))
    w_pdf = max(0.0, float(user_row["wallet_pdf_only"] or 0.0))
    w_chat = max(0.0, float(user_row["wallet_chat_only"] or 0.0))
    curr_vault = max(0.0, float(user_row["rollover_vault"] or 0.0))
    is_free_plan = (user_row["plan_id"] or "free").strip().lower() == "free"

    cycle_unspent = round(w_roll + w_cyc, 2)
    earned_vault = 0.0 if is_free_plan else (round(cycle_unspent * (roll_pct / 100.0), 0) if (keep_safe and cycle_unspent > 0) else 0.0)
    expired_amt = round(max(0.0, cycle_unspent - earned_vault), 2)
    new_vault = round(curr_vault + earned_vault, 2)
    new_spendable = round(w_free + w_aio + w_api + w_pdf + w_chat, 2)

    conn.execute(
        """
        UPDATE users
        SET wallet_rollover=0.0,
            wallet_cycle=0.0,
            rollover_vault=?,
            credit_balance=?,
            plan_id='free',
            cap_budget_base=?,
            cap_used_api=0.0,
            cap_used_pdf=0.0,
            cap_used_chat_text=0.0,
            cap_used_chat_detail=0.0,
            cap_used_chat_tts=0.0,
            cycle_settled_exp=?
        WHERE id=?
        """,
        (new_vault, new_spendable, round(w_free + w_aio, 2), exp_str, user_row["id"]),
    )
    if cycle_unspent > 0:
        desc = (
            f"Free cycle expired ({exp_str}): {int(cycle_unspent):,} credits expired (0 rollover)."
            if is_free_plan
            else f"Cycle expired ({exp_str}): {int(earned_vault):,} credits parked safely in Rollover Vault; {int(expired_amt):,} non-rollover closed."
        )
        conn.execute(
            """
            INSERT INTO ledger_entries (user_id, entry_type, category, amount, balance_after, description, reference_id, created_at)
            VALUES (?, 'CYCLE_SETTLE', ?, ?, ?, ?, ?, ?)
            """,
            (user_row["id"], "FREE_EXPIRED" if is_free_plan else "ROLLOVER_VAULT", -expired_amt, new_spendable, desc, f"CYC-{exp_str}", now_iso),
        )
    return conn.execute("SELECT * FROM users WHERE id=?", (user_row["id"],)).fetchone()


def settle_expired_cycle_in_conn(conn: sqlite3.Connection, user_row: sqlite3.Row, vars_map: Optional[Dict[str, Any]] = None) -> sqlite3.Row:
    """
    1) Free Plan (`wallet_free`): strict 30-day expiry with ZERO rollover under all circumstances.
    2) Paid Monthly/Yearly cycles (`wallet_rollover + wallet_cycle`): moves `rollover_balance_pct` (50%)
       of unspent paid cycle credits into the Pause-Safe `rollover_vault` (never forfeited during pause!).
    3) Active Yearly Plans (`yearly_tranches`): drips due monthly credits (1/12th per 30 days) with 50%/25% rollover.
    """
    ensure_yearly_tranches_table(conn)
    v = vars_map or get_pricing_variables(conn, apply_due=False)
    now_dt = datetime.now()
    now_iso = now_dt.isoformat()
    row_keys = user_row.keys()

    # 1) Strict 30-day Free Plan expiration (ALWAYS 0% rollover)
    f_exp = (user_row["free_plan_expires_at"] or "").strip() if "free_plan_expires_at" in row_keys else ""
    f_settled = (user_row["free_settled_exp"] or "").strip() if "free_settled_exp" in row_keys else ""
    if f_exp and f_settled != f_exp:
        f_dt = _parse_exp_dt(f_exp)
        if f_dt and f_dt < now_dt:
            w_free = max(0.0, float(user_row["wallet_free"] or 0.0)) if "wallet_free" in row_keys else 0.0
            w_roll = max(0.0, float(user_row["wallet_rollover"] or 0.0))
            w_cyc = max(0.0, float(user_row["wallet_cycle"] or 0.0))
            w_aio = max(0.0, float(user_row["wallet_aio"] or 0.0))
            w_api = max(0.0, float(user_row["wallet_api_only"] or 0.0))
            w_pdf = max(0.0, float(user_row["wallet_pdf_only"] or 0.0))
            w_chat = max(0.0, float(user_row["wallet_chat_only"] or 0.0))
            new_gen = round(w_roll + w_cyc + w_aio, 2)
            new_bal = round(new_gen + w_api + w_pdf + w_chat, 2)
            if new_gen <= 0.01:
                conn.execute(
                    """
                    UPDATE users
                    SET wallet_free=0.0, free_settled_exp=?, credit_balance=?,
                        cap_budget_base=0.0, cap_used_api=0.0, cap_used_pdf=0.0,
                        cap_used_chat_text=0.0, cap_used_chat_detail=0.0, cap_used_chat_tts=0.0
                    WHERE id=?
                    """,
                    (f_exp, new_bal, user_row["id"]),
                )
            else:
                conn.execute(
                    "UPDATE users SET wallet_free=0.0, free_settled_exp=?, credit_balance=?, cap_budget_base=? WHERE id=?",
                    (f_exp, new_bal, new_gen, user_row["id"]),
                )
            if w_free > 0:
                conn.execute(
                    """
                    INSERT INTO ledger_entries (user_id, entry_type, category, amount, balance_after, description, reference_id, created_at)
                    VALUES (?, 'CYCLE_SETTLE', 'FREE_EXPIRED', ?, ?, ?, ?, ?)
                    """,
                    (
                        user_row["id"],
                        -w_free,
                        new_bal,
                        f"Free Plan expired ({f_exp}): {int(w_free):,} unused credits expired (0 rollover allowed).",
                        f"FREE-{f_exp}",
                        now_iso,
                    ),
                )
            user_row = conn.execute("SELECT * FROM users WHERE id=?", (user_row["id"],)).fetchone()

    # 2) Settle expired current cycle first
    user_row = _settle_paid_cycle_once(conn, user_row, v)

    # 3) Drip any due monthly installments from active 12-month Yearly Plan
    for _ in range(13):
        tr = conn.execute(
            "SELECT * FROM yearly_tranches WHERE user_id=? AND status='ACTIVE' ORDER BY created_at DESC LIMIT 1",
            (user_row["id"],),
        ).fetchone()
        if not tr:
            break
        m_done = int(tr["months_granted"] or 0)
        m_total = int(tr["months_total"] or 12)
        if m_done >= m_total:
            conn.execute("UPDATE yearly_tranches SET status='COMPLETED', updated_at=? WHERE id=?", (now_iso, tr["id"]))
            break
        rel_str = (tr["next_release_at"] or "").strip()
        rel_dt = _parse_exp_dt(rel_str)
        if not rel_dt or rel_dt > now_dt:
            break

        # Release Month (m_done + 1) of m_total
        next_m = m_done + 1
        rem_total = max(0.0, round(float(tr["total_credits"]) - float(tr["credits_granted_so_far"]), 2))
        tranche_amt = rem_total if next_m >= m_total else min(rem_total, round(float(tr["monthly_credits"]), 2))

        w_free = max(0.0, float(user_row["wallet_free"] or 0.0)) if "wallet_free" in user_row.keys() else 0.0
        w_aio = max(0.0, float(user_row["wallet_aio"] or 0.0))
        w_api = max(0.0, float(user_row["wallet_api_only"] or 0.0))
        w_pdf = max(0.0, float(user_row["wallet_pdf_only"] or 0.0))
        w_chat = max(0.0, float(user_row["wallet_chat_only"] or 0.0))
        vault = max(0.0, float(user_row["rollover_vault"] or 0.0))

        unlocked = 0.0
        vault_settled = 0.0
        if vault > 0 and tranche_amt > 0:
            cap_pct = max(0.0, min(100.0, float(v.get("rollover_cap_new_pct", 25.0))))
            max_unlock = round(tranche_amt * (cap_pct / 100.0), 0)
            unlocked = min(vault, max_unlock)
            vault_settled = max(0.0, round(vault - unlocked, 2))
            vault = 0.0

        cycle_days = 35 if next_m >= m_total else 30
        base_dt = rel_dt.replace(hour=0, minute=0, second=0, microsecond=0)
        next_cyc_exp_dt = base_dt + timedelta(days=cycle_days)
        final_dt = _parse_exp_dt(tr["final_expires_at"])
        if final_dt and (next_m >= m_total or next_cyc_exp_dt > final_dt):
            cycle_exp = (tr["final_expires_at"] or "")[:10]
        else:
            cycle_exp = next_cyc_exp_dt.strftime("%Y-%m-%d")

        new_roll = round(max(0.0, float(user_row["wallet_rollover"] or 0.0)) + unlocked, 2)
        new_cyc = round(max(0.0, float(user_row["wallet_cycle"] or 0.0)) + tranche_amt, 2)
        new_gen = round(w_free + new_roll + new_cyc + w_aio, 2)
        new_bal = round(new_gen + w_api + w_pdf + w_chat, 2)

        conn.execute(
            """
            UPDATE users
            SET credit_balance=?, wallet_rollover=?, wallet_cycle=?, rollover_vault=?,
                cap_budget_base=?, cap_used_api=0.0, cap_used_pdf=0.0,
                cap_used_chat_text=0.0, cap_used_chat_detail=0.0, cap_used_chat_tts=0.0,
                plan_id=?, plan_expires_at=?, monthly_quota=?, cycle_settled_exp=''
            WHERE id=?
            """,
            (new_bal, new_roll, new_cyc, vault, new_gen, tr["plan_id"], cycle_exp, int(round(tranche_amt)), user_row["id"]),
        )
        new_granted_sum = round(float(tr["credits_granted_so_far"]) + tranche_amt, 2)
        new_status = "COMPLETED" if next_m >= m_total else "ACTIVE"
        conn.execute(
            """
            UPDATE yearly_tranches
            SET months_granted=?, credits_granted_so_far=?, next_release_at=?, status=?, updated_at=?
            WHERE id=?
            """,
            (next_m, new_granted_sum, cycle_exp, new_status, now_iso, tr["id"]),
        )
        conn.execute(
            """
            INSERT INTO ledger_entries (user_id, entry_type, category, amount, balance_after, description, reference_id, created_at)
            VALUES (?, 'CREDIT', 'YEARLY_TRANCHE', ?, ?, ?, ?, ?)
            """,
            (
                user_row["id"],
                tranche_amt,
                new_bal,
                f"Yearly Plan Month {next_m}/{m_total} release (+{int(tranche_amt):,} cr; expires {cycle_exp})",
                tr["order_ref"] or tr["id"],
                now_iso,
            ),
        )
        if unlocked > 0:
            conn.execute(
                """
                INSERT INTO ledger_entries (user_id, entry_type, category, amount, balance_after, description, reference_id, created_at)
                VALUES (?, 'CREDIT', 'ROLLOVER_UNLOCK', ?, ?, ?, ?, ?)
                """,
                (
                    user_row["id"],
                    unlocked,
                    new_bal,
                    f"Safe Rollover Vault unlocked (+{int(unlocked):,} consumed first; {int(vault_settled):,} settled above 25% cap)",
                    tr["order_ref"] or tr["id"],
                    now_iso,
                ),
            )
        user_row = conn.execute("SELECT * FROM users WHERE id=?", (user_row["id"],)).fetchone()
        # If that tranche's own cycle already expired (e.g. multiple elapsed months), settle before next loop
        user_row = _settle_paid_cycle_once(conn, user_row, v)

    return user_row


def grant_purchase_to_wallet_in_conn(
    conn: sqlite3.Connection,
    user_row: sqlite3.Row,
    *,
    product_scope: str,
    credits_to_add: float,
    new_plan_id: str,
    new_plan_expires_at: str,
    new_monthly_quota: int,
    validity_days: int,
    is_plan: bool,
    item_title: str,
    ref_id: str,
    purchased_pack_id: str = "",
) -> Dict[str, Any]:
    """
    Credits newly purchased plan/top-up into the exact scope bucket and unlocks
    any Pause-Safe Rollover Vault up to `rollover_cap_new_pct` (25%) of new allocation.
    """
    v = get_pricing_variables(conn, apply_due=False)
    user_row = settle_expired_cycle_in_conn(conn, user_row, v)
    now_iso = datetime.now().isoformat()

    w_free = max(0.0, float(user_row["wallet_free"] or 0.0)) if "wallet_free" in user_row.keys() else 0.0
    w_roll = max(0.0, float(user_row["wallet_rollover"] or 0.0))
    w_cyc = max(0.0, float(user_row["wallet_cycle"] or 0.0))
    w_aio = max(0.0, float(user_row["wallet_aio"] or 0.0))
    w_api = max(0.0, float(user_row["wallet_api_only"] or 0.0))
    w_pdf = max(0.0, float(user_row["wallet_pdf_only"] or 0.0))
    w_chat = max(0.0, float(user_row["wallet_chat_only"] or 0.0))
    vault = max(0.0, float(user_row["rollover_vault"] or 0.0))
    cap_base = max(0.0, float(user_row["cap_budget_base"] or 0.0))

    add_amt = max(0.0, round(float(credits_to_add or 0.0), 2))
    is_yearly = bool(is_plan and validity_days > 60)
    months_total = 12 if is_yearly else 1
    monthly_tranche_amt = round(float(new_monthly_quota or round(add_amt / 12.0)), 2) if is_yearly else add_amt
    if is_yearly and monthly_tranche_amt > add_amt:
        monthly_tranche_amt = add_amt
    credit_now = min(add_amt, monthly_tranche_amt) if is_yearly else add_amt
    eff_plan_exp = new_plan_expires_at
    if is_yearly:
        eff_plan_exp = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")

    unlocked = 0.0
    vault_settled = 0.0
    if vault > 0 and credit_now > 0:
        cap_pct = max(0.0, min(100.0, float(v.get("rollover_cap_new_pct", 25.0))))
        max_unlock = round(credit_now * (cap_pct / 100.0), 0)
        unlocked = min(vault, max_unlock)
        vault_settled = max(0.0, round(vault - unlocked, 2))
        w_roll = round(w_roll + unlocked, 2)
        vault = 0.0

    scope = (product_scope or "combined").strip().lower()
    if scope in ("api_only", "api"):
        w_api = round(w_api + credit_now, 2)
        if unlocked > 0:
            cap_base = round(cap_base + unlocked, 2)
    elif scope == "pdf_only":
        w_pdf = round(w_pdf + credit_now, 2)
        if unlocked > 0:
            cap_base = round(cap_base + unlocked, 2)
    elif scope in ("chat_only", "chat"):
        w_chat = round(w_chat + credit_now, 2)
        if unlocked > 0:
            cap_base = round(cap_base + unlocked, 2)
    elif is_plan and validity_days > 0:
        w_cyc = round(w_cyc + credit_now, 2)
        cap_base = round(cap_base + unlocked + credit_now, 2)
    else:
        w_aio = round(w_aio + credit_now, 2)
        cap_base = round(cap_base + unlocked + credit_now, 2)

    # Reset cycle cap counters cleanly if prior general pool was empty
    prior_general = w_free + max(0.0, float(user_row["wallet_rollover"] or 0.0)) + max(0.0, float(user_row["wallet_cycle"] or 0.0)) + max(0.0, float(user_row["wallet_aio"] or 0.0))
    reset_caps = (prior_general <= 0.01) or is_plan

    new_topup_id = (purchased_pack_id or "").strip() if not is_plan else (user_row["active_topup_pack_id"] or "" if "active_topup_pack_id" in user_row.keys() else "")
    new_total = round(w_free + w_roll + w_cyc + w_aio + w_api + w_pdf + w_chat, 2)
    eff_monthly_quota = int(round(credit_now)) if is_yearly else int(new_monthly_quota)
    if reset_caps and scope not in ("api_only", "api", "pdf_only", "chat_only", "chat"):
        cap_base = round(w_free + w_roll + w_cyc + w_aio, 2)
        conn.execute(
            """
            UPDATE users
            SET credit_balance=?, wallet_rollover=?, wallet_cycle=?, wallet_aio=?,
                wallet_api_only=?, wallet_pdf_only=?, wallet_chat_only=?, rollover_vault=?,
                cap_budget_base=?, cap_used_api=0.0, cap_used_pdf=0.0,
                cap_used_chat_text=0.0, cap_used_chat_detail=0.0, cap_used_chat_tts=0.0,
                plan_id=?, plan_expires_at=?, monthly_quota=?, active_topup_pack_id=?, cycle_settled_exp=''
            WHERE id=?
            """,
            (
                new_total, w_roll, w_cyc, w_aio, w_api, w_pdf, w_chat, vault, cap_base,
                new_plan_id, eff_plan_exp, eff_monthly_quota, new_topup_id, user_row["id"],
            ),
        )
    else:
        conn.execute(
            """
            UPDATE users
            SET credit_balance=?, wallet_rollover=?, wallet_cycle=?, wallet_aio=?,
                wallet_api_only=?, wallet_pdf_only=?, wallet_chat_only=?, rollover_vault=?,
                cap_budget_base=?, plan_id=?, plan_expires_at=?, monthly_quota=?, active_topup_pack_id=?, cycle_settled_exp=''
            WHERE id=?
            """,
            (
                new_total, w_roll, w_cyc, w_aio, w_api, w_pdf, w_chat, vault, cap_base,
                new_plan_id, eff_plan_exp, eff_monthly_quota, new_topup_id, user_row["id"],
            ),
        )

    if is_yearly:
        ensure_yearly_tranches_table(conn)
        conn.execute("UPDATE yearly_tranches SET status='SUPERSEDED', updated_at=? WHERE user_id=? AND status='ACTIVE'", (now_iso, user_row["id"]))
        conn.execute(
            """
            INSERT INTO yearly_tranches (
                id, user_id, plan_id, order_ref, total_credits, monthly_credits,
                months_total, months_granted, credits_granted_so_far,
                next_release_at, final_expires_at, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, 'ACTIVE', ?, ?)
            """,
            (
                f"yt_{secrets.token_hex(6)}",
                user_row["id"],
                new_plan_id,
                ref_id,
                add_amt,
                monthly_tranche_amt,
                months_total,
                credit_now,
                eff_plan_exp,
                new_plan_expires_at,
                now_iso,
                now_iso,
            ),
        )

    if unlocked > 0:
        conn.execute(
            """
            INSERT INTO ledger_entries (user_id, entry_type, category, amount, balance_after, description, reference_id, created_at)
            VALUES (?, 'CREDIT', 'ROLLOVER_UNLOCK', ?, ?, ?, ?, ?)
            """,
            (
                user_row["id"],
                unlocked,
                new_total,
                f"Safe Rollover Vault unlocked (+{int(unlocked):,} consumed first; {int(vault_settled):,} settled above 25% cap)",
                ref_id,
                now_iso,
            ),
        )
    return {
        "new_bal": new_total,
        "credited_now": credit_now,
        "is_yearly": is_yearly,
        "monthly_credits": monthly_tranche_amt,
        "unlocked_rollover": unlocked,
        "vault_settled": vault_settled,
    }


def _evaluate_deduction_plan(
    user_row: Any,
    service_key: str,
    cost: float,
    vars_map: Dict[str, Any],
    conn: Optional[sqlite3.Connection] = None,
) -> Dict[str, Any]:
    """Determines exact bucket deductions respecting strict priority (Rollover -> Cycle -> AIO -> Scoped) & caps."""
    d = dict(user_row)
    w_free = max(0.0, float(d.get("wallet_free") or 0.0))
    w_roll = max(0.0, float(d.get("wallet_rollover") or 0.0))
    w_cyc = max(0.0, float(d.get("wallet_cycle") or 0.0))
    w_aio = max(0.0, float(d.get("wallet_aio") or 0.0))
    scoped_col = SERVICE_TO_SCOPED_COL.get(service_key, "wallet_api_only")
    w_scoped = max(0.0, float(d.get(scoped_col) or 0.0))

    # Backward compatibility if user wasn't migrated
    if not int(d.get("wallet_migrated") or 0):
        w_aio = max(0.0, float(d.get("credit_balance") or 0.0))

    general_avail = w_free + w_roll + w_cyc + w_aio
    cap_col, cap_pct_key, cap_label = SERVICE_TO_CAP_COL[service_key]
    cap_pct = _resolve_plan_cap_pct(d.get("plan_id") or "free", service_key, vars_map, conn=conn)
    cap_base = max(float(d.get("cap_budget_base") or 0.0), general_avail)
    cap_used = max(0.0, float(d.get(cap_col) or 0.0))
    cap_limit = cap_base * (cap_pct / 100.0)
    cap_headroom = max(0.0, round(cap_limit - cap_used + 1e-6, 4))

    general_usable = min(general_avail, cap_headroom) if cost > 0 else general_avail
    total_usable = general_usable + w_scoped

    if cost > 0 and total_usable + 1e-6 < cost:
        total_wallet = round(
            w_free + w_roll + w_cyc + w_aio + float(d.get("wallet_api_only") or 0.0) + float(d.get("wallet_pdf_only") or 0.0) + float(d.get("wallet_chat_only") or 0.0),
            2,
        )
        if general_avail >= cost and cap_headroom < cost:
            reason = "SERVICE_CAP_REACHED"
            msg = (
                f"{cap_label} usage cap reached on your plan/All-In-One credits "
                f"({int(cap_used):,}/{int(cap_limit):,} used). Top up with an uncapped pack or All-In-One pack to continue."
            )
        elif total_wallet >= cost and w_scoped < cost and general_avail < cost:
            reason = "SCOPE_LOCKED"
            msg = (
                f"Your remaining {total_wallet:,.0f} credits are locked to a different product pack "
                f"(API-Only / PDF-Only / Chat-Only). Recharge for {cap_label} to continue."
            )
        else:
            reason = "INSUFFICIENT_CREDITS"
            msg = f"Insufficient credits for {cap_label}. Requires {int(cost)} credits (usable now: {int(total_usable)})."
        return {
            "allowed": False,
            "reason": reason,
            "error": msg,
            "usable_credits": round(total_usable, 2),
            "total_wallet": total_wallet,
            "cap_used": round(cap_used, 2),
            "cap_limit": round(cap_limit, 2),
        }

    # Allocate deduction: 1st Free (strict 30d expiry, 0 rollover) -> 2nd Rollover -> 3rd Cycle -> 4th All-In-One -> 5th Scoped Bucket
    rem = float(cost)
    gen_take = min(rem, general_usable)
    rem -= gen_take
    scoped_take = min(rem, w_scoped)

    g_rem = gen_take
    t_free = min(g_rem, w_free)
    g_rem -= t_free
    t_roll = min(g_rem, w_roll)
    g_rem -= t_roll
    t_cyc = min(g_rem, w_cyc)
    g_rem -= t_cyc
    t_aio = min(g_rem, w_aio)

    return {
        "allowed": True,
        "cap_col": cap_col,
        "scoped_col": scoped_col,
        "take_free": round(t_free, 2),
        "take_rollover": round(t_roll, 2),
        "take_cycle": round(t_cyc, 2),
        "take_aio": round(t_aio, 2),
        "take_scoped": round(scoped_take, 2),
        "gen_taken": round(gen_take, 2),
    }


def classify_api_path_service(raw_path: str) -> str:
    from core.credit_pricing import is_pdf_or_heavy_path, normalize_credit_path
    norm = normalize_credit_path(raw_path)
    return "pdf" if is_pdf_or_heavy_path(norm) else "other_api"


def _user_needs_cycle_settlement(conn: sqlite3.Connection, user_row: sqlite3.Row) -> bool:
    """Fast read-only check so active non-expired requests never acquire BEGIN IMMEDIATE locks."""
    now_dt = datetime.now()
    row_keys = user_row.keys()

    f_exp = (user_row["free_plan_expires_at"] or "").strip() if "free_plan_expires_at" in row_keys else ""
    f_settled = (user_row["free_settled_exp"] or "").strip() if "free_settled_exp" in row_keys else ""
    if f_exp and f_settled != f_exp:
        f_dt = _parse_exp_dt(f_exp)
        if f_dt and f_dt < now_dt:
            return True

    exp_str = (user_row["plan_expires_at"] or "").strip()
    cyc_settled = (user_row["cycle_settled_exp"] or "").strip() if "cycle_settled_exp" in row_keys else ""
    if exp_str and cyc_settled != exp_str:
        exp_dt = _parse_exp_dt(exp_str)
        if exp_dt and exp_dt < now_dt:
            return True

    try:
        today_str = now_dt.strftime("%Y-%m-%d")
        due_yt = conn.execute(
            "SELECT 1 FROM yearly_tranches WHERE user_id=? AND status='ACTIVE' AND substr(next_release_at,1,10) <= ? LIMIT 1",
            (user_row["id"], today_str),
        ).fetchone()
        if due_yt:
            return True
    except sqlite3.OperationalError:
        return True
    return False


def check_user_service_balance(user_id: str, service_key: str, cost: float) -> Dict[str, Any]:
    """Checks balance + active cap headroom with lock-free reads unless settlement is due."""
    from core.auth_db import get_conn, is_admin_user

    maybe_apply_due_schedules()
    v = get_pricing_variables(apply_due=False)
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not row:
            return {"allowed": False, "reason": "NOT_FOUND", "error": "Account not found."}
        if is_admin_user(dict(row)):
            return {"allowed": True, "is_admin": True, "balance": float(row["credit_balance"] or 0.0)}

        if _user_needs_cycle_settlement(conn, row):
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
            if not row:
                conn.commit()
                return {"allowed": False, "reason": "NOT_FOUND", "error": "Account not found."}
            row = settle_expired_cycle_in_conn(conn, row, v)
            conn.commit()

        res = _evaluate_deduction_plan(row, service_key, cost, v, conn=conn)
        res["balance"] = round(float(row["credit_balance"] or 0.0), 2)
        return res
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        conn.close()


def deduct_user_service_credits(
    user_id: str,
    service_key: str,
    cost: float,
    *,
    conn: Optional[sqlite3.Connection] = None,
) -> Dict[str, Any]:
    """Atomically deducts credits across Rollover -> Cycle -> AIO -> Scoped bucket."""
    from core.auth_db import get_conn, is_admin_user

    own = conn is None
    c = conn or get_conn()
    try:
        if own:
            c.execute("BEGIN IMMEDIATE")
        row = c.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not row:
            if own:
                c.commit()
            return {"allowed": False, "balance_after": 0.0}
        if is_admin_user(dict(row)) or cost <= 0:
            if own:
                c.commit()
            return {"allowed": True, "deducted": 0.0, "balance_after": round(float(row["credit_balance"] or 0.0), 2)}

        v = get_pricing_variables(apply_due=False)
        if _user_needs_cycle_settlement(c, row):
            row = settle_expired_cycle_in_conn(c, row, v)
        plan = _evaluate_deduction_plan(row, service_key, cost, v, conn=c)
        if not plan["allowed"]:
            if own:
                c.commit()
            return {**plan, "balance_after": round(float(row["credit_balance"] or 0.0), 2)}

        w_free_cur = max(0.0, float(row["wallet_free"] or 0.0)) if "wallet_free" in row.keys() else 0.0
        new_free = max(0.0, round(w_free_cur - float(plan.get("take_free") or 0.0), 2))
        new_roll = max(0.0, round(float(row["wallet_rollover"] or 0.0) - plan["take_rollover"], 2))
        new_cyc = max(0.0, round(float(row["wallet_cycle"] or 0.0) - plan["take_cycle"], 2))
        new_aio = max(0.0, round((float(row["wallet_aio"] or 0.0) if int(row["wallet_migrated"] or 0) else float(row["credit_balance"] or 0.0)) - plan["take_aio"], 2))
        scoped_col = plan["scoped_col"]
        new_scoped = max(0.0, round(float(row[scoped_col] or 0.0) - plan["take_scoped"], 2))
        cap_col = plan["cap_col"]
        new_cap_used = round(float(row[cap_col] or 0.0) + plan["gen_taken"], 2)

        w_api = new_scoped if scoped_col == "wallet_api_only" else max(0.0, float(row["wallet_api_only"] or 0.0))
        w_pdf = new_scoped if scoped_col == "wallet_pdf_only" else max(0.0, float(row["wallet_pdf_only"] or 0.0))
        w_chat = new_scoped if scoped_col == "wallet_chat_only" else max(0.0, float(row["wallet_chat_only"] or 0.0))
        new_total = round(new_free + new_roll + new_cyc + new_aio + w_api + w_pdf + w_chat, 2)

        c.execute(
            f"""
            UPDATE users
            SET credit_balance=?, wallet_free=?, wallet_rollover=?, wallet_cycle=?, wallet_aio=?,
                {scoped_col}=?, {cap_col}=?, wallet_migrated=1, last_seen=?
            WHERE id=?
            """,
            (new_total, new_free, new_roll, new_cyc, new_aio, new_scoped, new_cap_used, datetime.now().isoformat(), user_id),
        )
        if own:
            c.commit()
        return {"allowed": True, "deducted": round(cost, 2), "balance_after": new_total, "breakdown": plan}
    except Exception:
        if own:
            try:
                c.rollback()
            except Exception:
                pass
        raise
    finally:
        if own:
            c.close()


# ─── Future Scheduled Pricing & Variable Changes ──────────────────────────────

def ensure_scheduler_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS scheduled_pricing_changes (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            target_type TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            effective_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'PENDING',
            created_by TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            applied_at TEXT DEFAULT '',
            result_note TEXT DEFAULT ''
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sched_status_eff ON scheduled_pricing_changes(status, effective_at)")


def schedule_pricing_change(
    *,
    title: str,
    target_type: str,
    payload: Dict[str, Any],
    effective_at: str,
    created_by: str = "admin",
) -> Dict[str, Any]:
    from core.auth_db import get_conn

    clean_type = (target_type or "").strip().lower()
    if clean_type not in ("variables", "catalog_item", "endpoint_overrides"):
        raise ValueError("target_type must be 'variables', 'catalog_item', or 'endpoint_overrides'.")
    eff_iso = normalize_effective_at_ist(effective_at)
    if not eff_iso:
        raise ValueError("effective_at date & time is required.")

    sid = f"sched_{secrets.token_hex(6)}"
    now_iso = now_ist().isoformat()
    clean_title = (title or f"Scheduled {clean_type} update").strip()[:140]

    with get_conn() as conn:
        ensure_scheduler_table(conn)
        conn.execute(
            """
            INSERT INTO scheduled_pricing_changes (
                id, title, target_type, payload_json, effective_at, status, created_by, created_at
            ) VALUES (?, ?, ?, ?, ?, 'PENDING', ?, ?)
            """,
            (sid, clean_title, clean_type, json.dumps(payload), eff_iso, (created_by or "")[:120], now_iso),
        )
        conn.commit()
        row = dict(conn.execute("SELECT * FROM scheduled_pricing_changes WHERE id=?", (sid,)).fetchone())
    # Apply immediately if effective_at <= now
    maybe_apply_due_schedules(force=True)
    with get_conn() as conn:
        row = dict(conn.execute("SELECT * FROM scheduled_pricing_changes WHERE id=?", (sid,)).fetchone())
    row["payload"] = json.loads(row.get("payload_json") or "{}")
    return row


def list_scheduled_changes(limit: int = 100) -> List[Dict[str, Any]]:
    from core.auth_db import get_conn

    maybe_apply_due_schedules(force=True)
    with get_conn() as conn:
        ensure_scheduler_table(conn)
        rows = conn.execute(
            "SELECT * FROM scheduled_pricing_changes ORDER BY CASE status WHEN 'PENDING' THEN 0 WHEN 'FAILED' THEN 1 ELSE 2 END, effective_at ASC, created_at DESC LIMIT ?",
            (max(1, min(int(limit or 100), 300)),),
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        try:
            d["payload"] = json.loads(d.get("payload_json") or "{}")
        except Exception:
            d["payload"] = {}
        out.append(d)
    return out


def cancel_scheduled_change(sched_id: str) -> bool:
    from core.auth_db import get_conn

    with get_conn() as conn:
        ensure_scheduler_table(conn)
        cur = conn.execute(
            "UPDATE scheduled_pricing_changes SET status='CANCELLED', result_note='Cancelled by Admin' WHERE id=? AND status='PENDING'",
            ((sched_id or "").strip(),),
        )
        conn.commit()
        return cur.rowcount > 0


def _execute_schedule_payload(row: Dict[str, Any]) -> str:
    ttype = row["target_type"]
    payload = json.loads(row["payload_json"] or "{}")
    actor = row.get("created_by") or "scheduler"

    if ttype == "variables":
        save_pricing_variables(payload, updated_by=f"sched:{actor}")
        return f"Updated {len(payload)} pricing variable(s)."

    if ttype == "catalog_item":
        from core.admin_db import admin_upsert_catalog_item
        item = admin_upsert_catalog_item(
            item_id=payload.get("id"),
            kind=payload.get("kind", "pack"),
            product_scope=payload.get("product_scope", "combined"),
            name=payload.get("name", "Updated Item"),
            price_inr=float(payload.get("price_inr", 0)),
            credits=int(payload.get("credits", 0)),
            chat_credits=int(payload.get("chat_credits", 0)),
            monthly_quota=int(payload.get("monthly_quota", 0)),
            validity_days=int(payload.get("validity_days", 0)),
            rate_limit=payload.get("rate_limit", ""),
            rate_limit_rpm=payload.get("rate_limit_rpm"),
            burst_rps=int(payload.get("burst_rps", 0) or 0),
            pdf_rpm=int(payload.get("pdf_rpm", 0) or 0),
            quota_api_credits=payload.get("quota_api_credits"),
            quota_pdf_credits=payload.get("quota_pdf_credits"),
            quota_chat_text_credits=payload.get("quota_chat_text_credits"),
            quota_chat_voice_credits=payload.get("quota_chat_voice_credits"),
            razorpay_plan_id=payload.get("razorpay_plan_id", ""),
            badge=payload.get("badge", ""),
            features=payload.get("features") or [],
            popular=bool(payload.get("popular", False)),
            active=bool(payload.get("active", True)),
            sort_order=int(payload.get("sort_order", 50) or 50),
        )
        return f"Catalog item '{item['id']}' updated (₹{item['price_inr']} -> {item['credits']} cr)."

    if ttype == "endpoint_overrides":
        from core.credit_pricing import save_credit_pricing_config
        save_credit_pricing_config(
            default_api_credits=payload.get("default_api_credits"),
            default_pdf_credits=payload.get("default_pdf_credits"),
            overrides=payload.get("overrides") or [],
            updated_by=f"sched:{actor}",
        )
        return "Applied endpoint credit overrides."

    return "Unknown target_type."


def apply_scheduled_change_now(sched_id: str) -> Dict[str, Any]:
    from core.auth_db import get_conn

    now_iso = now_ist().isoformat()
    with get_conn() as conn:
        ensure_scheduler_table(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM scheduled_pricing_changes WHERE id=?", (sched_id,)).fetchone()
        if not row:
            conn.rollback()
            raise ValueError("Scheduled change not found.")
        if row["status"] != "PENDING":
            conn.rollback()
            raise ValueError(f"Scheduled change is already {row['status']}.")
        cur = conn.execute(
            "UPDATE scheduled_pricing_changes SET status='APPLYING' WHERE id=? AND status='PENDING'",
            (sched_id,),
        )
        if cur.rowcount != 1:
            conn.rollback()
            raise ValueError("Concurrent execution in progress.")
        conn.commit()
        row_d = dict(row)

    try:
        note = _execute_schedule_payload(row_d)
        with get_conn() as conn:
            conn.execute(
                "UPDATE scheduled_pricing_changes SET status='APPLIED', applied_at=?, result_note=? WHERE id=?",
                (now_iso, note[:240], sched_id),
            )
            conn.commit()
            res = dict(conn.execute("SELECT * FROM scheduled_pricing_changes WHERE id=?", (sched_id,)).fetchone())
            res["payload"] = json.loads(res.get("payload_json") or "{}")
            return res
    except Exception as exc:
        with get_conn() as conn:
            conn.execute(
                "UPDATE scheduled_pricing_changes SET status='FAILED', applied_at=?, result_note=? WHERE id=?",
                (now_iso, str(exc)[:240], sched_id),
            )
            conn.commit()
        raise


def maybe_apply_due_schedules(force: bool = False) -> int:
    """Checks for pending scheduled pricing changes whose effective_at <= now(IST) and applies them once."""
    global _LAST_SCHED_CHECK
    now_m = time.monotonic()
    if not force and (now_m - _LAST_SCHED_CHECK) < 5.0:
        return 0
    _LAST_SCHED_CHECK = now_m

    try:
        from core.auth_db import get_conn
    except Exception:
        return 0

    now_dt = now_ist()
    due_ids: List[str] = []
    try:
        with get_conn() as conn:
            ensure_scheduler_table(conn)
            rows = conn.execute(
                "SELECT id, effective_at FROM scheduled_pricing_changes WHERE status='PENDING' ORDER BY effective_at ASC"
            ).fetchall()
            for r in rows:
                try:
                    eff_dt = datetime.fromisoformat(r["effective_at"])
                    if eff_dt.tzinfo is None:
                        eff_dt = eff_dt.replace(tzinfo=IST_TZ)
                    if eff_dt <= now_dt:
                        due_ids.append(r["id"])
                except Exception:
                    continue
    except Exception:
        return 0

    applied = 0
    for sid in due_ids:
        try:
            apply_scheduled_change_now(sid)
            applied += 1
        except Exception:
            pass
    try:
        maybe_release_due_yearly_tranches()
    except Exception:
        pass
    return applied


def maybe_release_due_yearly_tranches() -> int:
    """Releases due monthly installments on active 12-month Yearly Plans across users."""
    from core.auth_db import get_conn

    released = 0
    today_str = datetime.now().strftime("%Y-%m-%d")
    try:
        with get_conn() as conn:
            ensure_yearly_tranches_table(conn)
            uids = [
                r["user_id"]
                for r in conn.execute(
                    "SELECT DISTINCT user_id FROM yearly_tranches WHERE status='ACTIVE' AND substr(next_release_at,1,10) <= ?",
                    (today_str,),
                ).fetchall()
            ]
            v = get_pricing_variables(conn, apply_due=False)
            for uid in uids:
                conn.execute("BEGIN IMMEDIATE")
                u = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
                if u:
                    settle_expired_cycle_in_conn(conn, u, v)
                    released += 1
                conn.commit()
    except Exception:
        pass
    return released
