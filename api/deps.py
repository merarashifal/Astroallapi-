from fastapi import Header, Query, HTTPException, Request, status
from typing import Optional
from core.auth_db import get_user_by_key, increment_request_count, is_admin_user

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

    # 4. Check credit balance (verified admin accounts have unlimited API hits by default)
    is_unlimited_admin = is_admin_user(user)
    if not is_unlimited_admin and float(user.get("credit_balance") or 0.0) <= 0.0:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "status": 402,
                "error": "Insufficient API credits. Please recharge your wallet or upgrade your plan at https://astroallapi.com/accounts.",
            },
        )

    # 5. Track request count and attach user metadata for usage metering middleware
    increment_request_count(key)
    request.state.api_user_id = user["id"]
    request.state.api_key = key
    request.state.api_is_admin = is_unlimited_admin
    return key
