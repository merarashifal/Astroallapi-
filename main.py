import asyncio
from contextlib import asynccontextmanager
import json
import os
import time
import uvicorn
from typing import Optional
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response, RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool

from api.v1.router import router as v1_router
from api.v1.auth_router import router as auth_router, SESSION_COOKIE, _clear_session_cookie, _set_session_cookie
from api.v1.admin_router import router as admin_router
from core.admin_db import is_admin_user
from core.blog_db import (
    get_blog_post_by_slug,
    init_blog_db,
    list_blog_categories,
    list_blog_posts,
)
from core.seo import (
    CANONICAL_ALIAS_PATHS,
    EXPLORER_ALIAS_PATHS,
    PRIVATE_NOINDEX_PREFIXES,
    build_llms_txt,
    build_robots_txt,
    build_sitemap_xml,
    get_blog_post_seo,
    get_page_seo,
    is_api_host,
)
from pydantic import BaseModel
from core.portal_catalog import PORTAL_DATA
from core.portal_builder import build_full_portal_catalog
from core.universe_kb import answer_universe_query, get_universe_bootstrap
from core.translator import translate_payload
from core.payments import generate_invoice_pdf_bytes
from core.auth_db import (
    init_db,
    PLANS_CATALOG,
    RECHARGE_PACKS,
    get_active_plans_list,
    get_active_packs_list,
    get_user_by_id,
    get_user_by_session,
    delete_session,
    logout_user,
    log_api_usage_and_deduct,
    get_invoice_by_id,
    validate_password_reset_token,
    get_ga_measurement_id,
)
from core.credit_pricing import get_credit_defaults, get_endpoint_credit_cost
from core.mr_pdf_renderer import PDFCapacityBusyError
from core.pricing_engine import compute_model_economics, get_pricing_variables, maybe_apply_due_schedules

# Initialize database schema on startup
init_db()
init_blog_db()
maybe_apply_due_schedules(force=True)

BASE_DIR = os.path.dirname(__file__)
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, ".env"))
except ImportError:
    pass

templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
templates.env.globals["get_ga_measurement_id"] = get_ga_measurement_id
templates.env.globals["get_credit_defaults"] = get_credit_defaults
templates.env.globals["get_pricing_variables"] = get_pricing_variables


async def _pricing_scheduler_worker():
    while True:
        try:
            await run_in_threadpool(maybe_apply_due_schedules, True)
        except Exception:
            pass
        await asyncio.sleep(30)


@asynccontextmanager
async def _app_lifespan(app: FastAPI):
    task = asyncio.create_task(_pricing_scheduler_worker())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="AstroAllAPI — Universal Vedic, Western & Tarot Astrology API",
    description="High-performance, standalone astronomical & astrological calculation engine across 16 supported languages.",
    version="1.0.0",
    docs_url=None,
    redoc_url="/redoc",
    lifespan=_app_lifespan,
)


@app.exception_handler(PDFCapacityBusyError)
async def _pdf_capacity_busy_handler(request: Request, exc: PDFCapacityBusyError):
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=429,
        headers={"Retry-After": "10", "X-Server-Capacity-Guard": "global_pdf_inflight"},
        content={
            "status": 429,
            "error": "server_capacity_guard",
            "limit_type": "global_pdf_inflight",
            "retry_after_seconds": 10,
            "message": str(exc),
        },
    )

# Enable CORS across astroallapi.com, api.astroallapi.com, and external client apps
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-RateLimit-Plan",
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
        "X-RateLimit-Reset",
        "X-RateLimit-PDF-Limit",
        "X-RateLimit-PDF-Remaining",
        "X-Credits-Cost",
        "Retry-After",
    ],
)


def _current_session_user(request: Request) -> Optional[dict]:
    token = request.cookies.get(SESSION_COOKIE)
    return get_user_by_session(token) if token else None


def _page_ctx(request: Request, active_page: str, **extra) -> dict:
    u = _current_session_user(request)
    return {
        "request": request,
        "active_page": active_page,
        "current_user": u,
        "is_admin": is_admin_user(u),
        "seo": get_page_seo(active_page, plans=extra.get("plans"), packs=extra.get("packs")),
        **extra,
    }


@app.middleware("http")
async def metering_and_i18n_middleware(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    latency_ms = max(1, int((time.perf_counter() - t0) * 1000))

    path = request.url.path
    lang = (request.query_params.get("lang") or "en").lower().strip()

    # Attach X-RateLimit-* headers to every authenticated response (200, 402, 429, etc.)
    rl_headers = getattr(request.state, "rate_limit_headers", None)
    if isinstance(rl_headers, dict):
        for hk, hv in rl_headers.items():
            response.headers[hk] = str(hv)

    # 1. Usage metering & credit deduction for authenticated API key calls
    api_user_id = getattr(request.state, "api_user_id", None)
    api_key = getattr(request.state, "api_key", None)
    if api_user_id and api_key:
        api_is_admin = bool(getattr(request.state, "api_is_admin", False))
        st_cost = getattr(request.state, "required_credits", None)
        eff_cost = float(st_cost) if st_cost is not None else get_endpoint_credit_cost(path)
        credits_used = 0.0 if (api_is_admin or response.status_code >= 400) else eff_cost
        client_ip = (request.headers.get("x-real-ip") or (request.client.host if request.client else ""))[:64]
        await run_in_threadpool(
            log_api_usage_and_deduct,
            api_user_id,
            api_key,
            path,
            request.method,
            response.status_code,
            latency_ms,
            credits_used,
            lang or "en",
            client_ip,
            api_is_admin,
        )

    # Apply X-Robots-Tag cleanly so private/auth/API routes never pollute search indexes
    host_hdr = request.headers.get("host") or ""
    if any(path.startswith(pref) for pref in PRIVATE_NOINDEX_PREFIXES):
        response.headers.setdefault("X-Robots-Tag", "noindex, nofollow, noarchive")
    elif (not is_api_host(host_hdr) and path in EXPLORER_ALIAS_PATHS) or path in CANONICAL_ALIAS_PATHS:
        response.headers.setdefault("X-Robots-Tag", "noindex, follow")

    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")

    # 2. Skip translation for English or non-API frontend/auth/static routes
    if lang in ("", "en", "english"):
        return response

    skip_exact = {
        "/", "/api", "/api-explorer", "/portal", "/developer", "/docs/portal",
        "/docs", "/redoc", "/openapi.json", "/api/portal-catalog", "/health",
        "/robots.txt", "/sitemap.xml", "/llms.txt", "/llms-full.txt",
        "/login", "/logout", "/reset-password", "/verify-email", "/accounts", "/checkout", "/admin",
        "/products", "/pricing", "/about", "/team", "/contact", "/terms",
        "/tnc", "/privacy", "/privacy-policy",
    }
    if (
        path in skip_exact
        or path == "/favicon.ico"
        or path.startswith("/reports")
        or path.startswith("/static/")
        or path.startswith("/account/")
        or path.startswith("/accounts/")
        or path.startswith("/admin")
        or path.startswith("/api/auth/")
        or path.startswith("/api/accounts/")
        or path.startswith("/api/payments/")
        or path.startswith("/api/admin/")
        or path.startswith("/api/cart/")
        or path.startswith("/api/dpdp/")
        or path == "/api/contact"
    ):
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


# ─── Static Mounts ────────────────────────────────────────────────────────────
reports_dir = os.path.join(BASE_DIR, "static", "reports")
os.makedirs(reports_dir, exist_ok=True)
app.mount("/reports", StaticFiles(directory=reports_dir), name="reports")

tarot_dir = os.path.join(BASE_DIR, "static", "tarot")
os.makedirs(tarot_dir, exist_ok=True)
app.mount("/static/tarot", StaticFiles(directory=tarot_dir), name="tarot_images")

img_dir = os.path.join(BASE_DIR, "static", "img")
os.makedirs(img_dir, exist_ok=True)
app.mount("/static/img", StaticFiles(directory=img_dir), name="brand_images")

brand_logo_dir = os.path.join(BASE_DIR, "static", "brand_logos")
os.makedirs(brand_logo_dir, exist_ok=True)
app.mount("/static/brand_logos", StaticFiles(directory=brand_logo_dir), name="pdf_brand_logos")

audio_dir = os.path.join(BASE_DIR, "static", "audio")
os.makedirs(audio_dir, exist_ok=True)
app.mount("/static/audio", StaticFiles(directory=audio_dir), name="voice_audio_samples")


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    ico_path = os.path.join(img_dir, "favicon.ico")
    if os.path.exists(ico_path):
        return FileResponse(ico_path, media_type="image/x-icon")
    return Response(status_code=204)


@app.get("/robots.txt", include_in_schema=False)
def robots_txt(request: Request):
    return PlainTextResponse(
        content=build_robots_txt(request.headers.get("host") or ""),
        headers={"Cache-Control": "public, max-age=3600"},
    )


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml(request: Request):
    return Response(
        content=build_sitemap_xml(
            request.headers.get("host") or "",
            blog_posts=list_blog_posts(published_only=True),
        ),
        media_type="application/xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@app.get("/llms.txt", include_in_schema=False)
def llms_txt():
    return PlainTextResponse(
        content=build_llms_txt(
            full=False,
            plans=get_active_plans_list(),
            packs=get_active_packs_list(),
            blog_posts=list_blog_posts(published_only=True),
        ),
        media_type="text/plain; charset=utf-8",
        headers={"Cache-Control": "public, max-age=1800"},
    )


@app.get("/llms-full.txt", include_in_schema=False)
def llms_full_txt():
    return PlainTextResponse(
        content=build_llms_txt(
            full=True,
            plans=get_active_plans_list(),
            packs=get_active_packs_list(),
            blog_posts=list_blog_posts(published_only=True),
        ),
        media_type="text/plain; charset=utf-8",
        headers={"Cache-Control": "public, max-age=1800"},
    )

_CACHED_CATALOG = None


# ─── Auth, Accounts & Admin API Routers ───────────────────────────────────────
app.include_router(auth_router)
app.include_router(admin_router)


# ─── Root Route: Host-aware (api.astroallapi.com -> Explorer, main -> SaaS) ──
@app.get("/", response_class=HTMLResponse, tags=["Website"])
def root_router(request: Request):
    host = (request.headers.get("host") or "").split(":")[0].lower()
    if host.startswith("api."):
        return templates.TemplateResponse(request, "portal.html", {"request": request})
    pvars = get_pricing_variables()
    return templates.TemplateResponse(
        request,
        "site_home.html",
        _page_ctx(
            request,
            "home",
            plans=get_active_plans_list(),
            packs=get_active_packs_list(),
            pricing_variables=pvars,
            pricing_economics=compute_model_economics(pvars),
            subscriptions_enabled=bool(int(pvars.get("subscriptions_enabled", 0))),
            blog_posts=list_blog_posts(published_only=True)[:3],
        ),
    )


# ─── Public SaaS Website Pages (astroallapi.com) ──────────────────────────────
@app.get("/products", response_class=HTMLResponse, tags=["Website"])
def products_page(request: Request):
    return templates.TemplateResponse(request, "site_products.html", _page_ctx(request, "products"))


@app.get("/pricing", response_class=HTMLResponse, tags=["Website"])
def pricing_page(request: Request):
    pvars = get_pricing_variables()
    return templates.TemplateResponse(
        request,
        "site_pricing.html",
        _page_ctx(
            request,
            "pricing",
            plans=get_active_plans_list(),
            packs=get_active_packs_list(),
            pricing_variables=pvars,
            pricing_economics=compute_model_economics(pvars),
            subscriptions_enabled=bool(int(pvars.get("subscriptions_enabled", 0))),
        ),
    )


@app.get("/about", response_class=HTMLResponse, tags=["Website"])
def about_page(request: Request):
    return templates.TemplateResponse(request, "site_about.html", _page_ctx(request, "about"))


@app.get("/team", response_class=HTMLResponse, tags=["Website"])
def team_page(request: Request):
    return templates.TemplateResponse(request, "site_team.html", _page_ctx(request, "team"))


@app.get("/contact", response_class=HTMLResponse, tags=["Website"])
def contact_page(request: Request):
    return templates.TemplateResponse(request, "site_contact.html", _page_ctx(request, "contact"))


@app.get("/blog", response_class=HTMLResponse, tags=["Website"])
def blog_index_page(request: Request, category: str = ""):
    posts = list_blog_posts(published_only=True, category=category)
    categories = list_blog_categories(published_only=True)
    featured_post = next((p for p in posts if p.get("featured")), posts[0] if posts else None)
    remaining_posts = [p for p in posts if not featured_post or p["id"] != featured_post["id"]]
    return templates.TemplateResponse(
        request,
        "site_blog.html",
        _page_ctx(
            request,
            "blog",
            posts=posts,
            featured_post=featured_post,
            remaining_posts=remaining_posts,
            categories=categories,
            active_category=category.strip(),
        ),
    )


@app.get("/blog/{slug}", response_class=HTMLResponse, tags=["Website"])
def blog_detail_page(request: Request, slug: str):
    post = get_blog_post_by_slug(slug, published_only=True)
    if not post:
        ctx = _page_ctx(request, "blog", post=None, related_posts=list_blog_posts(published_only=True)[:3])
        return templates.TemplateResponse(request, "site_blog_post.html", ctx, status_code=404)
    all_posts = list_blog_posts(published_only=True)
    related = [p for p in all_posts if p["slug"] != post["slug"]][:3]
    ctx = _page_ctx(request, "blog", post=post, related_posts=related)
    ctx["seo"] = get_blog_post_seo(post)
    return templates.TemplateResponse(request, "site_blog_post.html", ctx)


@app.get("/terms", response_class=HTMLResponse, tags=["Website"])
@app.get("/tnc", response_class=HTMLResponse, include_in_schema=False)
def terms_page(request: Request):
    return templates.TemplateResponse(
        request,
        "site_legal.html",
        _page_ctx(request, "terms", page_title="Terms & Conditions", legal_type="terms"),
    )


@app.get("/privacy", response_class=HTMLResponse, tags=["Website"])
@app.get("/privacy-policy", response_class=HTMLResponse, include_in_schema=False)
def privacy_page(request: Request):
    return templates.TemplateResponse(
        request,
        "site_legal.html",
        _page_ctx(request, "privacy", page_title="Privacy Policy", legal_type="privacy"),
    )


@app.get("/docs", response_class=HTMLResponse, tags=["Documentation"])
@app.get("/guide", response_class=HTMLResponse, include_in_schema=False)
def docs_or_swagger_page(request: Request):
    host = (request.headers.get("host") or "").split(":")[0].lower()
    if host.startswith("api."):
        return get_swagger_ui_html(openapi_url="/openapi.json", title="AstroAllAPI — OpenAPI Reference")
    return templates.TemplateResponse(
        request,
        "site_docs.html",
        _page_ctx(request, "docs", pricing_variables=get_pricing_variables()),
    )


# ─── Postman-Style API Explorer (api.astroallapi.com + preview fallbacks) ────
@app.get("/api", response_class=HTMLResponse, tags=["Documentation"])
@app.get("/api-explorer", response_class=HTMLResponse, tags=["Documentation"])
@app.get("/portal", response_class=HTMLResponse, tags=["Documentation"])
@app.get("/developer", response_class=HTMLResponse, include_in_schema=False)
@app.get("/docs/portal", response_class=HTMLResponse, include_in_schema=False)
def get_developer_portal(request: Request):
    return templates.TemplateResponse(request, "portal.html", {"request": request})


# ─── Login / Logout / Accounts / Admin Portal ─────────────────────────────────
@app.get("/login", response_class=HTMLResponse, tags=["Authentication & Accounts"])
def get_login_page(request: Request):
    if _current_session_user(request):
        return RedirectResponse(url="/accounts", status_code=303)
    return templates.TemplateResponse(request, "login.html", {"request": request})


@app.get("/reset-password", response_class=HTMLResponse, tags=["Authentication & Accounts"])
def reset_password_page(request: Request, token: str = ""):
    valid = bool(token and validate_password_reset_token(token))
    return templates.TemplateResponse(
        request,
        "reset_password.html",
        {"valid_token": valid, "token": token},
    )


@app.get("/logout", tags=["Authentication & Accounts"])
def logout_page(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        sess_user = get_user_by_session(token)
        if sess_user:
            logout_user(sess_user["id"])
        delete_session(token)
    resp = RedirectResponse(url="/login?msg=logged_out", status_code=303)
    _clear_session_cookie(resp, request)
    return resp


@app.get("/accounts", response_class=HTMLResponse, tags=["Authentication & Accounts"])
def get_accounts_page(request: Request):
    user = _current_session_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(request, "accounts.html", {"request": request})


@app.get("/checkout", response_class=HTMLResponse, tags=["Authentication & Accounts"])
def get_checkout_page(request: Request):
    user = _current_session_user(request)
    if not user:
        target = request.url.path + (f"?{request.url.query}" if request.url.query else "")
        import urllib.parse as _up
        return RedirectResponse(url=f"/login?next={_up.quote(target, safe='')}", status_code=303)
    return templates.TemplateResponse(request, "checkout.html", {"request": request})


@app.get("/admin", response_class=HTMLResponse, tags=["Super Admin"])
def get_admin_page(request: Request):
    user = _current_session_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not is_admin_user(user):
        return HTMLResponse(
            content=(
                "<!doctype html><html><body style='background:#070b14;color:#f8fafc;font-family:sans-serif;"
                "display:flex;align-items:center;justify-content:center;min-height:100vh'>"
                "<div style='max-width:440px;padding:28px;border:1px solid #334155;border-radius:16px;background:#0f172a'>"
                "<h2 style='margin:0 0 8px;color:#fb7185'>403 — Super Admin Access Required</h2>"
                "<p style='color:#94a3b8;font-size:14px'>Your signed-in account does not have Super Admin privileges.</p>"
                "<a href='/accounts' style='display:inline-block;margin-top:12px;color:#fb923c;font-weight:bold'>← Back to Console</a>"
                "</div></body></html>"
            ),
            status_code=403,
        )
    return templates.TemplateResponse(request, "admin.html", {"request": request, "admin_user": user})


@app.get("/accounts/invoice/{invoice_id}", response_class=HTMLResponse, tags=["Authentication & Accounts"])
def view_invoice_page(invoice_id: str, request: Request):
    user = _current_session_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    bundle = get_invoice_by_id(invoice_id)
    if not bundle or (bundle["invoice"]["user_id"] != user["id"] and not is_admin_user(user)):
        return HTMLResponse(content="<h1>Invoice not found</h1>", status_code=404)
    return templates.TemplateResponse(
        request,
        "invoice.html",
        {"invoice": bundle["invoice"], "user": bundle["user"], "seller": bundle.get("seller") or {}},
    )


@app.get("/accounts/invoice/{invoice_id}/pdf", tags=["Authentication & Accounts"])
def download_invoice_pdf(invoice_id: str, request: Request):
    user = _current_session_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    bundle = get_invoice_by_id(invoice_id)
    if not bundle or (bundle["invoice"]["user_id"] != user["id"] and not is_admin_user(user)):
        return HTMLResponse(content="<h1>Invoice not found</h1>", status_code=404)
    pdf_bytes = generate_invoice_pdf_bytes(bundle["invoice"], bundle["user"])
    inv_num = bundle["invoice"].get("invoice_number") or invoice_id
    safe_inv = str(inv_num).replace("/", "-").replace(" ", "-")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="MeraRashifal-{safe_inv}.pdf"'},
    )


@app.get("/account/{user_id}", response_class=HTMLResponse, include_in_schema=False)
def legacy_account_redirect(user_id: str, request: Request):
    curr = _current_session_user(request)
    if curr and (curr["id"] == user_id or is_admin_user(curr)):
        return RedirectResponse(url="/accounts", status_code=303)
    return RedirectResponse(url="/login", status_code=303)


# ─── API Catalog Endpoint ────────────────────────────────────────────────────
@app.get("/api/portal-catalog", tags=["Documentation"])
def get_portal_catalog():
    global _CACHED_CATALOG
    if _CACHED_CATALOG is None:
        _CACHED_CATALOG = build_full_portal_catalog(app, PORTAL_DATA)
    return _CACHED_CATALOG


# ─── Universe Local Assistant Endpoints (100% Local KB, Zero External LLM) ──
class _UniverseAskRequest(BaseModel):
    query: str = ""
    node_id: str = ""


@app.get("/api/universe/tree", tags=["Documentation"])
def get_universe_tree():
    return get_universe_bootstrap()


@app.post("/api/universe/ask", tags=["Documentation"])
def post_universe_ask(payload: _UniverseAskRequest):
    return answer_universe_query(query=payload.query, node_id=payload.node_id)


# ─── Core Astrology API Routers ──────────────────────────────────────────────
# Mount on /v3-json, /v1 and on root for 100% drop-in backward compatibility
app.include_router(v1_router, prefix="/v3-json", include_in_schema=False)
app.include_router(v1_router, prefix="/v1")
app.include_router(v1_router, prefix="", include_in_schema=False)


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "online",
        "languages": 16,
        "mode": "standalone_microservice",
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
