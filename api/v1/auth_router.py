"""
auth_router.py — Authentication, Social OAuth (Google/GitHub), Magic Link,
Session Management, Account Billing/Recharge, Ledger, Invoices, and Contact APIs.
"""
import base64
import hmac
import json
import os
import secrets
import urllib.parse
from typing import Dict, Optional
import httpx
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel

from core.pdf_branding import (
    FONT_MAP,
    THEME_PRESETS,
    delete_uploaded_brand_logo,
    save_uploaded_brand_logo,
)
from core.auth_db import (
    get_user_pdf_branding,
    save_user_pdf_branding,
    send_otp,
    verify_otp_and_login,
    register_email_user,
    authenticate_email_user,
    get_user_by_email,
    can_resend_verification,
    create_email_verification_token,
    verify_email_token,
    create_password_reset_token,
    reset_password_with_token,
    create_magic_link,
    verify_magic_link,
    upsert_oauth_user,
    create_session,
    get_user_by_session,
    delete_session,
    logout_user,
    logout_user_by_key,
    get_user_by_id,
    regenerate_api_key,
    update_user_profile,
    recharge_account,
    prepare_payment_quote,
    save_payment_order,
    finalize_paid_order,
    save_user_subscription,
    get_user_subscription_by_rzp_id,
    update_user_subscription_status,
    finalize_subscription_charge,
    list_billing_catalog,
    get_account_summary,
    record_cart_intent,
    save_contact_message,
)
from core.admin_db import is_admin_user
from core.rate_limiter import check_public_rate_limit
from core.dpdp import (
    GRIEVANCE_OFFICER,
    erase_user_account_dpdp,
    export_user_dpdp_bundle,
    get_user_consent_state,
    list_user_grievances,
    record_dpdp_consent,
    record_login_consents,
    record_signup_consents,
    submit_grievance,
    update_user_nominee,
)
from core.phone_validator import list_phone_countries, validate_mobile_number
from core.address_validator import (
    list_address_countries,
    get_country_address_rules,
    validate_billing_address_fields,
)
from core.email_service import (
    validate_and_standardize_email,
    send_verification_email,
    send_password_reset_email,
    send_magic_link_email,
    send_invoice_email,
    send_contact_inquiry_emails,
    send_dpdp_grievance_emails,
)
from core.payments import (
    cancel_razorpay_subscription,
    create_razorpay_order,
    create_razorpay_subscription,
    fetch_razorpay_payment,
    fetch_razorpay_subscription,
    generate_invoice_pdf_bytes,
    get_razorpay_config,
    is_razorpay_configured,
    is_sandbox_recharge_allowed,
    verify_razorpay_checkout_signature,
    verify_razorpay_subscription_signature,
    verify_razorpay_webhook_signature,
)

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env"))
except Exception:
    pass

router = APIRouter(tags=["Authentication & Accounts"])

SESSION_COOKIE = "astro_session"


def _cookie_params(request: Request) -> dict:
    host = (request.headers.get("host") or "").split(":")[0].lower()
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "http").lower()
    is_prod_domain = host == "astroallapi.com" or host.endswith(".astroallapi.com")
    return {
        "httponly": True,
        "samesite": "lax",
        "secure": proto == "https",
        "domain": ".astroallapi.com" if is_prod_domain else None,
        "max_age": 30 * 24 * 3600,
        "path": "/",
    }


def _set_session_cookie(resp: Response, request: Request, user_id: str) -> str:
    token = create_session(user_id)
    params = _cookie_params(request)
    resp.set_cookie(key=SESSION_COOKIE, value=token, **params)
    return token


def _clear_session_cookie(resp: Response, request: Request) -> None:
    params = _cookie_params(request)
    resp.delete_cookie(key=SESSION_COOKIE, path="/", domain=params.get("domain"))


def _base_url(request: Request) -> str:
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "http").split(",")[0].strip()
    host = (request.headers.get("host") or request.url.netloc).split(",")[0].strip()
    return f"{proto}://{host}"


def _require_session_user(request: Request) -> dict:
    token = request.cookies.get(SESSION_COOKIE)
    user = get_user_by_session(token) if token else None
    if not user:
        raise HTTPException(status_code=401, detail={"status": 401, "error": "Please sign in to access your account."})
    return user


def _client_ip(request: Request) -> str:
    return (request.headers.get("x-real-ip") or (request.client.host if request.client else "") or "unknown").split(",")[0].strip()[:64]


def _enforce_pub_limit(request: Request, bucket: str, limit: int, window_sec: int = 60, extra: str = "") -> None:
    ident = f"{_client_ip(request)}:{extra}" if extra else _client_ip(request)
    retry = check_public_rate_limit(bucket, ident, limit, window_sec=window_sec)
    if retry:
        raise HTTPException(
            status_code=429,
            headers={"Retry-After": str(retry)},
            detail={"status": 429, "error": f"Too many attempts. Please wait {retry} seconds and try again."},
        )


# ─── Request Models ───────────────────────────────────────────────────────────

class OTPRequest(BaseModel):
    mobile: str


class OTPVerify(BaseModel):
    mobile: str
    otp: str


class EmailRegisterRequest(BaseModel):
    name: str = ""
    email: str
    password: str
    dpdp_consent: Optional[bool] = None
    tnc_consent: Optional[bool] = None
    marketing_consent: Optional[bool] = False


class EmailLoginRequest(BaseModel):
    email: str
    password: str
    dpdp_consent: Optional[bool] = None
    tnc_consent: Optional[bool] = None
    marketing_consent: Optional[bool] = None


class MagicLinkRequest(BaseModel):
    email: str
    dpdp_consent: Optional[bool] = None
    tnc_consent: Optional[bool] = None
    marketing_consent: Optional[bool] = False


class ResendVerificationRequest(BaseModel):
    email: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class LogoutRequest(BaseModel):
    user_id: Optional[str] = None
    api_key: Optional[str] = None


class BillingDetailsInput(BaseModel):
    name: str = ""
    email: str = ""
    country_iso: str = "IN"
    mobile: str = ""
    company_name: str = ""
    gstin: str = ""
    billing_address: str = ""
    billing_country: str = "IN"
    billing_state: str = ""
    billing_postal_code: str = ""
    billing_city: str = ""


class PhoneValidateRequest(BaseModel):
    country_iso: str = "IN"
    dial_code: str = ""
    mobile: str = ""


class AddressValidateRequest(BaseModel):
    country_iso: str = "IN"
    state: str = ""
    postal_code: str = ""
    city: str = ""
    street_address: str = ""
    require_street: bool = False


class RechargeRequest(BaseModel):
    pack_id: Optional[str] = None
    plan_id: Optional[str] = None
    custom_amount_inr: Optional[float] = None
    coupon_code: Optional[str] = None
    payment_method: str = "Instant Sandbox Pay"
    billing_details: Optional[BillingDetailsInput] = None


class CreateOrderRequest(BaseModel):
    pack_id: Optional[str] = None
    plan_id: Optional[str] = None
    custom_amount_inr: Optional[float] = None
    coupon_code: Optional[str] = None
    return_to: str = ""
    billing_details: Optional[BillingDetailsInput] = None


class QuotePreviewRequest(BaseModel):
    pack_id: Optional[str] = None
    plan_id: Optional[str] = None
    custom_amount_inr: Optional[float] = None
    coupon_code: Optional[str] = None


class CartIntentRequest(BaseModel):
    product_area: str = "api"
    item_id: str = ""
    item_title: str = ""
    amount_inr: float = 0.0
    coupon_code: str = ""


class VerifyPaymentRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class CreateSubscriptionRequest(BaseModel):
    plan_id: str
    return_to: str = ""
    billing_details: Optional[BillingDetailsInput] = None


class VerifySubscriptionRequest(BaseModel):
    razorpay_subscription_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class CancelSubscriptionRequest(BaseModel):
    razorpay_subscription_id: str
    cancel_at_cycle_end: bool = True


class ProfileUpdateRequest(BaseModel):
    name: str = ""
    email: str = ""
    country_iso: str = "IN"
    mobile: str = ""
    company_name: str = ""
    gstin: str = ""
    billing_address: str = ""
    billing_country: str = "IN"
    billing_state: str = ""
    billing_postal_code: str = ""
    billing_city: str = ""


class DPDPNoticeConsentUpdate(BaseModel):
    purpose_key: str
    action: str  # "GIVEN" or "WITHDRAWN"


class DPDPNomineeRequest(BaseModel):
    name: str = ""
    email: str = ""
    relation: str = ""


class DPDPGrievanceRequest(BaseModel):
    requester_name: str = ""
    requester_email: str = ""
    category: str = "general"
    subject: str
    details: str


class DPDPEraseAccountRequest(BaseModel):
    confirm_text: str


class ContactFormRequest(BaseModel):
    name: str
    email: str
    phone: str = ""
    subject: str
    message: str


# ─── Mobile OTP Login (Disabled) ──────────────────────────────────────────────

@router.post("/api/auth/send-otp")
def send_otp_endpoint(body: OTPRequest):
    raise HTTPException(
        status_code=410,
        detail={"status": 410, "error": "Mobile OTP sign-in is disabled. Please sign in with Email, Magic Link, Google, or GitHub."},
    )


@router.post("/api/auth/verify-otp")
def verify_otp_endpoint(body: OTPVerify, request: Request):
    raise HTTPException(
        status_code=410,
        detail={"status": 410, "error": "Mobile OTP sign-in is disabled. Please sign in with Email, Magic Link, Google, or GitHub."},
    )


# ─── Email + Password Auth, Verification & Password Reset ────────────────────

def _dispatch_verification_email(request: Request, user: dict) -> dict:
    token = create_email_verification_token(user["id"], user["email"], hours=24)
    verify_url = f"{_base_url(request)}/api/auth/verify-email?token={urllib.parse.quote(token)}"
    return send_verification_email(user["email"], verify_url, user.get("name", ""))


@router.post("/api/auth/register-email")
def register_email_endpoint(body: EmailRegisterRequest, request: Request):
    _enforce_pub_limit(request, "register", 8, 60)
    if body.dpdp_consent is not True or body.tnc_consent is not True:
        raise HTTPException(
            status_code=400,
            detail={
                "status": 400,
                "error": "Please accept the Privacy Policy and Terms & Conditions (and confirm 18+ DPDP consent) to register.",
            },
        )
    if not body.password or len(body.password) < 6:
        raise HTTPException(
            status_code=400,
            detail={"status": 400, "error": "Password must be at least 6 characters long."},
        )
    try:
        user = register_email_user(body.email, body.password, body.name)
    except ValueError as exc:
        msg = str(exc)
        code = 409 if "already exists" in msg.lower() else 400
        raise HTTPException(status_code=code, detail={"status": code, "error": msg})

    if body.dpdp_consent is True:
        client_ip = (request.headers.get("x-real-ip") or (request.client.host if request.client else ""))[:64]
        ua = request.headers.get("user-agent") or ""
        record_signup_consents(
            user["id"],
            user["email"],
            marketing_opt_in=bool(body.marketing_consent),
            source="signup_web",
            ip_address=client_ip,
            user_agent=ua,
        )

    mail_res = _dispatch_verification_email(request, user)
    email_sent = bool(mail_res.get("sent"))
    if email_sent:
        notice = (
            f"Account created! A verification email has been sent to {user['email']} from "
            "noreply@astroallapi.com. Please verify your email before signing in."
        )
    else:
        notice = (
            f"Account created for {user['email']}, but verification email delivery failed "
            f"({mail_res.get('error', 'SMTP error')}). Click 'Resend verification email' once SMTP is active."
        )

    return {
        "status": 200,
        "response": {
            "requires_verification": True,
            "email": user["email"],
            "email_sent": email_sent,
            "message": notice,
        },
    }


@router.post("/api/auth/login-email")
def login_email_endpoint(body: EmailLoginRequest, request: Request):
    _enforce_pub_limit(request, "login", 15, 60)
    if body.dpdp_consent is not True or body.tnc_consent is not True:
        raise HTTPException(
            status_code=400,
            detail={
                "status": 400,
                "error": "Please agree to the Privacy Policy and Terms & Conditions (and confirm you are 18+ years old) to sign in.",
            },
        )
    user = authenticate_email_user(body.email, body.password)
    if not user:
        raise HTTPException(status_code=401, detail={"status": 401, "error": "Invalid email or password."})

    if int(user.get("email_verified") or 0) != 1:
        email_sent = False
        if can_resend_verification(user["id"], cooldown_seconds=30):
            mail_res = _dispatch_verification_email(request, user)
            email_sent = bool(mail_res.get("sent"))
        err_msg = (
            f"Email verification required before signing in. We sent a fresh verification link to "
            f"{user['email']} from noreply@astroallapi.com — please verify and try again."
            if email_sent
            else f"Email verification required before signing in. Please open the verification email sent from noreply@astroallapi.com to {user['email']}."
        )
        raise HTTPException(
            status_code=403,
            detail={
                "status": 403,
                "requires_verification": True,
                "email": user["email"],
                "email_sent": email_sent,
                "error": err_msg,
            },
        )

    client_ip = (request.headers.get("x-real-ip") or (request.client.host if request.client else ""))[:64]
    ua = request.headers.get("user-agent") or ""
    record_login_consents(
        user["id"],
        user.get("email", ""),
        marketing_opt_in=body.marketing_consent,
        source="login_web",
        ip_address=client_ip,
        user_agent=ua,
    )

    resp = JSONResponse(
        content={
            "status": 200,
            "response": {
                "user_id": user["id"],
                "email": user["email"],
                "api_key": user["api_key"],
                "redirect": "/accounts",
            },
        }
    )
    _set_session_cookie(resp, request, user["id"])
    return resp


@router.get("/api/auth/verify-email")
def verify_email_endpoint(token: str):
    user = verify_email_token(token)
    if not user:
        return RedirectResponse(url="/login?err=invalid_verification_link", status_code=303)
    em_q = urllib.parse.quote(user.get("email") or "")
    return RedirectResponse(url=f"/login?msg=email_verified&email={em_q}", status_code=303)


@router.post("/api/auth/resend-verification")
def resend_verification_endpoint(body: ResendVerificationRequest, request: Request):
    try:
        email_clean, _ = validate_and_standardize_email(body.email)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})

    user = get_user_by_email(email_clean)
    if not user:
        return {
            "status": 200,
            "response": {
                "message": f"If an unverified account exists for {email_clean}, a verification link has been sent from noreply@astroallapi.com."
            },
        }
    if int(user.get("email_verified") or 0) == 1:
        return {
            "status": 200,
            "response": {
                "already_verified": True,
                "message": "Your email is already verified. You can sign in now.",
            },
        }
    if not can_resend_verification(user["id"], cooldown_seconds=45):
        raise HTTPException(
            status_code=429,
            detail={"status": 429, "error": "Please wait 45 seconds before requesting another verification email."},
        )

    mail_res = _dispatch_verification_email(request, user)
    if not mail_res.get("sent"):
        raise HTTPException(
            status_code=503,
            detail={"status": 503, "error": f"Unable to send email via noreply@astroallapi.com: {mail_res.get('error', 'SMTP error')}"},
        )
    return {
        "status": 200,
        "response": {
            "email_sent": True,
            "message": f"Verification email resent to {user['email']} from noreply@astroallapi.com.",
        },
    }


@router.post("/api/auth/forgot-password")
def forgot_password_endpoint(body: ForgotPasswordRequest, request: Request):
    _enforce_pub_limit(request, "forgot_pw", 4, 60)
    try:
        email_clean, _ = validate_and_standardize_email(body.email)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})

    user = get_user_by_email(email_clean)
    email_sent = True
    if user:
        token = create_password_reset_token(user["id"], user["email"], minutes=30)
        reset_url = f"{_base_url(request)}/reset-password?token={urllib.parse.quote(token)}"
        mail_res = send_password_reset_email(user["email"], reset_url, user.get("name", ""))
        email_sent = bool(mail_res.get("sent"))

    return {
        "status": 200,
        "response": {
            "email_sent": email_sent,
            "message": f"If an account exists for {email_clean}, a password reset link has been sent from noreply@astroallapi.com.",
        },
    }


@router.post("/api/auth/reset-password")
def reset_password_endpoint(body: ResetPasswordRequest):
    if not body.new_password or len(body.new_password) < 6:
        raise HTTPException(
            status_code=400,
            detail={"status": 400, "error": "New password must be at least 6 characters long."},
        )
    user = reset_password_with_token(body.token, body.new_password)
    if not user:
        raise HTTPException(
            status_code=400,
            detail={"status": 400, "error": "Invalid or expired password reset link. Please request a new one."},
        )
    return {
        "status": 200,
        "response": {
            "message": "Your password has been updated. You can now sign in.",
            "redirect": "/login?msg=password_reset",
        },
    }


# ─── Passwordless Magic Link ──────────────────────────────────────────────────

@router.post("/api/auth/magic-link")
def request_magic_link(body: MagicLinkRequest, request: Request):
    _enforce_pub_limit(request, "magic_link", 4, 60)
    if body.dpdp_consent is not True or body.tnc_consent is not True:
        raise HTTPException(
            status_code=400,
            detail={
                "status": 400,
                "error": "Please agree to the Privacy Policy and Terms & Conditions (and confirm you are 18+ years old) to request a magic sign-in link.",
            },
        )
    try:
        token, email_clean = create_magic_link(body.email)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    mkt_q = "&mkt=1" if body.marketing_consent else ""
    verify_url = f"{_base_url(request)}/api/auth/magic-verify?token={urllib.parse.quote(token)}{mkt_q}"
    mail_res = send_magic_link_email(email_clean, verify_url)
    if not mail_res.get("sent"):
        raise HTTPException(
            status_code=503,
            detail={
                "status": 503,
                "error": f"Could not send magic link from noreply@astroallapi.com ({mail_res.get('error', 'SMTP unavailable')}). Please use Email & Password or OAuth.",
            },
        )
    return {
        "status": 200,
        "response": {
            "email_sent": True,
            "message": f"Magic sign-in link sent to {email_clean} from noreply@astroallapi.com. Please check your inbox.",
        },
    }


@router.get("/api/auth/magic-verify")
def verify_magic_link_route(token: str, request: Request, mkt: Optional[str] = None):
    user = verify_magic_link(token)
    if not user:
        return RedirectResponse(url="/login?err=invalid_magic_link", status_code=303)
    client_ip = (request.headers.get("x-real-ip") or (request.client.host if request.client else ""))[:64]
    ua = request.headers.get("user-agent") or ""
    record_login_consents(
        user["id"],
        user.get("email", ""),
        marketing_opt_in=True if mkt == "1" else None,
        source="magic_link",
        ip_address=client_ip,
        user_agent=ua,
    )
    resp = RedirectResponse(url="/accounts", status_code=303)
    _set_session_cookie(resp, request, user["id"])
    return resp


# ─── Social OAuth (Google & GitHub) ───────────────────────────────────────────

@router.get("/api/auth/oauth/providers")
def oauth_providers():
    return {
        "status": 200,
        "response": {
            "google": bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET")),
            "github": bool(os.getenv("GITHUB_CLIENT_ID") and os.getenv("GITHUB_CLIENT_SECRET")),
        },
    }


def _oauth_unconfigured_page(provider: str, env_vars: str) -> HTMLResponse:
    return HTMLResponse(
        content=f"""<!DOCTYPE html><html><body style="background:#090d16;color:#f8fafc;font-family:system-ui,sans-serif;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0;padding:24px;">
        <div style="max-width:480px;background:#111827;border:1px solid #1f2937;border-radius:16px;padding:32px;text-align:center;">
          <h2 style="margin:0 0 12px;">{provider} OAuth Not Configured Yet</h2>
          <p style="color:#94a3b8;font-size:14px;line-height:1.6;">Add <code>{env_vars}</code> to your server <code>.env</code> file to enable live {provider} sign-in. Meanwhile, you can sign in using Email/Password or Magic Link.</p>
          <a href="/login" style="display:inline-block;margin-top:20px;background:#f97316;color:#fff;padding:10px 22px;border-radius:10px;text-decoration:none;font-weight:600;">← Back to Login</a>
        </div></body></html>""",
        status_code=200,
    )


@router.get("/api/auth/oauth/google")
def oauth_google_start(request: Request, consent: Optional[str] = None, mkt: Optional[str] = "0"):
    if consent != "1":
        return RedirectResponse(url="/login?err=consent_required", status_code=303)
    cid = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    csec = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
    if not cid or not csec:
        return _oauth_unconfigured_page("Google", "GOOGLE_CLIENT_ID & GOOGLE_CLIENT_SECRET")
    redirect_uri = f"{_base_url(request)}/api/auth/oauth/google/callback"
    state = secrets.token_urlsafe(16)
    params = urllib.parse.urlencode(
        {
            "client_id": cid,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "offline",
            "prompt": "select_account",
        }
    )
    resp = RedirectResponse(url=f"https://accounts.google.com/o/oauth2/v2/auth?{params}", status_code=302)
    resp.set_cookie("oauth_state", state, httponly=True, max_age=600)
    resp.set_cookie("oauth_consent", f"1:{'1' if mkt == '1' else '0'}", httponly=True, max_age=600)
    return resp


async def _oauth_http(
    method: str,
    url: str,
    *,
    data: Optional[dict] = None,
    headers: Optional[dict] = None,
) -> tuple[int, dict]:
    """Resilient OAuth HTTP call with User-Agent, retries, and stdlib urllib fallback."""
    import json as _json
    import urllib.request as _ureq
    from starlette.concurrency import run_in_threadpool

    req_headers = {"User-Agent": "AstroAllAPI/1.0", **(headers or {})}
    last_exc: Optional[Exception] = None

    try:
        transport = httpx.AsyncHTTPTransport(retries=1)
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(12.0, connect=5.0),
            transport=transport,
            follow_redirects=True,
        ) as client:
            if method.upper() == "POST":
                r = await client.post(url, data=data, headers=req_headers)
            else:
                r = await client.get(url, headers=req_headers)
            try:
                return r.status_code, r.json()
            except Exception:
                return r.status_code, {}
    except Exception as exc:
        last_exc = exc

    # Fast fallback to stdlib urllib in threadpool if async transport hits ConnectTimeout
    def _sync_urllib() -> tuple[int, dict]:
        body = urllib.parse.urlencode(data).encode("utf-8") if data is not None else None
        req = _ureq.Request(url, data=body, headers=req_headers, method=method.upper())
        with _ureq.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, (_json.loads(raw) if raw else {})

    try:
        return await run_in_threadpool(_sync_urllib)
    except Exception as exc:
        raise last_exc or exc


@router.get("/api/auth/oauth/google/callback")
async def oauth_google_callback(request: Request, code: Optional[str] = None, state: Optional[str] = None):
    cid = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    csec = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
    cookie_state = (request.cookies.get("oauth_state") or "").strip()
    if not cid or not csec or not code or not state or not cookie_state or not hmac.compare_digest(cookie_state, state.strip()):
        resp_err = RedirectResponse(url="/login?err=oauth_failed", status_code=303)
        resp_err.delete_cookie("oauth_state")
        return resp_err
    redirect_uri = f"{_base_url(request)}/api/auth/oauth/google/callback"
    try:
        st, tok = await _oauth_http(
            "POST",
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": cid,
                "client_secret": csec,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        access_token = tok.get("access_token") if st == 200 else None
        if not access_token:
            return RedirectResponse(url="/login?err=oauth_token_failed", status_code=303)

        pst, prof = await _oauth_http(
            "GET",
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if pst != 200:
            return RedirectResponse(url="/login?err=oauth_profile_failed", status_code=303)
    except Exception as exc:
        print(f"[OAuth Google Error] {type(exc).__name__}: {exc}")
        return RedirectResponse(url="/login?err=oauth_network_timeout", status_code=303)

    user = upsert_oauth_user("google", str(prof.get("id", "")), prof.get("email", ""), prof.get("name", ""))
    consent_ck = request.cookies.get("oauth_consent", "")
    client_ip = (request.headers.get("x-real-ip") or (request.client.host if request.client else ""))[:64]
    ua = request.headers.get("user-agent") or ""
    record_login_consents(
        user["id"],
        user.get("email", ""),
        marketing_opt_in=True if consent_ck == "1:1" else None,
        source="oauth_google",
        ip_address=client_ip,
        user_agent=ua,
    )
    resp = RedirectResponse(url="/accounts", status_code=303)
    resp.delete_cookie("oauth_consent")
    resp.delete_cookie("oauth_state")
    _set_session_cookie(resp, request, user["id"])
    return resp


@router.get("/api/auth/oauth/github")
def oauth_github_start(request: Request, consent: Optional[str] = None, mkt: Optional[str] = "0"):
    if consent != "1":
        return RedirectResponse(url="/login?err=consent_required", status_code=303)
    cid = os.getenv("GITHUB_CLIENT_ID", "").strip()
    csec = os.getenv("GITHUB_CLIENT_SECRET", "").strip()
    if not cid or not csec:
        return _oauth_unconfigured_page("GitHub", "GITHUB_CLIENT_ID & GITHUB_CLIENT_SECRET")
    redirect_uri = f"{_base_url(request)}/api/auth/oauth/github/callback"
    state = secrets.token_urlsafe(16)
    params = urllib.parse.urlencode(
        {
            "client_id": cid,
            "redirect_uri": redirect_uri,
            "scope": "read:user user:email",
            "state": state,
        }
    )
    resp = RedirectResponse(url=f"https://github.com/login/oauth/authorize?{params}", status_code=302)
    resp.set_cookie("oauth_state", state, httponly=True, max_age=600)
    resp.set_cookie("oauth_consent", f"1:{'1' if mkt == '1' else '0'}", httponly=True, max_age=600)
    return resp


@router.get("/api/auth/oauth/github/callback")
async def oauth_github_callback(request: Request, code: Optional[str] = None, state: Optional[str] = None):
    cid = os.getenv("GITHUB_CLIENT_ID", "").strip()
    csec = os.getenv("GITHUB_CLIENT_SECRET", "").strip()
    cookie_state = (request.cookies.get("oauth_state") or "").strip()
    if not cid or not csec or not code or not state or not cookie_state or not hmac.compare_digest(cookie_state, state.strip()):
        resp_err = RedirectResponse(url="/login?err=oauth_failed", status_code=303)
        resp_err.delete_cookie("oauth_state")
        return resp_err
    try:
        st, tok = await _oauth_http(
            "POST",
            "https://github.com/login/oauth/access_token",
            data={"client_id": cid, "client_secret": csec, "code": code},
            headers={"Accept": "application/json"},
        )
        access_token = tok.get("access_token") if st == 200 else None
        if not access_token:
            return RedirectResponse(url="/login?err=oauth_token_failed", status_code=303)

        gh_headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
        pst, prof = await _oauth_http("GET", "https://api.github.com/user", headers=gh_headers)
        if pst != 200 or not isinstance(prof, dict):
            return RedirectResponse(url="/login?err=oauth_profile_failed", status_code=303)

        email = ""
        est, emails = await _oauth_http("GET", "https://api.github.com/user/emails", headers=gh_headers)
        if est == 200 and isinstance(emails, list) and emails:
            verified = [e for e in emails if isinstance(e, dict) and e.get("verified") and e.get("email")]
            primary = next((e.get("email", "") for e in verified if e.get("primary")), "")
            email = primary or (verified[0].get("email", "") if verified else "")
        if not email:
            email = (prof.get("email") or "").strip()
        if not email:
            return RedirectResponse(url="/login?err=oauth_email_unverified", status_code=303)
    except Exception as exc:
        print(f"[OAuth GitHub Error] {type(exc).__name__}: {exc}")
        return RedirectResponse(url="/login?err=oauth_network_timeout", status_code=303)

    user = upsert_oauth_user("github", str(prof.get("id", "")), email, prof.get("name") or prof.get("login") or "")
    consent_ck = request.cookies.get("oauth_consent", "")
    client_ip = (request.headers.get("x-real-ip") or (request.client.host if request.client else ""))[:64]
    ua = request.headers.get("user-agent") or ""
    record_login_consents(
        user["id"],
        user.get("email", ""),
        marketing_opt_in=True if consent_ck == "1:1" else None,
        source="oauth_github",
        ip_address=client_ip,
        user_agent=ua,
    )
    resp = RedirectResponse(url="/accounts", status_code=303)
    resp.delete_cookie("oauth_consent")
    resp.delete_cookie("oauth_state")
    _set_session_cookie(resp, request, user["id"])
    return resp


# ─── Session, Logout & Account Management APIs ────────────────────────────────

@router.post("/api/auth/logout")
def logout_endpoint(request: Request, body: Optional[LogoutRequest] = None):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        sess_user = get_user_by_session(token)
        if sess_user:
            logout_user(sess_user["id"])
        delete_session(token)

    resp = JSONResponse(
        content={"status": 200, "response": {"message": "Successfully logged out of the web console. Your API key remains active."}}
    )
    _clear_session_cookie(resp, request)
    return resp


@router.get("/api/auth/me")
def get_me_endpoint(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    user = get_user_by_session(token) if token else None
    if not user:
        return {"status": 200, "response": {"authenticated": False}}
    adm = is_admin_user(user)
    return {
        "status": 200,
        "response": {
            "authenticated": True,
            "user_id": user["id"],
            "name": user.get("name") or "",
            "email": user.get("email") or "",
            "mobile": "" if str(user.get("mobile", "")).startswith("user:") else user.get("mobile", ""),
            "api_key": user["api_key"],
            "plan_id": user.get("plan_id") or "free",
            "credit_balance": round(float(user.get("credit_balance") or 0.0), 2),
            "is_admin": adm,
            "unlimited_hits": adm,
        },
    }


@router.get("/api/auth/user/{user_id}")
def get_user_endpoint(user_id: str, request: Request):
    curr = _require_session_user(request)
    if curr["id"] != user_id and not is_admin_user(curr):
        raise HTTPException(status_code=403, detail={"status": 403, "error": "Access denied."})
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail={"status": 404, "error": "User not found."})
    return {
        "status": 200,
        "response": {
            "user_id": user["id"],
            "mobile": "" if str(user.get("mobile", "")).startswith("user:") else user.get("mobile", ""),
            "is_active": bool(user.get("is_active", 0)),
            "created_at": user["created_at"],
            "request_count": user["request_count"],
        },
    }


@router.get("/api/accounts/summary")
def account_summary_endpoint(request: Request):
    user = _require_session_user(request)
    summary = get_account_summary(user["id"])
    if summary is not None:
        summary["is_admin"] = is_admin_user(user)
    return {"status": 200, "response": summary}


def _safe_return_to(raw_url: str) -> str:
    val = (raw_url or "").strip()
    if not val:
        return ""
    try:
        parsed = urllib.parse.urlparse(val)
        host = (parsed.hostname or "").lower()
        if parsed.scheme in ("http", "https") and (host == "astroallapi.com" or host.endswith(".astroallapi.com")):
            return val
    except Exception:
        pass
    return ""


def _send_receipt_email_safe(invoice: dict, user: dict, base_url: str) -> bool:
    to_email = ((invoice or {}).get("billed_to_email") or user.get("email") or "").strip()
    if not to_email or not invoice:
        return False
    try:
        pdf_bytes = generate_invoice_pdf_bytes(invoice, user)
        recipient_name = (invoice.get("billed_to_name") or user.get("name") or "").strip()
        res = send_invoice_email(to_email, invoice, pdf_bytes, base_url=base_url, name=recipient_name)
        return bool(res.get("sent"))
    except Exception:
        return False


def _sync_billing_snapshot(user: dict, billing: Optional[BillingDetailsInput]) -> Dict[str, str]:
    raw_user_mobile = "" if str(user.get("mobile") or "").startswith("user:") else (user.get("mobile") or "")
    u_country_iso = (user.get("billing_country") or "IN").strip().upper() or "IN"
    try:
        u_country_name = get_country_address_rules(u_country_iso)["country_name"]
    except ValueError:
        u_country_name = u_country_iso
    if billing is None:
        return {
            "name": user.get("name") or "",
            "email": user.get("email") or "",
            "mobile": raw_user_mobile,
            "company_name": user.get("company_name") or "",
            "gstin": user.get("gstin") or "",
            "billing_address": user.get("billing_address") or "",
            "city": user.get("billing_city") or "",
            "state": user.get("billing_state") or "",
            "postal_code": user.get("billing_postal_code") or "",
            "country": u_country_name,
            "country_iso": u_country_iso,
        }
    mobile_raw = (billing.mobile or "").strip()
    if not mobile_raw:
        raise ValueError("Please enter a valid mobile number with country code for billing.")
    validated = validate_mobile_number(mobile_raw, country_iso=(billing.country_iso or "IN"))

    addr_val = validate_billing_address_fields(
        country_iso=(billing.billing_country or "IN"),
        state=billing.billing_state,
        postal_code=billing.billing_postal_code,
        city=billing.billing_city,
        street_address=billing.billing_address,
        require_street=True,
    )

    snap = {
        "name": (billing.name or user.get("name") or "").strip(),
        "email": (billing.email or user.get("email") or "").strip(),
        "mobile": validated["e164"],
        "company_name": (billing.company_name or "").strip(),
        "gstin": (billing.gstin or "").strip().upper(),
        "billing_address": addr_val["street_address"],
        "city": addr_val["city"],
        "state": addr_val["state_name"],
        "postal_code": addr_val["postal_code"],
        "country": addr_val["country_name"],
        "country_iso": addr_val["country_iso"],
    }
    if any(snap.values()):
        has_login_email = bool((user.get("email") or "").strip())
        update_user_profile(
            user["id"],
            name=snap["name"],
            email=snap["email"],
            company_name=snap["company_name"],
            gstin=snap["gstin"],
            billing_address=snap["billing_address"],
            mobile=snap["mobile"],
            country_iso=validated["country_iso"],
            billing_country=addr_val["country_iso"],
            billing_state=addr_val["state_name"],
            billing_postal_code=addr_val["postal_code"],
            billing_city=addr_val["city"],
            update_login_email=not has_login_email,
        )
    return snap


@router.get("/api/utils/phone-countries")
def list_phone_countries_endpoint():
    return {"status": 200, "response": list_phone_countries()}


@router.post("/api/utils/validate-phone")
def validate_phone_endpoint(body: PhoneValidateRequest):
    try:
        res = validate_mobile_number(body.mobile, country_iso=body.country_iso, dial_code=body.dial_code)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    return {"status": 200, "response": res}


@router.get("/api/utils/address-countries")
def list_address_countries_endpoint():
    return {"status": 200, "response": list_address_countries()}


@router.get("/api/utils/address-rules/{country_iso}")
def get_address_rules_endpoint(country_iso: str):
    try:
        rules = get_country_address_rules(country_iso)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    return {"status": 200, "response": rules}


@router.post("/api/utils/validate-address")
def validate_address_endpoint(body: AddressValidateRequest):
    try:
        res = validate_billing_address_fields(
            country_iso=body.country_iso,
            state=body.state,
            postal_code=body.postal_code,
            city=body.city,
            street_address=body.street_address,
            require_street=body.require_street,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    return {"status": 200, "response": res}


@router.post("/api/cart/intent")
def record_cart_intent_endpoint(body: CartIntentRequest, request: Request):
    user = _require_session_user(request)
    cart = record_cart_intent(
        user["id"],
        product_area=body.product_area,
        item_id=body.item_id,
        item_title=body.item_title,
        amount_inr=body.amount_inr,
        coupon_code=body.coupon_code,
    )
    return {"status": 200, "response": cart}


@router.post("/api/payments/preview-quote")
def preview_payment_quote_endpoint(body: QuotePreviewRequest, request: Request):
    user = _require_session_user(request)
    try:
        quote = prepare_payment_quote(
            user["id"],
            pack_id=body.pack_id,
            plan_id=body.plan_id,
            custom_amount_inr=body.custom_amount_inr,
            coupon_code=body.coupon_code,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    return {"status": 200, "response": quote}


@router.post("/api/accounts/recharge")
def account_recharge_endpoint(body: RechargeRequest, request: Request):
    user = _require_session_user(request)
    if not is_sandbox_recharge_allowed():
        raise HTTPException(
            status_code=403,
            detail={
                "status": 403,
                "error": "Direct sandbox recharge is disabled in live mode. Please complete payment via Razorpay checkout.",
            },
        )
    try:
        snap = _sync_billing_snapshot(user, body.billing_details)
        result = recharge_account(
            user["id"],
            pack_id=body.pack_id,
            plan_id=body.plan_id,
            custom_amount_inr=body.custom_amount_inr,
            coupon_code=body.coupon_code,
            payment_method=body.payment_method,
            billing_snapshot=snap,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    return {"status": 200, "response": result}


@router.post("/api/payments/create-order")
def create_payment_order_endpoint(body: CreateOrderRequest, request: Request):
    user = _require_session_user(request)
    if not is_razorpay_configured():
        raise HTTPException(
            status_code=503,
            detail={"status": 503, "error": "Razorpay keys are not configured on the server yet."},
        )
    try:
        snap = _sync_billing_snapshot(user, body.billing_details)
        quote = prepare_payment_quote(
            user["id"],
            pack_id=body.pack_id,
            plan_id=body.plan_id,
            custom_amount_inr=body.custom_amount_inr,
            coupon_code=body.coupon_code,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})

    amount_paise = int(round(quote["total_amount"] * 100))
    receipt_ref = f"astro_{user['id'][:8]}_{secrets.token_hex(4)}"
    safe_ret = _safe_return_to(body.return_to)

    try:
        rzp_order = create_razorpay_order(
            amount_paise=amount_paise,
            currency="INR",
            receipt=receipt_ref,
            notes={
                "user_id": user["id"],
                "email": snap.get("email") or user.get("email") or "",
                "contact": snap.get("mobile") or "",
                "country": snap.get("country") or "",
                "state": snap.get("state") or "",
                "postal_code": snap.get("postal_code") or "",
                "item_title": quote["item_title"],
                "pack_id": quote["pack_id"],
                "plan_id": quote["plan_id"],
                "coupon_code": quote.get("coupon_code") or "",
            },
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail={"status": 502, "error": str(exc)})

    save_payment_order(
        user["id"],
        gateway="razorpay",
        gateway_order_id=rzp_order["id"],
        quote=quote,
        return_to=safe_ret,
        billing_snapshot=snap,
    )
    cfg = get_razorpay_config()
    return {
        "status": 200,
        "response": {
            "key_id": cfg["key_id"],
            "order_id": rzp_order["id"],
            "amount": amount_paise,
            "currency": "INR",
            "name": "MeraRashifal Technologies (AstroAllAPI)",
            "description": quote["item_title"],
            "quote": {
                "original_subtotal": quote["original_subtotal"],
                "coupon_code": quote.get("coupon_code") or "",
                "discount_amount": quote.get("discount_amount") or 0.0,
                "subtotal": quote["subtotal"],
                "tax_rate": quote["tax_rate"],
                "tax_amount": quote["tax_amount"],
                "total_amount": quote["total_amount"],
                "credits": int(quote["credits_to_grant"]),
                "chat_credits": int(quote.get("chat_credits_to_grant") or 0),
                "product_scope": quote.get("product_scope") or "api",
            },
            "prefill": {
                "name": snap.get("company_name") or snap.get("name") or "",
                "email": snap.get("email") or user.get("email") or "",
                "contact": snap.get("mobile") or "",
            },
        },
    }


@router.post("/api/payments/verify")
def verify_payment_endpoint(body: VerifyPaymentRequest, request: Request):
    user = _require_session_user(request)
    if not verify_razorpay_checkout_signature(
        body.razorpay_order_id,
        body.razorpay_payment_id,
        body.razorpay_signature,
    ):
        raise HTTPException(
            status_code=400,
            detail={"status": 400, "error": "Payment signature verification failed. No credits were added."},
        )

    pay_details = fetch_razorpay_payment(body.razorpay_payment_id)
    pay_method = "Razorpay Online"
    if pay_details and pay_details.get("method"):
        pay_method = f"Razorpay ({str(pay_details['method']).upper()})"

    try:
        result = finalize_paid_order(
            gateway_order_id=body.razorpay_order_id,
            gateway_payment_id=body.razorpay_payment_id,
            payment_method=pay_method,
            expected_user_id=user["id"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})

    receipt_emailed = False
    if not result.get("already_processed") and result.get("invoice"):
        receipt_emailed = _send_receipt_email_safe(result["invoice"], result["user"], _base_url(request))

    return {
        "status": 200,
        "response": {
            "invoice": result["invoice"],
            "credit_balance": result["credit_balance"],
            "chat_credit_balance": result.get("chat_credit_balance", 0),
            "chat_credits_added": result.get("chat_credits_added", 0),
            "plan_id": result["plan_id"],
            "plan_expires_at": result["plan_expires_at"],
            "return_to": result.get("return_to") or "",
            "receipt_emailed": receipt_emailed,
        },
    }


def _unix_to_date_str(ts_val) -> Optional[str]:
    try:
        iv = int(ts_val or 0)
        if iv > 0:
            import datetime as _dt
            return _dt.datetime.utcfromtimestamp(iv).strftime("%Y-%m-%d")
    except Exception:
        pass
    return None


@router.post("/api/payments/create-subscription")
def create_subscription_endpoint(body: CreateSubscriptionRequest, request: Request):
    user = _require_session_user(request)
    if not is_razorpay_configured():
        raise HTTPException(
            status_code=503,
            detail={"status": 503, "error": "Razorpay keys are not configured on the server yet."},
        )
    plans = [p for p in list_billing_catalog(kind="plan", active_only=True) if p.get("id") == body.plan_id]
    if not plans:
        raise HTTPException(status_code=400, detail={"status": 400, "error": "Invalid or inactive subscription plan selected."})
    plan = plans[0]
    rzp_plan_id = (plan.get("razorpay_plan_id") or "").strip()
    if not rzp_plan_id:
        raise HTTPException(
            status_code=400,
            detail={
                "status": 400,
                "error": f"Monthly Auto-Pay is not configured yet for {plan['name']}. Switch to Prepaid mode or map its Razorpay Plan ID in /admin.",
            },
        )
    try:
        snap = _sync_billing_snapshot(user, body.billing_details)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})

    safe_ret = _safe_return_to(body.return_to)
    try:
        rzp_sub = create_razorpay_subscription(
            plan_id=rzp_plan_id,
            total_count=120,
            customer_notify=1,
            notes={
                "user_id": user["id"],
                "email": snap.get("email") or user.get("email") or "",
                "contact": snap.get("mobile") or "",
                "plan_id": plan["id"],
                "plan_name": plan["name"],
                "billing_mode": "autopay",
            },
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail={"status": 502, "error": str(exc)})

    save_user_subscription(
        user["id"],
        plan_id=plan["id"],
        razorpay_plan_id=rzp_plan_id,
        razorpay_subscription_id=rzp_sub["id"],
        status=rzp_sub.get("status") or "created",
        return_to=safe_ret,
        billing_snapshot=snap,
    )
    cfg = get_razorpay_config()
    return {
        "status": 200,
        "response": {
            "key_id": cfg["key_id"],
            "subscription_id": rzp_sub["id"],
            "razorpay_plan_id": rzp_plan_id,
            "plan_id": plan["id"],
            "name": "MeraRashifal Technologies (AstroAllAPI)",
            "description": f"{plan['name']} — Monthly Auto-Pay Subscription",
            "amount_inr": float(plan["price_inr"]),
            "prefill": {
                "name": snap.get("company_name") or snap.get("name") or "",
                "email": snap.get("email") or user.get("email") or "",
                "contact": snap.get("mobile") or "",
            },
        },
    }


@router.post("/api/payments/verify-subscription")
def verify_subscription_endpoint(body: VerifySubscriptionRequest, request: Request):
    user = _require_session_user(request)
    if not verify_razorpay_subscription_signature(
        body.razorpay_subscription_id,
        body.razorpay_payment_id,
        body.razorpay_signature,
    ):
        raise HTTPException(
            status_code=400,
            detail={"status": 400, "error": "Subscription signature verification failed. No credits were added."},
        )

    pay_details = fetch_razorpay_payment(body.razorpay_payment_id)
    pay_method = "Razorpay AutoPay"
    if pay_details and pay_details.get("method"):
        pay_method = f"Razorpay AutoPay ({str(pay_details['method']).upper()})"

    rzp_sub = fetch_razorpay_subscription(body.razorpay_subscription_id) or {}
    c_start = _unix_to_date_str(rzp_sub.get("current_start"))
    c_end = _unix_to_date_str(rzp_sub.get("current_end"))
    nxt = _unix_to_date_str(rzp_sub.get("charge_at"))

    try:
        result = finalize_subscription_charge(
            razorpay_subscription_id=body.razorpay_subscription_id,
            gateway_payment_id=body.razorpay_payment_id,
            payment_method=pay_method,
            expected_user_id=user["id"],
            cycle_start=c_start,
            cycle_end=c_end,
            next_charge_at=nxt,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})

    receipt_emailed = False
    if not result.get("already_processed") and result.get("invoice"):
        receipt_emailed = _send_receipt_email_safe(result["invoice"], result["user"], _base_url(request))

    return {
        "status": 200,
        "response": {
            "invoice": result["invoice"],
            "credit_balance": result["credit_balance"],
            "chat_credit_balance": result.get("chat_credit_balance", 0),
            "chat_credits_added": result.get("chat_credits_added", 0),
            "plan_id": result["plan_id"],
            "plan_expires_at": result["plan_expires_at"],
            "subscription": result.get("subscription"),
            "return_to": result.get("return_to") or "",
            "receipt_emailed": receipt_emailed,
        },
    }


@router.post("/api/payments/cancel-subscription")
def cancel_subscription_endpoint(body: CancelSubscriptionRequest, request: Request):
    user = _require_session_user(request)
    sub = get_user_subscription_by_rzp_id(body.razorpay_subscription_id)
    if not sub or sub["user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail={"status": 404, "error": "Subscription not found."})

    new_status = "active" if body.cancel_at_cycle_end else "cancelled"
    if is_razorpay_configured() and not body.razorpay_subscription_id.startswith("sub_mock_"):
        try:
            rzp_res = cancel_razorpay_subscription(
                body.razorpay_subscription_id,
                cancel_at_cycle_end=body.cancel_at_cycle_end,
            )
            new_status = rzp_res.get("status") or new_status
        except Exception as exc:
            raise HTTPException(status_code=502, detail={"status": 502, "error": str(exc)})

    updated = update_user_subscription_status(
        body.razorpay_subscription_id,
        status=new_status,
        cancel_at_cycle_end=body.cancel_at_cycle_end,
    )
    return {"status": 200, "response": {"subscription": updated}}


@router.post("/api/payments/webhook")
async def razorpay_webhook_endpoint(request: Request):
    raw_body = await request.body()
    sig = request.headers.get("x-razorpay-signature", "")
    if not verify_razorpay_webhook_signature(raw_body, sig):
        raise HTTPException(status_code=400, detail={"status": 400, "error": "Invalid webhook signature."})

    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail={"status": 400, "error": "Invalid webhook payload."})

    event = payload.get("event", "")
    pl = payload.get("payload") or {}
    if event in ("payment.captured", "order.paid"):
        pay_ent = pl.get("payment", {}).get("entity", {}) or {}
        ord_ent = pl.get("order", {}).get("entity", {}) or {}
        order_id = pay_ent.get("order_id") or ord_ent.get("id") or ""
        payment_id = pay_ent.get("id") or ""
        method = pay_ent.get("method") or "online"
        if order_id and payment_id:
            try:
                res = finalize_paid_order(
                    gateway_order_id=order_id,
                    gateway_payment_id=payment_id,
                    payment_method=f"Razorpay ({str(method).upper()})",
                )
                if not res.get("already_processed") and res.get("invoice"):
                    _send_receipt_email_safe(res["invoice"], res["user"], _base_url(request))
            except ValueError:
                pass
    elif event == "subscription.charged":
        sub_ent = pl.get("subscription", {}).get("entity", {}) or {}
        pay_ent = pl.get("payment", {}).get("entity", {}) or {}
        sub_id = sub_ent.get("id") or ""
        payment_id = pay_ent.get("id") or ""
        method = pay_ent.get("method") or "autopay"
        if sub_id and payment_id:
            try:
                res = finalize_subscription_charge(
                    razorpay_subscription_id=sub_id,
                    gateway_payment_id=payment_id,
                    payment_method=f"Razorpay AutoPay ({str(method).upper()})",
                    cycle_start=_unix_to_date_str(sub_ent.get("current_start")),
                    cycle_end=_unix_to_date_str(sub_ent.get("current_end")),
                    next_charge_at=_unix_to_date_str(sub_ent.get("charge_at")),
                )
                if not res.get("already_processed") and res.get("invoice"):
                    _send_receipt_email_safe(res["invoice"], res["user"], _base_url(request))
            except ValueError:
                pass
    elif event in ("subscription.authenticated", "subscription.activated", "subscription.pending", "subscription.halted", "subscription.cancelled", "subscription.completed", "subscription.expired"):
        sub_ent = pl.get("subscription", {}).get("entity", {}) or {}
        sub_id = sub_ent.get("id") or ""
        if sub_id:
            update_user_subscription_status(
                sub_id,
                status=sub_ent.get("status") or event.split(".", 1)[-1],
                current_start=_unix_to_date_str(sub_ent.get("current_start")),
                current_end=_unix_to_date_str(sub_ent.get("current_end")),
                next_charge_at=_unix_to_date_str(sub_ent.get("charge_at")),
            )
    return {"status": "ok"}


@router.post("/api/accounts/regenerate-key")
def account_regenerate_key_endpoint(request: Request):
    user = _require_session_user(request)
    new_key = regenerate_api_key(user["id"])
    if not new_key:
        raise HTTPException(status_code=500, detail={"status": 500, "error": "Failed to regenerate key."})
    return {"status": 200, "response": {"api_key": new_key}}


@router.post("/api/accounts/profile")
def account_profile_endpoint(body: ProfileUpdateRequest, request: Request):
    user = _require_session_user(request)
    try:
        updated = update_user_profile(
            user["id"],
            body.name,
            body.email,
            body.company_name,
            body.gstin,
            body.billing_address,
            mobile=body.mobile,
            country_iso=body.country_iso,
            billing_country=body.billing_country,
            billing_state=body.billing_state,
            billing_postal_code=body.billing_postal_code,
            billing_city=body.billing_city,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    if updated:
        updated.pop("password_hash", None)
    return {"status": 200, "response": updated}


class PdfBrandingRequest(BaseModel):
    company_name: str = ""
    tagline: str = ""
    logo_url: str = ""
    website: str = ""
    email: str = ""
    phone: str = ""
    address: str = ""
    footer_text: str = ""
    bg_color: str = "#FFFFFF"
    card_bg_color: str = "#F8F9FA"
    header_color: str = "#1B365D"
    header_text_color: str = "#FFFFFF"
    accent_color: str = "#B8860B"
    text_color: str = "#2C3E50"
    header_font: str = "Helvetica"
    text_font: str = "Helvetica"


@router.get("/api/accounts/pdf-branding")
def account_get_pdf_branding_endpoint(request: Request):
    user = _require_session_user(request)
    branding = get_user_pdf_branding(user["id"])
    return {
        "status": 200,
        "response": {
            "branding": branding,
            "fonts": [{"id": k, "label": v["label"]} for k, v in FONT_MAP.items()],
            "presets": THEME_PRESETS,
        },
    }


@router.post("/api/accounts/pdf-branding")
def account_save_pdf_branding_endpoint(body: PdfBrandingRequest, request: Request):
    user = _require_session_user(request)
    saved = save_user_pdf_branding(user["id"], body.model_dump())
    return {"status": 200, "response": {"branding": saved}}


class PdfLogoUploadRequest(BaseModel):
    data_url: str


@router.post("/api/accounts/pdf-branding/logo")
def account_upload_pdf_logo_endpoint(body: PdfLogoUploadRequest, request: Request):
    user = _require_session_user(request)
    raw = (body.data_url or "").strip()
    if "," in raw and raw.startswith("data:"):
        raw = raw.split(",", 1)[1]
    try:
        raw_bytes = base64.b64decode(raw, validate=True)
        rel_path = save_uploaded_brand_logo(user["id"], raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    except Exception:
        raise HTTPException(status_code=400, detail={"status": 400, "error": "Invalid base64 image payload."})
    saved = save_user_pdf_branding(user["id"], {"logo_path": rel_path})
    return {"status": 200, "response": {"logo_path": rel_path, "branding": saved}}


@router.delete("/api/accounts/pdf-branding/logo")
def account_delete_pdf_logo_endpoint(request: Request):
    user = _require_session_user(request)
    delete_uploaded_brand_logo(user["id"])
    saved = save_user_pdf_branding(user["id"], {"logo_path": ""})
    return {"status": 200, "response": {"branding": saved}}


@router.post("/api/contact")
def contact_submit_endpoint(body: ContactFormRequest, request: Request):
    _enforce_pub_limit(request, "contact", 5, 60)
    if not body.name.strip() or "@" not in body.email or not body.message.strip():
        raise HTTPException(status_code=400, detail={"status": 400, "error": "Please fill in your name, valid email, and message."})
    msg_id = save_contact_message(body.name, body.email, body.phone, body.subject, body.message)
    ticket_id = f"TKT-{msg_id:05d}"
    mail_status = send_contact_inquiry_emails(
        ticket_id=ticket_id,
        name=body.name.strip(),
        email=body.email.strip(),
        phone=(body.phone or "").strip(),
        subject=(body.subject or "").strip() or "General Inquiry",
        message=body.message.strip(),
        base_url=_base_url(request),
    )
    return {
        "status": 200,
        "response": {
            "ticket_id": ticket_id,
            "support_email_sent": bool((mail_status.get("support") or {}).get("sent")),
            "ack_email_sent": bool((mail_status.get("acknowledgement") or {}).get("sent")),
            "message": "Thank you for reaching out! Our team will respond within 1 business day.",
        },
    }


# ─── DPDP Act 2023 Compliance Endpoints (Sections 5, 6, 11, 12, 13, 14) ─────

@router.get("/api/dpdp/status")
def dpdp_status_endpoint(request: Request):
    user = _require_session_user(request)
    state = get_user_consent_state(user["id"])
    state["grievances"] = list_user_grievances(user["id"])
    return {"status": 200, "response": state}


@router.get("/api/dpdp/my-data")
def dpdp_access_summary_endpoint(request: Request):
    user = _require_session_user(request)
    return {"status": 200, "response": export_user_dpdp_bundle(user["id"])}


@router.get("/api/dpdp/export-json")
def dpdp_export_download_endpoint(request: Request):
    user = _require_session_user(request)
    bundle = export_user_dpdp_bundle(user["id"])
    return Response(
        content=json.dumps(bundle, indent=2, ensure_ascii=False),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="astroallapi-dpdp-data-export.json"'},
    )


@router.post("/api/dpdp/consent/update")
def dpdp_consent_update_endpoint(body: DPDPNoticeConsentUpdate, request: Request):
    user = _require_session_user(request)
    pkey = (body.purpose_key or "").strip()
    action = (body.action or "").strip().upper()
    if pkey != "recovery_and_product_updates" and action == "WITHDRAWN":
        raise HTTPException(
            status_code=400,
            detail={
                "status": 400,
                "error": "Core authentication/billing/ephemeris processing is necessary to operate the API service. To withdraw all consent and close your account, use the Right to Erasure control below.",
            },
        )
    client_ip = (request.headers.get("x-real-ip") or (request.client.host if request.client else ""))[:64]
    ua = request.headers.get("user-agent") or ""
    try:
        res = record_dpdp_consent(
            user["id"],
            user.get("email", ""),
            pkey,
            action=action,
            source="accounts_dpdp_portal",
            ip_address=client_ip,
            user_agent=ua,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    return {"status": 200, "response": res}


@router.post("/api/dpdp/nominee")
def dpdp_nominee_endpoint(body: DPDPNomineeRequest, request: Request):
    user = _require_session_user(request)
    try:
        nom = update_user_nominee(user["id"], body.name, body.email, body.relation)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    return {"status": 200, "response": {"nominee": nom, "message": "DPDP Section 14 nominee saved."}}


@router.post("/api/dpdp/grievance")
def dpdp_submit_grievance_endpoint(body: DPDPGrievanceRequest, request: Request):
    _enforce_pub_limit(request, "dpdp_grievance", 5, 60)
    token = request.cookies.get(SESSION_COOKIE)
    sess_user = get_user_by_session(token) if token else None
    r_name = (body.requester_name or (sess_user.get("name") if sess_user else "") or "Data Principal").strip()
    r_email = (body.requester_email or (sess_user.get("email") if sess_user else "")).strip()
    try:
        ticket = submit_grievance(
            requester_name=r_name,
            requester_email=r_email,
            category=body.category,
            subject=body.subject,
            details=body.details,
            user_id=sess_user["id"] if sess_user else "",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    mail_status = send_dpdp_grievance_emails(
        ticket=ticket,
        officer=GRIEVANCE_OFFICER,
        base_url=_base_url(request),
    )
    return {
        "status": 200,
        "response": {
            "ticket": ticket,
            "grievance_officer": GRIEVANCE_OFFICER,
            "support_email_sent": bool((mail_status.get("support") or {}).get("sent")),
            "ack_email_sent": bool((mail_status.get("acknowledgement") or {}).get("sent")),
            "message": f"Grievance registered ({ticket['ticket_no']}). {GRIEVANCE_OFFICER['response_sla']}",
        },
    }


@router.post("/api/dpdp/erase-account")
def dpdp_erase_account_endpoint(body: DPDPEraseAccountRequest, request: Request, response: Response):
    user = _require_session_user(request)
    if (body.confirm_text or "").strip().upper() != "DELETE MY ACCOUNT":
        raise HTTPException(
            status_code=400,
            detail={"status": 400, "error": "Please type exactly DELETE MY ACCOUNT to confirm permanent DPDP erasure."},
        )
    try:
        res = erase_user_account_dpdp(user["id"], requested_by="self_dpdp_portal")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    _clear_session_cookie(response, request)
    return {"status": 200, "response": res}
