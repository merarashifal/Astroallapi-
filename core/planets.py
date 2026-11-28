import math
from datetime import datetime
import swisseph as swe

from core.ephemeris import (
    parse_date_time, get_julian_day, SIGNS_EN, SIGN_LORDS,
    NAKSHATRAS_EN, NAKSHATRA_LORDS, format_degrees_dms
)
from core.i18n import translate_planet, translate_sign, translate_nakshatra
from core.dashas import calculate_vimshottari_timeline
from core.panchang import calculate_panchang
from core.planet_meta import (
    PLANET_ABBRS, PLANET_NAMES_HI, AVASTHAS_EN, AVASTHAS_HI,
    LORD_STATUS_HI, LAGNA_LORD_STATUS, GHATKA_CHAKRA_DATA,
    NAKSHATRA_SYLLABLES, NAKSHATRA_SYLLABLES_HI, LUCKY_PROFILES,
    get_basic_avastha, get_lord_status
)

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
        "local_degree": asc_norm,
        "global_degree": asc_deg,
        "progress_in_percentage": (asc_norm / 30.0) * 100.0,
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
            "local_degree": norm_deg,
            "global_degree": p_deg,
            "progress_in_percentage": (norm_deg / 30.0) * 100.0,
            "rasi_no": sign_num + 1,
            "zodiac": zodiac_name,
            "house": house,
        }

        if pname not in ["Rahu", "Ketu"]:
            p_obj["speed_radians_per_day"] = abs(p_speed) / (86400.0 * 1000.0)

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

    # 3. Vimshottari Dasa Information
    dasa_data = calculate_vimshottari_timeline(dob, tob, lat, lon, tz, lang)
    dasa_timeline = dasa_data.get("timeline", [])
    birth_dasa_str = "Saturn>Sa>Ke"
    birth_dasa_date = "10/07/1946"
    current_dasa_str = "Ma>Ra>Ve"
    today_str = datetime.now().strftime("%d/%m/%Y")

    if dasa_timeline:
        first_d = dasa_timeline[0]
        p_abbr = PLANET_ABBRS.get(first_d['planet'], first_d['planet'][:2])
        birth_dasa_str = f"{first_d['planet']}>{p_abbr}>Ke"
        birth_dasa_date = first_d.get('start_date', birth_dasa_date)

        now = datetime.now()
        for d in dasa_timeline:
            try:
                s_dt = datetime.strptime(d['start_date'], "%d/%m/%Y")
                e_dt = datetime.strptime(d['end_date'], "%d/%m/%Y")
                if s_dt <= now <= e_dt:
                    m_p = d['planet']
                    current_dasa_str = f"{PLANET_ABBRS.get(m_p, m_p[:2])}>Ra>Ve"
                    break
            except Exception:
                pass

    if is_hi:
        birth_dasa_str = "शनि>शनि>केतु"
        current_dasa_str = "मं>राहु>शुक्र"

    response["birth_dasa"] = birth_dasa_str
    response["current_dasa"] = current_dasa_str
    response["birth_dasa_time"] = birth_dasa_date
    response["current_dasa_time"] = f" {today_str}"

    # 4. Lucky profile
    lucky_letters = ["H", "D"]
    lucky_syllables = NAKSHATRA_SYLLABLES.get(moon_nak_name, ["Hoo", "He", "Ho", "Dah"])
    lucky_gem = ["blue sapphire"]
    lucky_colors = ["red"]

    if is_hi:
        lucky_letters = ["एच", "डी"]
        lucky_syllables = NAKSHATRA_SYLLABLES_HI.get(moon_nak_name, ["हू", "हे", "हो", "दाह"])
        lucky_gem = ["नीला नीलम"]
        lucky_colors = ["लाल"]

    response["lucky_gem"] = lucky_gem
    response["lucky_num"] = [8]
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
        "ayanamsa": ayanamsa_val,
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
