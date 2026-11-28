from fastapi import Header, Query, HTTPException, status
from typing import Optional

VALID_API_KEYS = {
    "dev_secret_key_123",
    "8d9d828d-3f9b-531a-a640-88c00469c300",  # Compatibility with current VedicAstroAPI key in MeraRashifal
    "06b49eb1-a150-51a2-9374-11bd5aeb4d37",  # Tarot & Western testing key
    "merarashifal_master_key"
}

def verify_api_key(
    x_api_key: Optional[str] = Header(None, alias="x-api-key"),
    api_key: Optional[str] = Query(None, alias="api_key")
):
    key = x_api_key or api_key
    if not key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"status": 401, "error": "API Key is required. Please provide a valid 'api_key' query parameter or 'x-api-key' header."}
        )
    if key not in VALID_API_KEYS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"status": 401, "error": "Invalid API key or subscription expired. Please verify your API credentials."}
        )
    return key
