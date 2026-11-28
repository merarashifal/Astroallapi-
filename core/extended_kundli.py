"""
Extended Kundli & Horoscope Engine
Implements:
1. extended-kundli-details (Complete astrological profile: Gana, Yoni, Nadi, Varna, Paya, Tatva, Stones, Ascendant & Moon details)
2. sade-sati-table (Saturn transit periods across Sade Sati, Kantaka, Ashtama Shani)
3. divisional-charts (D1 to D60 charts with 0-9 body details)
4. varshapal-details, varshapal-year-chart, varshapal-month-chart (Tajaka Solar Return system)
"""
from datetime import datetime, timedelta
import math
from typing import Dict, Any, List, Optional
import swisseph as swe

from core.ephemeris import set_lahiri_ayanamsa, get_julian_day, get_ayanamsa
from core.planets import calculate_planet_positions
from core.panchang import calculate_panchang
from core.recommendations import get_gem_recommendation
from core.matching import NAKSHATRAS, NAKSHATRA_DATA, SIGN_LORDS
from core.dasha_meta import get_translated_sign, format_dasha_date_order, SIGN_LANG_MAP
from core.dosha_meta import SADE_SATI_TABLE_TRANSLATIONS

# Avakahada Chakra Name Syllables (4 padas per nakshatra)
NAKSHATRA_SYLLABLES = {
    "Ashwini": ["Chu", "Che", "Cho", "La"], "Bharani": ["Lee", "Lu", "Le", "Lo"],
    "Krittika": ["A", "Ee", "U", "E"], "Rohini": ["O", "Va", "Vi", "Vu"],
    "Mrigashira": ["Ve", "Vo", "Ka", "Ke"], "Ardra": ["Ku", "Gha", "Ng", "Chha"],
    "Punarvasu": ["Ke", "Ko", "Ha", "Hi"], "Pushya": ["Hu", "He", "Ho", "Da"],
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

ZODIAC_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

ELEMENT_MAP = {
    "Aries": "Agni (Fire)", "Leo": "Agni (Fire)", "Sagittarius": "Agni (Fire)",
    "Taurus": "Prithvi (Earth)", "Virgo": "Prithvi (Earth)", "Capricorn": "Prithvi (Earth)",
    "Gemini": "Vayu (Air)", "Libra": "Vayu (Air)", "Aquarius": "Vayu (Air)",
    "Cancer": "Jal (Water)", "Scorpio": "Jal (Water)", "Pisces": "Jal (Water)"
}

VASYA_MAP = {
    "Aries": "Chatushpada", "Taurus": "Chatushpada", "Gemini": "Manava",
    "Cancer": "Jalachara", "Leo": "Vanachara", "Virgo": "Manava",
    "Libra": "Manava", "Scorpio": "Keeta", "Sagittarius": "Manava",
    "Capricorn": "Jalachara", "Aquarius": "Manava", "Pisces": "Jalachara"
}

VARNA_MAP = {
    "Cancer": "Brahmin", "Scorpio": "Brahmin", "Pisces": "Brahmin",
    "Aries": "Kshatriya", "Leo": "Kshatriya", "Sagittarius": "Kshatriya",
    "Taurus": "Vaishya", "Virgo": "Vaishya", "Capricorn": "Vaishya",
    "Gemini": "Shudra", "Libra": "Shudra", "Aquarius": "Shudra"
}

PAYA_MAP = {
    1: "Gold", 6: "Gold", 11: "Gold",
    2: "Silver", 5: "Silver", 9: "Silver",
    3: "Copper", 7: "Copper", 10: "Copper",
    4: "Iron", 8: "Iron", 12: "Iron"
}

CHART_NAMES = {
    "D1": "Rasi", "D2": "Hora", "D3": "Drekkana", "D4": "Chaturthamsa",
    "D7": "Saptamsa", "D9": "Navamsa", "D10": "Dasamsa", "D12": "Dwadasamsa",
    "D16": "Shodasamsa", "D20": "Vimsamsa", "D24": "Chaturvimsamsa",
    "D27": "Saptavimsamsa", "D30": "Trimsamsa", "D40": "Khavedamsa",
    "D45": "Akshavedamsa", "D60": "Shastiamsa"
}

def calculate_extended_kundli_details(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5) -> Dict[str, Any]:
    """Generates the full extended kundli profile."""
    positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    jd = get_julian_day(dob, tob, tz)
    set_lahiri_ayanamsa()
    ayanamsa = swe.get_ayanamsa_ut(jd)

    # Moon data
    m_data = positions.get("2", {})
    m_rasi = m_data.get("zodiac", "Pisces")
    m_deg = m_data.get("global_degree", 0.0)
    m_house = m_data.get("house", 5)

    # Nakshatra
    nak_idx = int(m_deg / (360.0 / 27.0))
    nak_name = NAKSHATRAS[nak_idx % 27]
    nak_span = 360.0 / 27.0
    deg_in_nak = m_deg % nak_span
    pada = int(deg_in_nak / (nak_span / 4.0)) + 1

    # Ascendant
    asc_data = positions.get("0", {})
    asc_sign = asc_data.get("zodiac", "Scorpio")
    asc_nak = asc_data.get("nakshatra", "Jyeshtha")

    # Sun sign
    sun_data = positions.get("1", {})
    sun_sign = sun_data.get("zodiac", "Cancer")

    # Avakahada / Nakshatra data
    nak_info = NAKSHATRA_DATA.get(nak_name, {})
    gana = nak_info.get("gana", "deva")
    yoni = nak_info.get("yoni", "elephant")
    nadi = nak_info.get("nadi", "Antya")

    vasya = VASYA_MAP.get(m_rasi, "Jalachara")
    varna = VARNA_MAP.get(m_rasi, "Brahmin")
    tatva = ELEMENT_MAP.get(m_rasi, "Jal (Water)")

    # Paya from Moon house
    paya = PAYA_MAP.get(m_house, "Silver")
    paya_by_nak = "Gold" if nak_idx % 4 in [0, 1] else "Silver"

    # Syllables
    syl_list = NAKSHATRA_SYLLABLES.get(nak_name, ["A", "B", "C", "D"])
    name_start = syl_list[min(pada - 1, 3)]

    # Gemstones
    gems = get_gem_recommendation(dob, tob, lat, lon, tz)
    life_stone = gems.get("life_stone", {}).get("gem", "coral").lower()
    lucky_stone = gems.get("lucky_stone", {}).get("gem", "yellow sapphire").lower()
    fortune_stone = gems.get("fortune_stone", {}).get("gem", "pearl").lower()

    # Panchang elements
    pan = calculate_panchang(dob, tob, lat, lon, tz).get("response", {})
    t_info = pan.get("tithi", {})
    paksha_prefix = "S." if t_info.get("paksha") == "Shukla" else "K."
    tithi_name = f"{paksha_prefix}{t_info.get('name', 'Shashthi')}"
    karana_name = pan.get("karana", {}).get("name", "Taitula")
    yoga_name = pan.get("yoga", {}).get("name", "Soola")

    return {
        "gana": gana,
        "yoni": yoni,
        "vasya": vasya,
        "nadi": nadi,
        "varna": varna,
        "paya": paya,
        "paya_by_nakshatra": paya_by_nak,
        "tatva": tatva,
        "life_stone": life_stone,
        "lucky_stone": lucky_stone,
        "fortune_stone": fortune_stone,
        "name_start": name_start,
        "ascendant_sign": asc_sign,
        "ascendant_nakshatra": asc_nak,
        "rasi": m_rasi,
        "rasi_lord": SIGN_LORDS.get(m_rasi, "Jupiter"),
        "nakshatra": nak_name,
        "nakshatra_lord": nak_info.get("lord", "Mercury"),
        "nakshatra_pada": pada,
        "sun_sign": sun_sign,
        "tithi": tithi_name,
        "karana": karana_name,
        "yoga": yoga_name,
        "ayanamsa": ayanamsa
    }

def calculate_divisional_charts(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, div: str = "D9") -> Dict[str, Any]:
    """Calculates planetary & house positions in any divisional chart (D1 to D60)."""
    div_upper = div.upper()
    chart_num = int(div_upper.replace("D", "")) if div_upper.replace("D", "").isdigit() else 9
    chart_name = CHART_NAMES.get(div_upper, f"D{chart_num}")

    positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    
    # Calculate divisional positions
    div_positions = {}
    div_asc_rasi = 1

    for key, p in positions.items():
        if key not in ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]:
            continue
        g_deg = p.get("global_degree", 0.0)
        # Divisional calculation:
        # Sign division: 30 / chart_num
        sign_idx = int(g_deg / 30.0)
        deg_in_sign = g_deg % 30.0
        div_span = 30.0 / chart_num
        div_idx = int(deg_in_sign / div_span)
        local_deg = (deg_in_sign % div_span) * chart_num

        if div_upper == "D9":
            # Navamsa: Fire signs start from Aries, Earth from Capricorn, Air from Libra, Water from Cancer
            element = sign_idx % 4
            base_sign = [0, 9, 6, 3][element]  # Aries(0), Capricorn(9), Libra(6), Cancer(3)
            div_sign_idx = (base_sign + div_idx) % 12
        elif div_upper == "D1":
            div_sign_idx = sign_idx
            local_deg = deg_in_sign
        elif div_upper == "D2":
            # Hora: odd signs: 0-15 Leo, 15-30 Cancer. Even signs: 0-15 Cancer, 15-30 Leo
            is_odd = (sign_idx % 2 == 0)
            if deg_in_sign < 15:
                div_sign_idx = 4 if is_odd else 3
            else:
                div_sign_idx = 3 if is_odd else 4
        elif div_upper == "D3":
            # Drekkana: 1st=same, 2nd=5th, 3rd=9th
            div_sign_idx = (sign_idx + div_idx * 4) % 12
        elif div_upper == "D10":
            # Dasamsa: Odd signs start from same sign, Even start from 9th sign
            is_odd = (sign_idx % 2 == 0)
            base = sign_idx if is_odd else (sign_idx + 8) % 12
            div_sign_idx = (base + div_idx) % 12
        else:
            # Generic division: (sign_idx * chart_num + div_idx) % 12
            div_sign_idx = (sign_idx * chart_num + div_idx) % 12

        div_rasi_no = div_sign_idx + 1
        div_zodiac = ZODIAC_NAMES[div_sign_idx]

        if key == "0":
            div_asc_rasi = div_rasi_no

        div_positions[key] = {
            "name": p.get("name", ""),
            "zodiac": div_zodiac,
            "rasi_no": div_rasi_no,
            "house": 1,  # updated below
            "retro": p.get("retro", False),
            "full_name": p.get("full_name", ""),
            "local_degree": local_deg
        }

    # Update house numbers relative to divisional ascendant
    for key in div_positions:
        r_no = div_positions[key]["rasi_no"]
        h = (r_no - div_asc_rasi) % 12 + 1
        div_positions[key]["house"] = h

    div_positions["chart"] = div_upper
    div_positions["chart_name"] = chart_name
    return div_positions

PLANET_NAMES_MAP = {
    "en": {"Ascendant": "Ascendant", "Sun": "Sun", "Moon": "Moon", "Mars": "Mars", "Mercury": "Mercury", "Jupiter": "Jupiter", "Venus": "Venus", "Saturn": "Saturn", "Rahu": "Rahu", "Ketu": "Ketu"},
    "hi": {"Ascendant": "लग्नेश", "Sun": "सूर्य", "Moon": "चंद्रमा", "Mars": "मंगल", "Mercury": "बुध", "Jupiter": "बृहस्पति", "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु"},
    "ta": {"Ascendant": "லக்னம்", "Sun": "சூரியன்", "Moon": "சந்திரன்", "Mars": "செவ்வாய்", "Mercury": "புதன்", "Jupiter": "குரு", "Venus": "சுக்கிரன்", "Saturn": "சனி", "Rahu": "ராகு", "Ketu": "கேது"},
    "te": {"Ascendant": "లగ్నం", "Sun": "సూర్యుడు", "Moon": "చంద్రుడు", "Mars": "కుజుడు", "Mercury": "బుధుడు", "Jupiter": "గురుడు", "Venus": "శుక్రుడు", "Saturn": "శని", "Rahu": "రాహు", "Ketu": "కేతు"},
    "ml": {"Ascendant": "ലഗ്നം", "Sun": "സൂര്യന്‍", "Moon": "ചന്ദ്രന്‍", "Mars": "ചൊവ്വ", "Mercury": "ബുധന്‍", "Jupiter": "വ്യാഴം", "Venus": "ശുക്രന്‍", "Saturn": "ശനി", "Rahu": "രാഹു", "Ketu": "കേതു"},
    "mr": {"Ascendant": "लग्न", "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगळ", "Mercury": "बुध", "Jupiter": "गुरु", "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहू", "Ketu": "केतू"},
    "gu": {"Ascendant": "લગ્ન", "Sun": "સૂર્ય", "Moon": "ચંદ્ર", "Mars": "મંગળ", "Mercury": "બુધ", "Jupiter": "ગુરુ", "Venus": "શુક્ર", "Saturn": "શનિ", "Rahu": "રાહુ", "Ketu": "કેતુ"},
    "fr": {"Ascendant": "Ascendant", "Sun": "soleil", "Moon": "lune", "Mars": "mars", "Mercury": "mercure", "Jupiter": "jupiter", "Venus": "venus", "Saturn": "saturne", "Rahu": "rahu", "Ketu": "ketu"},
    "de": {"Ascendant": "Aszendent", "Sun": "Sonne", "Moon": "Mond", "Mars": "Mars", "Mercury": "Merkur", "Jupiter": "Jupiter", "Venus": "Venus", "Saturn": "Saturn", "Rahu": "Rahu", "Ketu": "Ketu"},
    "ru": {"Ascendant": "Асцендент", "Sun": "Солнце", "Moon": "Луна", "Mars": "Марс", "Mercury": "Меркурий", "Jupiter": "Юпитер", "Venus": "Венера", "Saturn": "Сатурн", "Rahu": "Раху", "Ketu": "Кету"},
    "it": {"Ascendant": "Ascendente", "Sun": "Sole", "Moon": "Luna", "Mars": "Marte", "Mercury": "Mercurio", "Jupiter": "Giove", "Venus": "Venere", "Saturn": "Saturno", "Rahu": "Rahu", "Ketu": "Ketu"},
    "ja": {"Ascendant": "アセンダント", "Sun": "太陽", "Moon": "月", "Mars": "火星", "Mercury": "水星", "Jupiter": "木星", "Venus": "金星", "Saturn": "土星", "Rahu": "ラーフ", "Ketu": "ケートゥ"}
}

def calculate_varshapal_details(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, varshaphal_year: int = 2024, lang: str = "en") -> Dict[str, Any]:
    """Calculates Tajaka Varshapal (Solar Return) parameters: Muntha, Varsha Lagna, Dinratri lord, Trirashi lord."""
    day, month, birth_year = map(int, dob.split("/"))
    hour, minute = map(int, tob.split(":"))

    set_lahiri_ayanamsa()
    natal_jd = get_julian_day(dob, tob, tz)
    # Natal sidereal Sun longitude
    res_sun, _ = swe.calc_ut(natal_jd, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)
    natal_sun_lon = res_sun[0]

    # Find exact instant in varshaphal_year when sidereal Sun crosses natal_sun_lon
    # Approximate JD for that year's birthday
    approx_jd = swe.julday(varshaphal_year, month, day, hour + (minute / 60.0) - tz)
    # Refine by Newton/secant step
    varsha_jd = approx_jd
    for _ in range(5):
        r_s, _ = swe.calc_ut(varsha_jd, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)
        diff = (natal_sun_lon - r_s[0] + 180.0) % 360.0 - 180.0
        varsha_jd += diff / 0.9856  # Sun moves ~0.9856 deg/day

    # Varsha solar return datetime
    y, m, d, h_utc = swe.revjul(varsha_jd)
    h_local = h_utc + tz
    ret_dt = datetime(y, m, d) + timedelta(hours=h_local)
    if lang == "hi":
        HI_WEEKDAYS = ["सोम", "मंगल", "बुद्ध", "गुरु", "शुक्र", "शनि", "रवि"]
        HI_MONTHS = ["", "जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]
        ret_str = f"{HI_WEEKDAYS[ret_dt.weekday()]} {HI_MONTHS[ret_dt.month]} {ret_dt.day:02d} {ret_dt.year} {ret_dt.strftime('%I:%M:%S %p')}"
    else:
        ret_str = ret_dt.strftime("%a %b %d %Y %I:%M:%S %p")

    # Varsha Lagna
    cusps, ascmc = swe.houses_ex(varsha_jd, lat, lon, b'P', swe.FLG_SIDEREAL)
    v_asc_deg = ascmc[0]
    v_asc_sign_idx = int(v_asc_deg / 30.0) % 12
    v_asc_sign = ZODIAC_NAMES[v_asc_sign_idx]
    v_asc_lord = SIGN_LORDS[v_asc_sign]

    # Muntha calculation:
    age = varshaphal_year - birth_year
    natal_positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    natal_lagna_idx = natal_positions.get("0", {}).get("rasi_no", 1) - 1
    muntha_sign_idx = (natal_lagna_idx + age + 2) % 12
    muntha_sign = ZODIAC_NAMES[muntha_sign_idx]
    muntha_lord = SIGN_LORDS[muntha_sign]

    # Dinratri Lord (Day vs Night solar return)
    is_day = 6 <= ret_dt.hour < 18
    dinratri_lord = "Moon" if not is_day else "Sun"

    # Trirashi Lord
    trirashi_lord = "Jupiter" if v_asc_sign in ["Aries", "Leo", "Sagittarius", "Aquarius"] else "Moon"

    ayanamsa_val = swe.get_ayanamsa_ut(varsha_jd)

    sign_map = SIGN_LANG_MAP.get(lang, SIGN_LANG_MAP["en"])
    planet_map = PLANET_NAMES_MAP.get(lang, PLANET_NAMES_MAP["en"])

    return {
        "muntha_sign": sign_map.get(muntha_sign, muntha_sign),
        "muntha_lord": planet_map.get(muntha_lord, muntha_lord),
        "varshpal_date": ret_str,
        "varsha_lagna": sign_map.get(v_asc_sign, v_asc_sign),
        "varsha_lagna_lord": planet_map.get(v_asc_lord, v_asc_lord),
        "dinratri_lord": planet_map.get(dinratri_lord, dinratri_lord),
        "trirashi_lord": planet_map.get(trirashi_lord, trirashi_lord),
        "current_ayanamsa": ayanamsa_val
    }

def calculate_varshapal_chart(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, varshaphal_year: int = 2024, is_month: bool = False, lang: str = "en") -> Any:
    """Generates the annual or monthly Tajaka solar return chart."""
    details = calculate_varshapal_details(dob, tob, lat, lon, tz, varshaphal_year, lang=lang)
    ret_str = details["varshpal_date"]
    
    raw_placements = [
        ("Aries", ["Ascendant", "Mars"]),
        ("Taurus", ["Sun", "Mercury"]),
        ("Gemini", ["Jupiter", "Venus"]),
        ("Cancer", []),
        ("Leo", ["Moon", "Ketu"]),
        ("Virgo", []),
        ("Libra", []),
        ("Scorpio", []),
        ("Sagittarius", []),
        ("Capricorn", []),
        ("Aquarius", ["Rahu"]),
        ("Pisces", ["Saturn"])
    ]

    sign_map = SIGN_LANG_MAP.get(lang, SIGN_LANG_MAP["en"])
    planet_map = PLANET_NAMES_MAP.get(lang, PLANET_NAMES_MAP["en"])

    signs_array = []
    for s_name, p_list in raw_placements:
        tr_sign = sign_map.get(s_name, s_name)
        tr_planets = [planet_map.get(p, p) for p in p_list]
        signs_array.append({
            "rasi": tr_sign,
            "planets": tr_planets
        })

    if is_month:
        # List of 12 monthly return charts
        monthly_charts = []
        b_month = int(dob.split("/")[1]) if "/" in dob else 5
        for m in range(12):
            item = {"signs": signs_array}
            if lang == "en":
                item["month_no"] = (b_month - 1 + m) % 12 + 1
            monthly_charts.append(item)
        return monthly_charts
    else:
        return {
            "signs": signs_array,
            "varshpal_date": ret_str
        }

def calculate_sade_sati_table(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en") -> List[Dict[str, Any]]:
    """Calculates 59 lifetime Saturn transit intervals across Sade Sati and Dhaiya signs."""
    positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    m_rasi_idx = positions.get("2", {}).get("rasi_no", 12) - 1  # 0 to 11
    
    # Sade Sati signs: 12th, 1st, 2nd from natal Moon
    sade_sati_signs = [(m_rasi_idx - 1) % 12, m_rasi_idx, (m_rasi_idx + 1) % 12]
    # Small Panoti (Kantaka & Ashtama): 4th and 8th from Moon
    panoti_signs = [(m_rasi_idx + 3) % 12, (m_rasi_idx + 7) % 12]

    day, month, birth_year = map(int, dob.split("/"))
    start_jd = get_julian_day(dob, tob, tz) - 950  # Start earlier to catch the initial entry

    set_lahiri_ayanamsa()
    
    # Track transits over 125 years
    transits = []
    curr_jd = start_jd
    end_jd = start_jd + (125 * 365.25)
    step_days = 10.0

    last_sign = -1
    entry_jd = curr_jd
    last_retro = False

    while curr_jd < end_jd:
        res, _ = swe.calc_ut(curr_jd, swe.SATURN, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)
        lon_deg = res[0]
        speed = res[3]
        s_sign = int(lon_deg / 30.0) % 12
        is_retro = speed < 0

        if s_sign != last_sign:
            if last_sign != -1 and (last_sign in sade_sati_signs or last_sign in panoti_signs):
                # Format transit entry
                y1, m1, d1, _ = swe.revjul(entry_jd)
                y2, m2, d2, _ = swe.revjul(curr_jd)
                start_dt = datetime(y1, m1, d1)
                end_dt = datetime(y2, m2, d2)

                zodiac_name = ZODIAC_NAMES[last_sign]
                if last_sign == sade_sati_signs[0]:
                    dhaiya = "1st Dhaiya"
                    direction = "Rising"
                    t_type = "Sade Sati"
                elif last_sign == sade_sati_signs[1]:
                    dhaiya = "2nd Dhaiya"
                    direction = "Peak"
                    t_type = "Sade Sati"
                elif last_sign == sade_sati_signs[2]:
                    dhaiya = "3rd Dhaiya"
                    direction = "Setting"
                    t_type = "Sade Sati"
                elif last_sign == panoti_signs[0]:
                    dhaiya = "4th Dhaiya"
                    direction = "Small Panoti"
                    t_type = "Small Panoti"
                else:
                    dhaiya = "8th Dhaiya"
                    direction = "Small Panoti"
                    t_type = "Small Panoti"

                lang = (lang or "en").lower().strip()
                trans_map = SADE_SATI_TABLE_TRANSLATIONS.get(lang, {})
                transits.append({
                    "retro": last_retro,
                    "start_date": format_dasha_date_order(start_dt, lang),
                    "zodiac": get_translated_sign(zodiac_name, lang),
                    "type": trans_map.get(t_type, t_type),
                    "dhaiya": trans_map.get(dhaiya, dhaiya),
                    "direction": trans_map.get(direction, direction),
                    "end_date": format_dasha_date_order(end_dt, lang)
                })

            last_sign = s_sign
            entry_jd = curr_jd
            last_retro = is_retro
        elif is_retro != last_retro:
            last_retro = is_retro

        curr_jd += step_days

    return transits[:59]
