from core.planets import calculate_planet_details
from core.i18n import translate_planet, translate_sign

PLANET_SHORT = {
    "Ascendant": "As",
    "Sun": "Su",
    "Moon": "Mo",
    "Mars": "Ma",
    "Mercury": "Me",
    "Jupiter": "Ju",
    "Venus": "Ve",
    "Saturn": "Sa",
    "Rahu": "Ra",
    "Ketu": "Ke"
}

PLANET_SHORT_HI = {
    "Ascendant": "लग्न",
    "Sun": "सूर्य",
    "Moon": "चंद्र",
    "Mars": "मंगल",
    "Mercury": "बुध",
    "Jupiter": "गुरु",
    "Venus": "शुक्र",
    "Saturn": "शनि",
    "Rahu": "राहु",
    "Ketu": "केतु"
}

def get_chart_data(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, div: str = "D1", lang: str = "en"):
    """
    Computes structured house-by-house planet distribution for D1 (Rasi) or D9 (Navamsha).
    """
    p_details = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    
    # Lagna and 9 planets
    planets_info = []
    # 0 = Lagna, 1..9 = Sun..Ketu
    for key in ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]:
        p = p_details[key]
        p_name = p["full_name"]
        g_deg = p["global_degree"]
        is_retro = p.get("retro", False)
        
        if div.upper() == "D9":
            # Navamsha sign (0-indexed: 0=Aries..11=Pisces)
            nav_sign = int(g_deg / (360.0 / 108.0)) % 12
            rasi_no = nav_sign + 1
        else:
            # D1 Rasi sign
            rasi_no = p["rasi_no"]

        planets_info.append({
            "name": p_name,
            "display_name": PLANET_SHORT_HI.get(p_name, p_name[:2]) if lang == "hi" else PLANET_SHORT.get(p_name, p_name[:2]),
            "degree": round(p["local_degree"], 2),
            "rasi_no": rasi_no,
            "retro": is_retro
        })

    asc_rasi = planets_info[0]["rasi_no"]

    # Assign house 1..12 from Lagna
    houses = {h: {"rasi_no": ((asc_rasi - 1 + (h - 1)) % 12) + 1, "planets": []} for h in range(1, 13)}
    
    for p in planets_info:
        # Calculate house (1-indexed)
        h_num = ((p["rasi_no"] - asc_rasi) % 12) + 1
        houses[h_num]["planets"].append(p)

    return {
        "status": 200,
        "div": div.upper(),
        "lagna_rasi": asc_rasi,
        "houses": houses
    }

def generate_chart_svg(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, div: str = "D1", style: str = "north", color: str = "000", lang: str = "en") -> str:
    """
    Generates pure vector SVG for North Indian or South Indian Kundali.
    """
    chart_info = get_chart_data(dob, tob, lat, lon, tz, div, lang)
    houses = chart_info["houses"]

    stroke_color = f"#{color}" if not color.startswith("#") else color
    bg_color = "#FFFFFF"
    text_color = "#1F222E"
    rasi_num_color = "#888888"

    if style.lower() == "south":
        return _render_south_indian_svg(houses, stroke_color, bg_color, text_color, rasi_num_color)
    else:
        return _render_north_indian_svg(houses, stroke_color, bg_color, text_color, rasi_num_color)

def _render_north_indian_svg(houses, stroke, bg, text_col, rasi_col):
    # Fixed House Coordinates in a 500x500 box for North Indian Chart
    house_centers = {
        1: (250, 140),
        2: (125, 75),
        3: (75, 125),
        4: (140, 250),
        5: (75, 375),
        6: (125, 425),
        7: (250, 360),
        8: (375, 425),
        9: (425, 375),
        10: (360, 250),
        11: (425, 125),
        12: (375, 75)
    }

    rasi_num_positions = {
        1: (250, 230),
        2: (220, 115),
        3: (115, 220),
        4: (230, 250),
        5: (115, 280),
        6: (220, 385),
        7: (250, 270),
        8: (280, 385),
        9: (385, 280),
        10: (270, 250),
        11: (385, 220),
        12: (280, 115)
    }

    svg_lines = [
        f'<?xml version="1.0" encoding="UTF-8"?>',
        f'<!-- Engine: MeraRashifal In-House Standalone Microservice (Swiss Ephemeris 2.10) -->',
        f'<svg height="500" width="500" xmlns="http://www.w3.org/2000/svg" data-engine="in-house-local-api" data-source="http://127.0.0.1:8000" style="background:{bg}; font-family:sans-serif;">',
        # Outer Border
        f'<rect x="2" y="2" width="496" height="496" fill="none" stroke="{stroke}" stroke-width="3"/>',
        # Main Diagonals
        f'<line x1="0" y1="0" x2="500" y2="500" stroke="{stroke}" stroke-width="2"/>',
        f'<line x1="500" y1="0" x2="0" y2="500" stroke="{stroke}" stroke-width="2"/>',
        # Inner Diamond
        f'<line x1="250" y1="0" x2="0" y2="250" stroke="{stroke}" stroke-width="2"/>',
        f'<line x1="250" y1="0" x2="500" y2="250" stroke="{stroke}" stroke-width="2"/>',
        f'<line x1="250" y1="500" x2="500" y2="250" stroke="{stroke}" stroke-width="2"/>',
        f'<line x1="250" y1="500" x2="0" y2="250" stroke="{stroke}" stroke-width="2"/>'
    ]

    for h in range(1, 13):
        h_data = houses[h]
        # Rasi number
        rx, ry = rasi_num_positions[h]
        svg_lines.append(f'<text x="{rx}" y="{ry}" font-size="11" fill="{rasi_col}" text-anchor="middle" font-weight="bold">{h_data["rasi_no"]}</text>')

        # Planets text
        cx, cy = house_centers[h]
        planets = h_data["planets"]
        if planets:
            # Group planets into lines of 2
            line_y = cy - (len(planets) * 7)
            for idx, p in enumerate(planets):
                retro_str = "(R)" if p["retro"] else ""
                txt = f"{p['display_name']}{retro_str}"
                svg_lines.append(f'<text x="{cx}" y="{line_y + (idx * 16)}" font-size="12" fill="{text_col}" text-anchor="middle" font-weight="bold">{txt}</text>')

    svg_lines.append('</svg>')
    return "\n".join(svg_lines)

def _render_south_indian_svg(houses, stroke, bg, text_col, rasi_col):
    # 4x4 Grid - Fixed signs in South Indian style
    # Top: Pisces (12), Aries (1), Taurus (2), Gemini (3)
    # Right: Cancer (4), Leo (5)
    # Bottom: Virgo (6), Libra (7), Scorpio (8), Sagittarius (9)
    # Left: Capricorn (10), Aquarius (11)
    
    # Map rasi_no to box grid (row, col)
    rasi_to_grid = {
        12: (0, 0), 1: (0, 1), 2: (0, 2), 3: (0, 3),
        11: (1, 0),                         4: (1, 3),
        10: (2, 0),                         5: (2, 3),
        9: (3, 0),  8: (3, 1), 7: (3, 2),  6: (3, 3)
    }

    svg_lines = [
        f'<?xml version="1.0" encoding="UTF-8"?>',
        f'<!-- Engine: MeraRashifal In-House Standalone Microservice (Swiss Ephemeris 2.10) -->',
        f'<svg height="500" width="500" xmlns="http://www.w3.org/2000/svg" data-engine="in-house-local-api" data-source="http://127.0.0.1:8000" style="background:{bg}; font-family:sans-serif;">',
        # Outer Border
        f'<rect x="2" y="2" width="496" height="496" fill="none" stroke="{stroke}" stroke-width="3"/>',
        # Inner 2x2 empty box cutout
        f'<rect x="125" y="125" width="250" height="250" fill="none" stroke="{stroke}" stroke-width="2"/>',
        # Horizontal grid lines
        f'<line x1="0" y1="125" x2="500" y2="125" stroke="{stroke}" stroke-width="2"/>',
        f'<line x1="0" y1="250" x2="125" y2="250" stroke="{stroke}" stroke-width="2"/>',
        f'<line x1="375" y1="250" x2="500" y2="250" stroke="{stroke}" stroke-width="2"/>',
        f'<line x1="0" y1="375" x2="500" y2="375" stroke="{stroke}" stroke-width="2"/>',
        # Vertical grid lines
        f'<line x1="125" y1="0" x2="125" y2="500" stroke="{stroke}" stroke-width="2"/>',
        f'<line x1="250" y1="0" x2="250" y2="125" stroke="{stroke}" stroke-width="2"/>',
        f'<line x1="250" y1="375" x2="250" y2="500" stroke="{stroke}" stroke-width="2"/>',
        f'<line x1="375" y1="0" x2="375" y2="500" stroke="{stroke}" stroke-width="2"/>'
    ]

    # Map houses by rasi_no
    rasi_houses = {h_data["rasi_no"]: (h_num, h_data["planets"]) for h_num, h_data in houses.items()}

    box_w = 125
    box_h = 125

    for rasi_no, (row, col) in rasi_to_grid.items():
        x0 = col * box_w
        y0 = row * box_h
        cx = x0 + (box_w / 2)
        cy = y0 + 35

        h_num, planets = rasi_houses.get(rasi_no, (0, []))
        
        # Mark Lagna / Asc if house 1
        if h_num == 1:
            svg_lines.append(f'<line x1="{x0}" y1="{y0}" x2="{x0 + 35}" y2="{y0 + 35}" stroke="{stroke}" stroke-width="2"/>')
            svg_lines.append(f'<text x="{x0 + 10}" y="{y0 + 25}" font-size="10" fill="{text_col}" font-weight="bold">ASC</text>')

        # Render planets
        if planets:
            for idx, p in enumerate(planets):
                retro_str = "(R)" if p["retro"] else ""
                txt = f"{p['display_name']}{retro_str}"
                svg_lines.append(f'<text x="{cx}" y="{cy + (idx * 16)}" font-size="11" fill="{text_col}" text-anchor="middle" font-weight="bold">{txt}</text>')

    svg_lines.append('</svg>')
    return "\n".join(svg_lines)
