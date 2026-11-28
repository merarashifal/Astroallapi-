import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.v1.router import router as v1_router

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

import os
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from core.portal_catalog import PORTAL_DATA
from core.portal_builder import build_full_portal_catalog

reports_dir = os.path.join(os.path.dirname(__file__), "static", "reports")
os.makedirs(reports_dir, exist_ok=True)
app.mount("/reports", StaticFiles(directory=reports_dir), name="reports")

_CACHED_CATALOG = None

# Developer Interactive Documentation Portal (Matches Postman Documenter UI)
@app.get("/", response_class=HTMLResponse, tags=["Documentation"])
@app.get("/portal", response_class=HTMLResponse, tags=["Documentation"])
@app.get("/developer", response_class=HTMLResponse, include_in_schema=False)
@app.get("/docs/portal", response_class=HTMLResponse, include_in_schema=False)
def get_developer_portal():
    template_path = os.path.join(os.path.dirname(__file__), "templates", "portal.html")
    with open(template_path, "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/portal-catalog", tags=["Documentation"])
def get_portal_catalog():
    global _CACHED_CATALOG
    if _CACHED_CATALOG is None:
        _CACHED_CATALOG = build_full_portal_catalog(app, PORTAL_DATA)
    return _CACHED_CATALOG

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
