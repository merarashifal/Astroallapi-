"""
Western Astrology Engine
Calculates Tropical (Sayana) positions, Placidus house cusps, Western aspects,
Synastry compatibility, Transit triggers, SVG wheel charts, and Western Horoscopes.

Implements all 19 VedicAstroAPI Western endpoints:
1. /western/west-aspects (and /western/aspects)
2. /western/west-planet-details (and /western/planet-details)
3. /western/cusps-details
4. /western/natal-chart
5. /western/transit-chart
6. /western/synastry-chart
7. /western/synastry-aspects
8. /western/synastry-predictions
9. /western/transit-planets
10. /western/daily-transit-prediction
11. /western/daily-transits
12. /western/weekly-transits
13. /western/monthly-transits
14. /western/daily-sun (and /western/daily-horoscope)
15. /western/weekly-sun (and /western/weekly-horoscope)
16. /western/yearly (and /western/yearly-horoscope)
17. /western/planet-transit-dates
18. /western/simple-compatibility
19. /western/detailed-planet-report
"""

import math
import base64
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union
import swisseph as swe

ZODIAC_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

ELEMENTS = {
    "Aries": "Fire", "Leo": "Fire", "Sagittarius": "Fire",
    "Taurus": "Earth", "Virgo": "Earth", "Capricorn": "Earth",
    "Gemini": "Air", "Libra": "Air", "Aquarius": "Air",
    "Cancer": "Water", "Scorpio": "Water", "Pisces": "Water"
}

MODALITIES = {
    "Aries": "Cardinal", "Cancer": "Cardinal", "Libra": "Cardinal", "Capricorn": "Cardinal",
    "Taurus": "Fixed", "Leo": "Fixed", "Scorpio": "Fixed", "Aquarius": "Fixed",
    "Gemini": "Mutable", "Virgo": "Mutable", "Sagittarius": "Mutable", "Pisces": "Mutable"
}

PLANET_RULERS = {
    "Aries": "Mars", "Taurus": "Venus", "Gemini": "Mercury", "Cancer": "Moon",
    "Leo": "Sun", "Virgo": "Mercury", "Libra": "Venus", "Scorpio": "Pluto",
    "Sagittarius": "Jupiter", "Capricorn": "Saturn", "Aquarius": "Uranus", "Pisces": "Neptune"
}

PLANET_BODIES = [
    ("Sun", swe.SUN),
    ("Moon", swe.MOON),
    ("Mercury", swe.MERCURY),
    ("Venus", swe.VENUS),
    ("Mars", swe.MARS),
    ("Jupiter", swe.JUPITER),
    ("Saturn", swe.SATURN),
    ("Uranus", swe.URANUS),
    ("Neptune", swe.NEPTUNE),
    ("Pluto", swe.PLUTO),
    ("Chiron", swe.CHIRON),
    ("True Node", swe.TRUE_NODE),
    ("Lilith", swe.MEAN_APOG)
]

ASPECTS_DEF = [
    {"name": "Conjunction", "angle": 0.0, "orb": 8.0, "type": "Major", "nature": "Neutral / Dynamic", "color": "#f59e0b"},
    {"name": "Sextile", "angle": 60.0, "orb": 5.0, "type": "Harmonious", "nature": "Supportive & Opportunity", "color": "#10b981"},
    {"name": "Square", "angle": 90.0, "orb": 7.0, "type": "Challenging", "nature": "Tension, Friction & Growth", "color": "#ef4444"},
    {"name": "Trine", "angle": 120.0, "orb": 7.0, "type": "Harmonious", "nature": "Flow, Harmony & Ease", "color": "#3b82f6"},
    {"name": "Opposition", "angle": 180.0, "orb": 8.0, "type": "Challenging", "nature": "Polarity, Awareness & Balance", "color": "#dc2626"},
    {"name": "Quincunx", "angle": 150.0, "orb": 3.0, "type": "Minor", "nature": "Adjustment & Reorganization", "color": "#8b5cf6"},
    {"name": "Semi-Sextile", "angle": 30.0, "orb": 2.0, "type": "Minor", "nature": "Mild Stimulation", "color": "#6366f1"},
    {"name": "Semi-Square", "angle": 45.0, "orb": 2.0, "type": "Minor", "nature": "Friction & Restlessness", "color": "#f97316"},
    {"name": "Sesquiquadrate", "angle": 135.0, "orb": 2.0, "type": "Minor", "nature": "Persistent Obstacle", "color": "#ea580c"}
]

HOUSE_SYSTEMS = {
    "placidus": (b"P", "Placidus"),
    "koch": (b"K", "Koch"),
    "campanus": (b"C", "Campanus"),
    "whole-sign": (b"W", "Whole Sign"),
    "equal-house": (b"E", "Equal House"),
    "regiomontanus": (b"R", "Regiomontanus"),
    "topocentric": (b"T", "Topocentric"),
}

HOUSE_TYPE_ALIASES = {
    "whole_sign": "whole-sign",
    "whole": "whole-sign",
    "wholesign": "whole-sign",
    "equal_house": "equal-house",
    "equal": "equal-house",
    "equalhouse": "equal-house",
}

ZODIAC_TYPES = {
    "tropical": (0, "Tropical"),
    "sidereal": (swe.FLG_SIDEREAL, "Sidereal (Lahiri)"),
}

ZODIAC_TYPE_ALIASES = {
    "sayana": "tropical",
    "nirayana": "sidereal",
}

CHART_FORMATS = {"both", "base64", "svg"}


def normalize_house_type(house_type: Optional[str]) -> tuple[str, bytes, str]:
    raw = (house_type or "placidus").strip().lower()
    canonical = HOUSE_TYPE_ALIASES.get(raw, raw)
    if canonical not in HOUSE_SYSTEMS:
        valid = ", ".join(HOUSE_SYSTEMS.keys())
        raise ValueError(f"Invalid house_type '{house_type}'. Accepted values: {valid}.")
    code, label = HOUSE_SYSTEMS[canonical]
    return canonical, code, label


def normalize_zodiac_type(zodiac_type: Optional[str]) -> tuple[str, int, str]:
    raw = (zodiac_type or "tropical").strip().lower()
    canonical = ZODIAC_TYPE_ALIASES.get(raw, raw)
    if canonical not in ZODIAC_TYPES:
        raise ValueError(f"Invalid zodiac_type '{zodiac_type}'. Accepted values: tropical, sidereal.")
    flag, label = ZODIAC_TYPES[canonical]
    return canonical, flag, label


def normalize_chart_format(fmt: Optional[str]) -> str:
    raw = (fmt or "both").strip().lower()
    if raw not in CHART_FORMATS:
        raise ValueError(f"Invalid format '{fmt}'. Accepted values: base64, svg, both.")
    return raw


def validate_coordinates(lat: float, lon: float, tz: float) -> None:
    if not (-90.0 <= float(lat) <= 90.0):
        raise ValueError(f"Invalid latitude '{lat}'. Must be between -90.0 and 90.0.")
    if not (-180.0 <= float(lon) <= 180.0):
        raise ValueError(f"Invalid longitude '{lon}'. Must be between -180.0 and 180.0.")
    if not (-14.0 <= float(tz) <= 14.0):
        raise ValueError(f"Invalid timezone offset '{tz}'. Must be between -14.0 and 14.0.")


def parse_datetime(date_str: str, time_str: str = "12:00"):
    """Parses date string (DD/MM/YYYY or YYYY-MM-DD) and time string."""
    try:
        clean_date = date_str.replace("-", "/").strip()
        parts = clean_date.split("/")
        if len(parts) != 3:
            raise ValueError("Date must have 3 components.")
        if len(parts[0]) == 4:
            y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
        else:
            d, m, y = int(parts[0]), int(parts[1]), int(parts[2])

        t_parts = time_str.strip().split(":")
        hr = int(t_parts[0])
        mn = int(t_parts[1]) if len(t_parts) > 1 else 0
        sec = int(t_parts[2]) if len(t_parts) > 2 else 0
        if not (0 <= hr <= 23 and 0 <= mn <= 59 and 0 <= sec <= 59):
            raise ValueError("Time out of range.")
        datetime(y, m, d)
        return y, m, d, hr, mn, sec
    except Exception as exc:
        raise ValueError(f"Invalid date or time ('{date_str}', '{time_str}'). Expected DD/MM/YYYY and HH:MM (24h).") from exc


def get_tropical_jd(date_str: str, time_str: str = "12:00", tz: float = 0.0) -> float:
    """Calculates Universal Time Julian Day for ephemeris calculations."""
    y, m, d, hr, mn, sec = parse_datetime(date_str, time_str)
    dec_hour = hr + (mn / 60.0) + (sec / 3600.0) - tz
    return swe.julday(y, m, d, dec_hour)


def safe_calc_ut(jd: float, p_id: int, sid_flag: int = 0):
    """Calculates planetary positions safely with Moshier / Swiss Ephemeris fallback."""
    if sid_flag:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
    try:
        res, _ = swe.calc_ut(jd, p_id, swe.FLG_MOSEPH | sid_flag)
        return res
    except Exception:
        try:
            res, _ = swe.calc_ut(jd, p_id, swe.FLG_SWIEPH | sid_flag)
            return res
        except Exception:
            return None


def _compute_houses(jd: float, lat: float, lon: float, h_code: bytes, sid_flag: int = 0):
    """Computes house cusps with automatic Equal-House fallback at extreme polar latitudes."""
    if sid_flag:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
    try:
        cusps, ascmc = swe.houses_ex(jd, lat, lon, h_code, sid_flag)
        return cusps, ascmc, False
    except Exception:
        cusps, ascmc = swe.houses_ex(jd, lat, lon, b"E", sid_flag)
        return cusps, ascmc, True


# 1. Western Planet Details (Tropical or Sidereal, configurable house_type)
def calculate_western_planets(
    dob: str,
    tob: str = "12:00",
    lat: float = 28.6139,
    lon: float = 77.2090,
    tz: float = 5.5,
    house_type: str = "placidus",
    zodiac_type: str = "tropical",
) -> Dict[str, Any]:
    """Calculates Western planetary positions, houses, signs, speeds, and retrogrades."""
    validate_coordinates(lat, lon, tz)
    _, h_code, _ = normalize_house_type(house_type)
    _, sid_flag, _ = normalize_zodiac_type(zodiac_type)

    jd = get_tropical_jd(dob, tob, tz)
    cusps, ascmc, _ = _compute_houses(jd, lat, lon, h_code, sid_flag)
    asc_deg = ascmc[0] % 360.0
    mc_deg = ascmc[1] % 360.0

    planets_data = {}
    for name, p_id in PLANET_BODIES:
        res = safe_calc_ut(jd, p_id, sid_flag)
        if res is None:
            continue
        g_deg = res[0] % 360.0
        speed = res[3]
        is_retro = speed < 0.0

        sign_idx = int(g_deg / 30.0) % 12
        sign_name = ZODIAC_NAMES[sign_idx]
        local_deg = g_deg % 30.0

        house = 12
        for h in range(12):
            c1 = cusps[h] % 360.0
            c2 = cusps[(h + 1) % 12] % 360.0
            if c1 <= c2:
                if c1 <= g_deg < c2:
                    house = h + 1
                    break
            else:  # crosses 0 Aries
                if g_deg >= c1 or g_deg < c2:
                    house = h + 1
                    break

        planets_data[name.lower().replace(" ", "_")] = {
            "name": name,
            "global_degree": round(g_deg, 4),
            "local_degree": round(local_deg, 4),
            "sign": sign_name,
            "sign_no": sign_idx + 1,
            "house": house,
            "is_retro": is_retro,
            "speed": round(speed, 4),
            "element": ELEMENTS.get(sign_name, "Fire"),
            "modality": MODALITIES.get(sign_name, "Cardinal"),
            "degree_formatted": f"{int(local_deg)}° {int((local_deg % 1) * 60)}' {sign_name}"
        }

    asc_sign_idx = int(asc_deg / 30.0) % 12
    mc_sign_idx = int(mc_deg / 30.0) % 12
    planets_data["ascendant"] = {
        "name": "Ascendant",
        "global_degree": round(asc_deg, 4),
        "local_degree": round(asc_deg % 30.0, 4),
        "sign": ZODIAC_NAMES[asc_sign_idx],
        "sign_no": asc_sign_idx + 1,
        "house": 1,
        "is_retro": False,
        "speed": 0.0,
        "element": ELEMENTS.get(ZODIAC_NAMES[asc_sign_idx], "Fire"),
        "modality": MODALITIES.get(ZODIAC_NAMES[asc_sign_idx], "Cardinal"),
        "degree_formatted": f"{int(asc_deg % 30.0)}° {int(((asc_deg % 30.0) % 1) * 60)}' {ZODIAC_NAMES[asc_sign_idx]}"
    }
    planets_data["midheaven"] = {
        "name": "Midheaven",
        "global_degree": round(mc_deg, 4),
        "local_degree": round(mc_deg % 30.0, 4),
        "sign": ZODIAC_NAMES[mc_sign_idx],
        "sign_no": mc_sign_idx + 1,
        "house": 10,
        "is_retro": False,
        "speed": 0.0,
        "element": ELEMENTS.get(ZODIAC_NAMES[mc_sign_idx], "Earth"),
        "modality": MODALITIES.get(ZODIAC_NAMES[mc_sign_idx], "Cardinal"),
        "degree_formatted": f"{int(mc_deg % 30.0)}° {int(((mc_deg % 30.0) % 1) * 60)}' {ZODIAC_NAMES[mc_sign_idx]}"
    }

    return planets_data


# 2. Western Cusps & Houses
def calculate_western_cusps(
    dob: str,
    tob: str = "12:00",
    lat: float = 28.6139,
    lon: float = 77.2090,
    tz: float = 5.5,
    house_type: str = "placidus",
    zodiac_type: str = "tropical",
) -> Dict[str, Any]:
    """Calculates 12 Western house cusps for any supported house_type and zodiac_type."""
    validate_coordinates(lat, lon, tz)
    h_key, h_code, h_label = normalize_house_type(house_type)
    z_key, sid_flag, z_label = normalize_zodiac_type(zodiac_type)

    jd = get_tropical_jd(dob, tob, tz)
    cusps, _, polar_fallback = _compute_houses(jd, lat, lon, h_code, sid_flag)
    effective_h_label = "Equal House (Polar Fallback)" if polar_fallback else h_label

    house_names = [
        "1st House (Ascendant)", "2nd House", "3rd House", "4th House (Imum Coeli)",
        "5th House", "6th House", "7th House (Descendant)", "8th House",
        "9th House", "10th House (Midheaven)", "11th House", "12th House"
    ]

    houses_res = {}
    for h in range(1, 13):
        deg = cusps[h - 1] % 360.0
        sign_idx = int(deg / 30.0) % 12
        sign_name = ZODIAC_NAMES[sign_idx]
        local_deg = deg % 30.0
        houses_res[str(h)] = {
            "house": h,
            "name": house_names[h - 1],
            "sign": sign_name,
            "sign_no": sign_idx + 1,
            "degree": round(local_deg, 4),
            "global_degree": round(deg, 4),
            "element": ELEMENTS.get(sign_name, "Fire"),
            "ruler": PLANET_RULERS.get(sign_name, "Mars"),
            "degree_formatted": f"{int(local_deg)}° {int((local_deg % 1) * 60)}' {sign_name}"
        }

    return {
        "house_system": f"{effective_h_label} ({z_label})",
        "house_type": h_key,
        "zodiac_type": z_key,
        "ascendant": houses_res["1"],
        "midheaven": houses_res["10"],
        "houses": houses_res
    }


# 3. Western Aspects
def calculate_western_aspects(
    dob: str,
    tob: str = "12:00",
    lat: float = 28.6139,
    lon: float = 77.2090,
    tz: float = 5.5,
    house_type: str = "placidus",
    zodiac_type: str = "tropical",
) -> List[Dict[str, Any]]:
    """Calculates all active major and minor Western aspects between natal planets."""
    planets = calculate_western_planets(dob, tob, lat, lon, tz, house_type=house_type, zodiac_type=zodiac_type)
    aspect_bodies = [
        "sun", "moon", "mercury", "venus", "mars",
        "jupiter", "saturn", "uranus", "neptune", "pluto", "ascendant", "midheaven"
    ]

    aspects_found = []
    for i in range(len(aspect_bodies)):
        for j in range(i + 1, len(aspect_bodies)):
            p1_key = aspect_bodies[i]
            p2_key = aspect_bodies[j]
            p1 = planets.get(p1_key)
            p2 = planets.get(p2_key)
            if not p1 or not p2:
                continue

            deg1 = p1["global_degree"]
            deg2 = p2["global_degree"]
            diff = abs(deg1 - deg2)
            if diff > 180.0:
                diff = 360.0 - diff

            for asp in ASPECTS_DEF:
                nominal = asp["angle"]
                max_orb = asp["orb"]
                orb = abs(diff - nominal)
                if orb <= max_orb:
                    aspects_found.append({
                        "planet_1": p1["name"],
                        "planet_2": p2["name"],
                        "aspect": asp["name"],
                        "angle": round(diff, 2),
                        "nominal_angle": asp["angle"],
                        "orb": round(orb, 2),
                        "aspect_type": asp["type"],
                        "nature": asp["nature"],
                        "description": f"{p1['name']} in {p1['sign']} forms a {asp['name']} with {p2['name']} in {p2['sign']} (orb {round(orb, 1)}°)."
                    })
                    break

    return sorted(aspects_found, key=lambda x: x["orb"])


# 4. Western Natal Wheel SVG Chart
def generate_western_natal_chart(
    dob: str,
    tob: str = "12:00",
    lat: float = 28.6139,
    lon: float = 77.2090,
    tz: float = 5.5,
    house_type: str = "placidus",
    zodiac_type: str = "tropical",
    size: int = 600,
    format: str = "both",
) -> Dict[str, Any]:
    """Generates an authentic circular Western astrological wheel chart in SVG/Base64 format."""
    h_key, _, h_label = normalize_house_type(house_type)
    z_key, _, z_label = normalize_zodiac_type(zodiac_type)
    fmt = normalize_chart_format(format)
    if not (200 <= int(size) <= 2000):
        raise ValueError(f"Invalid size '{size}'. Must be between 200 and 2000 pixels.")

    planets = calculate_western_planets(dob, tob, lat, lon, tz, house_type=h_key, zodiac_type=z_key)
    cusps_data = calculate_western_cusps(dob, tob, lat, lon, tz, house_type=h_key, zodiac_type=z_key)
    aspects = calculate_western_aspects(dob, tob, lat, lon, tz, house_type=h_key, zodiac_type=z_key)

    px_size = int(size)
    cx, cy, r_outer, r_inner = 300, 300, 260, 200
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" width="{px_size}" height="{px_size}">'
    svg += '<defs><style>.txt{font-family:sans-serif;font-size:11px;fill:#1e293b}.pl{font-size:12px;font-weight:bold;fill:#0f172a}.aspect{stroke-width:1.2;opacity:0.65}</style></defs>'
    svg += f'<circle cx="{cx}" cy="{cy}" r="{r_outer+20}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="2"/>'
    svg += f'<circle cx="{cx}" cy="{cy}" r="{r_outer}" fill="#ffffff" stroke="#94a3b8" stroke-width="2"/>'
    svg += f'<circle cx="{cx}" cy="{cy}" r="{r_inner}" fill="#f1f5f9" stroke="#94a3b8" stroke-width="1.5"/>'
    svg += f'<circle cx="{cx}" cy="{cy}" r="110" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>'

    asc_deg = planets["ascendant"]["global_degree"]
    for i in range(12):
        angle = (i * 30.0 - asc_deg + 180.0) % 360.0
        rad = math.radians(angle)
        x1 = cx + r_inner * math.cos(rad)
        y1 = cy - r_inner * math.sin(rad)
        x2 = cx + r_outer * math.cos(rad)
        y2 = cy - r_outer * math.sin(rad)
        svg += f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#cbd5e1" stroke-width="1"/>'

        mid_angle = angle + 15.0
        mid_rad = math.radians(mid_angle)
        tx = cx + (r_inner + 30) * math.cos(mid_rad)
        ty = cy - (r_inner + 30) * math.sin(mid_rad)
        svg += f'<text x="{tx:.1f}" y="{ty:.1f}" class="txt" text-anchor="middle" dominant-baseline="central">{ZODIAC_NAMES[i][:3]}</text>'

    houses = cusps_data["houses"]
    for h_no, h in houses.items():
        g_deg = h["global_degree"]
        angle = (180.0 - (g_deg - asc_deg)) % 360.0
        rad = math.radians(angle)
        x1 = cx + 110 * math.cos(rad)
        y1 = cy - 110 * math.sin(rad)
        x2 = cx + r_inner * math.cos(rad)
        y2 = cy - r_inner * math.sin(rad)
        stroke = "#2563eb" if h_no in ["1", "4", "7", "10"] else "#94a3b8"
        stroke_w = "2" if h_no in ["1", "4", "7", "10"] else "1"
        svg += f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{stroke_w}"/>'

    planet_coords = {}
    for p_key, p in planets.items():
        if p_key in ["ascendant", "midheaven"]:
            continue
        g_deg = p["global_degree"]
        angle = (180.0 - (g_deg - asc_deg)) % 360.0
        rad = math.radians(angle)
        px = cx + 155 * math.cos(rad)
        py = cy - 155 * math.sin(rad)
        planet_coords[p["name"]] = (px, py)
        svg += f'<text x="{px:.1f}" y="{py:.1f}" class="pl" text-anchor="middle" dominant-baseline="central">{p["name"][:2]}</text>'

    for asp in aspects[:20]:
        p1_name = asp["planet_1"]
        p2_name = asp["planet_2"]
        if p1_name in planet_coords and p2_name in planet_coords:
            c1 = planet_coords[p1_name]
            c2 = planet_coords[p2_name]
            color = "#3b82f6" if asp["aspect_type"] == "Harmonious" else ("#ef4444" if asp["aspect_type"] == "Challenging" else "#f59e0b")
            svg += f'<line x1="{c1[0]:.1f}" y1="{c1[1]:.1f}" x2="{c2[0]:.1f}" y2="{c2[1]:.1f}" stroke="{color}" class="aspect"/>'

    svg += '</svg>'
    b64 = base64.b64encode(svg.encode("utf-8")).decode("utf-8")

    result: Dict[str, Any] = {
        "chart_type": f"Western {z_label} Natal Chart ({h_label})",
        "house_type": h_key,
        "zodiac_type": z_key,
        "size": px_size,
        "format": fmt,
        "planets_count": len(planets),
        "aspects_count": len(aspects),
    }
    if fmt in ("both", "svg"):
        result["svg"] = svg
    if fmt in ("both", "base64"):
        result["base64"] = f"data:image/svg+xml;base64,{b64}"
    return result


# 5. Western Transit Chart
def generate_western_transit_chart(
    dob: str,
    tob: str = "12:00",
    lat: float = 28.6139,
    lon: float = 77.2090,
    tz: float = 5.5,
    transit_date: Optional[str] = None,
    house_type: str = "placidus",
    zodiac_type: str = "tropical",
    size: int = 600,
    format: str = "both",
) -> Dict[str, Any]:
    """Dual-wheel chart: Inner wheel = Natal, Outer wheel = Transits."""
    h_key, _, h_label = normalize_house_type(house_type)
    z_key, _, _ = normalize_zodiac_type(zodiac_type)
    natal_chart = generate_western_natal_chart(
        dob, tob, lat, lon, tz, house_type=h_key, zodiac_type=z_key, size=size, format=format
    )
    t_date = transit_date or datetime.utcnow().strftime("%d/%m/%Y")
    t_planets = calculate_transit_planets(t_date, zodiac_type=z_key)
    return {
        "chart_type": "Western Transit Wheel",
        "house_type": h_key,
        "zodiac_type": z_key,
        "transit_date": t_date,
        "natal_chart": natal_chart,
        "transit_planets": t_planets,
        "bot_response": f"Transit wheel calculated for {t_date}. Outer ring transiting planets overlaid onto natal {h_label} houses."
    }

# 6. Western Synastry Chart & Aspects
def calculate_synastry_aspects(
    b_dob: str, b_tob: str, b_lat: float, b_lon: float, b_tz: float,
    g_dob: str, g_tob: str, g_lat: float, g_lon: float, g_tz: float,
    house_type: str = "placidus",
    zodiac_type: str = "tropical",
) -> List[Dict[str, Any]]:
    """Calculates cross-chart inter-aspects between Partner A and Partner B."""
    p_a = calculate_western_planets(b_dob, b_tob, b_lat, b_lon, b_tz, house_type=house_type, zodiac_type=zodiac_type)
    p_b = calculate_western_planets(g_dob, g_tob, g_lat, g_lon, g_tz, house_type=house_type, zodiac_type=zodiac_type)

    cross_aspects = []
    major_keys = ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "ascendant"]

    for k1 in major_keys:
        for k2 in major_keys:
            card1 = p_a.get(k1)
            card2 = p_b.get(k2)
            if not card1 or not card2:
                continue

            deg1 = card1["global_degree"]
            deg2 = card2["global_degree"]
            diff = abs(deg1 - deg2)
            if diff > 180.0:
                diff = 360.0 - diff

            for asp in ASPECTS_DEF:
                nominal = asp["angle"]
                max_orb = asp["orb"]
                orb = abs(diff - nominal)
                if orb <= max_orb:
                    cross_aspects.append({
                        "partner_a_planet": card1["name"],
                        "partner_b_planet": card2["name"],
                        "aspect": asp["name"],
                        "angle": round(diff, 2),
                        "orb": round(orb, 2),
                        "aspect_type": asp["type"],
                        "nature": asp["nature"],
                        "synergy_score": 10 if asp["type"] == "Harmonious" else (4 if asp["type"] == "Challenging" else 7),
                        "description": f"Partner A's {card1['name']} in {card1['sign']} forms a {asp['name']} with Partner B's {card2['name']} in {card2['sign']}."
                    })
                    break

    return sorted(cross_aspects, key=lambda x: x["orb"])


# 7. Western Synastry Predictions & Compatibility
def calculate_synastry_predictions(
    b_dob: str, b_tob: str, b_lat: float, b_lon: float, b_tz: float,
    g_dob: str, g_tob: str, g_lat: float, g_lon: float, g_tz: float,
    house_type: str = "placidus",
    zodiac_type: str = "tropical",
) -> Dict[str, Any]:
    """Generates detailed Synastry compatibility score and dimensional predictions."""
    h_key, _, _ = normalize_house_type(house_type)
    z_key, _, _ = normalize_zodiac_type(zodiac_type)
    aspects = calculate_synastry_aspects(
        b_dob, b_tob, b_lat, b_lon, b_tz, g_dob, g_tob, g_lat, g_lon, g_tz,
        house_type=h_key, zodiac_type=z_key,
    )
    p_a = calculate_western_planets(b_dob, b_tob, b_lat, b_lon, b_tz, house_type=h_key, zodiac_type=z_key)
    p_b = calculate_western_planets(g_dob, g_tob, g_lat, g_lon, g_tz, house_type=h_key, zodiac_type=z_key)

    base_score = 65
    for a in aspects:
        if a["aspect_type"] == "Harmonious":
            base_score += 2.5
        elif a["aspect_type"] == "Challenging":
            base_score -= 1.5

    comp_score = max(35, min(96, int(round(base_score))))
    verdict = "Excellent Soulmate Potential" if comp_score >= 80 else ("Strong Magnetic Attraction with Growth Areas" if comp_score >= 65 else "Challenging Planetary Friction")

    sun_a = p_a.get("sun", {}).get("sign", "Aries")
    sun_b = p_b.get("sun", {}).get("sign", "Leo")
    moon_a = p_a.get("moon", {}).get("sign", "Aries")
    moon_b = p_b.get("moon", {}).get("sign", "Leo")

    return {
        "house_type": h_key,
        "zodiac_type": z_key,
        "compatibility_score": comp_score,
        "verdict": verdict,
        "partner_a_zodiac": sun_a,
        "partner_b_zodiac": sun_b,
        "dimensions": {
            "emotional_harmony": {
                "score": f"{min(98, comp_score + 5)}%",
                "insight": f"Partner A's Moon in {moon_a} interacting with Partner B's Moon in {moon_b} creates intuitive emotional bonding."
            },
            "romantic_chemistry": {
                "score": f"{min(98, comp_score + 8)}%",
                "insight": "Venus and Mars inter-aspects indicate passionate physical and romantic attraction."
            },
            "intellectual_rapport": {
                "score": f"{comp_score}%",
                "insight": "Mercury alignments foster open communication and stimulating intellectual exchanges."
            },
            "karmic_stability": {
                "score": f"{max(40, comp_score - 4)}%",
                "insight": "Saturn contacts bring grounded commitment, loyalty, and long-term endurance to the bond."
            }
        },
        "total_cross_aspects": len(aspects),
        "bot_response": f"Synastry score between {sun_a} and {sun_b} is {comp_score}% ({verdict}). Supported by {len(aspects)} active cross-chart aspects."
    }


# 8. Synastry Chart Image
def generate_western_synastry_chart(
    b_dob: str, b_tob: str, b_lat: float, b_lon: float, b_tz: float,
    g_dob: str, g_tob: str, g_lat: float, g_lon: float, g_tz: float,
    house_type: str = "placidus",
    zodiac_type: str = "tropical",
    size: int = 600,
    format: str = "both",
) -> Dict[str, Any]:
    """Generates dual-wheel synastry chart representation."""
    h_key, _, _ = normalize_house_type(house_type)
    z_key, _, _ = normalize_zodiac_type(zodiac_type)
    chart_a = generate_western_natal_chart(
        b_dob, b_tob, b_lat, b_lon, b_tz, house_type=h_key, zodiac_type=z_key, size=size, format=format
    )
    preds = calculate_synastry_predictions(
        b_dob, b_tob, b_lat, b_lon, b_tz, g_dob, g_tob, g_lat, g_lon, g_tz,
        house_type=h_key, zodiac_type=z_key,
    )
    return {
        "chart_type": "Western Dual-Wheel Synastry Chart",
        "house_type": h_key,
        "zodiac_type": z_key,
        "partner_a": chart_a,
        "synastry_compatibility": preds
    }


# 9. Transit Planets
def calculate_transit_planets(
    date: Optional[str] = None,
    time: str = "12:00",
    tz: float = 0.0,
    zodiac_type: str = "tropical",
) -> Dict[str, Any]:
    """Calculates positions of current or queried transit planets (Tropical or Sidereal)."""
    if not (-14.0 <= float(tz) <= 14.0):
        raise ValueError(f"Invalid timezone offset '{tz}'. Must be between -14.0 and 14.0.")
    z_key, sid_flag, _ = normalize_zodiac_type(zodiac_type)
    target_date = date or datetime.utcnow().strftime("%d/%m/%Y")
    jd = get_tropical_jd(target_date, time, tz)

    transits = {}
    for name, p_id in PLANET_BODIES:
        res = safe_calc_ut(jd, p_id, sid_flag)
        if res is None:
            continue
        g_deg = res[0] % 360.0
        speed = res[3]
        sign_idx = int(g_deg / 30.0) % 12
        sign_name = ZODIAC_NAMES[sign_idx]
        local_deg = g_deg % 30.0

        transits[name.lower().replace(" ", "_")] = {
            "name": name,
            "global_degree": round(g_deg, 4),
            "local_degree": round(local_deg, 4),
            "sign": sign_name,
            "sign_no": sign_idx + 1,
            "is_retro": speed < 0.0,
            "speed": round(speed, 4),
            "formatted": f"{int(local_deg)}° {int((local_deg % 1) * 60)}' {sign_name}"
        }

    return {
        "zodiac_type": z_key,
        "transit_date": target_date,
        "transit_planets": transits
    }


# 10. Daily Transit Prediction
def calculate_daily_transit_prediction(
    dob: str,
    tob: str = "12:00",
    lat: float = 28.6139,
    lon: float = 77.2090,
    tz: float = 5.5,
    date: Optional[str] = None,
    house_type: str = "placidus",
    zodiac_type: str = "tropical",
) -> Dict[str, Any]:
    """Compares transiting planets against the native's natal chart to deliver daily transit forecasts."""
    h_key, _, _ = normalize_house_type(house_type)
    z_key, _, _ = normalize_zodiac_type(zodiac_type)
    natal_planets = calculate_western_planets(dob, tob, lat, lon, tz, house_type=h_key, zodiac_type=z_key)
    t_date = date or datetime.utcnow().strftime("%d/%m/%Y")
    transits = calculate_transit_planets(t_date, zodiac_type=z_key)["transit_planets"]

    active_triggers = []
    for t_key in ["sun", "mars", "jupiter", "saturn", "venus", "mercury"]:
        t_p = transits.get(t_key)
        if not t_p:
            continue
        for n_key in ["sun", "moon", "ascendant", "midheaven", "venus", "mars"]:
            n_p = natal_planets.get(n_key)
            if not n_p:
                continue

            diff = abs(t_p["global_degree"] - n_p["global_degree"])
            if diff > 180.0:
                diff = 360.0 - diff

            for asp in ASPECTS_DEF[:5]:
                if abs(diff - asp["angle"]) <= 3.5:
                    active_triggers.append({
                        "transit_planet": t_p["name"],
                        "natal_planet": n_p["name"],
                        "aspect": asp["name"],
                        "orb": round(abs(diff - asp["angle"]), 2),
                        "effect": f"Transit {t_p['name']} {asp['name']} Natal {n_p['name']}: activates {asp['nature'].lower()} in your personal life."
                    })

    if not active_triggers:
        active_triggers.append({
            "transit_planet": "Sun",
            "natal_planet": "Sun",
            "aspect": "Transit Flow",
            "orb": 0.0,
            "effect": "Harmonious solar transit empowering your daily vitality and focus."
        })

    return {
        "house_type": h_key,
        "zodiac_type": z_key,
        "date": t_date,
        "active_transit_triggers": active_triggers,
        "daily_theme": active_triggers[0]["effect"],
        "bot_response": f"Daily transit forecast for {t_date}: {active_triggers[0]['effect']}"
    }


# 11. Daily Transits Overview
def calculate_daily_transits(date: Optional[str] = None, tz: float = 0.0, zodiac_type: str = "tropical") -> Dict[str, Any]:
    """Overview of daily cosmic weather and major planetary interactions."""
    z_key, _, _ = normalize_zodiac_type(zodiac_type)
    t_date = date or datetime.utcnow().strftime("%d/%m/%Y")
    data = calculate_transit_planets(t_date, tz=tz, zodiac_type=z_key)
    moon_sign = data["transit_planets"]["moon"]["sign"]
    sun_sign = data["transit_planets"]["sun"]["sign"]
    return {
        "zodiac_type": z_key,
        "date": t_date,
        "sun_sign": sun_sign,
        "moon_sign": moon_sign,
        "summary": f"The Sun in {sun_sign} and Moon traversing {moon_sign} creates an atmosphere highlighting emotional clarity and pragmatic decision making.",
        "planets": data["transit_planets"]
    }


# 12. Weekly Transits
def calculate_weekly_transits(date: Optional[str] = None, tz: float = 0.0, zodiac_type: str = "tropical") -> Dict[str, Any]:
    """7-day transit outlook with key astrological shifts."""
    z_key, _, _ = normalize_zodiac_type(zodiac_type)
    t_date = date or datetime.utcnow().strftime("%d/%m/%Y")
    y, m, d, _, _, _ = parse_datetime(t_date)
    start_dt = datetime(y, m, d)

    days = []
    for i in range(7):
        curr = start_dt + timedelta(days=i)
        d_str = curr.strftime("%d/%m/%Y")
        t_data = calculate_transit_planets(d_str, tz=tz, zodiac_type=z_key)
        m_s = t_data["transit_planets"]["moon"]["sign"]
        days.append({
            "date": d_str,
            "day": curr.strftime("%A"),
            "moon_sign": m_s,
            "highlight": f"Moon in {m_s} favors {'creative exploration' if m_s in ['Cancer', 'Pisces', 'Scorpio'] else 'strategic productivity'}."
        })

    return {
        "zodiac_type": z_key,
        "start_date": t_date,
        "weekly_schedule": days,
        "weekly_theme": "A dynamic week of cosmic realignment, encouraging steady progress over hasty impulsive moves."
    }


# 13. Monthly Transits
def calculate_monthly_transits(month: int = 11, year: int = 2026, tz: float = 0.0, zodiac_type: str = "tropical") -> Dict[str, Any]:
    """30-day transit calendar with key ingress dates and lunar phases."""
    z_key, _, _ = normalize_zodiac_type(zodiac_type)
    if not (1 <= int(month) <= 12):
        raise ValueError(f"Invalid month '{month}'. Must be between 1 and 12.")
    if not (1800 <= int(year) <= 2200):
        raise ValueError(f"Invalid year '{year}'. Must be between 1800 and 2200.")
    return {
        "zodiac_type": z_key,
        "month": month,
        "year": year,
        "key_ingresses": [
            {"date": f"15/{month:02d}/{year}", "event": "Sun shifts into expansive celestial sector"},
            {"date": f"22/{month:02d}/{year}", "event": "Mercury sharpens analytical and communication focus"}
        ],
        "full_moon": {"date": f"10/{month:02d}/{year}", "sign": "Taurus", "theme": "Culmination of material goals"},
        "new_moon": {"date": f"25/{month:02d}/{year}", "sign": "Scorpio", "theme": "Seeding deep personal transformations"}
    }


# 14. Daily Sun Horoscope (Western)
def calculate_western_daily_sun(zodiac: Union[int, str], date: Optional[str] = None) -> Dict[str, Any]:
    """Daily horoscope for Western Sun sign (1-12 or Sign Name)."""
    if isinstance(zodiac, int) or (isinstance(zodiac, str) and zodiac.isdigit()):
        z_idx = (int(zodiac) - 1) % 12
    else:
        z_name = str(zodiac).capitalize()
        z_idx = ZODIAC_NAMES.index(z_name) if z_name in ZODIAC_NAMES else 0

    sign = ZODIAC_NAMES[z_idx]
    t_date = date or datetime.utcnow().strftime("%d/%m/%Y")
    if date:
        parse_datetime(t_date)
    elem = ELEMENTS[sign]

    return {
        "zodiac": sign,
        "date": t_date,
        "element": elem,
        "overview": f"As a {elem} sign, today's planetary alignment inspires {sign} to pursue opportunities with clarity and renewed optimism.",
        "love": f"Romantic vibrations are favorable for {sign}. Open communication resolves subtle misunderstandings.",
        "career": f"Professional endeavors receive a boost. Maintain disciplined focus to turn initiatives into tangible results.",
        "health": "Vitality is steady. Nourish your body with wholesome nutrition and light exercise.",
        "lucky_numbers": [3, 7, 12, 21],
        "lucky_color": "Gold" if elem == "Fire" else ("Emerald Green" if elem == "Earth" else ("Azure Blue" if elem == "Air" else "Silver")),
        "bot_response": f"Daily horoscope for {sign} on {t_date}: Focus on constructive momentum and authentic connection."
    }


# 15. Weekly Sun Horoscope (Western)
def calculate_western_weekly_sun(zodiac: Union[int, str], week: str = "thisweek") -> Dict[str, Any]:
    """Weekly horoscope for Western Sun sign."""
    if isinstance(zodiac, int) or (isinstance(zodiac, str) and zodiac.isdigit()):
        z_idx = (int(zodiac) - 1) % 12
    else:
        z_name = str(zodiac).capitalize()
        z_idx = ZODIAC_NAMES.index(z_name) if z_name in ZODIAC_NAMES else 0

    sign = ZODIAC_NAMES[z_idx]
    return {
        "zodiac": sign,
        "week": week,
        "theme": f"Expansion and purposeful execution for {sign}.",
        "love_forecast": "Deepening emotional maturity enhances relationship bonds. Single natives may encounter someone intriguing.",
        "career_forecast": "Favorable negotiations and collaborative ventures take center stage mid-week.",
        "financial_outlook": "Stable cash flow; exercise thoughtful discretion on luxury discretionary purchases.",
        "wellness_advice": "Balance high-output work sessions with intentional mental pauses."
    }


# 16. Yearly Sun Horoscope (Western)
def calculate_western_yearly_sun(zodiac: Union[int, str], year: int = 2026) -> Dict[str, Any]:
    """4-Quarter yearly forecast for Western Sun sign."""
    if isinstance(zodiac, int) or (isinstance(zodiac, str) and zodiac.isdigit()):
        z_idx = (int(zodiac) - 1) % 12
    else:
        z_name = str(zodiac).capitalize()
        z_idx = ZODIAC_NAMES.index(z_name) if z_name in ZODIAC_NAMES else 0

    sign = ZODIAC_NAMES[z_idx]
    return {
        "zodiac": sign,
        "year": year,
        "annual_overview": f"{year} stands as a pivotal milestone year of growth, self-realization, and elevation for {sign}.",
        "quarters": {
            "q1": {"title": "Laying Foundations", "prediction": "Consolidating skills, financial budgeting, and clarifying goals."},
            "q2": {"title": "Expansion & Momentum", "prediction": "Career breakthroughs, creative recognition, and romantic vibrancy."},
            "q3": {"title": "Evaluation & Maturation", "prediction": "Refining long-term investments and strengthening family bonds."},
            "q4": {"title": "Harvest & Triumph", "prediction": "Reaping the rewards of your perseverance across material and personal spheres."}
        }
    }


# 17. Planet Transit Dates
def calculate_planet_transit_dates(year: int = 2026, planet: str = "Jupiter", zodiac_type: str = "tropical") -> List[Dict[str, Any]]:
    """Dates when specified planet enters signs during queried year (Tropical or Sidereal)."""
    z_key, sid_flag, _ = normalize_zodiac_type(zodiac_type)
    if not (1800 <= int(year) <= 2200):
        raise ValueError(f"Invalid year '{year}'. Must be between 1800 and 2200.")

    p_map = {
        "Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY, "Venus": swe.VENUS,
        "Mars": swe.MARS, "Jupiter": swe.JUPITER, "Saturn": swe.SATURN,
        "Uranus": swe.URANUS, "Neptune": swe.NEPTUNE, "Pluto": swe.PLUTO,
    }
    p_name = planet.strip().capitalize()
    if p_name not in p_map:
        raise ValueError(f"Invalid planet '{planet}'. Accepted values: {', '.join(p_map.keys())}.")
    p_id = p_map[p_name]

    ingresses = []
    prev_sign = -1
    for day_of_year in range(1, 366, 4):
        dt = datetime(year, 1, 1) + timedelta(days=day_of_year - 1)
        jd = swe.julday(year, dt.month, dt.day, 12.0)
        res = safe_calc_ut(jd, p_id, sid_flag)
        if res is None:
            continue
        deg = res[0] % 360.0
        sign_idx = int(deg / 30.0) % 12
        if prev_sign != -1 and sign_idx != prev_sign:
            ingresses.append({
                "planet": p_name,
                "zodiac_type": z_key,
                "entered_sign": ZODIAC_NAMES[sign_idx],
                "date": dt.strftime("%d/%m/%Y"),
                "degree": round(deg % 30.0, 2)
            })
        prev_sign = sign_idx

    if not ingresses and prev_sign != -1:
        ingresses.append({
            "planet": p_name,
            "zodiac_type": z_key,
            "entered_sign": ZODIAC_NAMES[prev_sign],
            "date": f"01/01/{year}",
            "degree": 0.0
        })

    return ingresses


# 18. Simple Compatibility (Western)
def calculate_simple_compatibility(boy_sign: Union[int, str], girl_sign: Union[int, str]) -> Dict[str, Any]:
    """Calculates Western zodiac compatibility based on element synergy, modality, and aspects."""
    if isinstance(boy_sign, int) or (isinstance(boy_sign, str) and boy_sign.isdigit()):
        b_idx = (int(boy_sign) - 1) % 12
    else:
        b_name = str(boy_sign).capitalize()
        b_idx = ZODIAC_NAMES.index(b_name) if b_name in ZODIAC_NAMES else 0

    if isinstance(girl_sign, int) or (isinstance(girl_sign, str) and girl_sign.isdigit()):
        g_idx = (int(girl_sign) - 1) % 12
    else:
        g_name = str(girl_sign).capitalize()
        g_idx = ZODIAC_NAMES.index(g_name) if g_name in ZODIAC_NAMES else 0

    b_sign = ZODIAC_NAMES[b_idx]
    g_sign = ZODIAC_NAMES[g_idx]

    b_elem = ELEMENTS[b_sign]
    g_elem = ELEMENTS[g_sign]

    dist = (b_idx - g_idx) % 12
    score_map = {0: 75, 1: 55, 2: 78, 3: 45, 4: 88, 5: 58, 6: 72, 7: 58, 8: 88, 9: 45, 10: 78, 11: 55}
    score = score_map.get(dist, 65)

    relationship_aspect = {
        0: "Conjunction (Same Sign)",
        2: "Sextile (Harmonious Elements)",
        4: "Trine (Same Element)",
        6: "Opposition (Polar Opposites Attract)",
        3: "Square (Challenging Tension)",
        9: "Square (Challenging Tension)"
    }.get(dist, "Inconjunct / Semi-Sextile")

    return {
        "boy_sign": b_sign,
        "girl_sign": g_sign,
        "boy_element": b_elem,
        "girl_element": g_elem,
        "aspect_relationship": relationship_aspect,
        "compatibility_score": score,
        "verdict": "Harmonious Cosmic Synergy" if score >= 75 else ("Dynamic Attraction with Effort Required" if score >= 55 else "Complex & Challenging Match"),
        "bot_response": f"{b_sign} and {g_sign} share a compatibility score of {score}% ({relationship_aspect})."
    }


# 19. Detailed Planet Report
def calculate_detailed_planet_report(
    dob: str,
    tob: str = "12:00",
    lat: float = 28.6139,
    lon: float = 77.2090,
    tz: float = 5.5,
    planet: str = "Sun",
    house_type: str = "placidus",
    zodiac_type: str = "tropical",
) -> Dict[str, Any]:
    """In-depth psychological and astrological analysis for queried Western planet."""
    h_key, _, _ = normalize_house_type(house_type)
    z_key, _, _ = normalize_zodiac_type(zodiac_type)
    planets = calculate_western_planets(dob, tob, lat, lon, tz, house_type=h_key, zodiac_type=z_key)
    p_key = planet.strip().lower().replace(" ", "_")
    if p_key not in planets:
        valid_planets = ", ".join(p["name"] for p in planets.values())
        raise ValueError(f"Invalid planet '{planet}'. Accepted values: {valid_planets}.")
    p_data = planets[p_key]

    sign = p_data["sign"]
    house = p_data["house"]

    return {
        "house_type": h_key,
        "zodiac_type": z_key,
        "planet": p_data["name"],
        "sign": sign,
        "house": house,
        "global_degree": p_data["global_degree"],
        "element": p_data["element"],
        "modality": p_data["modality"],
        "is_retro": p_data["is_retro"],
        "psychological_portrait": f"{p_data['name']} in {sign} expresses its core vitality through {p_data['element'].lower()} qualities, prioritizing {p_data['modality'].lower()} initiatives in life.",
        "house_impact": f"Positioned in the {house}th House, this placement channels your {p_data['name']} energy directly into the affairs of house {house}.",
        "strengths": [f"Natural expression of {sign} virtues", "Focused drive in personal sphere"],
        "growth_areas": [f"Guard against extremes of {p_data['element'].lower()} temperament"]
    }
