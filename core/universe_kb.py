"""
universe_kb.py — 100% Local Nested Q&A Knowledge Base & Smart Intent Matcher for "Universe" Bot.
Zero external LLM/API calls: answers strictly from local platform knowledge + live SQLite catalog/variables,
with nested drill-down topics and clickable page hyperlinks for instant navigation.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


def _live_ctx() -> Dict[str, Any]:
    from core.pricing_engine import get_pricing_variables
    from core.auth_db import get_active_plans_list, get_active_packs_list

    pv = get_pricing_variables(apply_due=False)
    plans = get_active_plans_list()
    packs = get_active_packs_list()

    plans_by_id = {p["id"]: p for p in plans}
    packs_by_id = {p["id"]: p for p in packs}

    def _p_line(pid: str, fallback: str) -> str:
        p = plans_by_id.get(pid)
        if not p:
            return fallback
        if int(p.get("validity_days") or 30) > 60:
            mo = int(p.get("monthly_credits") or (int(p.get("credits") or 0) // 12))
            return f"{p['name']}: ₹{int(p['price_inr']):,}/yr ({mo:,} cr/mo × 12 = {int(p['credits']):,}/yr · {p.get('rate_limit')})"
        return f"{p['name']}: ₹{int(p['price_inr']):,}/30d ({int(p['credits']):,} cr · {p.get('rate_limit')})"

    return {
        "pv": pv,
        "plans": plans,
        "packs": packs,
        "plans_by_id": plans_by_id,
        "packs_by_id": packs_by_id,
        "free_cr": int(pv.get("free_signup_credits", 2000)),
        "roll_pct": int(pv.get("rollover_balance_pct", 50)),
        "unlock_pct": int(pv.get("rollover_cap_new_pct", 25)),
        "c_api": int(pv.get("credit_cost_other_api", 2)),
        "c_pdf": int(pv.get("credit_cost_pdf", 100)),
        "c_text": int(pv.get("credit_cost_chat_text", 5)),
        "c_det": int(pv.get("credit_cost_chat_detail", 20)),
        "c_rtts": int(pv.get("credit_cost_chat_read_tts", 50)),
        "c_ftts": int(pv.get("credit_cost_chat_full_tts", 70)),
        "cap_api": int(pv.get("cap_pct_other_api", 100)),
        "cap_pdf": int(pv.get("cap_pct_pdf", 20)),
        "cap_text": int(pv.get("cap_pct_chat_text", 50)),
        "cap_tts": int(pv.get("cap_pct_chat_tts_combined", 12)),
        "starter_line": _p_line("starter_monthly", "Starter Monthly: ₹999/30d (33,300 cr · 120 req/min)"),
        "growth_line": _p_line("growth_monthly", "Growth Monthly: ₹1,499/30d (51,690 cr · 250 req/min)"),
        "pro_line": _p_line("pro_monthly", "Pro Monthly: ₹2,499/30d (89,250 cr · 500 req/min)"),
        "scale_line": _p_line("scale_monthly", "Scale Monthly: ₹2,999/30d (111,074 cr · 1,000 req/min)"),
        "y_starter": _p_line("starter_yearly", "Starter Yearly (11+1): ₹10,989/yr (33,300 cr/mo × 12)"),
        "y_growth": _p_line("growth_yearly", "Growth Yearly (11+1): ₹16,489/yr (51,690 cr/mo × 12)"),
        "y_pro": _p_line("pro_yearly", "Pro Yearly (11+1): ₹27,489/yr (89,250 cr/mo × 12)"),
        "y_scale": _p_line("scale_yearly", "Scale Yearly (11+1): ₹32,989/yr (111,074 cr/mo × 12)"),
    }


def _build_nodes(ctx: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Builds full 360-degree nested Q&A tree keyed by node ID."""
    nodes: Dict[str, Dict[str, Any]] = {
        "root": {
            "id": "root",
            "title": "Main Topics",
            "answer": (
                "Namaste! I am <strong>Universe</strong>, your local AstroAllAPI assistant.<br>"
                "Pick any topic below—or type any question about accounts, pricing, coupons, credits, APIs, PDFs, Voice Avatars, or support:"
            ),
            "links": [
                {"label": "Platform Docs", "url": "/docs"},
                {"label": "Pricing Accordion", "url": "/pricing"},
                {"label": "Developer Console", "url": "/accounts"},
            ],
            "children": [
                "cat_account",
                "cat_nav",
                "cat_pricing",
                "cat_credits",
                "cat_billing",
                "cat_api",
                "cat_pdf",
                "cat_chat",
                "cat_support",
                "cat_company",
            ],
            "keywords": ["menu", "help", "start", "home", "universe", "options"],
        },
        # Conversational guardrails (not pinned in main menu pills, matched on free text)
        "q_greeting": {
            "id": "q_greeting",
            "parent": "root",
            "title": "Hello from Universe",
            "answer": (
                "Namaste! Welcome to <strong>AstroAllAPI</strong> by <strong>MeraRashifal Technologies</strong>.<br>"
                "Ask me anything about plans, rollover credits, white-label PDFs, AI Chat &amp; Voice, support, or pick any topic below:"
            ),
            "links": [
                {"label": "View Pricing", "url": "/pricing"},
                {"label": "Platform Docs", "url": "/docs"},
                {"label": "Developer Console", "url": "/accounts"},
            ],
            "children": ["cat_pricing", "cat_api", "cat_support", "cat_company"],
            "keywords": ["hi", "hello", "hey", "namaste", "good morning", "good afternoon", "good evening", "hola"],
        },
        "q_thanks_bye": {
            "id": "q_thanks_bye",
            "parent": "root",
            "title": "You're Welcome!",
            "answer": (
                "You're welcome! This chat stays saved in your browser tab session across page reloads and navigation. "
                "Explore <a href='/docs'>Platform Docs</a>, <a href='/pricing'>Pricing</a>, or <a href='/contact'>Contact Us</a> anytime."
            ),
            "links": [
                {"label": "Platform Docs", "url": "/docs"},
                {"label": "Contact Us", "url": "/contact"},
            ],
            "children": ["cat_pricing", "cat_support"],
            "keywords": ["thanks", "thank you", "thx", "ty", "bye", "goodbye", "okay", "ok", "awesome", "great"],
        },
        "q_personal_kundli": {
            "id": "q_personal_kundli",
            "parent": "root",
            "title": "Can Universe read my personal Kundli or predict my future?",
            "answer": (
                "I'm your <strong>developer portal &amp; billing guide</strong>, not a personal horoscope reader—so I don't generate personal predictions inside this widget.<br>"
                "Developers can test live Kundli, Panchang, Tarot &amp; PDF reports in <a href='https://api.astroallapi.com' target='_blank' rel='noopener'>API Explorer</a> or try our <a href='/products#chat'>AI Chat &amp; Voice Studio</a>."
            ),
            "links": [
                {"label": "Open API Explorer", "url": "https://api.astroallapi.com"},
                {"label": "AI Chat & Voice Studio", "url": "/products#chat"},
            ],
            "children": ["q_who_are_you", "cat_api", "cat_chat"],
            "keywords": ["my kundli", "my horoscope", "my future", "tell my future", "predict my life", "marriage prediction", "love life", "job prediction", "when will i"],
        },

        # ── 1. ACCOUNT CREATION & LOGIN ───────────────────────────────────────
        "cat_account": {
            "id": "cat_account",
            "parent": "root",
            "title": "Account Creation & Login",
            "answer": (
                "Create your account in 30 seconds on <a href='/login'>Sign In / Register</a> using Email + Password, Passwordless Magic Link, Google, or GitHub. "
                "Every verified user gets <strong>{free_cr:,} Free Sandbox credits</strong> once per User ID."
            ).format(**ctx),
            "links": [{"label": "Go to Sign In / Register", "url": "/login"}],
            "children": ["q_signup_steps", "q_free_sandbox", "q_email_verify", "q_mobile_login", "q_key_logout", "q_sso_portals"],
            "keywords": ["account", "signup", "register", "login", "sign in", "create account", "password"],
        },
        "q_signup_steps": {
            "id": "q_signup_steps",
            "parent": "cat_account",
            "title": "How do I create an account?",
            "answer": (
                "1. Open the <a href='/login'>Login &amp; Signup page</a>.<br>"
                "2. Tick the required <strong>Privacy Policy, Terms &amp; DPDP Consent</strong> box (mandatory across all methods).<br>"
                "3. Sign up with <strong>Email + Password</strong> (min 6 chars), click <strong>Magic Link</strong>, or continue via <strong>Google / GitHub</strong>.<br>"
                "4. Verify your inbox link from <code>noreply@astroallapi.com</code> to activate your key and enter your <a href='/accounts'>Developer Console</a>."
            ),
            "links": [
                {"label": "Open Signup Page", "url": "/login"},
                {"label": "Read Privacy & Terms", "url": "/terms"},
            ],
            "children": ["q_free_sandbox", "q_email_verify"],
            "keywords": ["create account", "how to signup", "register", "google", "github", "magic link", "oauth", "consent"],
        },
        "q_free_sandbox": {
            "id": "q_free_sandbox",
            "parent": "cat_account",
            "title": "How does the 2,000-credit Free Sandbox work?",
            "answer": (
                "Every new verified user receives <strong>{free_cr:,} Unified Credits</strong> once per User ID across Data APIs, PDFs, Chat Text, and Voice TTS:<br>"
                "• <strong>Strict 30-Day Expiry:</strong> Expires automatically after 30 days.<br>"
                "• <strong>Zero Rollover:</strong> Unused Free Sandbox credits do not carry over.<br>"
                "• <strong>One-Time Only:</strong> Cannot be claimed a second time by the same User ID.<br>"
                "• <strong>Speed:</strong> 20 req/min, 2 req/sec burst, 2 PDF/min."
            ).format(**ctx),
            "links": [
                {"label": "Claim Free Sandbox", "url": "/login"},
                {"label": "View Sandbox in Pricing", "url": "/pricing#sandbox"},
            ],
            "children": ["q_monthly_plans", "q_no_waste_test"],
            "keywords": ["free", "trial", "sandbox", "2000", "2,000", "30 days", "free credits"],
        },
        "q_email_verify": {
            "id": "q_email_verify",
            "parent": "cat_account",
            "title": "Didn't get verification / password reset email?",
            "answer": (
                "Automated verification, magic-link, and reset emails arrive from <code>noreply@astroallapi.com</code>. "
                "Please check your Spam/Promotions tab first. If expired or missing, sign in on <a href='/login'>/login</a> to resend verification, "
                "or click <em>Forgot Password</em> to reset via <a href='/reset-password'>/reset-password</a>."
            ),
            "links": [
                {"label": "Sign In / Resend", "url": "/login"},
                {"label": "Reset Password", "url": "/reset-password"},
            ],
            "children": ["q_contact_support"],
            "keywords": ["verification email", "verify email", "noreply", "forgot password", "reset password", "spam", "otp"],
        },
        "q_mobile_login": {
            "id": "q_mobile_login",
            "parent": "cat_account",
            "title": "Can I log in with a mobile number?",
            "answer": (
                "No—login and registration are strictly <strong>Email + Password</strong>, <strong>Email Magic Link</strong>, <strong>Google</strong>, or <strong>GitHub</strong>. "
                "Your mobile number is only collected inside <a href='/accounts?tab=profile'>Billing Profile</a> or <a href='/checkout'>Checkout</a> for invoice &amp; payment receipts."
            ),
            "links": [{"label": "Sign In Options", "url": "/login"}],
            "children": ["q_signup_steps", "q_billing_fields"],
            "keywords": ["mobile login", "phone login", "sms otp", "mobile number"],
        },
        "q_key_logout": {
            "id": "q_key_logout",
            "parent": "cat_account",
            "title": "Does logging out disable my API key?",
            "answer": (
                "<strong>No!</strong> Logging out only clears your browser session cookie. Your <code>ask_...</code> API key stays active <strong>24/7</strong> so your production apps, cron jobs, and websites never go down."
            ),
            "links": [{"label": "View Secret Key", "url": "/accounts"}],
            "children": ["q_get_key", "q_regen_key"],
            "keywords": ["logout", "key stop", "24/7", "active key", "sign out"],
        },
        "q_sso_portals": {
            "id": "q_sso_portals",
            "parent": "cat_account",
            "title": "Does one login work across Explorer & Chat Studio?",
            "answer": (
                "Yes! AstroAllAPI uses unified SSO across all three portals: <a href='/'>astroallapi.com</a>, <a href='https://api.astroallapi.com'>api.astroallapi.com</a>, and <a href='https://chat.astroallapi.com'>chat.astroallapi.com</a>—all sharing one wallet balance and secret key."
            ),
            "links": [
                {"label": "Open API Explorer", "url": "https://api.astroallapi.com"},
                {"label": "Open Chat Studio", "url": "https://chat.astroallapi.com"},
            ],
            "children": ["q_three_portals"],
            "keywords": ["sso", "single sign on", "chat login", "same account", "multiple portals"],
        },

        # ── 2. SITE NAVIGATION & PORTALS ──────────────────────────────────────
        "cat_nav": {
            "id": "cat_nav",
            "parent": "root",
            "title": "Site Navigation & Console Guide",
            "answer": (
                "AstroAllAPI connects three dedicated portals—<strong>Main Site &amp; Console</strong>, <strong>API Explorer</strong>, and <strong>AI Chat &amp; Voice Studio</strong>—all accessible from the top Ecosystem Bar."
            ),
            "links": [
                {"label": "Docs Navigation Map", "url": "/docs#doc-navigation"},
                {"label": "Open Developer Console", "url": "/accounts"},
            ],
            "children": ["q_three_portals", "q_console_tabs", "q_no_waste_test", "q_where_invoices"],
            "keywords": ["navigate", "navigation", "where is", "find", "menu", "dashboard", "portal", "tabs"],
        },
        "q_three_portals": {
            "id": "q_three_portals",
            "parent": "cat_nav",
            "title": "What are the 3 portals in the top bar?",
            "answer": (
                "• <a href='/'>astroallapi.com</a> — Website, <a href='/products'>Modules</a>, <a href='/pricing'>Pricing Accordion</a>, <a href='/docs'>User Docs</a>, <a href='/checkout'>Checkout</a> &amp; <a href='/accounts'>Developer Console</a>.<br>"
                "• <a href='https://api.astroallapi.com'>api.astroallapi.com</a> — Postman-style Interactive Explorer for all 130+ endpoints with 0-credit sample payloads &amp; code snippets.<br>"
                "• <a href='https://chat.astroallapi.com'>chat.astroallapi.com</a> — AI Chat &amp; Voice Studio for Astrologer Avatars and 2-line website widget embedding."
            ),
            "links": [
                {"label": "Modules Catalog", "url": "/products"},
                {"label": "API Explorer", "url": "https://api.astroallapi.com"},
                {"label": "Chat Studio", "url": "https://chat.astroallapi.com"},
            ],
            "children": ["q_console_tabs"],
            "keywords": ["three portals", "ecosystem", "subdomain", "api.astroallapi.com", "chat.astroallapi.com"],
        },
        "q_console_tabs": {
            "id": "q_console_tabs",
            "parent": "cat_nav",
            "title": "What are all 9 tabs inside /accounts Console?",
            "answer": (
                "Inside <a href='/accounts'>/accounts</a>:<br>"
                "1. <a href='/accounts?tab=overview'>Overview &amp; Key</a> — Show/Copy/Regenerate key &amp; quick cURL.<br>"
                "2. <a href='/accounts?tab=usage'>API Usage &amp; Logs</a> — Top endpoints + last 50 requests.<br>"
                "3. <a href='/accounts?tab=recharge'>Recharge &amp; Plans</a> — Promo coupons, Top-Ups &amp; Passes.<br>"
                "4. <a href='/accounts?tab=ledger'>Account Ledger</a> — Rollover Vault, Tranches &amp; spend history.<br>"
                "5. <a href='/accounts?tab=invoices'>Invoices &amp; PDFs</a> — Download billing receipts.<br>"
                "6. <a href='/accounts?tab=tester'>Live API Tester</a> — Test endpoints inside Console.<br>"
                "7. <a href='/accounts?tab=profile'>Billing Profile</a> — Address, phone &amp; optional GSTIN.<br>"
                "8. <a href='/accounts?tab=pdfbrand'>PDF Branding</a> — Custom logo, colors &amp; fonts.<br>"
                "9. <a href='/accounts?tab=dpdp'>DPDP Privacy &amp; Rights</a> — Consent, Export, Nominee &amp; Erasure."
            ),
            "links": [
                {"label": "Open Console", "url": "/accounts"},
                {"label": "Full Console Docs", "url": "/docs#doc-console"},
            ],
            "children": ["q_where_invoices", "q_pdf_branding"],
            "keywords": ["console tabs", "accounts page", "where is key", "logs", "ledger", "tester", "dpdp tab"],
        },
        "q_no_waste_test": {
            "id": "q_no_waste_test",
            "parent": "cat_nav",
            "title": "Can I preview API outputs without spending credits?",
            "answer": (
                "<strong>Yes!</strong> Visit <a href='https://api.astroallapi.com'>api.astroallapi.com</a> (logged in or logged out) to inspect static sample JSON outputs and open the full-screen <strong>Expand</strong> modal for every JSON endpoint with <strong>0 credits spent</strong>. Credits are only deducted when you click <em>Send Live Request</em> or call via API."
            ),
            "links": [{"label": "Open Free Explorer", "url": "https://api.astroallapi.com"}],
            "children": ["q_api_endpoints", "q_free_sandbox"],
            "keywords": ["static preview", "without spending", "free preview", "expand modal", "test explorer"],
        },
        "q_where_invoices": {
            "id": "q_where_invoices",
            "parent": "cat_nav",
            "title": "Where do I download my payment invoices?",
            "answer": (
                "PDF receipts are emailed automatically from <code>noreply@astroallapi.com</code> right after Razorpay confirmation and archived permanently inside <a href='/accounts?tab=invoices'>Console → Invoices &amp; PDFs</a> (billed by MeraRashifal Technologies)."
            ),
            "links": [{"label": "Open Invoices Tab", "url": "/accounts?tab=invoices"}],
            "children": ["q_billing_fields", "q_refund_policy"],
            "keywords": ["invoice", "receipt", "pdf invoice", "gst bill", "download invoice"],
        },

        # ── 3. PLANS, PRICING & TOP-UPS ───────────────────────────────────────
        "cat_pricing": {
            "id": "cat_pricing",
            "parent": "root",
            "title": "Plans, Pricing & Top-Ups",
            "answer": (
                "We offer <strong>₹0 Free Sandbox</strong>, <strong>Monthly Passes (₹999–₹2,999/mo)</strong>, <strong>Yearly 11+1 Passes (₹10,989–₹32,989/yr, released monthly)</strong>, and <strong>4 No-Expiry Top-Up lines</strong> from ₹299. "
                "Explore everything cleanly in our <a href='/pricing'>8-section Pricing Accordion</a> or use the <a href='/#usecase-calculator'>Interactive Plan Finder</a>."
            ),
            "links": [
                {"label": "Open Pricing Accordion", "url": "/pricing"},
                {"label": "Use Plan Finder", "url": "/#usecase-calculator"},
            ],
            "children": ["q_monthly_plans", "q_yearly_plans", "q_topups", "q_credit_rates", "q_vs_competitors"],
            "keywords": ["pricing", "plan", "plans", "pack", "packs", "cost", "price", "rate", "rupees"],
        },
        "q_monthly_plans": {
            "id": "q_monthly_plans",
            "parent": "cat_pricing",
            "title": "What are the Monthly Prepaid Passes?",
            "answer": (
                "All 30-day Monthly Passes work across Data APIs, PDFs &amp; AI Chat/Voice with 50% Pause-Safe Rollover:<br>"
                "• <strong>{starter_line}</strong><br>"
                "• <strong>{growth_line}</strong><br>"
                "• <strong>{pro_line}</strong><br>"
                "• <strong>{scale_line}</strong>"
            ).format(**ctx),
            "links": [
                {"label": "View Monthly Plans", "url": "/pricing#monthly"},
                {"label": "Buy Monthly Pass", "url": "/checkout?plan_id=starter_monthly&billing_mode=prepaid"},
            ],
            "children": ["q_yearly_plans", "q_topups", "q_rate_limits"],
            "keywords": ["monthly", "starter", "growth", "pro", "scale", "999", "1499", "2499", "2999"],
        },
        "q_yearly_plans": {
            "id": "q_yearly_plans",
            "parent": "cat_pricing",
            "title": "How do Yearly (11+1) Plans release credits?",
            "answer": (
                "Pay for 11 months and get 12 (1 month free). <strong>Important: Yearly credits are NOT dumped in one lump sum</strong>—instead, <strong>1/12th releases every 30 days</strong> with 50%/25% monthly Pause-Safe Rollover:<br>"
                "• <strong>{y_starter}</strong><br>"
                "• <strong>{y_growth}</strong><br>"
                "• <strong>{y_pro}</strong><br>"
                "• <strong>{y_scale}</strong><br>"
                "Track your active month &amp; next drop date in your <a href='/accounts'>Console Wallet Bar</a>."
            ).format(**ctx),
            "links": [
                {"label": "View Yearly Plans", "url": "/pricing#yearly"},
                {"label": "Buy Starter Yearly", "url": "/checkout?plan_id=starter_yearly&billing_mode=prepaid"},
            ],
            "children": ["q_rollover_vault", "q_monthly_plans"],
            "keywords": ["yearly", "annual", "11+1", "tranche", "monthly drop", "release", "one go"],
        },
        "q_topups": {
            "id": "q_topups",
            "parent": "cat_pricing",
            "title": "What are the 4 No-Expiry Top-Up groups?",
            "answer": (
                "Need credits that never expire? Pick any specialized Top-Up:<br>"
                "1. <a href='/pricing#topup-combined'>All In One Top Up (₹499–₹1,999)</a> — Unified pool across all services.<br>"
                "2. <a href='/pricing#topup-api'>Only Other API Top Up (₹299–₹1,499)</a> — Data JSON APIs only, down to <strong>₹0.017/cr (₹0.034/call)</strong>.<br>"
                "3. <a href='/pricing#topup-chat'>Only Chat API Top Up (₹499–₹1,999)</a> — <strong>100% Uncapped Voice &amp; TTS</strong> (zero % TTS cap!).<br>"
                "4. <a href='/pricing#topup-pdf'>Only PDF API Top Up (₹499–₹1,999)</a> — White-label PDFs down to <strong>₹1.70/PDF</strong>."
            ),
            "links": [
                {"label": "All-In-One Top-Ups", "url": "/pricing#topup-combined"},
                {"label": "Only Other API (₹299+)", "url": "/pricing#topup-api"},
                {"label": "Only Chat 100% Uncapped", "url": "/pricing#topup-chat"},
                {"label": "Only PDF Top-Ups", "url": "/pricing#topup-pdf"},
            ],
            "children": ["q_quota_caps", "q_wallet_order"],
            "keywords": ["topup", "top up", "top-up", "recharge", "only api", "only chat", "only pdf", "all in one", "no expiry", "uncapped"],
        },
        "q_credit_rates": {
            "id": "q_credit_rates",
            "parent": "cat_pricing",
            "title": "How many credits does each service consume?",
            "answer": (
                "Live credit consumption per successful request (failed `4xx`/`5xx` or rate-limited `429` calls deduct <strong>0 credits</strong>):<br>"
                "• <strong>Data JSON APIs (all 16 languages):</strong> {c_api} Credits / call<br>"
                "• <strong>White-Label PDF Report:</strong> {c_pdf} Credits / PDF<br>"
                "• <strong>AI Chat Text Turn:</strong> {c_text} Credits<br>"
                "• <strong>AI Chat Detail Deep-Dive:</strong> {c_det} Credits<br>"
                "• <strong>AI Chat Read-Aloud TTS:</strong> {c_rtts} Credits<br>"
                "• <strong>AI Voice-to-Voice Full Reply:</strong> {c_ftts} Credits"
            ).format(**ctx),
            "links": [
                {"label": "View Metering Matrix", "url": "/pricing#metering"},
                {"label": "Estimate Workload Cost", "url": "/#usecase-calculator"},
            ],
            "children": ["q_quota_caps", "q_error_codes"],
            "keywords": ["consumption", "credit cost", "how many credits", "per call", "per pdf", "per chat", "tts", "voice cost"],
        },
        "q_vs_competitors": {
            "id": "q_vs_competitors",
            "parent": "cat_pricing",
            "title": "How does AstroAllAPI compare to other APIs?",
            "answer": (
                "• <strong>1 Wallet &amp; 1 Key:</strong> Data APIs + 13+ White-Label PDFs (incl. Palmistry) + AI Voice Avatars without split plans.<br>"
                "• <strong>Lower Entry &amp; Rate:</strong> Passes start at ₹999/mo (33,300 cr) &amp; Top-Ups at ₹299 (down to ₹0.017/cr).<br>"
                "• <strong>50% Pause-Safe Rollover:</strong> Unlike providers that forfeit 100% of unused monthly balance.<br>"
                "• <strong>Zero Language Penalty:</strong> 16 languages at ₹0 extra cost.<br>"
                "• <strong>Higher Speed:</strong> 120 to 1,000 RPM + 40/s burst."
            ),
            "links": [
                {"label": "Full Comparison Table", "url": "/pricing"},
                {"label": "Explore Products", "url": "/products"},
            ],
            "children": ["q_monthly_plans", "q_rollover_vault"],
            "keywords": ["compare", "comparison", "vedicastroapi", "prokerala", "vedika", "better", "difference", "competitor"],
        },

        # ── 4. CREDITS, WALLETS & ROLLOVER VAULT ──────────────────────────────
        "cat_credits": {
            "id": "cat_credits",
            "parent": "root",
            "title": "Credits, Wallets & Rollover",
            "answer": (
                "Your Console separates credits cleanly into specialized pools so Rollover &amp; expiring credits are spent first and dedicated Top-Ups stay protected."
            ),
            "links": [{"label": "Credit Docs", "url": "/docs#doc-credits"}],
            "children": ["q_wallet_buckets", "q_wallet_order", "q_rollover_vault", "q_quota_caps"],
            "keywords": ["wallet", "wallets", "rollover", "vault", "bucket", "quota", "cap", "deduction", "balance"],
        },
        "q_wallet_buckets": {
            "id": "q_wallet_buckets",
            "parent": "cat_credits",
            "title": "What are the wallet buckets shown in my Console?",
            "answer": (
                "In <a href='/accounts'>Console Wallet Breakdown</a> you may see:<br>"
                "• <strong>Free Sandbox:</strong> 30-day starter trial (0 rollover).<br>"
                "• <strong>Rollover Active:</strong> Unlocked rollover credits spent first.<br>"
                "• <strong>Safe Vault:</strong> Paused rollover balance waiting safely for your next recharge.<br>"
                "• <strong>Cycle Pool:</strong> Active 30-day Monthly or Monthly Yearly-Tranche credits.<br>"
                "• <strong>All-In-One:</strong> No-expiry unified top-up balance.<br>"
                "• <strong>API-Only / PDF-Only / Chat-Only:</strong> Dedicated no-expiry pools locked to that product."
            ),
            "links": [{"label": "Check My Wallet", "url": "/accounts"}],
            "children": ["q_wallet_order", "q_rollover_vault"],
            "keywords": ["buckets", "safe vault", "rollover active", "cycle pool", "api-only", "pdf-only", "chat-only"],
        },
        "q_wallet_order": {
            "id": "q_wallet_order",
            "parent": "cat_credits",
            "title": "Which credit wallet is used first?",
            "answer": (
                "Deductions always follow strict customer-first priority:<br>"
                "<strong>1. Free Sandbox</strong> → <strong>2. Rollover Active</strong> → <strong>3. Cycle Pool</strong> → <strong>4. All-In-One</strong> → <strong>5. Scoped Pool</strong> (API-Only / PDF-Only / Chat-Only)."
            ),
            "links": [
                {"label": "Inspect Account Ledger", "url": "/accounts?tab=ledger"},
                {"label": "Read Wallet Rules", "url": "/docs#doc-credits"},
            ],
            "children": ["q_rollover_vault", "q_quota_caps"],
            "keywords": ["priority", "order", "deducted first", "which credit", "consume order"],
        },
        "q_rollover_vault": {
            "id": "q_rollover_vault",
            "parent": "cat_credits",
            "title": "How does the 50% Pause-Safe Rollover Vault work?",
            "answer": (
                "When a paid Monthly/Yearly cycle expires, <strong>{roll_pct}%</strong> of unused cycle credits move into your <strong>Rollover Vault</strong>. "
                "If you skip recharging for months, your Vault credits stay <strong>100% safe</strong> (never wiped). When you recharge next (or get your next Yearly monthly drop), up to <strong>{unlock_pct}%</strong> of your new credits unlocks immediately and is <strong>used first</strong>."
            ).format(**ctx),
            "links": [
                {"label": "View Rollover Policy", "url": "/pricing#metering"},
                {"label": "Check Safe Vault", "url": "/accounts"},
            ],
            "children": ["q_free_sandbox", "q_yearly_plans"],
            "keywords": ["pause", "forfeit", "rollover vault", "50%", "25%", "expire", "carry forward", "unused credits"],
        },
        "q_quota_caps": {
            "id": "q_quota_caps",
            "parent": "cat_credits",
            "title": "What are Per-Product Quotas & why use Scoped Top-Ups?",
            "answer": (
                "On Monthly/Yearly Passes &amp; All-In-One bundles, service caps keep low per-call prices sustainable: <strong>{cap_api}% API · {cap_pdf}% PDF · {cap_text}% Chat Text/Detail · {cap_tts}% Combined Voice TTS</strong>. "
                "If you hit the 12% Voice cap or 20% PDF cap and want unlimited share, simply buy a <strong>100% Uncapped <a href='/pricing#topup-chat'>Only Chat API</a></strong> or <strong><a href='/pricing#topup-pdf'>Only PDF API</a></strong> Top-Up!"
            ).format(**ctx),
            "links": [
                {"label": "Only Chat (100% Uncapped)", "url": "/pricing#topup-chat"},
                {"label": "Only PDF Top-Ups", "url": "/pricing#topup-pdf"},
            ],
            "children": ["q_topups", "q_error_codes"],
            "keywords": ["12%", "20%", "50%", "quota cap", "tts cap", "pdf cap", "service cap reached", "uncapped"],
        },

        # ── 5. PURCHASING, COUPONS & BILLING ──────────────────────────────────
        "cat_billing": {
            "id": "cat_billing",
            "parent": "root",
            "title": "Purchase, Coupons & Billing",
            "answer": (
                "All purchases run via prepaid Razorpay checkout (UPI, Cards, NetBanking) with instant wallet credit and automated GST-ready PDF invoicing from <strong>MeraRashifal Technologies</strong>."
            ),
            "links": [
                {"label": "Open Checkout", "url": "/checkout"},
                {"label": "Purchase Guide", "url": "/docs#doc-purchase"},
            ],
            "children": ["q_how_buy", "q_apply_coupon", "q_billing_fields", "q_autopay_sub", "q_refund_policy"],
            "keywords": ["buy", "purchase", "pay", "payment", "razorpay", "upi", "card", "checkout", "billing"],
        },
        "q_how_buy": {
            "id": "q_how_buy",
            "parent": "cat_billing",
            "title": "How do I buy a plan or top-up step by step?",
            "answer": (
                "1. Pick any Monthly/Yearly pass or Top-Up in <a href='/pricing'>/pricing</a> (or <a href='/accounts?tab=recharge'>Console → Recharge</a>).<br>"
                "2. On <a href='/checkout'>/checkout</a>, confirm your item &amp; apply an optional promo code.<br>"
                "3. Enter Billing Name, Email, Mobile, Address, State, PIN/ZIP (and optional GSTIN).<br>"
                "4. Click <strong>Proceed to Pay →</strong> and pay via Razorpay—credits apply instantly."
            ),
            "links": [
                {"label": "Choose Plan", "url": "/pricing"},
                {"label": "Go to Checkout", "url": "/checkout"},
            ],
            "children": ["q_apply_coupon", "q_where_invoices"],
            "keywords": ["how to buy", "checkout steps", "upgrade", "recharge wallet"],
        },
        "q_apply_coupon": {
            "id": "q_apply_coupon",
            "parent": "cat_billing",
            "title": "How do I apply a Discount Coupon?",
            "answer": (
                "Enter your promo code (e.g. <code>CODE</code>) in the <strong>Discount / Promo Coupon</strong> box on <a href='/checkout'>/checkout</a> or <a href='/accounts?tab=recharge'>Console → Recharge &amp; Plans</a> and click <strong>Apply</strong>. "
                "Your subtotal updates immediately (minimum payable floor is ₹1.00 for Razorpay verification)."
            ),
            "links": [{"label": "Apply Coupon at Checkout", "url": "/checkout"}],
            "children": ["q_how_buy"],
            "keywords": ["coupon", "promo", "discount", "code", "voucher", "offer"],
        },
        "q_billing_fields": {
            "id": "q_billing_fields",
            "parent": "cat_billing",
            "title": "Are GSTIN & Billing Address supported?",
            "answer": (
                "Yes! Under <a href='/accounts?tab=profile'>Billing Profile</a> or at <a href='/checkout'>Checkout</a>, you can save Company Name, 15-character GSTIN, country-validated Phone, and validated PIN/Postal Address—every invoice PDF prints your GSTIN and MeraRashifal Technologies details."
            ),
            "links": [{"label": "Edit Billing Profile", "url": "/accounts?tab=profile"}],
            "children": ["q_where_invoices"],
            "keywords": ["gst", "gstin", "billing address", "pin code", "company name", "tax"],
        },
        "q_autopay_sub": {
            "id": "q_autopay_sub",
            "parent": "cat_billing",
            "title": "Are auto-debit recurring subscriptions active?",
            "answer": (
                "Currently billing is <strong>Prepaid One-Time Only</strong>—zero forced auto-debits. You recharge whenever you need, and unused Monthly/Yearly cycle credits are protected by the 50% Pause-Safe Rollover Vault."
            ),
            "links": [{"label": "View Prepaid Passes", "url": "/pricing#monthly"}],
            "children": ["q_rollover_vault"],
            "keywords": ["subscription", "autopay", "auto pay", "recurring", "cancel subscription"],
        },
        "q_refund_policy": {
            "id": "q_refund_policy",
            "parent": "cat_billing",
            "title": "What is the cancellation & refund policy?",
            "answer": (
                "Prepaid passes and top-ups are non-refundable once activated (full legal terms are published on <a href='/terms'>Terms &amp; Conditions</a>). Always test thoroughly first using the 0-credit Explorer and your 2,000-credit Free Sandbox."
            ),
            "links": [
                {"label": "Read Terms & Conditions", "url": "/terms"},
                {"label": "Open Explorer", "url": "https://api.astroallapi.com"},
            ],
            "children": ["q_no_waste_test"],
            "keywords": ["refund", "cancel", "cancellation", "money back", "terms"],
        },

        # ── 6. API ENDPOINTS, LANGUAGES & MIGRATION ───────────────────────────
        "cat_api": {
            "id": "cat_api",
            "parent": "root",
            "title": "APIs, 16 Languages & Integration",
            "answer": (
                "Over <strong>130+ endpoints across 9 astrology &amp; divination modules</strong> in 16 native languages with drop-in <code>/v3-json</code> compatibility."
            ),
            "links": [
                {"label": "Browse 9 Modules", "url": "/products"},
                {"label": "Open Explorer", "url": "https://api.astroallapi.com"},
            ],
            "children": ["q_api_endpoints", "q_16_langs", "q_auth_header", "q_get_key", "q_regen_key", "q_tarot_assets"],
            "keywords": ["api", "endpoint", "endpoints", "kundli", "panchang", "ashtakoot", "tarot", "western", "numerology", "palmistry"],
        },
        "q_api_endpoints": {
            "id": "q_api_endpoints",
            "parent": "cat_api",
            "title": "Which 9 API modules are included?",
            "answer": (
                "Every account unlocks all 9 modules on <a href='/products'>/products</a>:<br>"
                "1. Vedic Horoscope &amp; D1–D60 + North/South SVG Charts<br>"
                "2. Matchmaking (36-pt Ashtakoot &amp; 10-pt Dashakoot)<br>"
                "3. Panchang, Choghadiya, Hora &amp; Rahukaal<br>"
                "4. Dashas (Vimshottari, Yogini, Char, Ashtottari), KP &amp; Jaimini<br>"
                "5. Doshas (Manglik, Kaalsarp, Pitra, Sade Sati) &amp; Gem/Rudraksh Remedies<br>"
                "6. Western Tropical, Placidus &amp; Synastry<br>"
                "7. Chaldean &amp; Vedic Numerology<br>"
                "8. Classic 1909 Tarot (Yes/No, 3-Card, Celtic Cross, Love)<br>"
                "9. White-Label PDF Reports (incl. Palmistry &amp; Numerology)"
            ),
            "links": [
                {"label": "See All 9 Modules", "url": "/products"},
                {"label": "Test Live in Explorer", "url": "https://api.astroallapi.com"},
            ],
            "children": ["q_16_langs", "q_auth_header"],
            "keywords": ["modules", "dasha", "kp", "jaimini", "dosha", "manglik", "muhurat", "divisional", "svg chart"],
        },
        "q_16_langs": {
            "id": "q_16_langs",
            "parent": "cat_api",
            "title": "Which 16 languages are supported & is there extra cost?",
            "answer": (
                "Pass <code>&amp;lang=code</code> on any request for <strong>₹0 extra cost</strong> (same 2 credits!): "
                "<code>en</code> English, <code>hi</code> Hindi, <code>ta</code> Tamil, <code>te</code> Telugu, <code>ml</code> Malayalam, <code>mr</code> Marathi, <code>gu</code> Gujarati, <code>kn</code> Kannada, <code>bn</code> Bengali, <code>pa</code> Punjabi, <code>fr</code> French, <code>de</code> German, <code>es</code> Spanish, <code>ru</code> Russian, <code>it</code> Italian, and <code>ja</code> Japanese."
            ),
            "links": [{"label": "Language Docs", "url": "/docs#doc-apikey"}],
            "children": ["q_auth_header"],
            "keywords": ["language", "languages", "hindi", "tamil", "telugu", "marathi", "gujarati", "bengali", "lang"],
        },
        "q_auth_header": {
            "id": "q_auth_header",
            "parent": "cat_api",
            "title": "How do I authenticate API requests & migrate /v3-json?",
            "answer": (
                "Authenticate via header <code>x-api-key: ask_YOUR_KEY</code> (recommended) or query parameter <code>?api_key=ask_YOUR_KEY</code>. "
                "Both <code>/v3-json/*</code> and <code>/v1/*</code> route prefixes work out of the box for instant drop-in migration."
            ),
            "links": [
                {"label": "Auth & cURL Example", "url": "/docs#doc-apikey"},
                {"label": "Open Explorer", "url": "https://api.astroallapi.com"},
            ],
            "children": ["q_get_key", "q_regen_key"],
            "keywords": ["x-api-key", "api_key", "authenticate", "v3-json", "migrate", "migration", "header", "curl"],
        },
        "q_get_key": {
            "id": "q_get_key",
            "parent": "cat_api",
            "title": "Where do I copy my Secret API Key?",
            "answer": (
                "Sign in and open <a href='/accounts'>Developer Console → Overview &amp; Key</a>, click <strong>Show</strong> to reveal your <code>ask_...</code> key, and click <strong>Copy</strong>."
            ),
            "links": [{"label": "Go to Overview & Key", "url": "/accounts"}],
            "children": ["q_regen_key", "q_key_logout"],
            "keywords": ["copy key", "find key", "secret key", "ask_", "where is api key"],
        },
        "q_regen_key": {
            "id": "q_regen_key",
            "parent": "cat_api",
            "title": "How do I rotate / regenerate a leaked API key?",
            "answer": (
                "Click <strong>Regenerate Key</strong> in <a href='/accounts'>Console → Overview &amp; Key</a>. Your old key stops immediately, a new <code>ask_...</code> key is issued, and your Chat Studio account syncs automatically."
            ),
            "links": [{"label": "Rotate Key in Console", "url": "/accounts"}],
            "children": ["q_get_key"],
            "keywords": ["regenerate", "rotate", "revoke", "leaked key", "new key"],
        },
        "q_tarot_assets": {
            "id": "q_tarot_assets",
            "parent": "cat_api",
            "title": "Are Tarot card images included & copyright-safe?",
            "answer": (
                "Yes! Every Tarot API response includes a hosted <code>image_url</code> pointing to all 78 public-domain 1909 Smith-Waite cards served directly from AstroAllAPI static storage—no external hotlinking needed."
            ),
            "links": [{"label": "See Tarot Showcase", "url": "/products"}],
            "children": ["q_api_endpoints"],
            "keywords": ["tarot image", "image_url", "cards", "copyright", "1909"],
        },

        # ── 7. WHITE-LABEL PDF REPORTS ────────────────────────────────────────
        "cat_pdf": {
            "id": "cat_pdf",
            "parent": "root",
            "title": "White-Label PDF Reports",
            "answer": (
                "Generate 13+ publication-grade PDF reports stamped with your brand name, logo, colors, fonts &amp; disclaimer—and test a live cover mockup right on our <a href='/'>Home Page</a>."
            ),
            "links": [
                {"label": "Configure PDF Branding", "url": "/accounts?tab=pdfbrand"},
                {"label": "PDF Docs", "url": "/docs#doc-pdf"},
            ],
            "children": ["q_pdf_branding", "q_pdf_types", "q_pdf_output"],
            "keywords": ["pdf", "white label", "branding", "logo", "report", "reports", "kundli pdf"],
        },
        "q_pdf_branding": {
            "id": "q_pdf_branding",
            "parent": "cat_pdf",
            "title": "How do I customize PDFs with my logo & colors?",
            "answer": (
                "Go to <a href='/accounts?tab=pdfbrand'>Console → PDF Branding</a>, upload your logo PNG/JPG, choose brand name, header/accent colors, background tint, font family &amp; custom footer text. Every API PDF call automatically applies your saved profile!"
            ),
            "links": [
                {"label": "Open PDF Branding Tab", "url": "/accounts?tab=pdfbrand"},
                {"label": "Try Live PDF Preview", "url": "/"},
            ],
            "children": ["q_pdf_types", "q_pdf_output"],
            "keywords": ["logo", "brand color", "font", "disclaimer", "customize pdf", "pdf branding"],
        },
        "q_pdf_types": {
            "id": "q_pdf_types",
            "parent": "cat_pdf",
            "title": "Which 13+ PDF report types are available?",
            "answer": (
                "We support <code>basic-horoscope</code>, <code>medium-horoscope</code>, <code>large-horoscope</code>, <code>matching</code> (Kundli Milan), <code>varshapal</code>, <code>western-horoscope</code>, <code>tarot-reading</code>, <code>panchang</code>, <code>palmistry</code>, <code>numerology</code>, <code>dasha-report</code>, <code>dosha-report</code>, and <code>monthly-horoscope</code>."
            ),
            "links": [
                {"label": "Only PDF Top-Ups (₹1.70+)", "url": "/pricing#topup-pdf"},
                {"label": "Test PDF in Explorer", "url": "https://api.astroallapi.com"},
            ],
            "children": ["q_pdf_output", "q_credit_rates"],
            "keywords": ["palmistry pdf", "numerology pdf", "varshapal pdf", "matching pdf", "report types"],
        },
        "q_pdf_output": {
            "id": "q_pdf_output",
            "parent": "cat_pdf",
            "title": "Should I use output_type=pdf or output_type=json?",
            "answer": (
                "Pass <code>output_type=pdf</code> to stream binary <code>application/pdf</code> directly for downloads, or <code>output_type=json</code> to get a JSON payload containing both a hosted <code>pdf_url</code> and <code>base64</code> file string."
            ),
            "links": [{"label": "PDF API Docs", "url": "/docs#doc-pdf"}],
            "children": ["q_pdf_branding"],
            "keywords": ["output_type", "base64", "pdf_url", "download pdf"],
        },

        # ── 8. AI CHAT & VOICE STUDIO ─────────────────────────────────────────
        "cat_chat": {
            "id": "cat_chat",
            "parent": "root",
            "title": "AI Chat & Voice Avatars",
            "answer": (
                "Launch multi-astrologer AI text &amp; spoken voice consultations on <a href='https://chat.astroallapi.com'>chat.astroallapi.com</a> via 2-line website embed or REST/SSE—sharing your AstroAllAPI wallet."
            ),
            "links": [
                {"label": "Open Chat Studio", "url": "https://chat.astroallapi.com"},
                {"label": "Chat & Voice Docs", "url": "/docs#doc-chat"},
            ],
            "children": ["q_avatars", "q_chat_embed", "q_chat_uncapped"],
            "keywords": ["chat", "voice", "ai chat", "tts", "avatar", "maa niyati", "acharya rudra", "widget"],
        },
        "q_avatars": {
            "id": "q_avatars",
            "parent": "cat_chat",
            "title": "What are Built-In & Custom Astrologer Avatars?",
            "answer": (
                "Start right away with <strong>Maa Niyati</strong> (Love, Marriage &amp; Remedies) and <strong>Acharya Rudra</strong> (Career, Business, Finance &amp; Dashas), or create <strong>unlimited custom Astrologer Avatars</strong> with their own bio, tone, Hindi/English voice, speed, and end-user pricing in Chat Studio."
            ),
            "links": [{"label": "Manage Avatars in Studio", "url": "https://chat.astroallapi.com/dashboard"}],
            "children": ["q_chat_embed", "q_chat_uncapped"],
            "keywords": ["niyati", "rudra", "persona", "astrologer avatar", "custom avatar"],
        },
        "q_chat_embed": {
            "id": "q_chat_embed",
            "parent": "cat_chat",
            "title": "How do I embed the AI Astrologer widget on my website?",
            "answer": (
                "Sign in to <a href='https://chat.astroallapi.com/dashboard'>Chat Studio</a> with SSO, configure allowed domains, and paste the 2-line script tag (<code>https://chat.astroallapi.com/sdk/astro-chat.js</code>) before <code>&lt;/body&gt;</code> on WordPress, React, or HTML. See exact snippet in <a href='/docs#doc-chat'>/docs</a>."
            ),
            "links": [
                {"label": "Copy Embed Snippet", "url": "/docs#doc-chat"},
                {"label": "Chat Studio Dashboard", "url": "https://chat.astroallapi.com/dashboard"},
            ],
            "children": ["q_chat_uncapped", "q_sso_portals"],
            "keywords": ["embed", "wordpress", "react", "sdk", "script tag", "widget"],
        },
        "q_chat_uncapped": {
            "id": "q_chat_uncapped",
            "parent": "cat_chat",
            "title": "How do I remove the 12% Voice/TTS cap?",
            "answer": (
                "While Monthly/Yearly All-In-One plans cap Voice TTS at 12%, our <a href='/pricing#topup-chat'>Only Chat API Top-Ups (₹499–₹1,999)</a> are <strong>100% Uncapped</strong>—you can spend 100% of those credits on Text, Detailed Readings, Read-Aloud TTS, or Voice-to-Voice!"
            ),
            "links": [{"label": "View Uncapped Chat Packs", "url": "/pricing#topup-chat"}],
            "children": ["q_topups", "q_quota_caps"],
            "keywords": ["uncapped", "100% voice", "chat topup", "voice limit", "tts limit"],
        },

        # ── 9. RATE LIMITS, ERRORS, DPDP & SUPPORT ────────────────────────────
        "cat_support": {
            "id": "cat_support",
            "parent": "root",
            "title": "Rate Limits, Errors, DPDP & Support",
            "answer": (
                "Understand tier RPM/burst/PDF speed limits, handle HTTP 401/402/429 responses cleanly (0 credits lost!), manage DPDP rights, or reach MeraRashifal Technologies Support (Mon–Sat, 10 AM – 7 PM IST)."
            ),
            "links": [
                {"label": "Error Code Reference", "url": "/docs#doc-errors"},
                {"label": "Contact Support", "url": "/contact"},
            ],
            "children": [
                "q_contact_support",
                "q_phone_whatsapp",
                "q_payment_missing",
                "q_rate_limits",
                "q_error_codes",
                "q_downtime_bug",
                "q_dpdp_rights",
                "q_security_disclosure",
            ],
            "keywords": ["support", "error", "401", "402", "429", "rate limit", "rpm", "burst", "dpdp", "privacy", "grievance"],
        },
        "q_rate_limits": {
            "id": "q_rate_limits",
            "parent": "cat_support",
            "title": "What are the RPM, Burst & PDF speed limits per tier?",
            "answer": (
                "• <strong>Free Sandbox:</strong> 20 RPM · 2/s burst · 2 PDF/min<br>"
                "• <strong>Starter:</strong> 120 RPM · 5/s burst · 6 PDF/min<br>"
                "• <strong>Growth:</strong> 250 RPM · 12/s burst · 10 PDF/min<br>"
                "• <strong>Pro:</strong> 500 RPM · 20/s burst · 15 PDF/min<br>"
                "• <strong>Scale:</strong> 1,000 RPM · 40/s burst · 22 PDF/min<br>"
                "Scoped Top-Ups include dedicated speeds (90–500 RPM). Check headers <code>X-RateLimit-Remaining</code> &amp; <code>Retry-After</code>."
            ),
            "links": [{"label": "Rate Headers Docs", "url": "/docs#doc-errors"}],
            "children": ["q_error_codes", "q_monthly_plans"],
            "keywords": ["rpm", "burst", "pdf/min", "speed limit", "throttle", "concurrent"],
        },
        "q_error_codes": {
            "id": "q_error_codes",
            "parent": "cat_support",
            "title": "What do HTTP 401, 402 & 429 mean? Are credits deducted?",
            "answer": (
                "<strong>0 credits are deducted</strong> on any failed or blocked request:<br>"
                "• <strong>401:</strong> Invalid/missing API key or unverified email.<br>"
                "• <strong>402:</strong> Insufficient wallet balance OR service cap reached (recharge in <a href='/pricing'>/pricing</a>).<br>"
                "• <strong>429:</strong> Burst/RPM/PDF limit or temporary server guard hit—wait <code>Retry-After</code> seconds before retrying."
            ),
            "links": [
                {"label": "Full Error Table", "url": "/docs#doc-errors"},
                {"label": "Check API Logs", "url": "/accounts?tab=usage"},
            ],
            "children": ["q_rate_limits", "q_quota_caps"],
            "keywords": ["401", "402", "429", "500", "retry-after", "insufficient credits", "rate limit exceeded"],
        },
        "q_dpdp_rights": {
            "id": "q_dpdp_rights",
            "parent": "cat_support",
            "title": "How do I manage DPDP Privacy, Nominee & Grievances?",
            "answer": (
                "AstroAllAPI is built for India's <strong>DPDP Act 2023</strong> (no persistent AI chat transcript logs). "
                "Open <a href='/accounts?tab=dpdp'>Console → DPDP Privacy &amp; Rights</a> to toggle consent, export data, set a Nominee, or delete your account. "
                "Submit formal grievances via <a href='/privacy#grievance'>/privacy#grievance</a> (48h acknowledgment, 90d statutory SLA)."
            ),
            "links": [
                {"label": "DPDP Console Tab", "url": "/accounts?tab=dpdp"},
                {"label": "Grievance Form", "url": "/privacy#grievance"},
            ],
            "children": ["q_data_privacy_charts", "q_contact_support"],
            "keywords": ["dpdp", "nominee", "delete account", "erasure", "export data", "grievance", "privacy"],
        },
        "q_contact_support": {
            "id": "q_contact_support",
            "parent": "cat_support",
            "title": "How do I contact support & what are your hours?",
            "answer": (
                "You have two direct channels:<br>"
                "1. Submit the form on <a href='/contact'>Contact Us</a> to get an instant <strong>Ticket ID</strong>.<br>"
                "2. Email <a href='mailto:support@astroallapi.com'>support@astroallapi.com</a> (automated confirmation arrives from <code>noreply@astroallapi.com</code>).<br>"
                "Operating hours: <strong>Monday–Saturday, 10:00 AM – 7:00 PM IST</strong>."
            ),
            "links": [
                {"label": "Contact Form", "url": "/contact"},
                {"label": "DPDP Grievance", "url": "/privacy#grievance"},
            ],
            "children": ["q_phone_whatsapp", "q_payment_missing", "q_office_location"],
            "keywords": ["support", "email", "helpdesk", "contact", "customer care", "working hours", "response time", "sla", "ticket"],
        },
        "q_phone_whatsapp": {
            "id": "q_phone_whatsapp",
            "parent": "cat_support",
            "title": "Do you have a phone number or WhatsApp support?",
            "answer": (
                "Technical and billing support runs via ticketed email (<a href='mailto:support@astroallapi.com'>support@astroallapi.com</a>) and <a href='/contact'>Contact Us</a> so every request gets a tracked Ticket ID. "
                "Leave your Phone / WhatsApp number in the <a href='/contact'>Contact Form</a> if you'd like our team to call or message you back."
            ),
            "links": [{"label": "Request Callback via Contact", "url": "/contact"}],
            "children": ["q_contact_support", "q_visit_demo"],
            "keywords": ["phone", "phone number", "whatsapp", "call", "mobile number", "helpline", "toll free", "talk to human"],
        },
        "q_payment_missing": {
            "id": "q_payment_missing",
            "parent": "cat_support",
            "title": "Payment deducted but credits didn't show up — what should I do?",
            "answer": (
                "First refresh <a href='/accounts?tab=billing'>Console → Billing &amp; Invoices</a> to see if the order settled. "
                "If it is still missing, email <a href='mailto:support@astroallapi.com'>support@astroallapi.com</a> or message <a href='/contact'>Contact Us</a> with your <strong>registered email</strong> and <strong>Razorpay Payment ID</strong> (<code>pay_...</code>) for prompt reconciliation."
            ),
            "links": [
                {"label": "Check Billing & Invoices", "url": "/accounts?tab=billing"},
                {"label": "Contact Billing Support", "url": "/contact"},
            ],
            "children": ["q_where_invoices", "q_refund_policy"],
            "keywords": ["payment deducted", "credits missing", "money debited", "payment failed", "razorpay issue", "billing issue", "not credited"],
        },
        "q_downtime_bug": {
            "id": "q_downtime_bug",
            "parent": "cat_support",
            "title": "Is the API down? How do I report a bug?",
            "answer": (
                "Test endpoint responses directly inside <a href='https://api.astroallapi.com' target='_blank' rel='noopener'>API Explorer</a>. "
                "If you observe unexpected <code>5xx</code> errors or latency spikes, share the endpoint path, timestamp, and sample payload on <a href='/contact'>Contact Us</a> or <a href='mailto:support@astroallapi.com'>support@astroallapi.com</a> for priority engineering review."
            ),
            "links": [
                {"label": "Open API Explorer", "url": "https://api.astroallapi.com"},
                {"label": "Report Issue", "url": "/contact"},
            ],
            "children": ["q_error_codes", "q_contact_support"],
            "keywords": ["down", "downtime", "outage", "bug", "not working", "server error", "broken", "status"],
        },
        "q_security_disclosure": {
            "id": "q_security_disclosure",
            "parent": "cat_support",
            "title": "How do I report a security vulnerability?",
            "answer": (
                "Please report security findings responsibly by emailing <a href='mailto:support@astroallapi.com'>support@astroallapi.com</a> or submitting via <a href='/contact'>Contact Us</a> with subject <strong>\"Security Disclosure\"</strong> before any public disclosure."
            ),
            "links": [{"label": "Contact Security Team", "url": "/contact"}],
            "children": ["q_data_privacy_charts", "q_dpdp_rights"],
            "keywords": ["security", "vulnerability", "bug bounty", "hack", "exploit", "responsible disclosure", "ssl", "https"],
        },

        # ── 10. COMPANY, OFFICE, IDENTITY & TRUST ─────────────────────────────
        "cat_company": {
            "id": "cat_company",
            "parent": "root",
            "title": "Company, Office & Trust",
            "answer": (
                "Learn who built <strong>Universe</strong>, where <strong>AstroAllAPI</strong> is headquartered, how we protect user privacy, and how to collaborate or request enterprise SLAs."
            ),
            "links": [
                {"label": "About Us", "url": "/about"},
                {"label": "Contact Us", "url": "/contact"},
            ],
            "children": [
                "q_who_are_you",
                "q_office_location",
                "q_who_owns",
                "q_legitimate_trust",
                "q_merarashifal_link",
                "q_visit_demo",
                "q_enterprise_custom",
                "q_calc_accuracy",
                "q_data_privacy_charts",
                "q_partnerships_jobs",
            ],
            "keywords": ["company", "about", "office", "headquarters", "founder", "owner", "who", "where", "trust", "legitimate"],
        },
        "q_who_are_you": {
            "id": "q_who_are_you",
            "parent": "cat_company",
            "title": "Who are you? Are you human or an AI?",
            "answer": (
                "I am <strong>Universe</strong>, the 100% local deterministic assistant for <strong>AstroAllAPI</strong> by <strong>MeraRashifal Technologies</strong>. "
                "I'm neither a human agent nor an external third-party chatbot—every answer runs locally inside our own portal without logging queries to external AI vendors. Learn more on <a href='/about'>About Us</a> or reach our team on <a href='/contact'>Contact Us</a>."
            ),
            "links": [
                {"label": "About Us", "url": "/about"},
                {"label": "Contact Human Team", "url": "/contact"},
            ],
            "children": ["q_office_location", "q_personal_kundli"],
            "keywords": ["who are you", "what are you", "are you human", "are you ai", "are you a bot", "chatgpt", "real person", "chatbot", "what is universe"],
        },
        "q_office_location": {
            "id": "q_office_location",
            "parent": "cat_company",
            "title": "Where is your office located? / Physical address?",
            "answer": (
                "We are headquartered at <strong>New Delhi</strong>. Reach us online via <a href='/contact'>Contact Us</a> or <a href='mailto:support@astroallapi.com'>support@astroallapi.com</a>."
            ),
            "links": [{"label": "Contact Us", "url": "/contact"}],
            "children": ["q_visit_demo", "q_legitimate_trust"],
            "keywords": ["where are you", "office", "headquarters", "headquartered", "location", "address", "physical address", "city", "new delhi", "delhi"],
        },
        "q_who_owns": {
            "id": "q_who_owns",
            "parent": "cat_company",
            "title": "Who owns or founded AstroAllAPI?",
            "answer": (
                "Reach us online via <a href='/contact'>Contact Us</a> or <a href='mailto:support@astroallapi.com'>support@astroallapi.com</a> to know more."
            ),
            "links": [
                {"label": "Contact Us", "url": "/contact"},
                {"label": "Team Page", "url": "/team"},
            ],
            "children": ["q_legitimate_trust", "q_merarashifal_link"],
            "keywords": ["who owns", "owner", "founder", "founded", "ceo", "director", "behind", "management", "leadership"],
        },
        "q_legitimate_trust": {
            "id": "q_legitimate_trust",
            "parent": "cat_company",
            "title": "Is AstroAllAPI legitimate, trustworthy, or registered in India?",
            "answer": (
                "Yes. AstroAllAPI is operated by <strong>MeraRashifal Technologies</strong> (New Delhi, India), processes payments securely through <strong>Razorpay</strong>, issues official invoices, and enforces <strong>DPDP Act 2023</strong> consent, erasure, and Section 13 Grievance Redressal rights. (<a href='/terms'>Terms</a> · <a href='/privacy'>Privacy &amp; DPDP</a>)"
            ),
            "links": [
                {"label": "Terms & Conditions", "url": "/terms"},
                {"label": "Privacy & DPDP", "url": "/privacy"},
            ],
            "children": ["q_office_location", "q_dpdp_rights"],
            "keywords": ["legit", "legitimate", "trust", "trustworthy", "scam", "fake", "safe", "registered", "legal", "jurisdiction", "real company"],
        },
        "q_merarashifal_link": {
            "id": "q_merarashifal_link",
            "parent": "cat_company",
            "title": "How are AstroAllAPI and MeraRashifal.com connected?",
            "answer": (
                "Both <strong>MeraRashifal.com</strong> and <strong>AstroAllAPI.com</strong> operate under <strong>MeraRashifal Technologies</strong>. "
                "Billing and downloadable PDF invoices are unified under MeraRashifal Technologies while keeping separate developer consoles and API wallets. Explore our engineering story on <a href='/about'>About Us</a>."
            ),
            "links": [
                {"label": "About Us", "url": "/about"},
                {"label": "Billing & Invoices", "url": "/accounts?tab=billing"},
            ],
            "children": ["q_legitimate_trust", "q_where_invoices"],
            "keywords": ["merarashifal", "mera rashifal", "parent company", "sister concern", "relation", "connected"],
        },
        "q_visit_demo": {
            "id": "q_visit_demo",
            "parent": "cat_company",
            "title": "Can I visit your office or book a live demo call?",
            "answer": (
                "Office meetings are strictly by prior appointment. For enterprise onboarding, custom volume packs, or a walkthrough call, submit your details on <a href='/contact'>Contact Us</a> or email <a href='mailto:support@astroallapi.com'>support@astroallapi.com</a> (Mon–Sat, 10:00 AM – 7:00 PM IST)."
            ),
            "links": [{"label": "Book Demo via Contact Us", "url": "/contact"}],
            "children": ["q_enterprise_custom", "q_contact_support"],
            "keywords": ["visit", "meeting", "demo", "walkthrough", "appointment", "book a call", "schedule call", "onboarding call"],
        },
        "q_enterprise_custom": {
            "id": "q_enterprise_custom",
            "parent": "cat_company",
            "title": "Do you offer custom Enterprise plans, SLAs, or reselling?",
            "answer": (
                "Yes! Beyond our self-serve plans on <a href='/pricing'>Pricing</a>, we configure custom high-volume rate limits, branded PDF templates, and dedicated onboarding for enterprise teams. Send your expected monthly call &amp; PDF volume via <a href='/contact'>Contact Us</a>."
            ),
            "links": [
                {"label": "Request Enterprise Quote", "url": "/contact"},
                {"label": "Compare Standard Tiers", "url": "/pricing"},
            ],
            "children": ["q_visit_demo", "q_why_astroallapi"],
            "keywords": ["enterprise", "custom plan", "sla", "resell", "reseller", "agency", "white label reseller", "high volume", "bulk"],
        },
        "q_calc_accuracy": {
            "id": "q_calc_accuracy",
            "parent": "cat_company",
            "title": "How accurate are your planetary calculations?",
            "answer": (
                "Our deterministic in-house pipeline computes Vedic &amp; Western planetary positions with <strong>arc-second precision</strong>, consistent 4-decimal rounding, verified combustion orbs, Parashari, KP, Jaimini, and 36-point Ashtakoot cancellation rules across <strong>16 languages</strong>. Test live outputs in <a href='https://api.astroallapi.com' target='_blank' rel='noopener'>API Explorer</a>."
            ),
            "links": [
                {"label": "Architecture & About", "url": "/about"},
                {"label": "API Explorer", "url": "https://api.astroallapi.com"},
            ],
            "children": ["q_api_endpoints", "q_16_langs"],
            "keywords": ["accurate", "accuracy", "precision", "ayanamsa", "lahiri", "kp", "jaimini", "reliable", "calculation"],
        },
        "q_data_privacy_charts": {
            "id": "q_data_privacy_charts",
            "parent": "cat_company",
            "title": "Do you store my users' birth charts or sell data?",
            "answer": (
                "No—we never sell personal data or train external models on your end-users' private chart inputs. Account holders also have full <strong>DPDP Act 2023</strong> controls (Data Export, Consent toggles, Erasure, Nominee &amp; Grievances) inside <a href='/accounts?tab=dpdp'>Console → DPDP</a> and <a href='/privacy'>Privacy Policy</a>."
            ),
            "links": [
                {"label": "Privacy Policy", "url": "/privacy"},
                {"label": "DPDP Console", "url": "/accounts?tab=dpdp"},
            ],
            "children": ["q_dpdp_rights", "q_legitimate_trust"],
            "keywords": ["sell data", "store chart", "birth data", "confidential", "nda", "data protection", "training"],
        },
        "q_partnerships_jobs": {
            "id": "q_partnerships_jobs",
            "parent": "cat_company",
            "title": "Are you hiring or open to affiliate partnerships?",
            "answer": (
                "Interested in partnering, integrating, or working with <strong>MeraRashifal Technologies</strong>? Send your profile, website, or proposal on <a href='/contact'>Contact Us</a> or email <a href='mailto:support@astroallapi.com'>support@astroallapi.com</a>."
            ),
            "links": [{"label": "Send Proposal / Profile", "url": "/contact"}],
            "children": ["q_enterprise_custom", "q_contact_support"],
            "keywords": ["job", "jobs", "hiring", "career", "careers", "internship", "affiliate", "partner", "partnership", "collaborate"],
        },
    }
    return nodes


def get_universe_bootstrap() -> Dict[str, Any]:
    ctx = _live_ctx()
    nodes = _build_nodes(ctx)
    root = nodes["root"]
    return {
        "bot_name": "Universe",
        "button_label": "Ask The Universe",
        "welcome": root,
        "categories": [
            {"id": cid, "title": nodes[cid]["title"]}
            for cid in root["children"]
            if cid in nodes
        ],
    }


def _format_node_reply(nodes: Dict[str, Dict[str, Any]], node_id: str) -> Dict[str, Any]:
    node = nodes[node_id]
    child_items = [
        {"id": cid, "title": nodes[cid]["title"]}
        for cid in node.get("children", [])
        if cid in nodes
    ]
    parent_id = node.get("parent")
    parent_item = (
        {"id": parent_id, "title": nodes[parent_id]["title"]}
        if parent_id and parent_id in nodes
        else None
    )
    return {
        "matched": True,
        "node_id": node["id"],
        "title": node["title"],
        "answer_html": node["answer"],
        "links": node.get("links", []),
        "suggestions": child_items,
        "parent": parent_item,
    }


def answer_universe_query(query: str = "", node_id: str = "") -> Dict[str, Any]:
    """
    Answers either a nested button click (`node_id`) or free-text user question (`query`)
    using strictly local keyword/phrase scoring across the 360-degree knowledge base.
    """
    ctx = _live_ctx()
    nodes = _build_nodes(ctx)

    nid = (node_id or "").strip()
    if nid and nid in nodes:
        return _format_node_reply(nodes, nid)

    q_raw = (query or "").strip().lower()
    if not q_raw:
        return _format_node_reply(nodes, "root")

    q_clean = re.sub(r"[^a-z0-9₹+/%._\-\s]", " ", q_raw)
    q_tokens = {w for w in q_clean.split() if len(w) >= 2}

    best_id = ""
    best_score = 0.0

    for key, nd in nodes.items():
        if key == "root":
            continue
        score = 0.0
        title_l = nd["title"].lower()
        ans_l = re.sub(r"<[^>]+>", " ", nd["answer"]).lower()

        if q_raw == title_l:
            score += 50.0
        for kw in nd.get("keywords", []):
            kw_l = kw.lower()
            if " " in kw_l:
                if kw_l in q_raw:
                    score += 8.0
            elif len(kw_l) <= 3:
                if kw_l in q_tokens:
                    score += 6.0
            else:
                if kw_l in q_tokens:
                    score += 6.5
                elif kw_l in q_raw:
                    score += 4.5
        for tok in q_tokens:
            if tok in title_l:
                score += 2.2
            if tok in ans_l:
                score += 0.8
        # Prefer specific leaf answers over broad category intro when tied or close
        if not key.startswith("cat_") and score > 0:
            score += 5.0

        if score > best_score:
            best_score = score
            best_id = key

    if best_id and best_score >= 2.0:
        return _format_node_reply(nodes, best_id)

    # Helpful fallback pointing to searchable /docs & top-level categories
    root_children = [{"id": cid, "title": nodes[cid]["title"]} for cid in nodes["root"]["children"]]
    return {
        "matched": False,
        "node_id": "fallback",
        "title": "Explore Topics",
        "answer_html": (
            "I couldn't find an exact match for <em>\""
            + re.sub(r"[<>]", "", query.strip()[:80])
            + "\"</em> locally. Pick a topic below, search our <a href='/docs'>Full Docs</a>, or reach <a href='/contact'>Support</a>:"
        ),
        "links": [
            {"label": "Search All Docs", "url": "/docs"},
            {"label": "View Pricing", "url": "/pricing"},
            {"label": "Contact Support", "url": "/contact"},
        ],
        "suggestions": root_children,
        "parent": {"id": "root", "title": "Main Topics"},
    }
