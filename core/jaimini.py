from core.planets import calculate_planet_details
from core.ephemeris import SIGN_LORDS, SIGNS_EN
from core.dasha_meta import get_translated_karaka

KARAKA_NAMES = [
    ("Atma", "Atmakaraka", "Self"),
    ("Amatya", "Amatyakaraka", "Wealth"),
    ("Bhratru", "Bhratrukaraka", "Siblings"),
    ("Matri", "Matrikaraka", "Mother"),
    ("Putra", "Putrakaraka", "Children"),
    ("Gnati", "Gnatikaraka", "Relations"),
    ("Dara", "Darakaraka", "Spouse"),
]

def calculate_jaimini_karakas(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Calculates the 7 Chara Karakas (variable signifiers) according to Jaimini Sutras.
    Planets (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn) ordered by local_degree.
    Matches VedicAstroAPI 1:1.
    """
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]

    # 7 classical planets
    planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    planet_details_list = []
    
    # ID mapping: 1=Sun, 2=Moon, 3=Mars, 4=Mercury, 5=Jupiter, 6=Venus, 7=Saturn
    for pid in range(1, 8):
        p_info = p_data[str(pid)]
        planet_details_list.append(p_info)

    # Sort ascending by local_degree (matching VedicAstroAPI's exact Karaka assignment)
    sorted_planets = sorted(planet_details_list, key=lambda x: x["local_degree"])

    response = {}
    for i in range(7):
        code, full_k_name, sig = KARAKA_NAMES[i]
        k_name_tr, sig_tr = get_translated_karaka(code, lang)
        p = sorted_planets[i]
        response[code] = {
            "name": k_name_tr,
            "planet": p["full_name"],
            "siginfier": sig_tr,
            "house": p["house"],
            "zodiac": p["zodiac"],
            "rasi_no": p["rasi_no"],
            "local_degree": p["local_degree"],
            "global_degree": p["global_degree"]
        }

    return {
        "status": 200,
        "response": response
    }

def calculate_arudha_padas(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Calculates Arudha Padas for all 12 houses (AL, A2..A11, UL) with classical Jaimini exceptions.
    Matches VedicAstroAPI 1:1.
    """
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    asc_sign = p_data["0"]["rasi_no"] - 1  # 0-indexed

    planet_sign_map = {
        "Sun": p_data["1"]["rasi_no"] - 1,
        "Moon": p_data["2"]["rasi_no"] - 1,
        "Mars": p_data["3"]["rasi_no"] - 1,
        "Mercury": p_data["4"]["rasi_no"] - 1,
        "Jupiter": p_data["5"]["rasi_no"] - 1,
        "Venus": p_data["6"]["rasi_no"] - 1,
        "Saturn": p_data["7"]["rasi_no"] - 1,
    }

    response = {}
    for h in range(1, 13):
        h_sign = (asc_sign + (h - 1)) % 12
        lord = SIGN_LORDS[h_sign]
        lord_sign = planet_sign_map[lord]
        dist = (lord_sign - h_sign) % 12
        pada_sign = (lord_sign + dist) % 12

        # Jaimini exceptions:
        # If pada falls in same house (1st) or 7th house from source, add 10 houses (9 signs forward)
        if pada_sign == h_sign:
            pada_sign = (pada_sign + 9) % 12
        elif pada_sign == (h_sign + 6) % 12:
            pada_sign = (pada_sign + 9) % 12

        # Name mapping: House 1 = AL (Arudha Lagna), House 12 = UL (Upapada), others = A2..A11
        if h == 1:
            name = "AL"
        elif h == 12:
            name = "UL"
        else:
            name = f"A{h}"

        response[str(h)] = {
            "lord": lord,
            "name": name,
            "rasi_no": pada_sign + 1,
            "zodiac": SIGNS_EN[pada_sign]
        }

    return {
        "status": 200,
        "response": response
    }
