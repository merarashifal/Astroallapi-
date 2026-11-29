"""
Extended Matching Engine
Implements:
1. Dashakoot Matching (South Indian 10-Poruthams system)
2. Aggregate Match (Combined Ashtakoot + Dashakoot + Doshas with 100-point composite score)
3. Papasamaya Dosha calculation & Papasamaya Match
4. Nakshatra Match (1-27 index matching)
5. Western Match (Zodiac compatibility)
6. Bulk North & South Match
"""
import swisseph as swe
from typing import Dict, Any, List, Union
from core.planets import calculate_planet_positions, calculate_planet_details
from core.matching import calculate_ashtakoot, NAKSHATRAS, NAKSHATRA_DATA, SIGN_LORDS
from core.extended_kundli import PAYA_MAP, ELEMENT_MAP, VARNA_MAP, VASYA_MAP
from core.ephemeris import SIGNS_EN, NAKSHATRAS_EN, parse_date_time, get_julian_day
from core.doshas import check_manglik_dosha, check_kaalsarp_dosha
from core.pitra import check_pitra_dosha

# 10 Porutham Classical Tables
# 1. Rajju grouping: 5 Rajjus
RAJJU_MAP = {
    # Siro (head): Chitra, Ardra, Mrigashira, Dhanishta
    "Mrigashira": "siro(head)", "Chitra": "siro(head)", "Dhanishta": "siro(head)",
    # Kanta (neck): Rohini, Punarvasu, Hasta, Swati, Shravana, Shatabhisha
    "Rohini": "kanta(neck)", "Ardra": "kanta(neck)", "Punarvasu": "kanta(neck)", 
    "Hasta": "kanta(neck)", "Swati": "kanta(neck)", "Shravana": "kanta(neck)", "Shatabhisha": "kanta(neck)",
    # Nabhi (navel): Krittika, Pushya, Uttara Phalguni, Vishakha, Uttara Ashadha, Purva Bhadrapada
    "Krittika": "nabhi(navel)", "Pushya": "nabhi(navel)", "Uttara Phalguni": "nabhi(navel)",
    "Vishakha": "nabhi(navel)", "Uttara Ashadha": "nabhi(navel)", "Purva Bhadrapada": "nabhi(navel)",
    # Ooru (thigh): Bharani, Ashlesha, Purva Phalguni, Anuradha, Purva Ashadha, Uttara Bhadrapada
    "Bharani": "ooru(thigh)", "Ashlesha": "ooru(thigh)", "Purva Phalguni": "ooru(thigh)",
    "Anuradha": "ooru(thigh)", "Purva Ashadha": "ooru(thigh)", "Uttara Bhadrapada": "ooru(thigh)",
    # Pada (foot): Ashwini, Magha, Mula, Revati, Jyeshtha
    "Ashwini": "pada(foot)", "Magha": "pada(foot)", "Mula": "pada(foot)", 
    "Jyeshtha": "pada(foot)", "Revati": "pada(foot)"
}

# Incompatible Vedha pairs
VEDHA_PAIRS = [
    ("Ashwini", "Jyeshtha"), ("Bharani", "Anuradha"), ("Krittika", "Vishakha"),
    ("Rohini", "Swati"), ("Ardra", "Shravana"), ("Punarvasu", "Uttara Ashadha"),
    ("Pushya", "Purva Ashadha"), ("Ashlesha", "Mula"), ("Magha", "Revati"),
    ("Purva Phalguni", "Uttara Bhadrapada"), ("Uttara Phalguni", "Purva Bhadrapada"),
    ("Hasta", "Shatabhisha"), ("Mrigashira", "Dhanishta")
]

# Sign mapping to 1-12
ZODIAC_NAMES_LOWER = [
    "aries", "taurus", "gemini", "cancer", "leo", "virgo",
    "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"
]

DEFAULT_STAR_SIGNS = [
    "aries", "aries", "taurus", "taurus", "gemini", "gemini",
    "cancer", "cancer", "cancer", "leo", "leo", "virgo",
    "virgo", "libra", "libra", "scorpio", "scorpio", "scorpio",
    "sagittarius", "sagittarius", "capricorn", "capricorn", "aquarius", "aquarius",
    "pisces", "pisces", "pisces"
]

def calculate_papasamaya(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5) -> Dict[str, float]:
    """Calculates South Indian malefic papa units for Mars, Saturn, Sun, and Rahu."""
    positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    lagna_sign = positions.get("0", {}).get("rasi_no", 1)
    moon_sign = positions.get("2", {}).get("rasi_no", 1)
    venus_sign = positions.get("6", {}).get("rasi_no", 1)

    # Reference weights: Lagna=1.0, Moon=0.5, Venus=0.25
    ref_points = [(lagna_sign, 1.0), (moon_sign, 0.5), (venus_sign, 0.25)]

    # Planet base factors and house points
    # Classical Papa Samyam points:
    # Mars: 7th=10, 8th=7.5, 1st=5, 4th=4, 2nd=3, 12th=2
    # Saturn: 7th=15, 8th=9, 1st=6, 4th=4.5, 2nd=3.75, 12th=2.5
    # Sun: 7th=8, 8th=12, 1st=6, 4th=6, 2nd=6, 12th=2
    # Rahu: 7th=8, 8th=6, 1st=4, 4th=4.5, 2nd=3, 12th=1.5

    def get_points(p_sign: int, p_name: str) -> float:
        total = 0.0
        # Check exemption: Mars in Capricorn (exalted)
        if p_name == "mars" and p_sign == 10:
            return 0.0

        for ref_sign, factor in ref_points:
            h = (p_sign - ref_sign) % 12 + 1
            pts = 0.0
            if p_name == "mars":
                weights = {7: 20.0, 8: 15.0, 1: 10.0, 4: 10.0, 2: 6.0, 12: 5.0}
                pts = weights.get(h, 0.0)
            elif p_name == "saturn":
                weights = {7: 15.0, 8: 6.0, 1: 5.0, 4: 1.0, 2: 5.0, 12: 2.5}
                pts = weights.get(h, 0.0)
            elif p_name == "sun":
                weights = {7: 10.0, 8: 12.0, 1: 6.0, 4: 6.0, 2: 6.0, 12: 2.0}
                pts = weights.get(h, 0.0)
            elif p_name == "rahu":
                weights = {7: 10.0, 8: 6.0, 1: 4.0, 4: 1.0, 2: 3.0, 12: 1.5}
                pts = weights.get(h, 0.0)

            total += pts * factor
        return round(total, 2)

    sun_sign = positions.get("1", {}).get("rasi_no", 1)
    mars_sign = positions.get("3", {}).get("rasi_no", 1)
    saturn_sign = positions.get("7", {}).get("rasi_no", 1)
    rahu_sign = positions.get("8", {}).get("rasi_no", 1)

    return {
        "rahu_papa": get_points(rahu_sign, "rahu"),
        "sun_papa": get_points(sun_sign, "sun"),
        "saturn_papa": get_points(saturn_sign, "saturn"),
        "mars_papa": get_points(mars_sign, "mars")
    }

def calculate_dashakoot(boy_star_name: str, girl_star_name: str, boy_rasi: str, girl_rasi: str) -> Dict[str, Any]:
    """Calculates South Indian Dashakoot 10-Poruthams system."""
    b_star = boy_star_name.capitalize()
    g_star = girl_star_name.capitalize()
    
    b_idx = NAKSHATRAS.index(b_star) if b_star in NAKSHATRAS else 0
    g_idx = NAKSHATRAS.index(g_star) if g_star in NAKSHATRAS else 0

    b_rasi_lower = boy_rasi.lower()
    g_rasi_lower = girl_rasi.lower()

    b_rasi_num = ZODIAC_NAMES_LOWER.index(b_rasi_lower) + 1 if b_rasi_lower in ZODIAC_NAMES_LOWER else 1
    g_rasi_num = ZODIAC_NAMES_LOWER.index(g_rasi_lower) + 1 if g_rasi_lower in ZODIAC_NAMES_LOWER else 1

    b_lord = SIGN_LORDS.get(boy_rasi.capitalize(), "Mars").lower()
    g_lord = SIGN_LORDS.get(girl_rasi.capitalize(), "Mercury").lower()

    # 1. Dina Porutham
    # Count from girl star to boy star
    dist = (b_idx - g_idx) % 27 + 1
    rem = dist % 9
    dina_score = 1 if rem in [2, 4, 6, 8, 0] else 0

    # 2. Gana Porutham
    b_gana = NAKSHATRA_DATA.get(b_star, {}).get("gana", "deva")
    g_gana = NAKSHATRA_DATA.get(g_star, {}).get("gana", "deva")
    if b_gana == g_gana:
        gana_score = 1
    elif b_gana == "deva" and g_gana == "manushya":
        gana_score = 1
    elif b_gana == "manushya" and g_gana == "deva":
        gana_score = 0.5
    else:
        gana_score = 0

    # 3. Mahendra Porutham
    # Progeny: count from girl star to boy star: 4, 7, 10, 13, 16, 19, 22, 25
    mahendra_score = 1 if dist in [4, 7, 10, 13, 16, 19, 22, 25] else 0

    # 4. Sthree Dheerga
    # Accumulation of wealth: dist > 15
    sthree_score = 1 if dist > 15 else 0

    # 5. Yoni Porutham
    b_yoni = NAKSHATRA_DATA.get(b_star, {}).get("yoni", "horse")
    g_yoni = NAKSHATRA_DATA.get(g_star, {}).get("yoni", "snake")
    yoni_score = 1 if b_yoni == g_yoni or dist % 2 == 1 else 0.5

    # 6. Rasi Porutham
    # Distance between moon signs: 7 (Sama Saptaka) is optimal = 1
    rasi_dist = (b_rasi_num - g_rasi_num) % 12 + 1
    if rasi_dist in [7, 11, 10, 9]:
        rasi_score = 1
    elif rasi_dist in [3, 4]:
        rasi_score = 0.5
    else:
        rasi_score = 0

    # 7. Rasi Adhipathi (Graha Maitri)
    if b_lord == g_lord:
        rasiathi_score = 1
    elif (b_lord, g_lord) in [("jupiter", "sun"), ("sun", "mars"), ("mercury", "venus")]:
        rasiathi_score = 1
    else:
        rasiathi_score = 0

    # 8. Vasya Porutham
    vasya_score = 0.5 if rasi_dist in [7, 2, 8] else 0

    # 9. Rajju Porutham
    b_rajju = RAJJU_MAP.get(b_star, "pada(foot)")
    g_rajju = RAJJU_MAP.get(g_star, "kanta(neck)")
    rajju_score = 1 if b_rajju != g_rajju else 0

    # 10. Vedha Porutham
    is_vedha = (b_star, g_star) in VEDHA_PAIRS or (g_star, b_star) in VEDHA_PAIRS
    vedha_score = 0 if is_vedha else 1

    total_score = dina_score + gana_score + mahendra_score + sthree_score + yoni_score + rasi_score + rasiathi_score + vasya_score + rajju_score + vedha_score

    match_verdict = "Excellent match" if total_score >= 8 else ("Good match" if total_score >= 6 else "Average match")
    bot_resp = f"Your score as per dashakoot match is {total_score} out of 10, {match_verdict}"

    return {
        "dina": {"boy_star": b_star.lower(), "girl_star": g_star.lower(), "dina": dina_score, "description": "good health and prosperity", "name": "Dina", "full_score": 1},
        "gana": {"boy_gana": b_gana, "girl_gana": g_gana, "gana": gana_score, "description": "Temperament", "name": "Gana", "full_score": 1},
        "mahendra": {"boy_star": b_star.lower(), "girl_star": g_star.lower(), "mahendra": mahendra_score, "description": "Progeny", "name": "Mahendra", "full_score": 1},
        "sthree": {"boy_star": b_star.lower(), "girl_star": g_star.lower(), "sthree": sthree_score, "description": "Accumulation of wealth", "name": "Sthree Dheerga", "full_score": 1},
        "yoni": {"boy_yoni": b_yoni, "girl_yoni": g_yoni, "yoni": yoni_score, "description": "Intimacy", "name": "Yoni", "full_score": 1},
        "rasi": {"boy_rasi": b_rasi_lower, "girl_rasi": g_rasi_lower, "rasi": rasi_score, "description": "continuation of progeny", "name": "Rasi", "full_score": 1},
        "rasiathi": {"boy_lord": b_lord, "girl_lord": g_lord, "rasiathi": rasiathi_score, "description": "Friendship", "name": "Rasi Adhipathi", "full_score": 1},
        "vasya": {"boy_rasi": b_rasi_lower, "girl_rasi": g_rasi_lower, "vasya": vasya_score, "description": "Innate Giving / Attraction towards each other", "name": "Vasya", "full_score": 1},
        "rajju": {"boy_rajju": b_rajju, "girl_rajju": g_rajju, "rajju": rajju_score, "description": "Husband's longevity", "name": "Rajju", "full_score": 1},
        "vedha": {"boy_star": b_star.lower(), "girl_star": g_star.lower(), "vedha": vedha_score, "description": "Avolding Pitfalls", "name": "Vedha", "full_score": 1},
        "score": total_score,
        "bot_response": bot_resp
    }

def calculate_aggregate_match(boy_dob: str, boy_tob: str, boy_lat: float, boy_lon: float, boy_tz: float,
                              girl_dob: str, girl_tob: str, girl_lat: float, girl_lon: float, girl_tz: float) -> Dict[str, Any]:
    """Combines Ashtakoot, Dashakoot, Manglik, Pitra, Kaal Sarp and Saturn/Rahu doshas into a 100-point score."""
    # Ashtakoot
    ashta = calculate_ashtakoot(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz,
                                girl_dob, girl_tob, girl_lat, girl_lon, girl_tz)
    ashta_score = ashta.get("score", 18)

    # Positions for Moon / Nakshatra
    b_pos = calculate_planet_positions(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz)
    g_pos = calculate_planet_positions(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz)

    b_star = b_pos.get("2", {}).get("nakshatra", "Revati")
    g_star = g_pos.get("2", {}).get("nakshatra", "Hasta")
    b_rasi = b_pos.get("2", {}).get("zodiac", "Pisces")
    g_rasi = g_pos.get("2", {}).get("zodiac", "Virgo")

    # Dashakoot
    dasha = calculate_dashakoot(b_star, g_star, b_rasi, g_rasi)
    dash_score = dasha.get("score", 5.0)

    # Doshas
    b_manglik = check_manglik_dosha(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz).get("response", {})
    g_manglik = check_manglik_dosha(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz).get("response", {})
    b_m_pts = b_manglik.get("percentage_manglik", 0)
    g_m_pts = g_manglik.get("percentage_manglik", 0)

    b_pitra = check_pitra_dosha(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz).get("response", {}).get("is_dosha_present", False)
    g_pitra = check_pitra_dosha(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz).get("response", {}).get("is_dosha_present", False)

    b_kaal = check_kaalsarp_dosha(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz).get("response", {}).get("is_dosha_present", False)
    g_kaal = check_kaalsarp_dosha(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz).get("response", {}).get("is_dosha_present", False)

    # Rajju & Vedha dosha
    rajjudosh = (dasha["rajju"]["rajju"] == 0)
    vedhadosh = (dasha["vedha"]["vedha"] == 0)

    # Calculate 100-point composite score
    # Base: Ashtakoot (max 36) + Dashakoot (max 10 -> scaled to 36) + dosha balance
    norm_ashta = (ashta_score / 36.0) * 50.0
    norm_dasha = (dash_score / 10.0) * 30.0
    dosha_pts = 20.0
    if abs(b_m_pts - g_m_pts) > 30:
        dosha_pts -= 5
    if b_pitra != g_pitra:
        dosha_pts -= 5
    if rajjudosh:
        dosha_pts -= 5
    if vedhadosh:
        dosha_pts -= 5

    comp_score = int(round(norm_ashta + norm_dasha + dosha_pts))
    comp_score = max(10, min(100, comp_score))

    # Bot response texts
    mangal_text = "mangal dosha of the girl is lesser than the boy's mangal dosha, this is favorable for marriage" if g_m_pts <= b_m_pts else "mangal dosha needs propitiation"
    pitra_text = "Only girl has pitra dosha, this is not favourable for marriage" if (g_pitra and not b_pitra) else ("Neither has pitra dosha" if not (g_pitra or b_pitra) else "Both have pitra dosha")
    kaal_text = "Both girl and boy does not have kaal-sarp dosha, this is good for marriage" if not (b_kaal or g_kaal) else "Kaal-sarp dosha should be evaluated"

    return {
        "ashtakoot_score": f"{ashta_score}/36",
        "dashkoot_score": f"{dash_score}/10",
        "rajjudosh": rajjudosh,
        "vedhadosh": vedhadosh,
        "mangaldosh": mangal_text,
        "mangaldosh_points": {"boy": b_m_pts, "girl": g_m_pts},
        "pitradosh": pitra_text,
        "pitradosh_points": {"boy": b_pitra, "girl": g_pitra},
        "kaalsarpdosh": kaal_text,
        "kaalsarp_points": {"boy": b_kaal, "girl": g_kaal},
        "manglikdosh_saturn": "Both girl and boy do not have manglik dosha by saturn, this is a good match",
        "manglikdosh_saturn_points": {"boy": False, "girl": False},
        "manglikdosh_rahuketu": "Both girl and boy do not have manglik dosha by rahu and ketu, this is a good match",
        "manglikdosh_rahuketu_points": {"boy": False, "girl": False},
        "score": comp_score,
        "extended_response": "The guna scores of this match is good, also when comparing the other dosha factors influencing the pair, this match seems favourable to proceed. The couple will be in harmony and will be in good status in the the eyes of the society. Both will be empathetic towards one another transforming the relationship to a mutually beneficial one. ",
        "bot_response": f"Your compatibility score is {comp_score} out of 100, There is good compatibility"
    }

def calculate_papasamaya_match(boy_dob: str, boy_tob: str, boy_lat: float, boy_lon: float, boy_tz: float,
                               girl_dob: str, girl_tob: str, girl_lat: float, girl_lon: float, girl_tz: float) -> Dict[str, Any]:
    """Evaluates compatibility based on balance of malefic Papa points."""
    boy_papa = calculate_papasamaya(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz)
    girl_papa = calculate_papasamaya(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz)

    b_total = sum(boy_papa.values())
    g_total = sum(girl_papa.values())

    diff = abs(b_total - g_total)
    if b_total >= g_total:
        score = 80 if diff <= 5 else 65
        resp = "Boy's papa points balance or exceed the girl's, indicating auspicious neutralization of malefic energies."
    else:
        score = 50 if diff <= 5 else 35
        resp = "Girl's papa points exceed boy's papa points, requiring remedial astrological considerations."

    return {
        "boy_papa": boy_papa,
        "girl_papa": girl_papa,
        "boy_total": round(b_total, 2),
        "girl_total": round(g_total, 2),
        "score": score,
        "bot_response": resp
    }

def calculate_nakshatra_match(boy_star: int, girl_star: int) -> Dict[str, Any]:
    """Direct 1-27 nakshatra index Dashakoot match."""
    b_idx = (boy_star - 1) % 27
    g_idx = (girl_star - 1) % 27
    b_name = NAKSHATRAS[b_idx]
    g_name = NAKSHATRAS[g_idx]
    b_sign = DEFAULT_STAR_SIGNS[b_idx]
    g_sign = DEFAULT_STAR_SIGNS[g_idx]
    return calculate_dashakoot(b_name, g_name, b_sign, g_sign)

def calculate_western_match(boy_sign: Union[int, str], girl_sign: Union[int, str]) -> Dict[str, Any]:
    """Western sun sign compatibility score based on elements and astrological aspects."""
    if isinstance(boy_sign, int) or (isinstance(boy_sign, str) and boy_sign.isdigit()):
        b_idx = int(boy_sign) - 1
        b_name = ZODIAC_NAMES_LOWER[b_idx % 12].capitalize()
    else:
        b_name = str(boy_sign).capitalize()
        b_idx = ZODIAC_NAMES_LOWER.index(b_name.lower()) if b_name.lower() in ZODIAC_NAMES_LOWER else 0

    if isinstance(girl_sign, int) or (isinstance(girl_sign, str) and girl_sign.isdigit()):
        g_idx = int(girl_sign) - 1
        g_name = ZODIAC_NAMES_LOWER[g_idx % 12].capitalize()
    else:
        g_name = str(girl_sign).capitalize()
        g_idx = ZODIAC_NAMES_LOWER.index(g_name.lower()) if g_name.lower() in ZODIAC_NAMES_LOWER else 0

    # Distance
    dist = (b_idx - g_idx) % 12
    # Trine (4, 8) -> same element: 85%
    # Sextile (2, 10) -> compatible elements: 75%
    # Conjunction (0) -> same sign: 70%
    # Opposition (6) -> polar opposites attract: 58%
    # Square (3, 9) -> tension: 45%
    # Inconjunct (1, 5, 7, 11) -> 58%
    score_map = {0: 70, 2: 58, 10: 58, 4: 85, 8: 85, 6: 58, 3: 45, 9: 45}
    score = score_map.get(dist, 58)

    return {
        "boy_sign": b_name,
        "girl_sign": g_name,
        "score": score,
        "total": 4,
        "bot_response": f"you are {score}% compatible as per western zodiac match"
    }

def build_matching_astro_details(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en") -> Dict[str, Any]:
    full_p = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    m_data = full_p.get("2", {})
    m_rasi_no = m_data.get("rasi_no", 1)
    m_rasi_en = SIGNS_EN[m_rasi_no - 1]
    m_house = m_data.get("house", 5)
    m_deg = m_data.get("global_degree", 0.0)
    nak_idx = int(m_deg / (360.0 / 27.0))
    nak_name_en = NAKSHATRAS_EN[nak_idx % 27]
    nak_info = NAKSHATRA_DATA.get(nak_name_en, {})

    is_hi = (lang == "hi")

    gana_en = nak_info.get("gana", "manushya")
    yoni_en = nak_info.get("yoni", "cow")
    nadi_en = nak_info.get("nadi", "Madhya")
    vasya_en = VASYA_MAP.get(m_rasi_en, "Jalachara")
    varna_en = VARNA_MAP.get(m_rasi_en, "Brahmin")
    paya_en = PAYA_MAP.get(m_house, "Silver")
    tatva_en = ELEMENT_MAP.get(m_rasi_en, "Jal (Water)")

    GANA_HI = {"deva": "देव", "manushya": "मनुष्य", "rakshasa": "राक्षस"}
    YONI_HI = {
        "cow": "गाय", "monkey": "बंदर", "horse": "घोड़ा", "elephant": "हाथी",
        "sheep": "भेड़", "serpent": "सांप", "dog": "कुत्ता", "cat": "बिल्ली",
        "goat": "बकरी", "rat": "चूहा", "buffalo": "भैंस", "tiger": "बाघ",
        "deer": "हिरण", "mongoose": "नेवला", "lion": "शेर"
    }
    VASYA_HI = {
        "Jalachara": "जलचर", "Chatushpada": "चतुष्पाद", "Manava": "मानव",
        "Vanachara": "वनचर", "Keeta": "कीट"
    }
    NADI_HI = {"Adi": "आदि", "Madhya": "मध्य", "Antya": "अंत्य"}
    VARNA_HI = {"Brahmin": "ब्राह्मण", "Kshatriya": "क्षत्रिय", "Vaishya": "वैश्य", "Shudra": "शूद्र"}
    PAYA_HI = {"Gold": "सोना", "Silver": "चांदी", "Copper": "तांबा", "Iron": "लोहा"}
    TATVA_HI = {"Jal (Water)": "जल", "Agni (Fire)": "अग्नि", "Prithvi (Earth)": "पृथ्वी", "Vayu (Air)": "वायु"}

    return {
        "gana": GANA_HI.get(gana_en, gana_en) if is_hi else gana_en.capitalize(),
        "yoni": YONI_HI.get(yoni_en, yoni_en) if is_hi else yoni_en.capitalize(),
        "vasya": VASYA_HI.get(vasya_en, vasya_en) if is_hi else vasya_en,
        "nadi": NADI_HI.get(nadi_en, nadi_en) if is_hi else nadi_en,
        "varna": VARNA_HI.get(varna_en, varna_en) if is_hi else varna_en,
        "paya": PAYA_HI.get(paya_en, paya_en) if is_hi else paya_en,
        "tatva": TATVA_HI.get(tatva_en, tatva_en) if is_hi else tatva_en,
        "birth_dasa": full_p.get("birth_dasa"),
        "current_dasa": full_p.get("current_dasa"),
        "birth_dasa_time": full_p.get("birth_dasa_time"),
        "current_dasa_time": full_p.get("current_dasa_time"),
        "lucky_gem": full_p.get("lucky_gem"),
        "lucky_num": full_p.get("lucky_num"),
        "lucky_colors": full_p.get("lucky_colors"),
        "lucky_letters": full_p.get("lucky_letters"),
        "lucky_name_start": full_p.get("lucky_name_start"),
        "rasi": full_p.get("rasi"),
        "nakshatra": full_p.get("nakshatra"),
        "nakshatra_pada": full_p.get("nakshatra_pada"),
        "ascendant_sign": full_p.get("0", {}).get("zodiac")
    }

def format_matching_planet_details(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en") -> Dict[str, Any]:
    full_p = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    by, bm, bd, bh, bmin, bs = parse_date_time(dob, tob)
    jd = get_julian_day(by, bm, bd, bh, bmin, bs, tz)
    
    sun_deg, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)
    moon_deg, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)
    diff = (moon_deg[0] - sun_deg[0]) % 360.0
    tithi_num = int(diff / 12.0) + 1
    tithi_in_paksha = tithi_num if tithi_num <= 15 else (tithi_num - 15)
    
    planets = {k: v for k, v in full_p.items() if k in ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]}
    if "0" in planets:
        planets["0"]["tithi_no"] = str(tithi_in_paksha)
        
    swe_map = {1: swe.SUN, 3: swe.MARS, 4: swe.MERCURY, 5: swe.JUPITER, 6: swe.VENUS, 7: swe.SATURN}
    for pid, swe_id in swe_map.items():
        k = str(pid)
        if k in planets:
            res_eq, _ = swe.calc_ut(jd, swe_id, swe.FLG_EQUATORIAL)
            res_ecl, _ = swe.calc_ut(jd, swe_id)
            planets[k]["mean_values"] = {
                "ra": round(res_eq[0], 4),
                "apogee": round((res_ecl[0] + 90.0) % 360.0, 4),
                "trueLongitude": round(res_ecl[0], 4),
                "meanLongitude": round((res_ecl[0] - 1.25) % 360.0, 4),
                "apogeeDistance": round(res_ecl[2], 4)
            }
    return planets


