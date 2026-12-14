"""
Dynamic Postman-Style API Catalog Builder
=========================================
Merges curated endpoint metadata from `core.portal_catalog.PORTAL_DATA`
with live FastAPI OpenAPI routes so all 130+ endpoints appear in the
customer-facing documentation portal with structured variable tables,
accepted value constraints, formulated requests, and expected responses.
"""

import json
import os
from typing import Dict, List, Any

_SAMPLES_PATH = os.path.join(os.path.dirname(__file__), "portal_samples.json")
_STATIC_SAMPLES_CACHE: Dict[str, Any] = {}


def _load_static_samples() -> Dict[str, Any]:
    global _STATIC_SAMPLES_CACHE
    if _STATIC_SAMPLES_CACHE:
        return _STATIC_SAMPLES_CACHE
    try:
        if os.path.isfile(_SAMPLES_PATH):
            with open(_SAMPLES_PATH, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict):
                _STATIC_SAMPLES_CACHE = data
    except Exception:
        pass
    return _STATIC_SAMPLES_CACHE

CATEGORY_ORDER = [
    "Predictions",
    "Horoscope",
    "Extended Horoscope",
    "Dashas",
    "Dosha",
    "Panchang",
    "Matching",
    "Western",
    "Tarot",
    "PDF Reports",
    "Utilities",
]

CATEGORY_DESCRIPTIONS = {
    "Predictions": "Daily Sun/Moon/Nakshatra, Weekly, Yearly, Numerology, and Biorhythm forecasts.",
    "Horoscope": "Natal planetary positions, Lagna/Navamsha SVG charts, Ashtakvarga, Yogas, and Personal Characteristics.",
    "Extended Horoscope": "Sade Sati, Shad Bala, KP Planets/Houses, Gem & Rudraksha suggestions, Jaimini, and Planetary Friendship.",
    "Dashas": "Vimshottari Mahadasha, Antardasha, Pratyantardasha, Yogini, Char, and Ashtottari Dashas.",
    "Dosha": "Mangal Dosh, Manglik Dosh, Kaalsarp Dosh, and Pitra Dosh evaluations with remedies.",
    "Panchang": "Daily & Monthly Hindu Panchang, Choghadiya Muhurta, Hora, Sunrise/Sunset, Moon phases, and Festivals.",
    "Matching": "North/South Indian Ashtakoot 36-Guna Milan, Nakshatra Match, Aggregate Match, and Dashakoot.",
    "Western": "Tropical Zodiac Natal Charts, Synastry, Transits, and Western Daily/Weekly Horoscopes.",
    "Tarot": "Daily Tarot, Three-Card Spread, Love, Career, Yes/No, and Major/Minor Arcana readings.",
    "PDF Reports": "Publication-grade downloadable PDF reports for Horoscope (Basic/Medium/Large), Matching, Varshapal, Monthly Horizon, Dasha, Dosha, Palmistry, Numerology, Western, Panchang, and Tarot.",
    "Utilities": "Geo-location coordinates lookup, Nakshatra/Zodiac helpers, and engine utilities.",
}

SMART_PARAM_DEFAULTS = {
    "dob": ("15/08/1990", "DD/MM/YYYY (e.g. 15/08/1990)"),
    "date": ("28/11/2026", "DD/MM/YYYY (e.g. 28/11/2026)"),
    "tob": ("10:30", "HH:MM in 24-hour format (e.g. 10:30)"),
    "time": ("10:30", "HH:MM in 24-hour format (e.g. 10:30)"),
    "lat": ("28.6139", "Decimal degrees (-90.0 to 90.0)"),
    "lon": ("77.2090", "Decimal degrees (-180.0 to 180.0)"),
    "tz": ("5.5", "UTC offset in hours (e.g. 5.5 for IST)"),
    "lang": ("en", "en | hi | ta | te | ml | mr | gu | kn | bn | pa | fr | de | ru | es | it | ja"),
    "zodiac": ("1", "1 (Aries) to 12 (Pisces)"),
    "sign": ("aries", "aries | taurus | gemini | ... | pisces"),
    "div": ("D1", "D1 | D2 | D3 | D4 | D7 | D9 | D10 | D12 | D16 | D20 | D24 | D27 | D30 | D40 | D45 | D60"),
    "style": ("north", "north | south"),
    "color": ("b45309", "Hex color without # (e.g. 000, b45309)"),
    "house_type": ("placidus", "placidus | koch | campanus | whole-sign | equal-house | regiomontanus | topocentric"),
    "zodiac_type": ("tropical", "tropical | sidereal"),
    "size": ("600", "200 to 2000 (SVG dimensions in px)"),
    "format": ("both", "both | base64 | svg"),
    "transit_date": ("20/11/2026", "DD/MM/YYYY"),
    "week": ("thisweek", "thisweek | nextweek"),
    "year": ("2026", "4-digit year (e.g. 2026)"),
    "month": ("11", "1 to 12"),
    "nakshatra": ("1", "1 to 27 (e.g. 1 for Ashwini)"),
    "boy_dob": ("15/08/1990", "DD/MM/YYYY"),
    "boy_tob": ("10:30", "HH:MM (24h)"),
    "boy_lat": ("28.6139", "Decimal latitude"),
    "boy_lon": ("77.2090", "Decimal longitude"),
    "boy_tz": ("5.5", "UTC offset"),
    "girl_dob": ("16/09/1992", "DD/MM/YYYY"),
    "girl_tob": ("14:15", "HH:MM (24h)"),
    "girl_lat": ("28.6139", "Decimal latitude"),
    "girl_lon": ("77.2090", "Decimal longitude"),
    "girl_tz": ("5.5", "UTC offset"),
    "split": ("false", "true | false"),
    "type": ("small", "small | big"),
    "name": ("Rahul Sharma", "Full name string"),
    "city": ("New Delhi", "City name for coordinate lookup"),
    "question": ("What does my career look like?", "Question string"),
    "company_name": ("", "Optional brand/company name (uses saved Console profile if omitted)"),
    "tagline": ("", "Optional brand tagline below company name"),
    "logo_url": ("", "Optional HTTPS logo URL (or upload logo in Console -> PDF Branding)"),
    "website": ("", "Optional brand website shown in report header"),
    "email": ("", "Optional brand support email shown in report header"),
    "phone": ("", "Optional brand phone shown in report header"),
    "address": ("", "Optional brand address shown in report header"),
    "footer_text": ("", "Optional custom running footer text"),
    "bg_color": ("", "Hex page background color (default #FFFFFF)"),
    "card_bg_color": ("", "Hex tint for metadata cards & table rows (default #F8F9FA)"),
    "header_color": ("", "Hex color for banners, headers & charts (default #1B365D)"),
    "header_text_color": ("", "Hex text color inside dark header banners (default #FFFFFF)"),
    "accent_color": ("", "Hex accent line & subtitle color (default #B8860B)"),
    "text_color": ("", "Hex body text color (default #2C3E50)"),
    "header_font": ("", "Helvetica | Times | Courier (default Helvetica)"),
    "text_font": ("", "Helvetica | Times | Courier (default Helvetica)"),
    "age": ("30", "Subject age in years (1 to 120)"),
    "gender": ("Male", "Male | Female | Other"),
    "dominant_hand": ("Right", "Right | Left"),
    "palm_image_url": ("", "Optional HTTPS URL to a clear palm photograph"),
    "palm_image_base64": ("", "Optional Base64-encoded palm photograph (PNG/JPEG)"),
    "month_year": ("December 2026", "Month and year (e.g. 'December 2026')"),
    "edition": ("long", "long (full dossier) | short (5-page starter)"),
    "target_year": ("2026", "Target forecast year (e.g. 2026)"),
}


def _extract_accepted_values(param_name: str, schema: Dict[str, Any], desc: str) -> str:
    if param_name in SMART_PARAM_DEFAULTS:
        return SMART_PARAM_DEFAULTS[param_name][1]
    parts = []
    if "enum" in schema:
        parts.append(" | ".join(str(v) for v in schema["enum"]))
    if "minimum" in schema or "maximum" in schema:
        lo = schema.get("minimum", "-∞")
        hi = schema.get("maximum", "∞")
        parts.append(f"Range: {lo} to {hi}")
    if parts:
        return " ; ".join(parts)
    ptype = schema.get("type", "string")
    if ptype == "boolean":
        return "true | false"
    if ptype == "integer":
        return "Integer"
    if ptype == "number":
        return "Float / Decimal"
    return "String"


def _humanize_endpoint_name(path: str, summary: str) -> str:
    if summary:
        return summary
    slug = path.strip("/").split("/")[-1]
    return slug.replace("-", " ").replace("_", " ").title()


def build_full_portal_catalog(app: Any, curated_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Combines curated Postman examples from PORTAL_DATA with all live OpenAPI endpoints.
    """
    # Index curated endpoints by path for fast lookup
    static_samples = _load_static_samples()
    curated_by_path: Dict[str, Dict[str, Any]] = {}
    for cat in curated_data.get("categories", []):
        for ep in cat.get("endpoints", []):
            curated_by_path[ep["path"]] = ep

    openapi = app.openapi()
    paths = openapi.get("paths", {})

    grouped: Dict[str, List[Dict[str, Any]]] = {c: [] for c in CATEGORY_ORDER}

    for raw_path, methods in sorted(paths.items()):
        if not raw_path.startswith("/v1/"):
            continue
        clean_path = raw_path[3:]  # strip '/v1' -> '/horoscope/planet-details'

        for method, details in methods.items():
            method_upper = method.upper()
            if method_upper not in ("GET", "POST"):
                continue

            tags = details.get("tags", ["Utilities"])
            tag = tags[0] if tags else "Utilities"
            if tag in ("Documentation", "System"):
                continue
            if tag not in grouped:
                grouped[tag] = []

            curated = curated_by_path.get(clean_path, {})
            curated_params = {p["name"]: p for p in curated.get("params", [])}

            raw_params = [p for p in details.get("parameters", []) if p.get("in") == "query" and p.get("name") != "api_key"]
            raw_names = {p.get("name") for p in raw_params}
            is_date_only_ep = clean_path.startswith("/panchang/") or clean_path.startswith("/prediction/daily-")

            params_list: List[Dict[str, Any]] = []
            for p in raw_params:
                pname = p.get("name", "")
                p_desc_raw = p.get("description") or ""
                # Hide internal backward-compatibility alias parameters from customer docs
                if pname == "date" and "dob" in raw_names and not is_date_only_ep:
                    continue
                if pname == "dob" and "date" in raw_names and is_date_only_ep:
                    continue
                if pname == "time" and "tob" in raw_names:
                    continue

                pschema = p.get("schema", {})
                # Handle anyOf (Optional[str] etc.)
                if "anyOf" in pschema:
                    non_null = [s for s in pschema["anyOf"] if s.get("type") != "null"]
                    if non_null:
                        pschema = {**pschema, **non_null[0]}

                ptype = pschema.get("type", "string")
                p_required = bool(p.get("required", False))
                p_desc = p_desc_raw or curated_params.get(pname, {}).get("desc", "")

                default_val = pschema.get("default")
                if default_val is None:
                    if pname in curated_params and curated_params[pname].get("default"):
                        default_val = curated_params[pname]["default"]
                    elif pname in SMART_PARAM_DEFAULTS:
                        default_val = SMART_PARAM_DEFAULTS[pname][0]
                    elif ptype == "boolean":
                        default_val = "false"
                    elif ptype in ("integer", "number"):
                        default_val = "1"
                    else:
                        default_val = ""

                accepted = _extract_accepted_values(pname, pschema, p_desc)

                params_list.append({
                    "name": pname,
                    "type": ptype,
                    "required": p_required,
                    "default": str(default_val),
                    "accepted_values": accepted,
                    "desc": p_desc or f"{pname} parameter",
                })

            if not any(p["name"] == "lang" for p in params_list):
                params_list.append({
                    "name": "lang",
                    "type": "string",
                    "required": False,
                    "default": "en",
                    "accepted_values": SMART_PARAM_DEFAULTS["lang"][1],
                    "desc": "Output language code (all text translated; numbers & dates preserved)",
                })

            ep_id = curated.get("id") or f"{tag.lower().replace(' ', '-')}-{clean_path.strip('/').replace('/', '-')}"
            ep_name = curated.get("name") or _humanize_endpoint_name(clean_path, details.get("summary", ""))
            ep_desc = curated.get("description") or (details.get("description") or "").strip() or f"Endpoint for {ep_name}."

            if clean_path.startswith("/pdf/"):
                sample_resp = {
                    "status": 200,
                    "response": {
                        "note": "PDF reports are generated live (returns binary application/pdf stream by default, or downloadable pdf_url + base64 when output_type=json). No static sample binary is preloaded for PDF endpoints."
                    },
                }
            else:
                sample_key = f"{method_upper} {clean_path}"
                sample_resp = (
                    static_samples.get(sample_key)
                    or curated.get("sample_response")
                    or {
                        "status": 200,
                        "response": {
                            "note": "Click 'Send Live Request' to inspect the live JSON/SVG payload returned by the server for your parameters."
                        },
                    }
                )

            grouped[tag].append({
                "id": ep_id,
                "name": ep_name,
                "method": method_upper,
                "path": clean_path,
                "description": ep_desc,
                "params": params_list,
                "sample_response": sample_resp,
            })

    categories_out = []
    for cat_name in list(CATEGORY_ORDER) + [k for k in grouped.keys() if k not in CATEGORY_ORDER]:
        eps = grouped.get(cat_name, [])
        if not eps:
            continue
        categories_out.append({
            "id": cat_name.lower().replace(" ", "-"),
            "name": cat_name,
            "description": CATEGORY_DESCRIPTIONS.get(cat_name, f"{cat_name} API endpoints."),
            "endpoints": eps,
        })

    return {
        "title": "AstroAllAPI — Vedic & Western Astrology API Documentation",
        "version": "v3.0 (VedicAstroAPI Parity)",
        "total_endpoints": sum(len(c["endpoints"]) for c in categories_out),
        "categories": categories_out,
    }
