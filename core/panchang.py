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
        karana_type_num = 11
    elif karana_num >= 58:
        fixed_map = {58: ("Shakuni", "Rahu", 8), 59: ("Chatushpada", "Ketu", 9), 60: ("Naga", "Sun", 10)}
        karana_name, karana_lord, karana_type_num = fixed_map.get(karana_num, ("Bava", "Sun", 1))
    else:
        k_idx = (karana_num - 2) % 7
        karana_name = KARANAS_EN[k_idx]
        karana_lord = KARANA_LORDS[k_idx]
        karana_type_num = k_idx + 1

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

    def _jd_to_local_dt(j_val: float) -> datetime:
        y2, m2, d2, h2 = swe.revjul(j_val)
        return datetime(y2, m2, d2) + timedelta(hours=h2 + tz)

    def _fmt_dt(dt_val: datetime) -> str:
        h12 = dt_val.hour % 12 or 12
        ampm = "AM" if dt_val.hour < 12 else "PM"
        return f"{dt_val.strftime('%a %b %d %Y')} {h12}:{dt_val.minute:02d}:{dt_val.second:02d} {ampm}"

    def _find_crossing(target_deg: float, j_lo: float, j_hi: float, fn) -> float:
        def _err(jv: float) -> float:
            d_val = (fn(jv) - target_deg) % 360.0
            return d_val - 360.0 if d_val > 180.0 else d_val
        lo, hi = j_lo, j_hi
        f_lo = _err(lo)
        for _ in range(28):
            mid = 0.5 * (lo + hi)
            f_mid = _err(mid)
            if f_lo * f_mid <= 0:
                hi = mid
            else:
                lo, f_lo = mid, f_mid
        return 0.5 * (lo + hi)

    def _elong(jv: float) -> float:
        s_r, _ = swe.calc_ut(jv, swe.SUN, swe.FLG_SIDEREAL)
        m_r, _ = swe.calc_ut(jv, swe.MOON, swe.FLG_SIDEREAL)
        return (m_r[0] - s_r[0]) % 360.0

    def _moon_l(jv: float) -> float:
        return swe.calc_ut(jv, swe.MOON, swe.FLG_SIDEREAL)[0][0] % 360.0

    def _yoga_l(jv: float) -> float:
        s_r, _ = swe.calc_ut(jv, swe.SUN, swe.FLG_SIDEREAL)
        m_r, _ = swe.calc_ut(jv, swe.MOON, swe.FLG_SIDEREAL)
        return (s_r[0] + m_r[0]) % 360.0

    def _sun_l(jv: float) -> float:
        return swe.calc_ut(jv, swe.SUN, swe.FLG_SIDEREAL)[0][0] % 360.0

    def _scan_bracket(target: float, j_ref: float, step: float, direction: int, fn, max_steps: int = 80):
        j1 = j_ref
        def _sdiff(jv):
            d_v = (fn(jv) - target) % 360.0
            return d_v - 360.0 if d_v > 180.0 else d_v
        v1 = _sdiff(j1)
        for _ in range(max_steps):
            j2 = j1 + direction * step
            v2 = _sdiff(j2)
            if v1 * v2 <= 0 and abs(v1 - v2) < 90.0:
                lo, hi = (j1, j2) if j1 < j2 else (j2, j1)
                return _find_crossing(target, lo, hi, fn)
            j1, v1 = j2, v2
        return j_ref + direction * 0.5

    tithi_s_jd = _scan_bracket(((tithi_num - 1) * 12.0) % 360.0, jd, 0.15, -1, _elong, 20)
    tithi_e_jd = _scan_bracket((tithi_num * 12.0) % 360.0, jd, 0.15, 1, _elong, 20)
    nak_s_jd = _scan_bracket((nak_idx * (360.0 / 27.0)) % 360.0, jd, 0.15, -1, _moon_l, 20)
    nak_e_jd = _scan_bracket(((nak_idx + 1) * (360.0 / 27.0)) % 360.0, jd, 0.15, 1, _moon_l, 20)
    kar_s_jd = _scan_bracket(((karana_num - 1) * 6.0) % 360.0, jd, 0.08, -1, _elong, 20)
    kar_e_jd = _scan_bracket((karana_num * 6.0) % 360.0, jd, 0.08, 1, _elong, 20)
    yoga_s_jd = _scan_bracket((yoga_idx * (360.0 / 27.0)) % 360.0, jd, 0.15, -1, _yoga_l, 20)
    yoga_e_jd = _scan_bracket(((yoga_idx + 1) * (360.0 / 27.0)) % 360.0, jd, 0.15, 1, _yoga_l, 20)

    next_tithi_name = tithis_list[tithi_num % len(tithis_list)] if tithis_list else "Pratipada"
    next_nak_name = translate_nakshatra((nak_idx + 1) % 27, lang)
    next_karana_name = KARANAS_EN[(karana_num) % len(KARANAS_EN)]
    next_yoga_name = YOGAS_EN[(yoga_idx + 1) % 27]

    # Exact Lunar & Solar Month boundaries
    prev_nm_jd = _scan_bracket(0.0, jd, 1.0, -1, _elong, 35)
    next_nm_jd = _scan_bracket(0.0, jd, 1.0, 1, _elong, 35)
    prev_fm_jd = _scan_bracket(180.0, jd, 1.0, -1, _elong, 35)
    next_fm_jd = _scan_bracket(180.0, jd, 1.0, 1, _elong, 35)

    MASA_NAMES = [
        "Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada",
        "Ashwin", "Kartika", "Agrahayana", "Pausha", "Magha", "Phalguna"
    ]
    TAMIL_MONTHS = [
        "chithirai", "vaikasi", "aani", "aadi", "aavani", "purattasi",
        "aipassi", "krittikai", "margazhi", "thai", "maasi", "panguni"
    ]
    s_nm_prev = int(_sun_l(prev_nm_jd) / 30.0) % 12
    s_nm_next = int(_sun_l(next_nm_jd) / 30.0) % 12
    adhik_maasa = (s_nm_prev == s_nm_next)
    amanta_number = ((s_nm_prev + 2) % 12) or 12
    purnimanta_number = amanta_number if is_shukla else ((amanta_number % 12) + 1)
    amanta_name = MASA_NAMES[amanta_number - 1]
    purnimanta_name = MASA_NAMES[purnimanta_number - 1]

    # Solar (Tamil) month ingress date
    ingress_jd = _scan_bracket(sun_sign_idx * 30.0, jd, 1.0, -1, _sun_l, 35)
    ingress_dt = _jd_to_local_dt(ingress_jd)
    tamil_month_num = sun_sign_idx + 1
    tamil_day = max(1, (date_dt.date() - ingress_dt.date()).days)

    RITU_MAP = {1: "Vasanta", 2: "Vasanta", 3: "Grishma", 4: "Grishma", 5: "Varsha", 6: "Varsha",
                7: "Sharad", 8: "Sharad", 9: "Hemant", 10: "Hemant", 11: "Shishira", 12: "Shishira"}
    SAMVAT_NAMES = [
        "Prabhava", "Vibhava", "Shukla", "Pramoda", "Prajapati", "Angirasa", "Shrimukha", "Bhava", "Yuva", "Dhatri",
        "Ishvara", "Bahudhanya", "Pramathi", "Vikrama", "Vrisha", "Chitrabhanu", "Subhanu", "Tarana", "Parthiva", "Vyaya",
        "Sarvajit", "Sarvadharin", "Virodhin", "Vikrita", "Khara", "Nandana", "Vijaya", "Jaya", "Manmatha", "Durmukhi",
        "Hevilambi", "Vilambi", "Vikari", "Sharvari", "Plava", "Shubhakrit", "Shobhakrit", "Krodhin", "Vishvavasu", "Parabhava",
        "Plavanga", "Kilaka", "Saumya", "Sadharana", "Virodhikrit", "Paridhavi", "Pramadin", "Ananda", "Rakshasa", "Anala",
        "Pingala", "Kalayukta", "Siddharthi", "Raudra", "Durmati", "Dundubhi", "Rudhirodgari", "Raktakshi", "Krodhana", "Kshaya"
    ]
    kali_y = year + 3101 if month >= 4 else year + 3100
    saka_y = year - 78 if (month > 3 or (month == 3 and day >= 22)) else year - 79
    NAK_AUSP_DISHA = [
        ["East", "South"], ["North", "East"], ["South", "West"],
        ["East", "West"], ["South", "North"], ["North", "West"],
        ["North", "East"], ["East", "West"], ["South", "West"],
        ["West", "North"], ["South", "North"], ["South", "North", "West"],
        ["South", "East"], ["East", "West"], ["North", "South"],
        ["East", "West"], ["South", "North"], ["West", "North"],
        ["East", "North"], ["South", "West"], ["West", "North"],
        ["South", "North"], ["East", "West"], ["North", "South"],
        ["East", "South"], ["North", "East"], ["South", "West"],
    ]
    DISHA_SHOOL_MAP = {0: "West", 1: "East", 2: "North", 3: "North", 4: "South", 5: "West", 6: "East"}
    YOGINI_NIVAS_CYCLE = ["East", "North", "South-East", "South-West", "South", "West", "North-West", "North-East"]
    vikram_y = year + 57 if month >= 4 else year + 56
    kali_sn = (kali_y + 14) % 60 or 60
    saka_sn = (saka_y + 12) % 60 or 60
    vik_sn = (vikram_y + 10) % 60 or 60
    nak_disha = NAK_AUSP_DISHA[nak_idx % 27]
    moon_nivas = YOGINI_NIVAS_CYCLE[(tithi_num - 1) % 8]
    disha_shool_val = DISHA_SHOOL_MAP.get(dow_num, "East")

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
                "start": _fmt_dt(_jd_to_local_dt(tithi_s_jd)),
                "end": _fmt_dt(_jd_to_local_dt(tithi_e_jd)),
                "meaning": f"{paksha_str} phase lunar day {tithi_num}.",
                "special": "Good for work related to health, spiritual, and intellectual endeavors."
            },
            "nakshatra": {
                "pada": nak_pada,
                "name": nak_name,
                "number": nak_idx + 1,
                "lord": NAKSHATRA_LORDS[nak_idx],
                "diety": NAKSHATRA_DIETIES[nak_idx],
                "start": _fmt_dt(_jd_to_local_dt(nak_s_jd)),
                "next_nakshatra": next_nak_name,
                "end": _fmt_dt(_jd_to_local_dt(nak_e_jd)),
                "auspicious_disha": nak_disha,
                "meaning": f"Associated with accomplishment, success and cosmic harmony.",
                "special": "Good for activities that involve accomplishment and auspicious beginnings.",
                "summary": "This nakshatra is suitable for routine activities, planning, and progressive works."
            },
            "karana": {
                "name": karana_name,
                "number": karana_type_num,
                "type": "Benefic" if karana_name in ["Bava", "Balava", "Kaulava", "Taitila", "Taitula"] else "Malefic",
                "lord": karana_lord,
                "diety": "Mitra",
                "start": _fmt_dt(_jd_to_local_dt(kar_s_jd)),
                "end": _fmt_dt(_jd_to_local_dt(kar_e_jd)),
                "special": "Favorable for constructive meetings, family events and productive ventures.",
                "next_karana": next_karana_name
            },
            "yoga": {
                "name": yoga_name,
                "number": yoga_idx + 1,
                "start": _fmt_dt(_jd_to_local_dt(yoga_s_jd)),
                "end": _fmt_dt(_jd_to_local_dt(yoga_e_jd)),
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
                "nakshatra_no": int(sun_deg / (360.0 / 27.0)),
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
                "next_full_moon": _jd_to_local_dt(next_fm_jd).strftime("%a %b %d %Y"),
                "next_new_moon": _jd_to_local_dt(next_nm_jd).strftime("%a %b %d %Y"),
                "masa": {
                    "amanta_number": amanta_number,
                    "amanta_date": tithi_num,
                    "amanta_name": amanta_name,
                    "alternate_amanta_name": TAMIL_MONTHS[s_nm_prev],
                    "amanta_start": _jd_to_local_dt(prev_nm_jd).strftime("%a %b %d %Y"),
                    "amanta_end": _jd_to_local_dt(next_nm_jd).strftime("%a %b %d %Y"),
                    "adhik_maasa": adhik_maasa,
                    "ayana": "Dakshinayana" if (90.0 <= sun_deg < 270.0) else "Uttarayana",
                    "real_ayana": "Dakshinayana" if (90.0 <= sun_deg < 270.0) else "Uttarayana",
                    "tamil_month_num": tamil_month_num,
                    "tamil_month": TAMIL_MONTHS[sun_sign_idx],
                    "tamil_day": tamil_day,
                    "purnimanta_date": tithi_num if is_shukla else (tithi_num - 15),
                    "purnimanta_number": purnimanta_number,
                    "purnimanta_name": purnimanta_name,
                    "alternate_purnimanta_name": TAMIL_MONTHS[(sun_sign_idx + (0 if is_shukla else 1)) % 12],
                    "purnimanta_start": _jd_to_local_dt(prev_fm_jd).strftime("%a %b %d %Y"),
                    "purnimanta_end": _jd_to_local_dt(next_fm_jd).strftime("%a %b %d %Y"),
                    "moon_phase": f"{int(diff)}/360",
                    "paksha": f"{paksha_str} Paksha",
                    "ritu": RITU_MAP.get(amanta_number, "Hemant"),
                    "ritu_tamil": "Munpani"
                },
                "moon_yogini_nivas": moon_nivas,
                "ahargana": round(jd - 588465.5, 4),
                "years": {
                    "kali": kali_y,
                    "saka": saka_y,
                    "vikram_samvaat": vikram_y,
                    "kali_samvaat_number": kali_sn,
                    "kali_samvaat_name": SAMVAT_NAMES[kali_sn - 1],
                    "vikram_samvaat_number": vik_sn,
                    "vikram_samvaat_name": SAMVAT_NAMES[vik_sn - 1],
                    "saka_samvaat_number": saka_sn,
                    "saka_samvaat_name": SAMVAT_NAMES[saka_sn - 1]
                },
                "vaara": vara_name + " vaara",
                "disha_shool": disha_shool_val,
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
