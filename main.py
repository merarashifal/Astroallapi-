import json
import os
import uvicorn
from typing import Optional
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse, Response, RedirectResponse
from starlette.concurrency import run_in_threadpool
from api.v1.router import router as v1_router
from api.v1.auth_router import router as auth_router
from core.portal_catalog import PORTAL_DATA
from core.portal_builder import build_full_portal_catalog
from core.translator import translate_payload
from core.auth_db import init_db, get_user_by_id, logout_user

# Initialize user authentication database on startup
init_db()

app = FastAPI(
    title="MeraRashifal Universal In-House Vedic Astrology API",
    description="High-performance, standalone, platform-agnostic astronomical & Vedic calculation engine powered by Swiss Ephemeris and NASA JPL DE431 data.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for universal cross-platform access (Web, Flutter Mobile, Laravel, React)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def i18n_translation_middleware(request: Request, call_next):
    response = await call_next(request)
    lang = (request.query_params.get("lang") or "en").lower().strip()
    if lang in ("", "en", "english"):
        return response

    path = request.url.path
    skip_exact = {
        "/", "/api", "/portal", "/developer", "/docs/portal", "/docs", 
        "/redoc", "/openapi.json", "/api/portal-catalog", "/health", "/login", "/logout"
    }
    if path in skip_exact or path.startswith("/reports") or path.startswith("/static/") or path.startswith("/account/") or path.startswith("/api/auth/"):
        return response

    content_type = response.headers.get("content-type", "")
    if "application/json" not in content_type or response.status_code != 200:
        return response

    body_bytes = b""
    async for chunk in response.body_iterator:
        body_bytes += chunk

    try:
        data = json.loads(body_bytes.decode("utf-8"))
        if isinstance(data, dict) and "response" in data:
            data["response"] = await run_in_threadpool(translate_payload, data["response"], lang)
        else:
            data = await run_in_threadpool(translate_payload, data, lang)
        new_headers = {k: v for k, v in response.headers.items() if k.lower() not in ("content-length", "content-encoding")}
        new_headers["x-translated-lang"] = lang
        return JSONResponse(content=data, status_code=response.status_code, headers=new_headers)
    except Exception:
        new_headers = {k: v for k, v in response.headers.items() if k.lower() not in ("content-length", "content-encoding")}
        return Response(content=body_bytes, status_code=response.status_code, headers=new_headers, media_type=content_type)


reports_dir = os.path.join(os.path.dirname(__file__), "static", "reports")
os.makedirs(reports_dir, exist_ok=True)
app.mount("/reports", StaticFiles(directory=reports_dir), name="reports")

tarot_dir = os.path.join(os.path.dirname(__file__), "static", "tarot")
os.makedirs(tarot_dir, exist_ok=True)
app.mount("/static/tarot", StaticFiles(directory=tarot_dir), name="tarot_images")

_CACHED_CATALOG = None


# ─── Auth Router ─────────────────────────────────────────────────────────────
app.include_router(auth_router)


# ─── Public API Showcase Portal (Static answers, parameters & structure) ─────
@app.get("/api", response_class=HTMLResponse, tags=["Documentation"])
@app.get("/", response_class=HTMLResponse, tags=["Documentation"])
@app.get("/portal", response_class=HTMLResponse, tags=["Documentation"])
@app.get("/developer", response_class=HTMLResponse, include_in_schema=False)
@app.get("/docs/portal", response_class=HTMLResponse, include_in_schema=False)
def get_developer_portal():
    template_path = os.path.join(os.path.dirname(__file__), "templates", "portal.html")
    with open(template_path, "r", encoding="utf-8") as f:
        return f.read()


# ─── Mobile OTP Login & Registration ─────────────────────────────────────────
@app.get("/login", response_class=HTMLResponse, tags=["Authentication"])
def get_login_page():
    template_path = os.path.join(os.path.dirname(__file__), "templates", "login.html")
    with open(template_path, "r", encoding="utf-8") as f:
        return f.read()


# ─── Logout Endpoint ─────────────────────────────────────────────────────────
@app.get("/logout", tags=["Authentication"])
def logout_page(user_id: Optional[str] = None):
    if user_id:
        logout_user(user_id)
    return RedirectResponse(url="/login?msg=logged_out", status_code=303)


# ─── User Dashboard & Live API Tester with Secret Key ────────────────────────
@app.get("/account/{user_id}", response_class=HTMLResponse, tags=["Authentication"])
def get_account_page(user_id: str):
    user = get_user_by_id(user_id)
    if not user:
        return HTMLResponse(
            content="""<!DOCTYPE html><html><body style="background:#0b0f19;color:#f8fafc;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0;">
            <div style="text-align:center;"><h2>User Not Found</h2><p style="color:#94a3b8;margin:12px 0 24px;">No account registered with this ID.</p><a href="/login" style="background:#6366f1;color:#fff;padding:10px 20px;border-radius:8px;text-decoration:none;font-weight:600;">Go to Login</a></div></body></html>""",
            status_code=404
        )
    
    # If user has logged out, redirect them to login page
    if not user.get("is_active"):
        return RedirectResponse(url="/login?msg=logged_out", status_code=303)

    template_path = os.path.join(os.path.dirname(__file__), "templates", "account.html")
    with open(template_path, "r", encoding="utf-8") as f:
        html = f.read()

    # Dynamic server-side interpolation of user data
    created_str = (user.get("created_at") or "")[:10]
    html = html.replace("__USER_ID__", user["id"])
    html = html.replace("__USER_MOBILE__", user["mobile"])
    html = html.replace("__USER_API_KEY__", user["api_key"])
    html = html.replace("__USER_CREATED__", created_str or "Today")
    html = html.replace("__USER_REQUESTS__", str(user.get("request_count", 0)))
    return html


# ─── API Catalog Endpoint ────────────────────────────────────────────────────
@app.get("/api/portal-catalog", tags=["Documentation"])
def get_portal_catalog():
    global _CACHED_CATALOG
    if _CACHED_CATALOG is None:
        _CACHED_CATALOG = build_full_portal_catalog(app, PORTAL_DATA)
    return _CACHED_CATALOG


# ─── Core Astrology API Routers ──────────────────────────────────────────────
# Mount on /v3-json, /v1 and on root for 100% drop-in backward compatibility
app.include_router(v1_router, prefix="/v3-json", include_in_schema=False)
app.include_router(v1_router, prefix="/v1")
app.include_router(v1_router, prefix="", include_in_schema=False)


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "online",
        "engine": "Swiss Ephemeris 2.10 (NASA JPL)",
        "ayanamsha": "Lahiri (Chitra Paksha)",
        "mode": "standalone_microservice"
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
