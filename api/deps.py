from fastapi import Header, Query, HTTPException, status
from typing import Optional
from core.auth_db import get_user_by_key, increment_request_count

# Hardcoded master/system keys for internal services (e.g., MeraRashifal WordPress)
SYSTEM_KEYS = {
    "8d9d828d-3f9b-531a-a640-88c00469c300",  # Compatibility with current VedicAstroAPI key in MeraRashifal
    "06b49eb1-a150-51a2-9374-11bd5aeb4d37",  # Tarot & Western testing key
    "merarashifal_master_key",               # Internal master key
}

def verify_api_key(
    x_api_key: Optional[str] = Header(None, alias="x-api-key"),
    api_key: Optional[str] = Query(None, alias="api_key")
):
    key = x_api_key or api_key
    if not key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "status": 401,
                "error": "API Key is required. Pass 'api_key' query parameter or 'x-api-key' header. Register at https://astroallapi.com/login to get your secret key."
            }
        )
    
    # 1. Fast check for internal system keys
    if key in SYSTEM_KEYS:
        return key

    # 2. Check registered user keys in database
    user = get_user_by_key(key)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "status": 401,
                "error": "Invalid API key. Please register at https://astroallapi.com/login to get your secret key."
            }
        )
    
    # 3. Check if user is currently active (logged in)
    if not user.get("is_active"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "status": 401,
                "error": "Your API key is currently inactive because you are logged out. Please log in at https://astroallapi.com/login to activate your key."
            }
        )
    
    # 4. Track request count
    increment_request_count(key)
    return key
