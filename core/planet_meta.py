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
    "Aries":       { "rasi": "Aries",       "tithi": ["1 (pratipada)", "6 (shashti)", "11 (ekadasi)"],  "day": "Sunday",    "nakshatra": "Magha",       "tatva": "Jal (Water)",    "lord": "Venus",   "same_sex_lagna": "Aries",       "opposite_sex_lagna": "Libra" },
    "Taurus":      { "rasi": "Virgo",       "tithi": ["5 (panchami)",  "10 (dasami)", "15 (purnima)"],   "day": "Saturday",  "nakshatra": "Hasta",       "tatva": "Akasha (Sky)",   "lord": "Jupiter", "same_sex_lagna": "Taurus",      "opposite_sex_lagna": "Scorpio" },
    "Gemini":      { "rasi": "Aquarius",    "tithi": ["2 (dvitiya)",   "7 (saptami)", "12 (dwadasi)"],   "day": "Monday",    "nakshatra": "Swati",       "tatva": "Prithvi (Earth)","lord": "Mercury", "same_sex_lagna": "Cancer",      "opposite_sex_lagna": "Capricorn" },
    "Cancer":      { "rasi": "Leo",         "tithi": ["2 (dvitiya)",   "7 (saptami)", "12 (dwadasi)"],   "day": "Wednesday", "nakshatra": "Anuradha",    "tatva": "Prithvi (Earth)","lord": "Mercury", "same_sex_lagna": "Libra",       "opposite_sex_lagna": "Aries" },
    "Leo":         { "rasi": "Capricorn",   "tithi": ["3 (tritiya)",   "8 (ashtami)", "13 (trayodasi)"], "day": "Saturday",  "nakshatra": "Mula",        "tatva": "Agni (Fire)",    "lord": "Mars",    "same_sex_lagna": "Capricorn",   "opposite_sex_lagna": "Cancer" },
    "Virgo":       { "rasi": "Gemini",      "tithi": ["5 (panchami)",  "10 (dasami)", "15 (purnima)"],   "day": "Saturday",  "nakshatra": "Shravana",    "tatva": "Akasha (Sky)",   "lord": "Jupiter", "same_sex_lagna": "Pisces",      "opposite_sex_lagna": "Virgo" },
    "Libra":       { "rasi": "Sagittarius", "tithi": ["4 (chaturthi)", "9 (navami)",  "14 (chaturdasi)"],"day": "Thursday",  "nakshatra": "Shatabhisha", "tatva": "Vayu (Air)",     "lord": "Saturn",  "same_sex_lagna": "Virgo",       "opposite_sex_lagna": "Pisces" },
    "Scorpio":     { "rasi": "Taurus",      "tithi": ["1 (pratipada)", "6 (shashti)", "11 (ekadasi)"],  "day": "Friday",    "nakshatra": "Revati",      "tatva": "Jal (Water)",    "lord": "Venus",   "same_sex_lagna": "Scorpio",     "opposite_sex_lagna": "Taurus" },
    "Sagittarius": { "rasi": "Pisces",      "tithi": ["3 (tritiya)",   "8 (ashtami)", "13 (trayodasi)"], "day": "Friday",    "nakshatra": "Dhanishta",   "tatva": "Agni (Fire)",    "lord": "Mars",    "same_sex_lagna": "Sagittarius", "opposite_sex_lagna": "Gemini" },
    "Capricorn":   { "rasi": "Leo",         "tithi": ["4 (chaturthi)", "9 (navami)",  "14 (chaturdasi)"],"day": "Tuesday",   "nakshatra": "Rohini",      "tatva": "Vayu (Air)",     "lord": "Saturn",  "same_sex_lagna": "Aquarius",    "opposite_sex_lagna": "Leo" },
    "Aquarius":    { "rasi": "Sagittarius", "tithi": ["3 (tritiya)",   "8 (ashtami)", "13 (trayodasi)"], "day": "Thursday",  "nakshatra": "Ardra",       "tatva": "Agni (Fire)",    "lord": "Mars",    "same_sex_lagna": "Gemini",      "opposite_sex_lagna": "Sagittarius" },
    "Pisces":      { "rasi": "Aquarius",    "tithi": ["5 (panchami)",  "10 (dasami)", "15 (purnima)"],   "day": "Friday",    "nakshatra": "Ashlesha",    "tatva": "Akasha (Sky)",   "lord": "Jupiter", "same_sex_lagna": "Leo",         "opposite_sex_lagna": "Aquarius" }
}

TATVA_HI_MAP = {
    "Agni (Fire)": "अग्नि",
    "Prithvi (Earth)": "पृथ्वी",
    "Vayu (Air)": "वायु",
    "Jal (Water)": "जल",
    "Akasha (Sky)": "आकाश",
}

TITHI_HI_NUMS = {
    "1 (pratipada)": "1 (प्रतिपदा)",
    "2 (dvitiya)": "2 (द्वितीया)",
    "3 (tritiya)": "3 (तृतीया)",
    "4 (chaturthi)": "4 (चतुर्थी)",
    "5 (panchami)": "5 (पञ्चमी)",
    "6 (shashti)": "6 (षष्ठी)",
    "7 (saptami)": "7 (सप्तमी)",
    "8 (ashtami)": "8 (अष्टमी)",
    "9 (navami)": "9 (नवमी)",
    "10 (dasami)": "10 (दशमी)",
    "11 (ekadasi)": "11 (एकादशी)",
    "12 (dwadasi)": "12 (द्वादशी)",
    "13 (trayodasi)": "13 (त्रयोदशी)",
    "14 (chaturdasi)": "14 (चतुर्दशी)",
    "15 (purnima)": "15 (पूर्णिमा / अमावस्या)",
}

# Classical Moon Nakshatra (1..27) lucky gem, numbers, colors, letters & starting syllables
NAKSHATRA_LUCKY_MAP = {
    1:  {"gem": ["cat's eye"],                   "num": [7, 9], "colors": ["black"],                        "letters": ["C", "L"],           "start": ["Chu", "Che", "Cho", "La"]},
    2:  {"gem": ["diamond"],                     "num": [2, 9], "colors": ["blood red", "red-orange"],      "letters": ["L"],                "start": ["Lee", "Lu", "Lay", "Lo"]},
    3:  {"gem": ["ruby"],                        "num": [1],    "colors": ["white", "pale yellow"],         "letters": ["A", "I", "U", "V"], "start": ["Ah", "Ee", "Oo", "Ay"]},
    4:  {"gem": ["pearl"],                       "num": [2],    "colors": ["white"],                        "letters": ["O", "V"],           "start": ["O", "Va", "Vi", "Vu"]},
    5:  {"gem": ["coral"],                       "num": [9],    "colors": ["Silver", "grey"],               "letters": ["V", "K"],           "start": ["Ve", "Vo", "Ka", "Kee"]},
    6:  {"gem": ["gomedhaka"],                   "num": [4],    "colors": ["Green"],                        "letters": ["K", "G", "N", "C"], "start": ["Ku", "Kham", "Ja", "Chha"]},
    7:  {"gem": ["yellow sapphire"],             "num": [3],    "colors": ["grey", "red"],                  "letters": ["K", "H"],           "start": ["Kay", "Ko", "Ha", "Hee"]},
    8:  {"gem": ["blue sapphire"],               "num": [8],    "colors": ["red"],                          "letters": ["H", "D"],           "start": ["Hoo", "He", "Ho", "Dah"]},
    9:  {"gem": ["emerald"],                     "num": [5],    "colors": ["black", "red"],                 "letters": ["D"],                "start": ["Di", "Du", "Dae", "Do"]},
    10: {"gem": ["cat's eye"],                   "num": [7],    "colors": ["ivory", "cream"],               "letters": ["M"],                "start": ["Ma", "Mi", "Mu", "Me"]},
    11: {"gem": ["diamond"],                     "num": [9],    "colors": ["light brown"],                  "letters": ["M", "T"],           "start": ["Mo", "Ta", "Tee", "Too"]},
    12: {"gem": ["ruby"],                        "num": [1],    "colors": ["bright blue"],                  "letters": ["T", "P"],           "start": ["Tay", "To", "Pa", "Pee"]},
    13: {"gem": ["pearl"],                       "num": [2],    "colors": ["deep green", "aquamarine"],     "letters": ["P", "S", "N", "D"], "start": ["Poo", "Sham", "Naa", "Taa"]},
    14: {"gem": ["coral"],                       "num": [9],    "colors": ["black", "bright red"],          "letters": ["P", "R"],           "start": ["Pe", "Po", "Ra", "Re"]},
    15: {"gem": ["gomedhaka"],                   "num": [4],    "colors": ["black"],                        "letters": ["R", "L"],           "start": ["Ru", "Re", "Ro", "Ta"]},
    16: {"gem": ["yellow sapphire"],             "num": [3],    "colors": ["golden", "turmeric yellow"],    "letters": ["Z"],                "start": ["Ti", "Tu", "Te", "To"]},
    17: {"gem": ["blue sapphire", "plain silver"],"num": [8],   "colors": ["red", "brown"],                 "letters": ["N"],                "start": ["Naa", "Nee", "Nuu", "Nae"]},
    18: {"gem": ["emerald"],                     "num": [5],    "colors": ["cream"],                        "letters": ["N", "Y"],           "start": ["No", "Ya", "Yi", "Yu"]},
    19: {"gem": ["cat's eye"],                   "num": [7],    "colors": ["brown", "yellow"],              "letters": ["Y", "B"],           "start": ["Ye", "Yo", "Bha", "Bhe"]},
    20: {"gem": ["diamond"],                     "num": [6],    "colors": ["black", "red"],                 "letters": ["B", "G"],           "start": ["Bu", "Dah", "Bha", "Dha"]},
    21: {"gem": ["ruby"],                        "num": [1],    "colors": ["copper"],                       "letters": ["B", "G"],           "start": ["Be", "Bo", "Ja", "Ji"]},
    22: {"gem": ["pearl"],                       "num": [2],    "colors": ["light blue"],                   "letters": ["K"],                "start": ["Ju", "Je", "Jo", "Gha"]},
    23: {"gem": ["coral"],                       "num": [9],    "colors": ["silver grey"],                  "letters": ["G"],                "start": ["Ga", "Gee", "Gu", "Ge"]},
    24: {"gem": ["gomedhaka"],                   "num": [4],    "colors": ["blue-green", "aquamarine"],     "letters": ["G", "S"],           "start": ["Go", "Sa", "Si", "Su"]},
    25: {"gem": ["yellow sapphire"],             "num": [3],    "colors": ["silver grey"],                  "letters": ["S", "D"],           "start": ["Se", "So", "The", "Di"]},
    26: {"gem": ["blue sapphire"],               "num": [8],    "colors": ["purple"],                       "letters": ["D", "Z", "N", "Y"], "start": ["Du", "Tha", "Jha", "Jna"]},
    27: {"gem": ["emerald"],                     "num": [5],    "colors": ["brown"],                        "letters": ["D", "C"],           "start": ["The", "Tho", "Cha", "Chi"]},
}

GEM_HI_MAP = {
    "cat's eye": "लहसुनिया", "diamond": "हीरा", "ruby": "माणिक्य", "pearl": "मोती",
    "coral": "मूंगा", "gomedhaka": "गोमेद", "yellow sapphire": "पुखराज",
    "blue sapphire": "नीलम", "plain silver": "चांदी", "emerald": "पन्ना",
}

COLOR_HI_MAP = {
    "black": "काला", "blood red": "रक्त लाल", "red-orange": "लाल-नारंगी", "white": "सफेद",
    "pale yellow": "हल्का पीला", "Silver": "चांदी", "grey": "स्लेटी", "Green": "हरा",
    "red": "लाल", "ivory": "हाथीदांत", "cream": "क्रीम", "light brown": "हल्का भूरा",
    "bright blue": "चमकदार नीला", "deep green": "गहरा हरा", "aquamarine": "फ़िरोज़ी",
    "bright red": "चमकदार लाल", "golden": "सुनहरा", "turmeric yellow": "हल्दी पीला",
    "brown": "भूरा", "yellow": "पीला", "copper": "तांबा", "light blue": "हल्का नीला",
    "silver grey": "चांदी स्लेटी", "blue-green": "नीला-हरा", "purple": "बैंगनी",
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

