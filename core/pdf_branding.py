"""
pdf_branding.py — White-label PDF branding configuration, theme validation,
SSRF-safe logo fetching/caching, and font resolution for AstroAllAPI PDF Reports.
"""
from __future__ import annotations

import base64
import hashlib
import io
import ipaddress
import os
import re
import socket
import urllib.parse
from typing import Any, Dict, Optional, Tuple

import httpx
from PIL import Image as PILImage

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
BRAND_LOGO_DIR = os.path.join(BASE_DIR, "static", "brand_logos")
os.makedirs(BRAND_LOGO_DIR, exist_ok=True)

FONT_MAP: Dict[str, Dict[str, str]] = {
    "Helvetica": {
        "label": "Helvetica (Modern Sans)",
        "regular": "Helvetica",
        "bold": "Helvetica-Bold",
        "italic": "Helvetica-Oblique",
    },
    "Times": {
        "label": "Times (Classic Editorial Serif)",
        "regular": "Times-Roman",
        "bold": "Times-Bold",
        "italic": "Times-Italic",
    },
    "Courier": {
        "label": "Courier (Technical Monospace)",
        "regular": "Courier",
        "bold": "Courier-Bold",
        "italic": "Courier-Oblique",
    },
}

FONT_ALIASES: Dict[str, str] = {
    "helvetica": "Helvetica",
    "sans": "Helvetica",
    "sans-serif": "Helvetica",
    "inter": "Helvetica",
    "arial": "Helvetica",
    "times": "Times",
    "times-roman": "Times",
    "times new roman": "Times",
    "serif": "Times",
    "georgia": "Times",
    "courier": "Courier",
    "mono": "Courier",
    "monospace": "Courier",
}

FONT_CSS_MAP: Dict[str, str] = {
    "Helvetica": "'Poppins', 'Inter', 'Liberation Sans', 'Noto Sans', 'Noto Sans Devanagari', Arial, sans-serif",
    "Times": "'Liberation Serif', 'Times New Roman', Georgia, 'Noto Serif', 'Noto Sans Devanagari', serif",
    "Courier": "'Liberation Mono', 'Courier New', Courier, 'Noto Sans Devanagari', monospace",
}

THEME_PRESETS: Dict[str, Dict[str, str]] = {
    "sovereign_parchment": {
        "name": "Sovereign Parchment (Default)",
        "bg_color": "#FAF7F2",
        "card_bg_color": "#FFFFFF",
        "header_color": "#C45738",
        "header_text_color": "#FFFFFF",
        "accent_color": "#C2964C",
        "text_color": "#111827",
        "header_font": "Helvetica",
        "text_font": "Helvetica",
    },
    "classic_navy": {
        "name": "Classic Navy & Gold",
        "bg_color": "#FFFFFF",
        "card_bg_color": "#F8F9FA",
        "header_color": "#1B365D",
        "header_text_color": "#FFFFFF",
        "accent_color": "#B8860B",
        "text_color": "#2C3E50",
        "header_font": "Helvetica",
        "text_font": "Helvetica",
    },
    "vedic_saffron": {
        "name": "Vedic Saffron Ivory",
        "bg_color": "#FFFBEB",
        "card_bg_color": "#FEF3C7",
        "header_color": "#9A3412",
        "header_text_color": "#FFFFFF",
        "accent_color": "#D97706",
        "text_color": "#292524",
        "header_font": "Times",
        "text_font": "Helvetica",
    },
    "royal_indigo": {
        "name": "Royal Indigo",
        "bg_color": "#FAF9FF",
        "card_bg_color": "#EEF2FF",
        "header_color": "#312E81",
        "header_text_color": "#FFFFFF",
        "accent_color": "#4F46E5",
        "text_color": "#1E293B",
        "header_font": "Helvetica",
        "text_font": "Helvetica",
    },
    "emerald_heritage": {
        "name": "Emerald Heritage",
        "bg_color": "#F8FDFB",
        "card_bg_color": "#ECFDF5",
        "header_color": "#065F46",
        "header_text_color": "#FFFFFF",
        "accent_color": "#B45309",
        "text_color": "#1F2937",
        "header_font": "Times",
        "text_font": "Times",
    },
}

DEFAULT_PDF_BRANDING: Dict[str, Any] = {
    "company_name": "",
    "tagline": "",
    "logo_path": "",
    "logo_url": "",
    "website": "",
    "email": "",
    "phone": "",
    "address": "",
    "footer_text": "",
    "bg_color": "#FAF7F2",
    "card_bg_color": "#FFFFFF",
    "header_color": "#C45738",
    "header_text_color": "#FFFFFF",
    "accent_color": "#C2964C",
    "text_color": "#111827",
    "header_font": "Helvetica",
    "text_font": "Helvetica",
}

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def normalize_hex_color(value: Optional[str], fallback: str) -> str:
    raw = (value or "").strip()
    if not raw:
        return fallback
    m = _HEX_RE.match(raw)
    if not m:
        return fallback
    h = m.group(1).upper()
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return f"#{h}"


def normalize_font_family(value: Optional[str], fallback: str = "Helvetica") -> str:
    raw = (value or "").strip()
    if not raw:
        return fallback
    mapped = FONT_ALIASES.get(raw.lower())
    if mapped and mapped in FONT_MAP:
        return mapped
    return fallback if fallback in FONT_MAP else "Helvetica"


def sanitize_pdf_branding(raw: Optional[Dict[str, Any]], base: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    src = dict(DEFAULT_PDF_BRANDING)
    if base:
        for k, v in base.items():
            if k in src and v is not None:
                src[k] = v

    inp = raw or {}
    text_limits = {
        "company_name": 120,
        "tagline": 160,
        "logo_path": 260,
        "logo_url": 500,
        "website": 180,
        "email": 160,
        "phone": 40,
        "address": 240,
        "footer_text": 220,
    }
    for k, max_len in text_limits.items():
        if k in inp and inp[k] is not None:
            src[k] = str(inp[k]).strip()[:max_len]

    for ck in ("bg_color", "card_bg_color", "header_color", "header_text_color", "accent_color", "text_color"):
        if ck in inp and inp[ck] is not None and str(inp[ck]).strip():
            src[ck] = normalize_hex_color(str(inp[ck]), src[ck])
        else:
            src[ck] = normalize_hex_color(str(src[ck]), DEFAULT_PDF_BRANDING[ck])

    for fk in ("header_font", "text_font"):
        if fk in inp and inp[fk] is not None and str(inp[fk]).strip():
            src[fk] = normalize_font_family(str(inp[fk]), src[fk])
        else:
            src[fk] = normalize_font_family(str(src[fk]), "Helvetica")

    # Computed helper keys for ReportLab and Chromium CSS
    src["header_font_spec"] = FONT_MAP[src["header_font"]]
    src["text_font_spec"] = FONT_MAP[src["text_font"]]
    src["css_header_font"] = FONT_CSS_MAP[src["header_font"]]
    src["css_text_font"] = FONT_CSS_MAP[src["text_font"]]
    src["chart_hex"] = src["header_color"].lstrip("#")
    return src


def _is_safe_public_url(url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse((url or "").strip())
    except Exception:
        return False
    if parsed.scheme.lower() not in ("https", "http"):
        return False
    host = (parsed.hostname or "").strip().lower()
    if not host or host in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        return False
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            ip_str = info[4][0]
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
            ):
                return False
    except Exception:
        return False
    return True


def save_uploaded_brand_logo(user_id: str, raw_bytes: bytes) -> str:
    """Validate and normalize an uploaded brand logo to PNG under static/brand_logos/."""
    if not raw_bytes or len(raw_bytes) > 2 * 1024 * 1024:
        raise ValueError("Logo file must be under 2 MB.")
    try:
        im = PILImage.open(io.BytesIO(raw_bytes))
        im.verify()
        im = PILImage.open(io.BytesIO(raw_bytes)).convert("RGBA")
    except Exception:
        raise ValueError("Unsupported image format. Please upload a valid PNG, JPG, or WEBP logo.")

    im.thumbnail((480, 240))
    safe_uid = re.sub(r"[^a-zA-Z0-9_-]", "", str(user_id)) or "user"
    rel_path = f"/static/brand_logos/{safe_uid}.png"
    abs_path = os.path.join(BRAND_LOGO_DIR, f"{safe_uid}.png")
    im.save(abs_path, format="PNG", optimize=True)
    return rel_path


def delete_uploaded_brand_logo(user_id: str) -> None:
    safe_uid = re.sub(r"[^a-zA-Z0-9_-]", "", str(user_id))
    if not safe_uid:
        return
    abs_path = os.path.join(BRAND_LOGO_DIR, f"{safe_uid}.png")
    if os.path.exists(abs_path):
        try:
            os.remove(abs_path)
        except OSError:
            pass


def _fetch_remote_logo_cached(url: str) -> Optional[str]:
    clean = (url or "").strip()
    if not clean:
        return None
    url_hash = hashlib.sha256(clean.encode("utf-8")).hexdigest()[:20]
    cache_path = os.path.join(BRAND_LOGO_DIR, f"remote_{url_hash}.png")
    if os.path.exists(cache_path):
        return cache_path
    if not _is_safe_public_url(clean):
        return None
    try:
        with httpx.Client(timeout=5.0, follow_redirects=False) as client:
            resp = client.get(clean, headers={"User-Agent": "AstroAllAPI-PDFBrand/1.0"})
        if resp.status_code != 200 or len(resp.content) > 2 * 1024 * 1024:
            return None
        im = PILImage.open(io.BytesIO(resp.content)).convert("RGBA")
        im.thumbnail((420, 180))
        im.save(cache_path, format="PNG", optimize=True)
        return cache_path
    except Exception:
        return None


def resolve_brand_logo_image(brand: Dict[str, Any]) -> Optional[Tuple[str, float, float]]:
    """
    Resolve either an explicit logo_url override, local uploaded logo_path, or saved logo_url.
    Returns (abs_path, draw_width_pt, draw_height_pt) or None.
    """
    candidate_path: Optional[str] = None
    explicit_url = (brand.get("_override_logo_url") or "").strip()
    if explicit_url:
        candidate_path = _fetch_remote_logo_cached(explicit_url)

    if not candidate_path:
        rel = (brand.get("logo_path") or "").strip()
        if rel.startswith("/static/brand_logos/"):
            fname = os.path.basename(rel)
            local_abs = os.path.join(BRAND_LOGO_DIR, fname)
            if os.path.exists(local_abs):
                candidate_path = local_abs

    if not candidate_path:
        saved_url = (brand.get("logo_url") or "").strip()
        if saved_url:
            candidate_path = _fetch_remote_logo_cached(saved_url)

    if not candidate_path or not os.path.exists(candidate_path):
        return None

    try:
        with PILImage.open(candidate_path) as im:
            w, h = im.size
        if w <= 0 or h <= 0:
            return None
        max_h = 34.0
        max_w = 110.0
        scale = min(max_h / float(h), max_w / float(w))
        return (candidate_path, round(w * scale, 2), round(h * scale, 2))
    except Exception:
        return None


def resolve_brand_logo_data_uri(brand: Dict[str, Any]) -> str:
    """Return a base64 data:image/png;base64 URI for embedded HTML/Chromium PDF logos."""
    resolved = resolve_brand_logo_image(brand)
    if not resolved:
        return ""
    path = resolved[0]
    try:
        with open(path, "rb") as fh:
            b64 = base64.b64encode(fh.read()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    except OSError:
        return ""
