from fastapi import Header, Query, HTTPException, Request, status
from typing import Optional
from core.auth_db import get_user_by_key, increment_request_count, is_admin_user
from core.credit_pricing import get_endpoint_credit_cost
from core.rate_limiter import check_and_consume_rate_limit

# Hardcoded master/system keys for internal services (e.g., MeraRashifal WordPress)
SYSTEM_KEYS = {
    "8d9d828d-3f9b-531a-a640-88c00469c300",  # Compatibility with current VedicAstroAPI key in MeraRashifal
    "06b49eb1-a150-51a2-9374-11bd5aeb4d37",  # Tarot & Western testing key
    "merarashifal_master_key",               # Internal master key
}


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

    # 1. Fast check for internal system keys
    if key in SYSTEM_KEYS:
        request.state.api_user_id = None
        request.state.api_key = key
        request.state.rate_limit_headers = {
            "X-RateLimit-Plan": "system",
            "X-RateLimit-Limit": "unlimited",
            "X-RateLimit-Remaining": "unlimited",
            "X-RateLimit-Reset": "0",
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

    # 4. Check credit balance against this endpoint's configured credit cost (verified admins are exempt)
    is_unlimited_admin = is_admin_user(user)
    required_credits = 0.0 if is_unlimited_admin else get_endpoint_credit_cost(request.url.path)
    user_bal = float(user.get("credit_balance") or 0.0)
    if not is_unlimited_admin and ((required_credits > 0 and user_bal < required_credits) or (required_credits <= 0 and user_bal < 0)):
        cost_str = str(int(required_credits) if required_credits.is_integer() else required_credits)
        bal_str = str(int(user_bal) if user_bal.is_integer() else round(user_bal, 2))
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "status": 402,
                "error": (
                    f"Insufficient API credits. This endpoint requires {cost_str} credits "
                    f"(current balance: {bal_str}). Recharge your wallet at https://astroallapi.com/accounts."
                ),
                "required_credits": required_credits,
                "credit_balance": user_bal,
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
            if ltype == "burst_rps":
                scope_msg = f"per-second burst limit ({lval} req/sec)"
            elif ltype == "pdf_rpm":
                scope_msg = f"PDF rendering limit ({lval} PDF/min)"
            else:
                scope_msg = f"rate limit ({lval} req/min)"
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                headers=hdrs,
                detail={
                    "status": 429,
                    "error": "rate_limit_exceeded",
                    "limit_type": ltype,
                    "plan": rl["plan_id"],
                    "plan_name": rl["plan_name"],
                    "limit_rpm": rl["rate_limit_rpm"],
                    "limit_value": lval,
                    "remaining": 0,
                    "retry_after_seconds": retry_s,
                    "upgrade_url": "https://astroallapi.com/pricing",
                    "message": (
                        f"Rate limit exceeded: {rl['plan_name']} allows {scope_msg}. "
                        f"Zero credits were deducted. Retry in {retry_s}s or upgrade at https://astroallapi.com/pricing."
                    ),
                },
            )

    # 6. Track request count and attach user metadata for usage metering middleware
    increment_request_count(key)
    request.state.api_user_id = user["id"]
    request.state.api_key = key
    request.state.api_is_admin = is_unlimited_admin
    request.state.required_credits = required_credits
    return key
