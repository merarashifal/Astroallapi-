import swisseph as swe
from datetime import datetime, timedelta
from core.ephemeris import init_thread_ephe, parse_date_time

CHALDEAN_HORA_CYCLE = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars"]

DAY_FIRST_HORA = {
    0: "Sun",       # Sunday
    1: "Moon",      # Monday
    2: "Mars",      # Tuesday
    3: "Mercury",   # Wednesday
    4: "Jupiter",   # Thursday
    5: "Venus",     # Friday
    6: "Saturn",    # Saturday
}

HORA_INFO = {
    'Sun': {
        'benefits': 'Good time for job application, new campaign, political efforts and starting new task',
        'lucky_gem': 'Ruby'
    },
    'Venus': {
        'benefits': 'Auspicious time for starting fine arts such as art, music and dance. Good time to start modelling, purchase jewellery, luxury items and start a romantic relationship .',
        'lucky_gem': 'Opal/Diamond'
    },
    'Mercury': {
        'benefits': 'Great time to start a business, accounting,finances and starting education. One can take up commiunication and media sessions during this time',
        'lucky_gem': 'Emerald'
    },
    'Moon': {
        'benefits': 'Good time to start any new task, social services, gardening and maintainence',
        'lucky_gem': 'Pearl'
    },
    'Saturn': {
        'benefits': 'Good time to indulge in heavy machinery, construction efforts, judiciary, farming and mining',
        'lucky_gem': 'Blue Sapphire/Amethyst/Hessonite'
    },
    'Jupiter': {
        'benefits': 'Auspicious for marriage, education, wisdom, meeting with high dignitaries, purchasing of clothes. This is a great time to mentor people',
        'lucky_gem': 'yellow sapphire'
    },
    'Mars': {
        'benefits': 'New business, judicial efforts, army training/actions, administrative efforts, purchasing properties and political arguments can be done during this period',
        'lucky_gem': "Coral/Cat's eye"
    }
}

HORA_INFO_HI = {
    "Mercury": {
        "hora": "बुध",
        "benefits": "व्यवसाय, लेखा, वित्त और शिक्षा शुरू करने के लिए बहुत अच्छा समय है। इस समय के दौरान कोई भी संचार और मीडिया सत्र ले सकता है",
        "lucky_gem": "पन्ना"
    },
    "Moon": {
        "hora": "चंद्रमा",
        "benefits": "कोई भी नया कार्य, सामाजिक सेवा, बागवानी और रखरखाव शुरू करने का अच्छा समय",
        "lucky_gem": "मोती"
    },
    "Saturn": {
        "hora": "शनि",
        "benefits": "भारी मशीनरी, निर्माण प्रयासों, न्यायपालिका, खेती और खनन में शामिल होने का अच्छा समय",
        "lucky_gem": "नीला/नीलम/हेसोनाइट"
    },
    "Jupiter": {
        "hora": "बृहस्पति",
        "benefits": "विवाह, शिक्षा, बुद्धि के लिए शुभ, उच्च गणमान्य व्यक्तियों से मिलना, कपड़े खरीदना। लोगों को सलाह देने का यह एक अच्छा समय है",
        "lucky_gem": "पीला नीलम"
    },
    "Mars": {
        "hora": "मंगल",
        "benefits": "नया व्यवसाय, न्यायिक प्रयास, सेना प्रशिक्षण/कार्य, प्रशासनिक प्रयास, संपत्ति क्रय और राजनीतिक तर्क इस अवधि के दौरान किए जा सकते हैं",
        "lucky_gem": "मूंगा/बिल्ली की आंख"
    },
    "Sun": {
        "hora": "सूर्य",
        "benefits": "नौकरी आवेदन, नया अभियान, राजनीतिक प्रयास और नया कार्य शुरू करने के लिए अच्छा समय",
        "lucky_gem": "माणिक"
    },
    "Venus": {
        "hora": "शुक्र",
        "benefits": "कला, संगीत और नृत्य जैसी ललित कलाओं को शुरू करने का शुभ समय। मॉडलिंग शुरू करने, आभूषण, विलासिता की चीजें खरीदने और रोमांटिक रिश्ते शुरू करने का अच्छा समय है।",
        "lucky_gem": "दूधिया पत्थर/हीरा"
    }
}

HORA_DOW_MAP = {
    "en": {0: "Monday", 1: "Tuesday", 2: "Wednesday", 3: "Thursday", 4: "Friday", 5: "Saturday", 6: "Sunday"},
    "hi": {0: "सोम", 1: "मंगल", 2: "बुद्ध", 3: "गुरु", 4: "शुक्र", 5: "शनि", 6: "रवि"}
}

def calculate_hora(date_str: str, time_str: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    """
    Calculates 24 Hora Muhurtas (12 day horas + 12 night horas) following Chaldean planetary order.
    Matches VedicAstroAPI 1:1.
    """
    init_thread_ephe()
    year, month, day, _, _, _ = parse_date_time(date_str, time_str)
    
    midnight_utc_hours = 0.0 - tz
    if midnight_utc_hours < 0:
        midnight_utc_hours += 24.0
        prev_jd = swe.julday(year, month, day, 12.0) - 1.0
        y, m, d, _ = swe.revjul(prev_jd)
        midnight_jd = swe.julday(y, m, d, midnight_utc_hours)
    else:
        midnight_jd = swe.julday(year, month, day, midnight_utc_hours)

    geopos = (lon, lat, 0.0)

    _, tret_rise = swe.rise_trans(midnight_jd, swe.SUN, swe.CALC_RISE, geopos)
    _, tret_set = swe.rise_trans(midnight_jd, swe.SUN, swe.CALC_SET, geopos)
    _, tret_next_rise = swe.rise_trans(midnight_jd + 1.0, swe.SUN, swe.CALC_RISE, geopos)

    def jd_to_dt(jd_val):
        y, m, d, h_dec = swe.revjul(jd_val)
        local_h = h_dec + tz
        base = datetime(y, m, d)
        return base + timedelta(hours=local_h)

    sunrise_dt = jd_to_dt(tret_rise[0])
    sunset_dt = jd_to_dt(tret_set[0])
    next_sunrise_dt = jd_to_dt(tret_next_rise[0])

    weekday_python = datetime(year, month, day).weekday()
    vedic_weekday = (weekday_python + 1) % 7
    first_hora_planet = DAY_FIRST_HORA[vedic_weekday]
    start_idx = CHALDEAN_HORA_CYCLE.index(first_hora_planet)

    day_hora_duration = (sunset_dt - sunrise_dt) / 12
    night_hora_duration = (next_sunrise_dt - sunset_dt) / 12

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

    horas = []

    # 12 Day Horas
    for i in range(12):
        start_t = sunrise_dt + (day_hora_duration * i)
        end_t = sunrise_dt + (day_hora_duration * (i + 1))
        p_name = CHALDEAN_HORA_CYCLE[(start_idx + i) % 7]
        if is_hi:
            meta = HORA_INFO_HI.get(p_name, {})
            horas.append({
                "start": format_va_date(start_t),
                "end": format_va_date(end_t),
                "hora": meta.get("hora", p_name),
                "benefits": meta.get("benefits", ""),
                "lucky_gem": meta.get("lucky_gem", "")
            })
        else:
            meta = HORA_INFO.get(p_name, {})
            horas.append({
                "start": format_va_date(start_t),
                "end": format_va_date(end_t),
                "hora": p_name,
                "benefits": meta.get("benefits", ""),
                "lucky_gem": meta.get("lucky_gem", "")
            })

    # 12 Night Horas
    for i in range(12):
        start_t = sunset_dt + (night_hora_duration * i)
        end_t = sunset_dt + (night_hora_duration * (i + 1))
        p_name = CHALDEAN_HORA_CYCLE[(start_idx + 12 + i) % 7]
        if is_hi:
            meta = HORA_INFO_HI.get(p_name, {})
            horas.append({
                "start": format_va_date(start_t),
                "end": format_va_date(end_t),
                "hora": meta.get("hora", p_name),
                "benefits": meta.get("benefits", ""),
                "lucky_gem": meta.get("lucky_gem", "")
            })
        else:
            meta = HORA_INFO.get(p_name, {})
            horas.append({
                "start": format_va_date(start_t),
                "end": format_va_date(end_t),
                "hora": p_name,
                "benefits": meta.get("benefits", ""),
                "lucky_gem": meta.get("lucky_gem", "")
            })

    dow_map = HORA_DOW_MAP.get(lang, HORA_DOW_MAP["en"])
    day_of_week_str = dow_map.get(weekday_python, "Monday")

    return {
        "status": 200,
        "response": {
            "horas": horas,
            "day_of_week": day_of_week_str
        }
    }
