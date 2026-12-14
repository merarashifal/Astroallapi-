"""
mr_palm_vision.py — Pure-Pillow Palm Photo Normalization, Glowing Bezier Crease Overlays,
and 4 Line Macro-Crops for Hast Rekha & Samudrik Shastra PDF Reports.
"""
from __future__ import annotations

import base64
import io
import math
from typing import Any, Dict, List, Optional, Tuple

import httpx
from PIL import Image, ImageDraw, ImageEnhance, ImageOps

from core.pdf_branding import _is_safe_public_url


def load_palm_image_bytes(
    palm_image_url: Optional[str] = None,
    palm_image_base64: Optional[str] = None,
) -> Tuple[Optional[bytes], str]:
    """Safely load palm image bytes from base64 payload or public HTTPS URL."""
    raw_b64 = (palm_image_base64 or "").strip()
    if raw_b64:
        if raw_b64.startswith("data:") and "," in raw_b64:
            raw_b64 = raw_b64.split(",", 1)[1]
        try:
            decoded = base64.b64decode(raw_b64, validate=True)
            if 100 <= len(decoded) <= 8 * 1024 * 1024:
                im = Image.open(io.BytesIO(decoded))
                im.verify()
                return decoded, "image/jpeg"
        except Exception:
            pass

    url = (palm_image_url or "").strip()
    if url and _is_safe_public_url(url):
        try:
            with httpx.Client(timeout=8.0, follow_redirects=False) as client:
                resp = client.get(url, headers={"User-Agent": "AstroAllAPI-PalmReader/1.0"})
            if resp.status_code == 200 and 100 <= len(resp.content) <= 8 * 1024 * 1024:
                im = Image.open(io.BytesIO(resp.content))
                im.verify()
                return resp.content, "image/jpeg"
        except Exception:
            pass

    return None, "image/jpeg"


def _bezier_points(ctrl: List[Tuple[float, float]], steps: int = 64) -> List[Tuple[float, float]]:
    n = len(ctrl) - 1
    if n < 1:
        return ctrl
    pts: List[Tuple[float, float]] = []
    for k in range(steps + 1):
        t = k / float(steps)
        x = y = 0.0
        for i, (px, py) in enumerate(ctrl):
            w = math.comb(n, i) * ((1.0 - t) ** (n - i)) * (t ** i)
            x += w * px
            y += w * py
        pts.append((x, y))
    return pts


def _draw_glow_spline(draw: ImageDraw.ImageDraw, ctrl: List[Tuple[float, float]], rgb: Tuple[int, int, int]) -> None:
    pts = _bezier_points(ctrl, 60)
    r, g, b = rgb
    for w, alpha in ((11, 55), (7, 120), (4, 225)):
        draw.line(pts, fill=(r, g, b, alpha), width=w, joint="curve")
    hi = (min(255, r + 80), min(255, g + 80), min(255, b + 80), 255)
    draw.line(pts, fill=hi, width=2, joint="curve")


def _to_data_uri(im: Image.Image, fmt: str = "JPEG") -> str:
    buf = io.BytesIO()
    out = im.convert("RGB") if fmt == "JPEG" else im
    out.save(buf, format=fmt, quality=84, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    mime = "image/jpeg" if fmt == "JPEG" else "image/png"
    return f"data:{mime};base64,{b64}"


def process_palm_visuals(image_bytes: Optional[bytes], hand: str = "Right") -> Dict[str, Any]:
    """
    Create master annotated palm data URI, 4 anatomical line macro-crop URIs,
    and JPEG bytes normalized to max 1080px for Gemini Vision.
    """
    if not image_bytes:
        return {"has_photo": False, "master_uri": "", "crops": {}, "vision_bytes": None}

    try:
        src = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
    except Exception:
        return {"has_photo": False, "master_uri": "", "crops": {}, "vision_bytes": None}

    src.thumbnail((1080, 1140), Image.Resampling.LANCZOS)
    v_buf = io.BytesIO()
    src.save(v_buf, format="JPEG", quality=82, optimize=True)
    vision_bytes = v_buf.getvalue()

    # Subtle contrast & sharpness boost to reveal crease topography
    enhanced = ImageEnhance.Contrast(src).enhance(1.18)
    enhanced = ImageEnhance.Sharpness(enhanced).enhance(1.25).convert("RGBA")
    w, h = enhanced.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    mirror = str(hand).strip().lower().startswith("l")

    def pt(xf: float, yf: float) -> Tuple[float, float]:
        x = (1.0 - xf) * w if mirror else xf * w
        return (x, yf * h)

    # Canonical anatomical curves for Heart (Red), Head (Indigo), Life (Emerald), Fate (Gold)
    heart_c = [pt(0.76, 0.42), pt(0.56, 0.43), pt(0.36, 0.39), pt(0.26, 0.35)]
    head_c = [pt(0.28, 0.47), pt(0.46, 0.50), pt(0.64, 0.56), pt(0.78, 0.62)]
    life_c = [pt(0.28, 0.47), pt(0.37, 0.58), pt(0.41, 0.72), pt(0.38, 0.85)]
    fate_c = [pt(0.50, 0.85), pt(0.50, 0.68), pt(0.49, 0.52), pt(0.48, 0.36)]

    _draw_glow_spline(draw, heart_c, (196, 87, 56))   # Terracotta Red
    _draw_glow_spline(draw, head_c, (49, 46, 129))    # Royal Indigo
    _draw_glow_spline(draw, life_c, (4, 120, 87))     # Sattva Emerald
    _draw_glow_spline(draw, fate_c, (194, 150, 76))   # Sovereign Gold

    annotated = Image.alpha_composite(enhanced, overlay).convert("RGB")
    master_uri = _to_data_uri(annotated)

    # 4 Focused regional macro crops
    def crop_box(x0f: float, y0f: float, x1f: float, y1f: float) -> str:
        x0, x1 = (min(x0f, x1f), max(x0f, x1f))
        if mirror:
            x0, x1 = (1.0 - x1, 1.0 - x0)
        box = (int(x0 * w), int(y0f * h), int(x1 * w), int(y1f * h))
        cropped = annotated.crop(box)
        cropped.thumbnail((420, 260), Image.Resampling.LANCZOS)
        return _to_data_uri(cropped)

    crops = {
        "heart": crop_box(0.20, 0.30, 0.85, 0.52),
        "head": crop_box(0.22, 0.40, 0.84, 0.68),
        "life": crop_box(0.18, 0.42, 0.58, 0.90),
        "fate": crop_box(0.34, 0.32, 0.66, 0.90),
    }
    return {
        "has_photo": True,
        "master_uri": master_uri,
        "crops": crops,
        "vision_bytes": vision_bytes,
    }
