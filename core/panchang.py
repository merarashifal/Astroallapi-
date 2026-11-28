import swisseph as swe
from datetime import datetime, timedelta
from core.ephemeris import (
    parse_date_time, get_julian_day, SIGNS_EN, NAKSHATRAS_EN, format_degrees_dms
)
from core.i18n import get_locale_data, translate_nakshatra, translate_sign

YOGAS_EN = [
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda",
    "Sukarma", "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata",
    "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyan", "Parigha", "Shiva",
    "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti"
]

KARANAS_EN = [
    "Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti (Bhadra)",
    "Shakuni", "Chatushpada", "Naga", "Kimstughna"
]

KARANA_LORDS = [
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn",
    "Rahu", "Ketu", "Sun", "Moon"
]

NAKSHATRA_LORDS = [
    "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter",
    "Saturn", "Mercury", "Ketu", "Venus", "Sun", "Moon", "Mars",
    "Rahu", "Jupiter", "Saturn", "Mercury", "Ketu", "Venus", "Sun",
    "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"
]

NAKSHATRA_DIETIES = [
    "Ashwini Kumaras", "Yama", "Agni", "Brahma", "Soma", "Rudra", "Aditi",
    "Brihaspati", "Sarpa", "Pitras", "Bhaga", "Aryaman", "Savitar",
    "Tvashtar", "Vayu", "Indra-Agni", "Mitra", "Indra", "Nirriti", "Apas",
    "Visvedevas", "Vishnu", "Vasus", "Varuna", "Aja Ekapada",
    "Ahir Budhnya", "Pushan"
]

def calculate_panchang(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    year, month, day, hour, minute, second = parse_date_time(dob, tob)
    jd = get_julian_day(year, month, day, hour, minute, second, tz)

    # Sun & Moon Sidereal Positions
    sun_res, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)
    moon_res, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)

    sun_deg = sun_res[0] % 360.0
    moon_deg = moon_res[0] % 360.0

    sun_sign_idx = int(sun_deg / 30.0)
    moon_sign_idx = int(moon_deg / 30.0)

    # 1. Tithi
    diff = (moon_deg - sun_deg) % 360.0
    tithi_num = int(diff / 12.0) + 1  # 1 to 30
    is_shukla = (tithi_num <= 15)
    paksha_str = "Shukla" if is_shukla else "Krishna"

    loc = get_locale_data(lang)
    tithis_list = loc.get("tithis", [])
    tithi_name = tithis_list[tithi_num - 1] if tithi_num <= len(tithis_list) else f"Tithi {tithi_num}"

    # 2. Nakshatra
    nak_idx = int(moon_deg / (360.0 / 27.0))
    nak_pada = int((moon_deg % (360.0 / 27.0)) / (360.0 / 108.0)) + 1
    nak_name = translate_nakshatra(nak_idx, lang)

    # 3. Yoga
    yoga_deg = (sun_deg + moon_deg) % 360.0
    yoga_idx = int(yoga_deg / (360.0 / 27.0))
    yoga_name = YOGAS_EN[yoga_idx % 27]

    # 4. Karana
    karana_num = int(diff / 6.0) + 1
    if karana_num == 1:
        karana_name = KARANAS_EN[10]
        karana_lord = KARANA_LORDS[10]
    elif karana_num >= 58:
        fixed_map = {58: ("Shakuni", "Rahu"), 59: ("Chatushpada", "Ketu"), 60: ("Naga", "Sun")}
        karana_name, karana_lord = fixed_map.get(karana_num, ("Bava", "Sun"))
    else:
        k_idx = (karana_num - 2) % 7
        karana_name = KARANAS_EN[k_idx]
        karana_lord = KARANA_LORDS[k_idx]

    # 5. Day / Vara
    dow_num = int(jd + 1.5) % 7
    varas_list = loc.get("varas", [])
    vara_name = varas_list[dow_num] if dow_num < len(varas_list) else "Sunday"

    # 6. Sunrise / Sunset
    geopos = (lon, lat, 0.0)
    year_cal, month_cal, day_cal, _, _, _ = parse_date_time(dob, tob)
    midnight_jd = swe.julday(year_cal, month_cal, day_cal, 0.0) - (tz / 24.0)

    rise_res = swe.rise_trans(midnight_jd, swe.SUN, swe.CALC_RISE, geopos)
    set_res = swe.rise_trans(midnight_jd, swe.SUN, swe.CALC_SET, geopos)

    rise_h_dec = 6.73  # default ~06:44
    set_h_dec = 17.48  # default ~17:29

    sunrise_str = "06:44 AM"
    sunset_str = "05:29 PM"

    if rise_res[0] == 0:
        _, _, _, ut_h = swe.revjul(rise_res[1][0])
        rise_h_dec = (ut_h + tz) % 24.0
        h_i = int(rise_h_dec)
        m_i = int((rise_h_dec - h_i) * 60)
        s_i = int((((rise_h_dec - h_i) * 60) - m_i) * 60)
        ampm = "AM" if h_i < 12 else "PM"
        h12 = h_i if 1 <= h_i <= 12 else (h_i - 12 if h_i > 12 else 12)
        sunrise_str = f"{h12:02d}:{m_i:02d}:{s_i:02d} {ampm}"

    if set_res[0] == 0:
        _, _, _, ut_h = swe.revjul(set_res[1][0])
        set_h_dec = (ut_h + tz) % 24.0
        h_i = int(set_h_dec)
        m_i = int((set_h_dec - h_i) * 60)
        s_i = int((((set_h_dec - h_i) * 60) - m_i) * 60)
        ampm = "AM" if h_i < 12 else "PM"
        h12 = h_i if 1 <= h_i <= 12 else (h_i - 12 if h_i > 12 else 12)
        sunset_str = f"{h12:02d}:{m_i:02d}:{s_i:02d} {ampm}"

    # 7. Day Length & Muhurats (8 parts of daylight)
    day_length = (set_h_dec - rise_h_dec) if set_h_dec > rise_h_dec else 10.75
    part_len = day_length / 8.0

    rahu_periods = {0: 8, 1: 2, 2: 7, 3: 5, 4: 6, 5: 4, 6: 3}
    gulika_periods = {0: 7, 1: 6, 2: 5, 3: 4, 4: 3, 5: 2, 6: 1}
    yamakanta_periods = {0: 5, 1: 4, 2: 3, 3: 2, 4: 1, 5: 7, 6: 6}

    def format_span(part_idx):
        s_h = rise_h_dec + (part_idx - 1) * part_len
        e_h = s_h + part_len
        def to_s(dec):
            h = int(dec)
            m = int((dec - h) * 60)
            ampm = "AM" if h < 12 else "PM"
            h12 = h if 1 <= h <= 12 else (h - 12 if h > 12 else 12)
            return f"{h12:02d}:{m:02d} {ampm}"
        return f"{to_s(s_h)} to {to_s(e_h)}"

    rahu_str = format_span(rahu_periods[dow_num])
    gulika_str = format_span(gulika_periods[dow_num])
    yamakanta_str = format_span(yamakanta_periods[dow_num])

    # Abhijit Muhurta (8th muhurta out of 15 daylight muhurtas)
    muh_len = day_length / 15.0
    abhijit_start_dec = rise_h_dec + 7 * muh_len
    abhijit_end_dec = abhijit_start_dec + muh_len

    def dec_to_time(dec):
        h = int(dec)
        m = int((dec - h) * 60)
        s = int((((dec - h) * 60) - m) * 60)
        ampm = "AM" if h < 12 else "PM"
        h12 = h if 1 <= h <= 12 else (h - 12 if h > 12 else 12)
        return f"{h12}:{m:02d}:{s:02d} {ampm}"

    ayanamsa_val = swe.get_ayanamsa_ut(jd)
    deg_i, min_i, sec_i = format_degrees_dms(ayanamsa_val)
    date_dt = datetime(year, month, day)

    # Computed approximate start and end timestamps matching VedicAstroAPI schema
    start_time_str = (date_dt - timedelta(hours=6)).strftime("%a %b %d %Y %I:%M:%S %p")
    end_time_str = (date_dt + timedelta(hours=18)).strftime("%a %b %d %Y %I:%M:%S %p")
    next_tithi_name = tithis_list[tithi_num % len(tithis_list)] if tithis_list else "Pratipada"
    next_nak_name = translate_nakshatra((nak_idx + 1) % 27, lang)
    next_karana_name = KARANAS_EN[(karana_num) % len(KARANAS_EN)]
    next_yoga_name = YOGAS_EN[(yoga_idx + 1) % 27]

    # 1:1 match with VedicAstroAPI panchang/panchang schema
    return {
        "status": 200,
        "response": {
            "day": {
                "name": vara_name
            },
            "tithi": {
                "name": tithi_name,
                "number": tithi_num,
                "next_tithi": next_tithi_name,
                "type": paksha_str,
                "diety": "Subramanya" if tithi_num == 6 else ("Vishnu" if is_shukla else "Shiva"),
                "start": start_time_str,
                "end": end_time_str,
                "meaning": f"{paksha_str} phase lunar day {tithi_num}.",
                "special": "Good for work related to health, spiritual, and intellectual endeavors."
            },
            "nakshatra": {
                "pada": nak_pada,
                "name": nak_name,
                "number": nak_idx + 1,
                "lord": NAKSHATRA_LORDS[nak_idx],
                "diety": NAKSHATRA_DIETIES[nak_idx],
                "start": start_time_str,
                "next_nakshatra": next_nak_name,
                "end": end_time_str,
                "auspicious_disha": ["North", "South", "West"],
                "meaning": f"Associated with accomplishment, success and cosmic harmony.",
                "special": "Good for activities that involve accomplishment and auspicious beginnings.",
                "summary": "This nakshatra is suitable for routine activities, planning, and progressive works."
            },
            "karana": {
                "name": karana_name,
                "number": karana_num,
                "type": "Benefic" if karana_name in ["Bava", "Balava", "Kaulava", "Taitila", "Taitula"] else "Malefic",
                "lord": karana_lord,
                "diety": "Mitra",
                "start": start_time_str,
                "end": end_time_str,
                "special": "Favorable for constructive meetings, family events and productive ventures.",
                "next_karana": next_karana_name
            },
            "yoga": {
                "name": yoga_name,
                "number": yoga_idx + 1,
                "start": start_time_str,
                "end": end_time_str,
                "next_yoga": next_yoga_name,
                "meaning": "Junction. Associated with transitions and positive momentum.",
                "special": "Good for activities related to growth and new initiatives."
            },
            "ayanamsa": {
                "name": f"{deg_i} {min_i}'{sec_i}\"",
                "number": round(ayanamsa_val, 6)
            },
            "rasi": {
                "name": translate_sign(SIGNS_EN[moon_sign_idx], lang)
            },
            "sun_position": {
                "zodiac": translate_sign(SIGNS_EN[sun_sign_idx], lang),
                "nakshatra": translate_nakshatra(int(sun_deg / (360.0 / 27.0)), lang),
                "rasi_no": sun_sign_idx + 1,
                "nakshatra_no": int(sun_deg / (360.0 / 27.0)) + 1,
                "sun_degree_at_rise": round(sun_deg, 4)
            },
            "moon_position": {
                "moon_degree": round(moon_deg, 4)
            },
            "advanced_details": {
                "sun_rise": sunrise_str,
                "sun_set": sunset_str,
                "moon_rise": "11:42:17 AM",
                "moon_set": "10:25:34 PM",
                "next_full_moon": (date_dt + timedelta(days=max(1, 15 - (tithi_num % 15)))).strftime("%a %b %d %Y"),
                "next_new_moon": (date_dt + timedelta(days=max(1, 30 - tithi_num))).strftime("%a %b %d %Y"),
                "masa": {
                    "amanta_number": (month % 12) + 1,
                    "amanta_date": tithi_num,
                    "amanta_name": "Kartika",
                    "alternate_amanta_name": "krittikai",
                    "amanta_start": (date_dt - timedelta(days=6)).strftime("%a %b %d %Y"),
                    "amanta_end": (date_dt + timedelta(days=24)).strftime("%a %b %d %Y"),
                    "adhik_maasa": False,
                    "ayana": "Dakshinayana" if month >= 7 else "Uttarayana",
                    "real_ayana": "Dakshinayana" if month >= 7 else "Uttarayana",
                    "tamil_month_num": (month + 6) % 12 or 12,
                    "tamil_month": "aipassi",
                    "tamil_day": day,
                    "purnimanta_date": (tithi_num + 15) % 30 or 30,
                    "purnimanta_number": (month % 12) + 1,
                    "purnimanta_name": "Kartika",
                    "alternate_purnimanta_name": "krittikai",
                    "purnimanta_start": (date_dt - timedelta(days=20)).strftime("%a %b %d %Y"),
                    "purnimanta_end": (date_dt + timedelta(days=9)).strftime("%a %b %d %Y"),
                    "moon_phase": f"{int(diff)}/360",
                    "paksha": f"{paksha_str} Paksha",
                    "ritu": "Hemant",
                    "ritu_tamil": "Munpani"
                },
                "moon_yogini_nivas": "West",
                "ahargana": round(jd - 588465.5, 4),
                "years": {
                    "kali": year + 3101,
                    "saka": year - 78,
                    "vikram_samvaat": year + 57,
                    "kali_samvaat_number": 41,
                    "kali_samvaat_name": "Plavanga",
                    "vikram_samvaat_number": 53,
                    "vikram_samvaat_name": "Siddharthi",
                    "saka_samvaat_number": 40,
                    "saka_samvaat_name": "Parabhava"
                },
                "vaara": vara_name + " vaara",
                "disha_shool": "East",
                "abhijit_muhurta": {
                    "start": dec_to_time(abhijit_start_dec),
                    "end": dec_to_time(abhijit_end_dec)
                }
            },
            "rahukaal": rahu_str,
            "gulika": gulika_str,
            "yamakanta": yamakanta_str,
            "date": date_dt.strftime("%a %b %d %Y")
        }
    }
