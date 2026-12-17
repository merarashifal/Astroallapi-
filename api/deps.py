import hmac
import os
from fastapi import Header, Query, HTTPException, Request, status
from typing import Optional
from core.auth_db import get_user_by_key, is_admin_user
from core.credit_pricing import get_endpoint_credit_cost
from core.pricing_engine import check_user_service_balance, classify_api_path_service
from core.rate_limiter import check_and_consume_rate_limit


def _is_env_system_key(candidate: str) -> bool:
    """Checks internal service keys strictly from server environment variable ASTRO_SYSTEM_KEYS."""
    raw = os.getenv("ASTRO_SYSTEM_KEYS", "").strip()
    if not raw or not candidate:
        return False
    for allowed in raw.split(","):
        tok = allowed.strip()
        if tok and hmac.compare_digest(candidate, tok):
            return True
    return False


def verify_api_key(
    request: Request,
    x_api_key: Optional[str] = Header(None, alias="x-api-key"),
    api_key: Optional[str] = Query(None, alias="api_key"),
):
    key = x_api_key or api_key
    if not key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "status": 401,
                "error": "API Key is required. Pass 'api_key' query parameter or 'x-api-key' header. Sign in at https://astroallapi.com/login to get your secret key.",
            },
        )

    # 1. Check env-configured internal system keys (no hardcoded keys in source)
    if _is_env_system_key(key):
        request.state.api_user_id = None
        request.state.api_key = key
        request.state.required_credits = 0.0
        request.state.rate_limit_headers = {
            "X-RateLimit-Plan": "system",
            "X-RateLimit-Limit": "unlimited",
            "X-RateLimit-Remaining": "unlimited",
            "X-RateLimit-Reset": "0",
            "X-Credits-Cost": "0",
        }
        return key

    # 2. Check registered user keys in database
    user = get_user_by_key(key)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "status": 401,
                "error": "Invalid API key. Please register at https://astroallapi.com/login to get your secret key.",
            },
        )

    # 3. Check if user account is active (verified)
    if not user.get("is_active"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "status": 401,
                "error": "Your API key is currently inactive. Please verify your email or check your account at https://astroallapi.com/login.",
            },
        )

    # 4. Check credit balance & service cap/scope against this endpoint's configured credit cost (admins exempt)
    is_unlimited_admin = is_admin_user(user)
    required_credits = 0.0 if is_unlimited_admin else get_endpoint_credit_cost(request.url.path)
    user_bal = float(user.get("credit_balance") or 0.0)
    if not is_unlimited_admin:
        svc_key = classify_api_path_service(request.url.path)
        elig = check_user_service_balance(user["id"], svc_key, required_credits)
        if not elig.get("allowed"):
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "status": 402,
                    "code": elig.get("reason") or "INSUFFICIENT_CREDITS",
                    "error": elig.get("error") or (
                        f"Insufficient API credits for this endpoint. Recharge your wallet at https://astroallapi.com/pricing."
                    ),
                    "required_credits": required_credits,
                    "credit_balance": elig.get("balance", user_bal),
                    "usable_credits": elig.get("usable_credits", 0),
                },
            )

    # 5. Per-plan / per-user sliding-window rate limit check (admins are exempt)
    if is_unlimited_admin:
        request.state.rate_limit_headers = {
            "X-RateLimit-Plan": "admin_unlimited",
            "X-RateLimit-Limit": "unlimited",
            "X-RateLimit-Remaining": "unlimited",
            "X-RateLimit-Reset": "0",
            "X-Credits-Cost": "0",
        }
    else:
        rl = check_and_consume_rate_limit(key, user, request.url.path)
        hdrs = dict(rl["headers"])
        hdrs["X-Credits-Cost"] = str(int(required_credits) if required_credits.is_integer() else required_credits)
        request.state.rate_limit_headers = hdrs
        if not rl["allowed"]:
            request.state.api_user_id = user["id"]
            request.state.api_key = key
            request.state.api_is_admin = False
            request.state.required_credits = 0.0
            ltype = rl["limit_type"]
            lval = rl["limit_value"]
            retry_s = rl["retry_after"]
            if rl.get("global_stop"):
                err_code = "server_capacity_guard"
                if ltype == "global_pdf_rpm":
                    msg_txt = f"Server PDF capacity guard reached ({lval} PDF/min server-wide). Zero credits were deducted. Retry in {retry_s}s."
                elif ltype == "global_burst_rps":
                    msg_txt = f"Server burst capacity guard reached ({lval} req/sec server-wide). Zero credits were deducted. Retry in {retry_s}s."
                else:
                    msg_txt = f"Server throughput guard reached ({lval} req/min server-wide). Zero credits were deducted. Retry in {retry_s}s."
            else:
                err_code = "rate_limit_exceeded"
                if ltype == "burst_rps":
                    scope_msg = f"per-second burst limit ({lval} req/sec)"
                elif ltype == "pdf_rpm":
                    scope_msg = f"PDF rendering limit ({lval} PDF/min)"
                else:
                    scope_msg = f"rate limit ({lval} req/min)"
                msg_txt = (
                    f"Rate limit exceeded: {rl['plan_name']} allows {scope_msg}. "
                    f"Zero credits were deducted. Retry in {retry_s}s or upgrade at https://astroallapi.com/pricing."
                )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                headers=hdrs,
                detail={
                    "status": 429,
                    "error": err_code,
                    "limit_type": ltype,
                    "plan": rl["plan_id"],
                    "plan_name": rl["plan_name"],
                    "limit_rpm": rl["rate_limit_rpm"],
                    "limit_value": lval,
                    "remaining": 0,
                    "retry_after_seconds": retry_s,
                    "upgrade_url": "https://astroallapi.com/pricing",
                    "message": msg_txt,
                },
            )

    # 6. Attach user metadata for single-transaction post-request metering & request_count
    request.state.api_user_id = user["id"]
    request.state.api_key = key
    request.state.api_is_admin = is_unlimited_admin
    request.state.required_credits = required_credits
    return key
