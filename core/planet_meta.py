import math
from datetime import datetime, date
import swisseph as swe

from core.ephemeris import (
    parse_date_time, get_julian_day, SIGNS_EN, SIGN_LORDS,
    NAKSHATRAS_EN, NAKSHATRA_LORDS, format_degrees_dms
)
from core.i18n import translate_planet, translate_sign, translate_nakshatra
from core.dashas import calculate_vimshottari_timeline
from core.panchang import calculate_panchang

PLANET_ABBRS = {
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

PLANET_NAMES_HI = {
    "Ascendant": "लग्न",
    "Sun": "सूर्य",
    "Moon": "चंद्रमा",
    "Mars": "मंगल",
    "Mercury": "बुध",
    "Jupiter": "बृहस्पति",
    "Venus": "शुक्र",
    "Saturn": "शनि",
    "Rahu": "राहु",
    "Ketu": "केतु"
}

PLANET_ABBRS_HI = {
    "Ascendant": "लग्न",
    "Sun": "सूर्य",
    "Moon": "चंद्रमा",
    "Mars": "मंगल",
    "Mercury": "बुध",
    "Jupiter": "गुरु",
    "Venus": "शुक्र",
    "Saturn": "शनि",
    "Rahu": "राहु",
    "Ketu": "केतु"
}

AVASTHAS_EN = ["Bala", "Kumara", "Yuva", "Vriddha", "Mritya"]
AVASTHAS_HI = ["बाल", "कुमार", "युवा", "वृद्ध", "मृत्यु"]

LORD_STATUS_HI = {
    "Benefic": "लाभकारी",
    "Malefic": "हानिकारक",
    "Yogakaraka": "योगकारक",
    "Maraka": "मारक",
    "Highly Malefic": "अत्यधिक हानिकारक",
    "-": "-"
}

LAGNA_LORD_STATUS = {
    1: { "Sun": "Benefic", "Moon": "Benefic", "Mars": "Benefic", "Mercury": "Malefic", "Jupiter": "Benefic", "Venus": "Maraka", "Saturn": "Malefic", "Rahu": "Malefic", "Ketu": "Malefic" },
    2: { "Sun": "Benefic", "Moon": "Malefic", "Mars": "Maraka", "Mercury": "Benefic", "Jupiter": "Highly Malefic", "Venus": "Benefic", "Saturn": "Yogakaraka", "Rahu": "Benefic", "Ketu": "Maraka" },
    3: { "Sun": "Malefic", "Moon": "Maraka", "Mars": "Malefic", "Mercury": "Benefic", "Jupiter": "Maraka", "Venus": "Benefic", "Saturn": "Benefic", "Rahu": "Benefic", "Ketu": "Benefic" },
    4: { "Sun": "Maraka", "Moon": "Benefic", "Mars": "Yogakaraka", "Mercury": "Malefic", "Jupiter": "Benefic", "Venus": "Malefic", "Saturn": "Maraka", "Rahu": "Benefic", "Ketu": "Malefic" },
    5: { "Sun": "Benefic", "Moon": "Malefic", "Mars": "Yogakaraka", "Mercury": "Benefic", "Jupiter": "Benefic", "Venus": "Malefic", "Saturn": "Maraka", "Rahu": "Benefic", "Ketu": "Malefic" },
    6: { "Sun": "Malefic", "Moon": "Malefic", "Mars": "Malefic", "Mercury": "Benefic", "Jupiter": "Maraka", "Venus": "Benefic", "Saturn": "Benefic", "Rahu": "Benefic", "Ketu": "Benefic" },
    7: { "Sun": "Malefic", "Moon": "Benefic", "Mars": "Maraka", "Mercury": "Benefic", "Jupiter": "Malefic", "Venus": "Benefic", "Saturn": "Yogakaraka", "Rahu": "Benefic", "Ketu": "Maraka" },
    8: { "Sun": "Benefic", "Moon": "Benefic", "Mars": "Benefic", "Mercury": "Malefic", "Jupiter": "Benefic", "Venus": "Maraka", "Saturn": "Malefic", "Rahu": "Malefic", "Ketu": "Malefic" },
    9: { "Sun": "Benefic", "Moon": "Malefic", "Mars": "Benefic", "Mercury": "Maraka", "Jupiter": "Benefic", "Venus": "Malefic", "Saturn": "Maraka", "Rahu": "Benefic", "Ketu": "Benefic" },
    10: { "Sun": "Malefic", "Moon": "Maraka", "Mars": "Benefic", "Mercury": "Benefic", "Jupiter": "Malefic", "Venus": "Yogakaraka", "Saturn": "Benefic", "Rahu": "Benefic", "Ketu": "Benefic" },
    11: { "Sun": "Maraka", "Moon": "Malefic", "Mars": "Benefic", "Mercury": "Benefic", "Jupiter": "Benefic", "Venus": "Yogakaraka", "Saturn": "Benefic", "Rahu": "Benefic", "Ketu": "Benefic" },
    12: { "Sun": "Malefic", "Moon": "Benefic", "Mars": "Benefic", "Mercury": "Maraka", "Jupiter": "Benefic", "Venus": "Malefic", "Saturn": "Malefic", "Rahu": "Benefic", "Ketu": "Benefic" }
}

GHATKA_CHAKRA_DATA = {
    "Aries": { "rasi": "Aries", "tithi": ["1 (pratipada)", "6 (shashti)", "11 (ekadasi)"], "day": "Sunday", "nakshatra": "Magha", "tatva": "Agni (Fire)", "lord": "Mars", "same_sex_lagna": "Aries", "opposite_sex_lagna": "Libra" },
    "Taurus": { "rasi": "Virgo", "tithi": ["5 (panchami)", "10 (dasami)", "15 (purnima)"], "day": "Saturday", "nakshatra": "Hasta", "tatva": "Prithvi (Earth)", "lord": "Venus", "same_sex_lagna": "Taurus", "opposite_sex_lagna": "Scorpio" },
    "Gemini": { "rasi": "Cancer", "tithi": ["2 (dvitiya)", "7 (saptami)", "12 (dwadasi)"], "day": "Monday", "nakshatra": "Swati", "tatva": "Vayu (Air)", "lord": "Mercury", "same_sex_lagna": "Gemini", "opposite_sex_lagna": "Sagittarius" },
    "Cancer": { "rasi": "Leo", "tithi": ["2 (dvitiya)", "7 (saptami)", "12 (dwadasi)"], "day": "Wednesday", "nakshatra": "Anuradha", "tatva": "Prithvi (Earth)", "lord": "Mercury", "same_sex_lagna": "Libra", "opposite_sex_lagna": "Aries" },
    "Leo": { "rasi": "Capricorn", "tithi": ["3 (tritiya)", "8 (ashtami)", "13 (trayodasi)"], "day": "Wednesday", "nakshatra": "Mula", "tatva": "Jala (Water)", "lord": "Sun", "same_sex_lagna": "Leo", "opposite_sex_lagna": "Aquarius" },
    "Virgo": { "rasi": "Pisces", "tithi": ["5 (panchami)", "10 (dasami)", "15 (purnima)"], "day": "Saturday", "nakshatra": "Shravana", "tatva": "Vayu (Air)", "lord": "Mercury", "same_sex_lagna": "Virgo", "opposite_sex_lagna": "Pisces" },
    "Libra": { "rasi": "Sagittarius", "tithi": ["4 (chaturthi)", "9 (navami)", "14 (chaturdasi)"], "day": "Thursday", "nakshatra": "Shatabhisha", "tatva": "Agni (Fire)", "lord": "Venus", "same_sex_lagna": "Libra", "opposite_sex_lagna": "Aries" },
    "Scorpio": { "rasi": "Taurus", "tithi": ["1 (pratipada)", "6 (shashti)", "11 (ekadasi)"], "day": "Friday", "nakshatra": "Revati", "tatva": "Vayu (Air)", "lord": "Mars", "same_sex_lagna": "Scorpio", "opposite_sex_lagna": "Taurus" },
    "Sagittarius": { "rasi": "Gemini", "tithi": ["3 (tritiya)", "8 (ashtami)", "13 (trayodasi)"], "day": "Friday", "nakshatra": "Bharani", "tatva": "Jala (Water)", "lord": "Jupiter", "same_sex_lagna": "Sagittarius", "opposite_sex_lagna": "Gemini" },
    "Capricorn": { "rasi": "Leo", "tithi": ["4 (chaturthi)", "9 (navami)", "14 (chaturdasi)"], "day": "Tuesday", "nakshatra": "Rohini", "tatva": "Agni (Fire)", "lord": "Saturn", "same_sex_lagna": "Capricorn", "opposite_sex_lagna": "Cancer" },
    "Aquarius": { "rasi": "Sagittarius", "tithi": ["3 (tritiya)", "8 (ashtami)", "13 (trayodasi)"], "day": "Thursday", "nakshatra": "Ardra", "tatva": "Jala (Water)", "lord": "Saturn", "same_sex_lagna": "Aquarius", "opposite_sex_lagna": "Leo" },
    "Pisces": { "rasi": "Aquarius", "tithi": ["1 (pratipada)", "6 (shashti)", "11 (ekadasi)"], "day": "Friday", "nakshatra": "Ashlesha", "tatva": "Agni (Fire)", "lord": "Jupiter", "same_sex_lagna": "Pisces", "opposite_sex_lagna": "Virgo" }
}

GHATKA_CHAKRA_DATA_HI = {
    "Cancer": { "rasi": "सिंह", "tithi": ["2 (द्वितीया)", "7 (सप्तमी)", "12 (द्वादशी)"], "day": "बुद्ध", "nakshatra": "अनुराधा", "tatva": "पृथ्वी", "lord": "बुध", "same_sex_lagna": "तुला", "opposite_sex_lagna": "मेष" }
}

NAKSHATRA_SYLLABLES = {
    "Ashwini": ["Chu", "Che", "Cho", "La"], "Bharani": ["Lee", "Lu", "Le", "Lo"],
    "Krittika": ["A", "Ee", "U", "E"], "Rohini": ["O", "Va", "Vi", "Vu"],
    "Mrigashira": ["Ve", "Vo", "Ka", "Ke"], "Ardra": ["Ku", "Gha", "Ng", "Chha"],
    "Punarvasu": ["Ke", "Ko", "Ha", "Hi"], "Pushya": ["Hoo", "He", "Ho", "Dah"],
    "Ashlesha": ["Dee", "Du", "De", "Do"], "Magha": ["Ma", "Mee", "Mu", "Me"],
    "Purva Phalguni": ["Mo", "Ta", "Tee", "Tu"], "Uttara Phalguni": ["Te", "To", "Pa", "Pee"],
    "Hasta": ["Pu", "Sha", "Na", "Tha"], "Chitra": ["Pe", "Po", "Ra", "Ree"],
    "Swati": ["Ru", "Re", "Ro", "Ta"], "Vishakha": ["Tee", "Tu", "Te", "To"],
    "Anuradha": ["Na", "Nee", "Nu", "Ne"], "Jyeshtha": ["No", "Ya", "Yee", "Yu"],
    "Mula": ["Ye", "Yo", "Bha", "Bhee"], "Purva Ashadha": ["Bhu", "Dha", "Pha", "Dha"],
    "Uttara Ashadha": ["Bhe", "Bho", "Ja", "Jee"], "Shravana": ["Khi", "Khu", "Khe", "Kho"],
    "Dhanishta": ["Ga", "Gee", "Gu", "Ge"], "Shatabhisha": ["Go", "Sa", "See", "Su"],
    "Purva Bhadrapada": ["Se", "So", "Da", "Dee"], "Uttara Bhadrapada": ["Du", "Tha", "Jha", "Na"],
    "Revati": ["De", "Do", "Chaa", "The"]
}

NAKSHATRA_SYLLABLES_HI = {
    "Pushya": ["हू", "हे", "हो", "दाह"]
}

LUCKY_PROFILES = {
    "Cancer": {
        "gem": ["blue sapphire"], "gem_hi": ["नीला नीलम"],
        "num": [8],
        "colors": ["red"], "colors_hi": ["लाल"],
        "letters": ["H", "D"], "letters_hi": ["एच", "डी"]
    }
}

def get_basic_avastha(norm_deg: float, lang: str = "en") -> str:
    idx = min(int(norm_deg / 6.0), 4)
    if lang == "hi":
        return AVASTHAS_HI[idx]
    return AVASTHAS_EN[idx]

def get_lord_status(pname: str, lagna_rasi_no: int, lang: str = "en") -> str:
    status_map = LAGNA_LORD_STATUS.get(lagna_rasi_no, {})
    stat = status_map.get(pname, "Benefic")
    if lang == "hi":
        return LORD_STATUS_HI.get(stat, stat)
    return stat

