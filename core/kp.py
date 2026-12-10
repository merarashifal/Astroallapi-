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
    Computes Krishnamurti Paddhati (KP) Planetary positions (Krishnamurti Ayanamsa),
    cusp placement, sub lords, and sub-sub lords.
    """
    lahiri_data = {k: v for k, v in calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"].items() if k.isdigit()}

    year, month, day, hour, minute, second = parse_date_time(dob, tob)
    jd = get_julian_day(year, month, day, hour, minute, second, tz)
    try:
        swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
        aya_kp = swe.get_ayanamsa_ut(jd)
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        aya_lah = swe.get_ayanamsa_ut(jd)
        aya_delta = aya_lah - aya_kp  # KP longitudes are ahead of Lahiri by ~0.097°
        swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
        cusps, ascmc = swe.houses_ex(jd, lat, lon, b'B', swe.FLG_SIDEREAL)
    finally:
        init_thread_ephe()

    def _kp_house_of(deg_val: float) -> int:
        for idx in range(12):
            c1 = cusps[idx] % 360.0
            c2 = cusps[(idx + 1) % 12] % 360.0
            span = (c2 - c1) % 360.0
            arc = (deg_val - c1 + 1e-6) % 360.0
            if arc < span:
                return idx + 1
        return 1

    response = {}
    for key, p in lahiri_data.items():
        g_deg = (p["global_degree"] + aya_delta) % 360.0
        l_deg = g_deg % 30.0
        sign_idx = int(g_deg / 30.0) % 12
        nak_idx = int(g_deg / (360.0 / 27.0)) % 27
        pada = int((g_deg % (360.0 / 27.0)) / (360.0 / 108.0)) + 1
        sub_lord, sub_sub_lord = get_kp_sub_and_sub_sub_lord(g_deg)
        full_name = p["full_name"]
        kp_house = 1 if key == "0" else _kp_house_of(g_deg)

        response[key] = {
            "rasi_no": sign_idx + 1,
            "zodiac": SIGNS_EN[sign_idx],
            "retro": p.get("retro", False),
            "name": PLANET_SHORT.get(full_name, full_name[:2]),
            "house": kp_house,
            "global_degree": round(g_deg, 6),
            "local_degree": round(l_deg, 6),
            "pseudo_rasi_no": sign_idx + 1,
            "pseudo_rasi": SIGNS_EN[sign_idx],
            "pseudo_rasi_lord": SIGN_LORDS[sign_idx],
            "pseudo_nakshatra": NAKSHATRAS_EN[nak_idx],
            "pseudo_nakshatra_no": nak_idx + 1,
            "pseudo_nakshatra_pada": pada,
            "pseudo_nakshatra_lord": NAKSHATRA_LORDS[nak_idx],
            "sub_lord": sub_lord,
            "sub_sub_lord": sub_sub_lord,
            "full_name": full_name
        }

    response["midheaven"] = round(ascmc[1] % 30.0, 6)
    response["ascendant"] = round(ascmc[0] % 30.0, 6)

    return {
        "status": 200,
        "response": response
    }

def calculate_kp_houses(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes KP Alcabitius/Placidus Bhava Cusps (Krishnamurti Ayanamsa),
    cusp sub lords, lengths, and occupying planets.
    """
    kp_planets = {k: v for k, v in calculate_kp_planets(dob, tob, lat, lon, tz, lang)["response"].items() if k.isdigit()}

    year, month, day, hour, minute, second = parse_date_time(dob, tob)
    jd = get_julian_day(year, month, day, hour, minute, second, tz)
    try:
        swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
        cusps, _ = swe.houses_ex(jd, lat, lon, b'B', swe.FLG_SIDEREAL)
    finally:
        init_thread_ephe()

    kp_houses_list = []
    for h in range(12):
        start_deg = cusps[h] % 360.0
        end_deg = cusps[(h + 1) % 12] % 360.0
        length = (end_deg - start_deg) % 360.0
        bhavmadhya = start_deg % 30.0
        local_start_deg = (bhavmadhya - (length / 2.0)) % 30.0
        local_end_deg = (bhavmadhya + (length / 2.0)) % 30.0

        start_sign_idx = int(start_deg / 30.0) % 12
        end_sign_idx = int(end_deg / 30.0) % 12
        start_nak_idx = int(start_deg / (360.0 / 27.0)) % 27
        end_nak_idx = int(end_deg / (360.0 / 27.0)) % 27

        sub_lord, sub_sub_lord = get_kp_sub_and_sub_sub_lord(start_deg)

        planets_in_house = []
        for pid_str, p in kp_planets.items():
            if pid_str == "0":
                continue
            pg_deg = p["global_degree"]
            arc = (pg_deg - start_deg) % 360.0
            if arc < length:
                planets_in_house.append({
                    "planetId": pid_str,
                    "full_name": p["full_name"],
                    "name": PLANET_SHORT.get(p["full_name"], p["full_name"][:2]),
                    "nakshatra": p["pseudo_nakshatra"],
                    "nakshatra_no": p["pseudo_nakshatra_no"],
                    "nakshatra_pada": p["pseudo_nakshatra_pada"],
                    "retro": p.get("retro", False)
                })

        kp_houses_list.append({
            "start_rasi": SIGNS_EN[start_sign_idx],
            "end_rasi": SIGNS_EN[end_sign_idx],
            "end_rasi_lord": SIGN_LORDS[end_sign_idx],
            "local_start_degree": round(local_start_deg, 6),
            "local_end_degree": round(local_end_deg, 6),
            "length": round(length, 4),
            "house": h + 1,
            "bhavmadhya": round(bhavmadhya, 6),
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
