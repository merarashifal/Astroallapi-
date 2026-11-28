from core.planets import calculate_planet_details

PARASHARA_RULES = {
    'Sun': {
        'Sun': [1, 2, 4, 7, 8, 9, 10, 11],
        'Moon': [3, 6, 10, 11],
        'Mars': [1, 2, 4, 7, 8, 9, 10, 11],
        'Mercury': [3, 5, 6, 9, 10, 11, 12],
        'Jupiter': [5, 6, 9, 11],
        'Venus': [6, 7, 12],
        'Saturn': [1, 2, 4, 7, 8, 9, 10, 11],
        'Ascendant': [3, 4, 6, 10, 11, 12],
    },
    'Moon': {
        'Sun': [3, 6, 7, 8, 10, 11],
        'Moon': [1, 3, 6, 7, 10, 11],
        'Mars': [2, 3, 5, 6, 9, 10, 11],
        'Mercury': [1, 3, 4, 5, 7, 8, 10, 11],
        'Jupiter': [1, 4, 7, 8, 10, 11, 12],
        'Venus': [3, 4, 5, 7, 9, 10, 11],
        'Saturn': [3, 5, 6, 11],
        'Ascendant': [3, 6, 10, 11],
    },
    'Mars': {
        'Sun': [3, 5, 6, 10, 11],
        'Moon': [3, 6, 11],
        'Mars': [1, 2, 4, 7, 8, 10, 11],
        'Mercury': [3, 5, 6, 11],
        'Jupiter': [6, 10, 11, 12],
        'Venus': [6, 8, 11, 12],
        'Saturn': [1, 4, 7, 8, 9, 10, 11],
        'Ascendant': [1, 3, 6, 10, 11],
    },
    'Mercury': {
        'Sun': [5, 6, 9, 11, 12],
        'Moon': [2, 4, 6, 8, 10, 11],
        'Mars': [1, 2, 4, 7, 8, 9, 10, 11],
        'Mercury': [1, 3, 5, 6, 9, 10, 11, 12],
        'Jupiter': [6, 8, 11, 12],
        'Venus': [1, 2, 3, 4, 5, 8, 9, 11],
        'Saturn': [1, 2, 4, 7, 8, 9, 10, 11],
        'Ascendant': [1, 2, 4, 6, 8, 10, 11],
    },
    'Jupiter': {
        'Sun': [1, 2, 3, 4, 7, 8, 9, 10, 11],
        'Moon': [2, 5, 7, 9, 11],
        'Mars': [1, 2, 4, 7, 8, 10, 11],
        'Mercury': [1, 2, 4, 5, 6, 9, 10, 11],
        'Jupiter': [1, 2, 3, 4, 7, 8, 10, 11],
        'Venus': [2, 5, 6, 9, 10, 11],
        'Saturn': [3, 5, 6, 12],
        'Ascendant': [1, 2, 4, 5, 6, 7, 9, 10, 11],
    },
    'Venus': {
        'Sun': [8, 11, 12],
        'Moon': [1, 2, 3, 4, 5, 8, 9, 11, 12],
        'Mars': [3, 5, 6, 9, 11, 12],
        'Mercury': [3, 5, 6, 9, 11],
        'Jupiter': [5, 8, 9, 10, 11],
        'Venus': [1, 2, 3, 4, 5, 8, 9, 10, 11],
        'Saturn': [3, 4, 5, 8, 9, 10, 11],
        'Ascendant': [1, 2, 3, 4, 5, 8, 9, 11],
    },
    'Saturn': {
        'Sun': [1, 2, 4, 7, 8, 10, 11],
        'Moon': [3, 6, 11],
        'Mars': [3, 5, 6, 10, 11, 12],
        'Mercury': [6, 8, 9, 10, 11, 12],
        'Jupiter': [5, 6, 11, 12],
        'Venus': [6, 11, 12],
        'Saturn': [3, 5, 6, 11],
        'Ascendant': [1, 3, 4, 6, 10, 11],
    },
    'Ascendant': {
        'Sun': [3, 4, 6, 10, 11, 12],
        'Moon': [3, 6, 10, 11, 12],
        'Mars': [1, 3, 6, 10, 11],
        'Mercury': [1, 2, 4, 6, 8, 10, 11],
        'Jupiter': [1, 2, 4, 5, 6, 7, 8, 9, 10, 11],
        'Venus': [1, 2, 3, 4, 5, 8, 9],
        'Saturn': [1, 3, 4, 6, 10, 11],
        'Ascendant': [3, 6, 10, 11],
    }
}

ASHTAK_ORDER = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Ascendant"]

def calculate_ashtakvarga(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes Parashara Bhinna Ashtakvarga (BAV) for all 7 planets + Lagna,
    and composite Sarvashtakavarga (SAV) points for all 12 rashis (337 bindus total).
    Matches VedicAstroAPI 1:1.
    """
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    
    planet_signs = {
        "Sun": p_data["1"]["rasi_no"] - 1,
        "Moon": p_data["2"]["rasi_no"] - 1,
        "Mars": p_data["3"]["rasi_no"] - 1,
        "Mercury": p_data["4"]["rasi_no"] - 1,
        "Jupiter": p_data["5"]["rasi_no"] - 1,
        "Venus": p_data["6"]["rasi_no"] - 1,
        "Saturn": p_data["7"]["rasi_no"] - 1,
        "Ascendant": p_data["0"]["rasi_no"] - 1,
    }

    ashtakvarga_points = []
    for p in ASHTAK_ORDER:
        sign_pts = [0] * 12
        rules = PARASHARA_RULES[p]
        for src_p, houses in rules.items():
            src_sign = planet_signs[src_p]
            for h in houses:
                sign_pts[(src_sign + (h - 1)) % 12] += 1
        ashtakvarga_points.append(sign_pts)

    # Sarvashtakavarga (SAV) is the sum across the 7 planets (0 to 6)
    ashtakvarga_total = [sum(ashtakvarga_points[i][s] for i in range(7)) for s in range(12)]

    return {
        "status": 200,
        "response": {
            "ashtakvarga_order": ASHTAK_ORDER,
            "ashtakvarga_points": ashtakvarga_points,
            "ashtakvarga_total": ashtakvarga_total
        }
    }

def calculate_binnashtakvarga(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, planet: str = "Sun", lang: str = "en"):
    """
    Computes individual Bhinna Ashtakvarga contribution table (0s and 1s) for the specified planet
    across all 8 contributing bodies (Ascendant + 7 planets) and 12 signs.
    """
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    planet_signs = {
        "Sun": p_data["1"]["rasi_no"] - 1,
        "Moon": p_data["2"]["rasi_no"] - 1,
        "Mars": p_data["3"]["rasi_no"] - 1,
        "Mercury": p_data["4"]["rasi_no"] - 1,
        "Jupiter": p_data["5"]["rasi_no"] - 1,
        "Venus": p_data["6"]["rasi_no"] - 1,
        "Saturn": p_data["7"]["rasi_no"] - 1,
        "Ascendant": p_data["0"]["rasi_no"] - 1,
    }

    p_cap = planet.capitalize()
    if p_cap not in PARASHARA_RULES:
        p_cap = "Sun"

    rules = PARASHARA_RULES[p_cap]
    bav_dict = {}
    contributor_order = ["Ascendant", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Saturn", "Venus"]
    
    for src_p in contributor_order:
        row = [0] * 12
        houses = rules.get(src_p, [])
        src_sign = planet_signs[src_p]
        for h in houses:
            row[(src_sign + (h - 1)) % 12] = 1
        bav_dict[src_p] = row

    return {
        "status": 200,
        "response": bav_dict
    }

