import json
import swisseph as swe
from datetime import datetime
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

# Standard Parashari Functional Benefics / Malefics by Lagna Sign (1=Aries to 12=Pisces)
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

print("Avastha & Lord Status definitions ready.")
