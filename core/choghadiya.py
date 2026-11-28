import swisseph as swe
from datetime import datetime, timedelta
from core.ephemeris import init_thread_ephe, parse_date_time

DAY_CHOGHADIYA_ORDER = {
    0: ["Udveg", "Chal", "Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg"],       # Sunday
    1: ["Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Chal", "Labh", "Amrit"],       # Monday
    2: ["Rog", "Udveg", "Chal", "Labh", "Amrit", "Kaal", "Shubh", "Rog"],         # Tuesday
    3: ["Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Chal", "Labh"],       # Wednesday
    4: ["Shubh", "Rog", "Udveg", "Chal", "Labh", "Amrit", "Kaal", "Shubh"],       # Thursday
    5: ["Chal", "Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Chal"],         # Friday
    6: ["Kaal", "Shubh", "Rog", "Udveg", "Chal", "Labh", "Amrit", "Kaal"],         # Saturday
}

NIGHT_CHOGHADIYA_ORDER = {
    0: ["Shubh", "Amrit", "Chal", "Rog", "Kaal", "Labh", "Udveg", "Shubh"],       # Sunday
    1: ["Chal", "Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Chal"],         # Monday
    2: ["Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Chal", "Rog", "Kaal"],         # Tuesday
    3: ["Udveg", "Shubh", "Amrit", "Chal", "Rog", "Kaal", "Labh", "Udveg"],       # Wednesday
    4: ["Amrit", "Chal", "Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit"],       # Thursday
    5: ["Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Chal", "Rog"],         # Friday
    6: ["Labh", "Udveg", "Shubh", "Amrit", "Chal", "Rog", "Kaal", "Labh"],         # Saturday
}

CHOGHADIYA_TYPES = {
    "Amrit": "Auspicious",
    "Shubh": "Auspicious",
    "Labh": "Auspicious",
    "Chal": "Good",
    "Udveg": "Inauspicious",
    "Rog": "Inauspicious",
    "Kaal": "Inauspicious",
}

CHOGHADIYA_MUHURAT_HI = {
    "Labh": "लाभ",
    "Amrit": "अमृत",
    "Kaal": "काल",
    "Shubh": "शुभ",
    "Rog": "रोग",
    "Udveg": "उदवेग",
    "Chal": "चल",
}

CHOGHADIYA_TYPE_HI = {
    "Auspicious": "शुभ",
    "Good": "अच्छा",
    "Inauspicious": "अशुभ",
}

CHOGHADIYA_DOW_MAP = {
    "en": {0: "Monday", 1: "Tuesday", 2: "Wednesday", 3: "Thursday", 4: "Friday", 5: "Saturday", 6: "Sunday"},
    "hi": {0: "सोम वार", 1: "मंगल वार", 2: "बुद्ध वार", 3: "गुरु वार", 4: "शुक्र वार", 5: "शनि वार", 6: "रवि वार"}
}

def calculate_choghadiya(date_str: str, time_str: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    """
    Calculates Day and Night Choghadiya Muhurtas for a given date and location.
    Matches VedicAstroAPI 1:1.
    """
    init_thread_ephe()
    year, month, day, _, _, _ = parse_date_time(date_str, time_str)
    
    # Julian day for local midnight
    midnight_utc_hours = 0.0 - tz
    if midnight_utc_hours < 0:
        midnight_utc_hours += 24.0
        prev_jd = swe.julday(year, month, day, 12.0) - 1.0
        y, m, d, _ = swe.revjul(prev_jd)
        midnight_jd = swe.julday(y, m, d, midnight_utc_hours)
    else:
        midnight_jd = swe.julday(year, month, day, midnight_utc_hours)

    geopos = (lon, lat, 0.0)

    # Calculate Sunrise and Sunset for the day
    _, tret_rise = swe.rise_trans(midnight_jd, swe.SUN, swe.CALC_RISE, geopos)
    _, tret_set = swe.rise_trans(midnight_jd, swe.SUN, swe.CALC_SET, geopos)

    # Next day sunrise for night choghadiya
    next_midnight_jd = midnight_jd + 1.0
    _, tret_next_rise = swe.rise_trans(next_midnight_jd, swe.SUN, swe.CALC_RISE, geopos)

    def jd_to_dt(jd_val):
        y, m, d, h_dec = swe.revjul(jd_val)
        local_h = h_dec + tz
        base = datetime(y, m, d)
        return base + timedelta(hours=local_h)

    sunrise_dt = jd_to_dt(tret_rise[0])
    sunset_dt = jd_to_dt(tret_set[0])
    next_sunrise_dt = jd_to_dt(tret_next_rise[0])

    # Day of week: 0=Monday in Python datetime, but 0=Sunday in our mapping
    weekday_python = datetime(year, month, day).weekday()
    # Convert Python (Mon=0..Sun=6) to Vedic (Sun=0, Mon=1...Sat=6)
    vedic_weekday = (weekday_python + 1) % 7

    day_span = (sunset_dt - sunrise_dt) / 8
    night_span = (next_sunrise_dt - sunset_dt) / 8

    is_hi = (lang == "hi")

    def format_va_date(dt):
        if is_hi:
            wk_hi = {'Mon': 'सोम', 'Tue': 'मंगल', 'Wed': 'बुद्ध', 'Thu': 'गुरु', 'Fri': 'शुक्र', 'Sat': 'शनि', 'Sun': 'रवि'}
            mo_hi = {'Jan': 'जनवरी', 'Feb': 'फरवरी', 'Mar': 'मार्च', 'Apr': 'अप्रैल', 'May': 'मई', 'Jun': 'जून', 'Jul': 'जुलाई', 'Aug': 'अगस्त', 'Sep': 'सितंबर', 'Oct': 'अक्टूबर', 'Nov': 'नवंबर', 'Dec': 'दिसंबर'}
            w = wk_hi.get(dt.strftime('%a'), dt.strftime('%a'))
            m = mo_hi.get(dt.strftime('%b'), dt.strftime('%b'))
            h = dt.hour
            mi = dt.minute
            if 4 <= h < 6:
                p = 'बहुत सवेरे'
            elif 6 <= h < 12:
                p = 'सुबह'
            elif 12 <= h < 17:
                p = 'दोपहर'
            elif 17 <= h < 20:
                p = 'शाम'
            else:
                p = 'रात'
            h12 = h % 12
            if h12 == 0:
                h12 = 12
            return f"{w} {m} {dt.day:02d} {dt.year} {p} {h12}:{mi:02d} बजे"
        else:
            h_12 = dt.hour % 12
            if h_12 == 0:
                h_12 = 12
            am_pm = "AM" if dt.hour < 12 else "PM"
            return f"{dt.strftime('%a %b %d %Y')} {h_12}:{dt.minute:02d}:{dt.second:02d} {am_pm}"

    day_list = []
    day_order = DAY_CHOGHADIYA_ORDER[vedic_weekday]
    for i in range(8):
        m_start = sunrise_dt + (day_span * i)
        m_end = sunrise_dt + (day_span * (i + 1))
        muh = day_order[i]
        c_type = CHOGHADIYA_TYPES.get(muh, "Good")
        day_list.append({
            "start": format_va_date(m_start),
            "end": format_va_date(m_end),
            "muhurat": CHOGHADIYA_MUHURAT_HI.get(muh, muh) if is_hi else muh,
            "type": CHOGHADIYA_TYPE_HI.get(c_type, c_type) if is_hi else c_type
        })

    night_list = []
    night_order = NIGHT_CHOGHADIYA_ORDER[vedic_weekday]
    for i in range(8):
        m_start = sunset_dt + (night_span * i)
        m_end = sunset_dt + (night_span * (i + 1))
        muh = night_order[i]
        c_type = CHOGHADIYA_TYPES.get(muh, "Good")
        night_list.append({
            "start": format_va_date(m_start),
            "end": format_va_date(m_end),
            "muhurat": CHOGHADIYA_MUHURAT_HI.get(muh, muh) if is_hi else muh,
            "type": CHOGHADIYA_TYPE_HI.get(c_type, c_type) if is_hi else c_type
        })

    # In VedicAstroAPI, day_of_week in choghadiya has a +1 offset from Python weekday
    dow_idx = (weekday_python + 1) % 7
    dow_map = CHOGHADIYA_DOW_MAP.get(lang, CHOGHADIYA_DOW_MAP["en"])
    day_of_week_str = dow_map.get(dow_idx, "Monday")

    return {
        "status": 200,
        "response": {
            "day": day_list,
            "night": night_list,
            "day_of_week": day_of_week_str
        }
    }
