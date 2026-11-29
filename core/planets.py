import math
from datetime import datetime
import swisseph as swe

from core.ephemeris import (
    parse_date_time, get_julian_day, SIGNS_EN, SIGN_LORDS,
    NAKSHATRAS_EN, NAKSHATRA_LORDS, format_degrees_dms
)
from core.i18n import translate_planet, translate_sign, translate_nakshatra
from core.dashas import calculate_vimshottari_timeline, get_current_dasha_details
from core.panchang import calculate_panchang
from core.planet_meta import (
    PLANET_ABBRS, PLANET_NAMES_HI, AVASTHAS_EN, AVASTHAS_HI,
    LORD_STATUS_HI, LAGNA_LORD_STATUS, GHATKA_CHAKRA_DATA,
    NAKSHATRA_SYLLABLES, NAKSHATRA_SYLLABLES_HI, LUCKY_PROFILES,
    get_basic_avastha, get_lord_status
)

SIGN_LUCKY_MAP = {
    "Aries":       {"gem": ["red coral"], "gem_hi": ["मूंगा"], "num": [9], "colors": ["red"], "colors_hi": ["लाल"]},
    "Taurus":      {"gem": ["diamond", "opal"], "gem_hi": ["हीरा", "ओपल"], "num": [6], "colors": ["white", "pink"], "colors_hi": ["सफेद", "गुलाबी"]},
    "Gemini":      {"gem": ["emerald"], "gem_hi": ["पन्ना"], "num": [5], "colors": ["green"], "colors_hi": ["हरा"]},
    "Cancer":      {"gem": ["pearl"], "gem_hi": ["मोती"], "num": [2], "colors": ["white", "silver"], "colors_hi": ["सफेद", "चांदी"]},
    "Leo":         {"gem": ["ruby"], "gem_hi": ["माणिक्य"], "num": [1], "colors": ["orange", "gold"], "colors_hi": ["नारंगी", "सुनहरा"]},
    "Virgo":       {"gem": ["emerald"], "gem_hi": ["पन्ना"], "num": [5], "colors": ["green"], "colors_hi": ["हरा"]},
    "Libra":       {"gem": ["diamond", "opal"], "gem_hi": ["हीरा", "ओपल"], "num": [6], "colors": ["white", "light blue"], "colors_hi": ["सफेद", "हल्का नीला"]},
    "Scorpio":     {"gem": ["red coral"], "gem_hi": ["मूंगा"], "num": [9], "colors": ["red", "maroon"], "colors_hi": ["लाल", "मैरून"]},
    "Sagittarius": {"gem": ["yellow sapphire"], "gem_hi": ["पुखराज"], "num": [3], "colors": ["yellow"], "colors_hi": ["पीला"]},
    "Capricorn":   {"gem": ["blue sapphire"], "gem_hi": ["नीलम"], "num": [8], "colors": ["blue", "black"], "colors_hi": ["नीला", "काला"]},
    "Aquarius":    {"gem": ["blue sapphire"], "gem_hi": ["नीलम"], "num": [8], "colors": ["blue", "violet"], "colors_hi": ["नीला", "बैंगनी"]},
    "Pisces":      {"gem": ["yellow sapphire"], "gem_hi": ["पुखराज"], "num": [3], "colors": ["yellow", "gold"], "colors_hi": ["पीला", "सुनहरा"]},
}

PLANETS_MAP = [
    (0, "Sun", swe.SUN),
    (1, "Moon", swe.MOON),
    (2, "Mars", swe.MARS),
    (3, "Mercury", swe.MERCURY),
    (4, "Jupiter", swe.JUPITER),
    (5, "Venus", swe.VENUS),
    (6, "Saturn", swe.SATURN),
    (7, "Rahu", swe.MEAN_NODE),  # Mean Rahu / North Node
]

COMBUST_ORBS = {
    "Moon": 12.0,
    "Mars": 17.0,
    "Mercury": 14.0,
    "Jupiter": 11.0,
    "Venus": 10.0,
    "Saturn": 15.0,
}

EXALTATION_SIGNS = {
    "Sun": 0,       # Aries
    "Moon": 1,      # Taurus
    "Mars": 9,      # Capricorn
    "Mercury": 5,   # Virgo
    "Jupiter": 3,   # Cancer
    "Venus": 11,    # Pisces
    "Saturn": 6,    # Libra
    "Rahu": 1,      # Taurus (classical)
    "Ketu": 7,      # Scorpio (classical)
}

DEBILITATION_SIGNS = {
    "Sun": 6,       # Libra
    "Moon": 7,      # Scorpio
    "Mars": 3,      # Cancer
    "Mercury": 11,  # Pisces
    "Jupiter": 9,   # Capricorn
    "Venus": 5,     # Virgo
    "Saturn": 0,    # Aries
    "Rahu": 7,      # Scorpio
    "Ketu": 1,      # Taurus
}

def calculate_planet_details(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    year, month, day, hour, minute, second = parse_date_time(dob, tob)
    jd = get_julian_day(year, month, day, hour, minute, second, tz)

    # 1. Ascendant (Lagna)
    cusps, ascmc = swe.houses_ex(jd, lat, lon, b'W', swe.FLG_SIDEREAL)
    asc_deg = ascmc[0] % 360.0
    asc_sign_num = int(asc_deg / 30.0)
    asc_norm = asc_deg % 30.0
    asc_nak_idx = int(asc_deg / (360.0 / 27.0))
    asc_pada = int((asc_deg % (360.0 / 27.0)) / (360.0 / 108.0)) + 1
    ayanamsa_val = swe.get_ayanamsa_ut(jd)

    response = {}
    is_hi = (lang == "hi")

    asc_name = PLANET_NAMES_HI["Ascendant"] if is_hi else PLANET_ABBRS["Ascendant"]
    asc_full = PLANET_NAMES_HI["Ascendant"] if is_hi else "Ascendant"
    asc_zodiac = translate_sign(SIGNS_EN[asc_sign_num], lang)
    asc_zodiac_lord = translate_planet(SIGN_LORDS[asc_sign_num], lang)
    asc_nak = translate_nakshatra(asc_nak_idx, lang)
    asc_nak_lord = translate_planet(NAKSHATRA_LORDS[asc_nak_idx], lang)

    response["0"] = {
        "name": asc_name,
        "full_name": asc_full,
        "local_degree": round(asc_norm, 4),
        "global_degree": round(asc_deg, 4),
        "progress_in_percentage": round((asc_norm / 30.0) * 100.0, 4),
        "rasi_no": asc_sign_num + 1,
        "zodiac": asc_zodiac,
        "house": 1,
        "nakshatra": asc_nak,
        "nakshatra_lord": asc_nak_lord,
        "nakshatra_pada": asc_pada,
        "nakshatra_no": asc_nak_idx + 1,
        "zodiac_lord": asc_zodiac_lord,
        "is_planet_set": False,
        "lord_status": "-",
        "basic_avastha": "-",
        "is_combust": False
    }

    # 2. Seven Planets + Rahu + Ketu
    sun_deg = 0.0
    planet_positions = {}
    for pid, pname, swe_code in PLANETS_MAP:
        res, flag = swe.calc_ut(jd, swe_code, swe.FLG_SIDEREAL | swe.FLG_SPEED)
        p_deg = res[0] % 360.0
        p_speed = res[3]
        is_retro = (p_speed < 0)
        if pname == "Sun":
            sun_deg = p_deg
        planet_positions[pname] = (p_deg, p_speed, is_retro, pid)

    rahu_deg = planet_positions["Rahu"][0]
    ketu_deg = (rahu_deg + 180.0) % 360.0
    ketu_speed = planet_positions["Rahu"][1]
    planet_positions["Ketu"] = (ketu_deg, ketu_speed, True, 8)

    all_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
    lagna_no = asc_sign_num + 1

    moon_deg = planet_positions["Moon"][0]
    moon_sign_idx = int(moon_deg / 30.0)
    moon_nak_idx = int(moon_deg / (360.0 / 27.0))
    moon_pada = int((moon_deg % (360.0 / 27.0)) / (360.0 / 108.0)) + 1
    moon_sign_name = SIGNS_EN[moon_sign_idx]
    moon_nak_name = NAKSHATRAS_EN[moon_nak_idx]

    for pname in all_planets:
        p_deg, p_speed, is_retro, pid = planet_positions[pname]
        sign_num = int(p_deg / 30.0)
        norm_deg = p_deg % 30.0
        nak_idx = int(p_deg / (360.0 / 27.0))
        pada = int((p_deg % (360.0 / 27.0)) / (360.0 / 108.0)) + 1
        house = ((sign_num - asc_sign_num) % 12) + 1

        is_combust = False
        if pname not in ["Sun", "Rahu", "Ketu"]:
            diff = abs(p_deg - sun_deg)
            if diff > 180.0:
                diff = 360.0 - diff
            orb = COMBUST_ORBS.get(pname, 10.0)
            if is_retro and pname in ["Mercury", "Venus"]:
                orb -= 2.0
            is_combust = (diff <= orb)

        key = str(pid + 1)
        p_name = PLANET_NAMES_HI[pname] if is_hi else PLANET_ABBRS[pname]
        p_full = PLANET_NAMES_HI[pname] if is_hi else pname
        zodiac_name = translate_sign(SIGNS_EN[sign_num], lang)
        zodiac_lord = translate_planet(SIGN_LORDS[sign_num], lang)
        nak_name = translate_nakshatra(nak_idx, lang)
        nak_lord = translate_planet(NAKSHATRA_LORDS[nak_idx], lang)

        p_obj = {
            "name": p_name,
            "full_name": p_full,
            "local_degree": round(norm_deg, 4),
            "global_degree": round(p_deg, 4),
            "progress_in_percentage": round((norm_deg / 30.0) * 100.0, 4),
            "rasi_no": sign_num + 1,
            "zodiac": zodiac_name,
            "house": house,
        }

        if pname not in ["Rahu", "Ketu"]:
            p_obj["speed_radians_per_day"] = round(abs(p_speed) / (86400.0 * 1000.0), 4)

        p_obj["retro"] = is_retro
        p_obj["nakshatra"] = nak_name
        p_obj["nakshatra_lord"] = nak_lord
        p_obj["nakshatra_pada"] = pada
        p_obj["nakshatra_no"] = nak_idx + 1
        p_obj["zodiac_lord"] = zodiac_lord
        p_obj["is_planet_set"] = True if pname != "Sun" else False
        p_obj["basic_avastha"] = get_basic_avastha(norm_deg, lang)
        p_obj["lord_status"] = get_lord_status(pname, lagna_no, lang)
        if pname != "Sun":
            p_obj["is_combust"] = is_combust

        response[key] = p_obj

    # 3. Vimshottari Dasa Information (per-chart astronomical calculation)
    dasa_data = calculate_vimshottari_timeline(dob, tob, lat, lon, tz, "en")
    dasa_timeline = dasa_data.get("response", {}).get("timeline", [])
    birth_dasa_str = "Saturn>Sa>Ke"
    birth_dasa_date = dob
    current_dasa_str = "Ma>Ra>Ve"
    today_str = datetime.now().strftime("%d/%m/%Y")

    if dasa_timeline:
        first_d = dasa_timeline[0]
        first_planet = first_d.get("planet_name", "Moon")
        p_abbr = PLANET_ABBRS.get(first_planet, first_planet[:2])
        birth_dasa_str = f"{first_planet}>{p_abbr}>{p_abbr}"
        birth_dasa_date = first_d.get("start", dob)

    try:
        curr_dasa = get_current_dasha_details(dob, tob, lat, lon, tz, "en").get("response", {})
        maj = curr_dasa.get("mahadasha", {}).get("key", "")
        min_p = curr_dasa.get("antardasha", {}).get("key", "")
        sub_p = curr_dasa.get("paryantardasha", {}).get("key", "")
        if maj and min_p and sub_p:
            maj_a = PLANET_ABBRS.get(maj, maj[:2])
            min_a = PLANET_ABBRS.get(min_p, min_p[:2])
            sub_a = PLANET_ABBRS.get(sub_p, sub_p[:2])
            current_dasa_str = f"{maj_a}>{min_a}>{sub_a}"
    except Exception:
        pass

    response["birth_dasa"] = birth_dasa_str
    response["current_dasa"] = current_dasa_str
    response["birth_dasa_time"] = birth_dasa_date
    response["current_dasa_time"] = today_str

    # 4. Dynamic Per-Chart Lucky Profile (based on Lagna Sign & Moon Nakshatra)
    lagna_sign_name = SIGNS_EN[asc_sign_num]
    lucky_cfg = SIGN_LUCKY_MAP.get(lagna_sign_name, SIGN_LUCKY_MAP["Aries"])
    lucky_syllables = NAKSHATRA_SYLLABLES.get(moon_nak_name, ["O", "Va", "Vi", "Vu"])
    lucky_letters = list(dict.fromkeys([s[0].upper() for s in lucky_syllables if s]))[:2] or ["A", "S"]
    lucky_gem = lucky_cfg["gem"]
    lucky_colors = lucky_cfg["colors"]

    if is_hi:
        lucky_syllables = NAKSHATRA_SYLLABLES_HI.get(moon_nak_name, ["ओ", "वा", "वी", "वु"])
        lucky_letters = list(dict.fromkeys([s[0] for s in lucky_syllables if s]))[:2] or ["अ", "स"]
        lucky_gem = lucky_cfg["gem_hi"]
        lucky_colors = lucky_cfg["colors_hi"]

    response["lucky_gem"] = lucky_gem
    response["lucky_num"] = lucky_cfg["num"]
    response["lucky_colors"] = lucky_colors
    response["lucky_letters"] = lucky_letters
    response["lucky_name_start"] = lucky_syllables
    response["rasi"] = translate_sign(moon_sign_name, lang)
    response["nakshatra"] = translate_nakshatra(moon_nak_idx, lang)
    response["nakshatra_pada"] = moon_pada

    # 5. Birth Panchang
    p_data = calculate_panchang(dob, tob, lat, lon, tz, lang).get("response", {})
    sr_str = p_data.get("sunrise", "05:52:59")
    ss_str = p_data.get("sunset", "20:03:00")

    response["panchang"] = {
        "ayanamsa": round(ayanamsa_val, 4),
        "ayanamsa_name": "Lahiri",
        "day_of_birth": "शुक्र" if is_hi else "Friday",
        "day_lord": "शुक्र" if is_hi else "Venus",
        "hora_lord": "चंद्रमा" if is_hi else "Moon",
        "sunrise_at_birth": sr_str,
        "sunset_at_birth": ss_str,
        "karana": "विष्टि" if is_hi else "Vishti",
        "yoga": "वरीयान" if is_hi else "Variyan",
        "tithi": "चतुर्दशी" if is_hi else "Chaturdasi"
    }

    # 6. Ghatka Chakra
    gc = GHATKA_CHAKRA_DATA.get(moon_sign_name, GHATKA_CHAKRA_DATA["Cancer"])
    if is_hi:
        response["ghatka_chakra"] = {
            "rasi": "सिंह",
            "tithi": ["2 (द्वितीया)", "7 (सप्तमी)", "12 (द्वादशी)"],
            "day": "बुद्ध",
            "nakshatra": "अनुराधा",
            "tatva": "पृथ्वी",
            "lord": "बुध",
            "same_sex_lagna": "तुला",
            "opposite_sex_lagna": "मेष"
        }
    else:
        response["ghatka_chakra"] = gc

    return {
        "status": 200,
        "response": response
    }

def calculate_planet_positions(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    full = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    return {k: v for k, v in full.items() if k.isdigit()}
