import swisseph as swe
from core.ephemeris import init_thread_ephe, get_julian_day, parse_date_time, SIGNS_EN, SIGN_LORDS, NAKSHATRAS_EN, NAKSHATRA_LORDS
from core.planets import calculate_planet_details

KP_DASHA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
KP_DASHA_YEARS = {
    "Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
    "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17
}

PLANET_SHORT = {
    "Ascendant": "As", "Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me",
    "Jupiter": "Ju", "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke",
    "Uranus": "Ur", "Neptune": "Ne", "Pluto": "Pl"
}

def get_kp_sub_and_sub_sub_lord(global_deg: float):
    """
    Computes KP Sub Lord and Sub-Sub Lord for any longitude based on Vimshottari proportions.
    """
    # Nakshatra span = 800 arc minutes (13° 20')
    deg_in_nak = (global_deg % (360.0 / 27.0))
    minutes_in_nak = deg_in_nak * 60.0

    nak_idx = int(global_deg / (360.0 / 27.0)) % 27
    nak_lord = NAKSHATRA_LORDS[nak_idx]

    start_idx = KP_DASHA_ORDER.index(nak_lord)

    # Accumulate sub spans
    current_min = 0.0
    sub_lord = nak_lord
    sub_span = 0.0
    rem_min_in_sub = 0.0

    for i in range(9):
        p_name = KP_DASHA_ORDER[(start_idx + i) % 9]
        p_years = KP_DASHA_YEARS[p_name]
        span = (p_years / 120.0) * 800.0  # arc minutes
        if current_min + span >= minutes_in_nak or i == 8:
            sub_lord = p_name
            sub_span = span
            rem_min_in_sub = minutes_in_nak - current_min
            break
        current_min += span

    # Sub-sub lord inside the sub span
    sub_sub_lord = sub_lord
    sub_start_idx = KP_DASHA_ORDER.index(sub_lord)
    current_sub_sub_min = 0.0

    for i in range(9):
        p_name = KP_DASHA_ORDER[(sub_start_idx + i) % 9]
        p_years = KP_DASHA_YEARS[p_name]
        ss_span = (p_years / 120.0) * sub_span
        if current_sub_sub_min + ss_span >= rem_min_in_sub or i == 8:
            sub_sub_lord = p_name
            break
        current_sub_sub_min += ss_span

    return sub_lord, sub_sub_lord

def calculate_kp_planets(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes Krishnamurti Paddhati (KP) Planetary positions, pseudo rashis, sub lords, and sub-sub lords.
    Matches VedicAstroAPI 1:1.
    """
    p_data = {k: v for k, v in calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"].items() if k.isdigit()}

    response = {}
    for key, p in p_data.items():
        g_deg = p["global_degree"]
        sub_lord, sub_sub_lord = get_kp_sub_and_sub_sub_lord(g_deg)
        full_name = p["full_name"]

        response[key] = {
            "rasi_no": p["rasi_no"],
            "zodiac": p["zodiac"],
            "retro": p.get("retro", False),
            "name": PLANET_SHORT.get(full_name, full_name[:2]),
            "house": p["house"],
            "global_degree": g_deg,
            "local_degree": p["local_degree"],
            "pseudo_rasi_no": p["rasi_no"],
            "pseudo_rasi": p["zodiac"],
            "pseudo_rasi_lord": p["zodiac_lord"],
            "pseudo_nakshatra": p["nakshatra"],
            "pseudo_nakshatra_no": p["nakshatra_no"],
            "pseudo_nakshatra_pada": p["nakshatra_pada"],
            "pseudo_nakshatra_lord": p["nakshatra_lord"],
            "sub_lord": sub_lord,
            "sub_sub_lord": sub_sub_lord,
            "full_name": full_name
        }

    init_thread_ephe()
    year, month, day, hour, minute, second = parse_date_time(dob, tob)
    jd = get_julian_day(year, month, day, hour, minute, second, tz)
    cusps, ascmc = swe.houses_ex(jd, lat, lon, b'P', swe.FLG_SIDEREAL)
    response["midheaven"] = ascmc[1] % 30.0
    response["ascendant"] = ascmc[0] % 30.0

    return {
        "status": 200,
        "response": response
    }

def calculate_kp_houses(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes KP Placidus Bhava Cusps, cusp sub lords, lengths, and occupying planets.
    Matches VedicAstroAPI 1:1.
    """
    init_thread_ephe()
    year, month, day, hour, minute, second = parse_date_time(dob, tob)
    jd = get_julian_day(year, month, day, hour, minute, second, tz)

    # KP Placidus house cusps (b'P')
    cusps, ascmc = swe.houses_ex(jd, lat, lon, b'P', swe.FLG_SIDEREAL)

    p_data = {k: v for k, v in calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"].items() if k.isdigit()}

    kp_houses_list = []
    for h in range(12):
        start_deg = cusps[h] % 360.0
        end_deg = cusps[(h + 1) % 12] % 360.0
        length = (end_deg - start_deg) % 360.0

        bhavmadhya = (start_deg + (length / 2.0)) % 360.0

        start_sign_idx = int(start_deg / 30.0)
        end_sign_idx = int(end_deg / 30.0)

        start_nak_idx = int(start_deg / (360.0 / 27.0)) % 27
        end_nak_idx = int(end_deg / (360.0 / 27.0)) % 27

        sub_lord, sub_sub_lord = get_kp_sub_and_sub_sub_lord(start_deg)

        # Find planets occupied in this KP house
        planets_in_house = []
        for pid_str, p in p_data.items():
            pg_deg = p["global_degree"]
            # Check if pg_deg is between start_deg and end_deg along zodiac circle
            arc = (pg_deg - start_deg) % 360.0
            if arc < length:
                planets_in_house.append({
                    "planetId": pid_str,
                    "full_name": p["full_name"],
                    "name": PLANET_SHORT.get(p["full_name"], p["full_name"][:2]),
                    "nakshatra": p["nakshatra"],
                    "nakshatra_no": p["nakshatra_no"],
                    "nakshatra_pada": p["nakshatra_pada"],
                    "retro": p.get("retro", False)
                })

        kp_houses_list.append({
            "start_rasi": SIGNS_EN[start_sign_idx],
            "end_rasi": SIGNS_EN[end_sign_idx],
            "end_rasi_lord": SIGN_LORDS[end_sign_idx],
            "local_start_degree": start_deg % 30.0,
            "local_end_degree": end_deg % 30.0,
            "length": round(length, 4),
            "house": h + 1,
            "bhavmadhya": round(bhavmadhya, 4),
            "global_start_degree": round(start_deg, 4),
            "global_end_degree": round(end_deg, 4),
            "start_nakshatra": NAKSHATRAS_EN[start_nak_idx],
            "end_nakshatra": NAKSHATRAS_EN[end_nak_idx],
            "start_nakshatra_lord": NAKSHATRA_LORDS[start_nak_idx],
            "end_nakshatra_lord": NAKSHATRA_LORDS[end_nak_idx],
            "planets": planets_in_house,
            "cusp_sub_lord": sub_lord,
            "cusp_sub_sub_lord": sub_sub_lord
        })

    return {
        "status": 200,
        "response": kp_houses_list
    }
