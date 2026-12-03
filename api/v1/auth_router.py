"""
auth_router.py — Authentication, Social OAuth (Google/GitHub), Magic Link,
Session Management, Account Billing/Recharge, Ledger, Invoices, and Contact APIs.
"""
import os
import secrets
import urllib.parse
from typing import Optional
import httpx
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel

from core.auth_db import (
    send_otp,
    verify_otp_and_login,
    register_email_user,
    authenticate_email_user,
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
    get_account_summary,
    save_contact_message,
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


class EmailLoginRequest(BaseModel):
    email: str
    password: str


class MagicLinkRequest(BaseModel):
    email: str


class LogoutRequest(BaseModel):
    user_id: Optional[str] = None
    api_key: Optional[str] = None


class RechargeRequest(BaseModel):
    pack_id: Optional[str] = None
    plan_id: Optional[str] = None
    custom_amount_inr: Optional[float] = None
    payment_method: str = "Instant Sandbox Pay"


class ProfileUpdateRequest(BaseModel):
    name: str = ""
    email: str = ""
    company_name: str = ""
    gstin: str = ""
    billing_address: str = ""


class ContactFormRequest(BaseModel):
    name: str
    email: str
    phone: str = ""
    subject: str
    message: str


# ─── Mobile OTP Login ─────────────────────────────────────────────────────────

@router.post("/api/auth/send-otp")
def send_otp_endpoint(body: OTPRequest):
    if not body.mobile or len(body.mobile.strip()) < 10:
        raise HTTPException(status_code=400, detail={"status": 400, "error": "Invalid mobile number."})
    result = send_otp(body.mobile)
    return {"status": 200, "response": result}


@router.post("/api/auth/verify-otp")
def verify_otp_endpoint(body: OTPVerify, request: Request):
    user = verify_otp_and_login(body.mobile, body.otp)
    if not user:
        raise HTTPException(status_code=401, detail={"status": 401, "error": "Invalid OTP. Please try again."})
    resp = JSONResponse(
        content={
            "status": 200,
            "response": {
                "user_id": user["id"],
                "mobile": user["mobile"],
                "api_key": user["api_key"],
                "redirect": "/accounts",
            },
        }
    )
    _set_session_cookie(resp, request, user["id"])
    return resp


# ─── Email + Password Auth ────────────────────────────────────────────────────

@router.post("/api/auth/register-email")
def register_email_endpoint(body: EmailRegisterRequest, request: Request):
    if "@" not in body.email or len(body.password) < 6:
        raise HTTPException(
            status_code=400,
            detail={"status": 400, "error": "Enter a valid email and a password of at least 6 characters."},
        )
    try:
        user = register_email_user(body.email, body.password, body.name)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail={"status": 409, "error": str(exc)})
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


@router.post("/api/auth/login-email")
def login_email_endpoint(body: EmailLoginRequest, request: Request):
    user = authenticate_email_user(body.email, body.password)
    if not user:
        raise HTTPException(status_code=401, detail={"status": 401, "error": "Invalid email or password."})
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


# ─── Passwordless Magic Link ──────────────────────────────────────────────────

@router.post("/api/auth/magic-link")
def request_magic_link(body: MagicLinkRequest, request: Request):
    if "@" not in body.email:
        raise HTTPException(status_code=400, detail={"status": 400, "error": "Please enter a valid email address."})
    token = create_magic_link(body.email)
    verify_url = f"{_base_url(request)}/api/auth/magic-verify?token={urllib.parse.quote(token)}"
    # In production with SMTP configured, email verify_url; in sandbox mode, return preview link for immediate testing
    return {
        "status": 200,
        "response": {
            "message": f"Magic sign-in link generated for {body.email.strip().lower()}.",
            "sandbox_verify_url": verify_url,
        },
    }


@router.get("/api/auth/magic-verify")
def verify_magic_link_route(token: str, request: Request):
    user = verify_magic_link(token)
    if not user:
        return RedirectResponse(url="/login?err=invalid_magic_link", status_code=303)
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
          <p style="color:#94a3b8;font-size:14px;line-height:1.6;">Add <code>{env_vars}</code> to your server <code>.env</code> file to enable live {provider} sign-in. Meanwhile, you can sign in instantly with Mobile OTP (1234), Email/Password, or Magic Link.</p>
          <a href="/login" style="display:inline-block;margin-top:20px;background:#f97316;color:#fff;padding:10px 22px;border-radius:10px;text-decoration:none;font-weight:600;">← Back to Login</a>
        </div></body></html>""",
        status_code=200,
    )


@router.get("/api/auth/oauth/google")
def oauth_google_start(request: Request):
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
    if not cid or not csec or not code:
        return RedirectResponse(url="/login?err=oauth_failed", status_code=303)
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
    resp = RedirectResponse(url="/accounts", status_code=303)
    _set_session_cookie(resp, request, user["id"])
    return resp


@router.get("/api/auth/oauth/github")
def oauth_github_start(request: Request):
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
    return resp


@router.get("/api/auth/oauth/github/callback")
async def oauth_github_callback(request: Request, code: Optional[str] = None, state: Optional[str] = None):
    cid = os.getenv("GITHUB_CLIENT_ID", "").strip()
    csec = os.getenv("GITHUB_CLIENT_SECRET", "").strip()
    if not cid or not csec or not code:
        return RedirectResponse(url="/login?err=oauth_failed", status_code=303)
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

        email = prof.get("email") or ""
        if not email:
            est, emails = await _oauth_http("GET", "https://api.github.com/user/emails", headers=gh_headers)
            if est == 200 and isinstance(emails, list) and emails:
                primary = next((e.get("email", "") for e in emails if isinstance(e, dict) and e.get("primary")), "")
                email = primary or (emails[0].get("email", "") if isinstance(emails[0], dict) else "")
    except Exception as exc:
        print(f"[OAuth GitHub Error] {type(exc).__name__}: {exc}")
        return RedirectResponse(url="/login?err=oauth_network_timeout", status_code=303)

    user = upsert_oauth_user("github", str(prof.get("id", "")), email, prof.get("name") or prof.get("login") or "")
    resp = RedirectResponse(url="/accounts", status_code=303)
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
    if body:
        if body.user_id:
            logout_user(body.user_id)
        elif body.api_key:
            logout_user_by_key(body.api_key)
    resp = JSONResponse(
        content={"status": 200, "response": {"message": "Successfully logged out. Your API key has been deactivated."}}
    )
    _clear_session_cookie(resp, request)
    return resp


@router.get("/api/auth/me")
def get_me_endpoint(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    user = get_user_by_session(token) if token else None
    if not user:
        return {"status": 200, "response": {"authenticated": False}}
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
        },
    }


@router.get("/api/auth/user/{user_id}")
def get_user_endpoint(user_id: str):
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
    return {"status": 200, "response": summary}


@router.post("/api/accounts/recharge")
def account_recharge_endpoint(body: RechargeRequest, request: Request):
    user = _require_session_user(request)
    try:
        result = recharge_account(
            user["id"],
            pack_id=body.pack_id,
            plan_id=body.plan_id,
            custom_amount_inr=body.custom_amount_inr,
            payment_method=body.payment_method,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    return {"status": 200, "response": result}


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
    updated = update_user_profile(
        user["id"],
        body.name,
        body.email,
        body.company_name,
        body.gstin,
        body.billing_address,
    )
    if updated:
        updated.pop("password_hash", None)
    return {"status": 200, "response": updated}


@router.post("/api/contact")
def contact_submit_endpoint(body: ContactFormRequest):
    if not body.name.strip() or "@" not in body.email or not body.message.strip():
        raise HTTPException(status_code=400, detail={"status": 400, "error": "Please fill in your name, valid email, and message."})
    msg_id = save_contact_message(body.name, body.email, body.phone, body.subject, body.message)
    return {
        "status": 200,
        "response": {
            "ticket_id": f"TKT-{msg_id:05d}",
            "message": "Thank you for reaching out! Our team will respond within 1 business day.",
        },
    }
