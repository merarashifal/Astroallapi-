"""
auth_router.py — Authentication endpoints for AstroAllAPI.
Supports mobile number + default OTP (1234) login/registration and logout.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from core.auth_db import (
    send_otp,
    verify_otp_and_login,
    logout_user,
    logout_user_by_key,
    get_user_by_id,
)

router = APIRouter(tags=["Authentication"])


class OTPRequest(BaseModel):
    mobile: str


class OTPVerify(BaseModel):
    mobile: str
    otp: str


class LogoutRequest(BaseModel):
    user_id: Optional[str] = None
    api_key: Optional[str] = None


@router.post("/api/auth/send-otp")
def send_otp_endpoint(body: OTPRequest):
    if not body.mobile or len(body.mobile.strip()) < 10:
        raise HTTPException(status_code=400, detail={"status": 400, "error": "Invalid mobile number."})
    result = send_otp(body.mobile)
    return {"status": 200, "response": result}


@router.post("/api/auth/verify-otp")
def verify_otp_endpoint(body: OTPVerify):
    user = verify_otp_and_login(body.mobile, body.otp)
    if not user:
        raise HTTPException(status_code=401, detail={"status": 401, "error": "Invalid OTP. Please check and try again."})
    return {
        "status": 200,
        "response": {
            "user_id": user["id"],
            "mobile": user["mobile"],
            "api_key": user["api_key"],
            "redirect": f"/account/{user['id']}"
        }
    }


@router.post("/api/auth/logout")
def logout_endpoint(body: LogoutRequest):
    if body.user_id:
        logout_user(body.user_id)
    elif body.api_key:
        logout_user_by_key(body.api_key)
    return {
        "status": 200,
        "response": {
            "message": "Successfully logged out. Your API key has been deactivated."
        }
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
            "mobile": user["mobile"],
            "is_active": bool(user.get("is_active", 0)),
            "created_at": user["created_at"],
            "request_count": user["request_count"]
        }
    }
