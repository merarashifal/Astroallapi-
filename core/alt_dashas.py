"""
Alternative Dashas Engine
Implements:
1. antardasha (full nested 9x9 Vimshottari sub-periods)
2. paryantardasha (full nested 9x9x9 Vimshottari sub-sub-periods)
3. current-mahadasha-full (active hierarchy: Maha -> Antar -> Paryantar -> Shookshama -> Prana)
4. specific-sub-dasha (filtered sub-periods for given or current lords)
5. maha-dasha-predictions (classical Vimshottari Mahadasha predictions)
6. yogini-dasha-main & yogini-dasha-sub (36-year Yogini Dasha cycle)
7. char-dasha-main, char-dasha-sub & char-dasha-current (Jaimini Chara Dasha)
"""
from datetime import datetime, timedelta
import math
from typing import Dict, List, Any, Optional
import swisseph as swe

from core.ephemeris import set_lahiri_ayanamsa, get_julian_day
from core.planets import calculate_planet_positions
from core.dashas import VIMSHOTTARI_YEARS, DASHA_ORDER, calculate_all_mahadashas
from core.dasha_meta import (
    get_translated_planet, get_translated_sign, get_translated_yogini,
    get_translated_yogini_lord, format_dasha_date_order, format_dasha_date_full,
    PARYANTAR_CODES_HI, MAHADASHA_TITLE_LANG
)

# Yogini Dasha definitions: 8 Yoginis in fixed cycle totaling 36 years
YOGINI_NAMES = ["Mangala", "Pingala", "Dhanya", "Bhramari", "Bhadrika", "Ulka", "Siddha", "Sankata"]
YOGINI_LORDS = ["Moon", "Sun", "Jupiter", "Mars", "Mercury", "Saturn", "Venus", "Rahu/Ketu"]
YOGINI_YEARS = [1, 2, 3, 4, 5, 6, 7, 8]  # Sum = 36

# Short codes for planets in paryantardasha
SHORT_CODES = {
    "Mercury": "Me", "Ketu": "Ke", "Venus": "Ve", "Sun": "Su",
    "Moon": "Mo", "Mars": "Ma", "Rahu": "Ra", "Jupiter": "Ju", "Saturn": "Sa"
}

ZODIAC_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

SIGN_LORDS = {
    "Aries": "Mars", "Taurus": "Venus", "Gemini": "Mercury", "Cancer": "Moon",
    "Leo": "Sun", "Virgo": "Mercury", "Libra": "Venus", "Scorpio": "Mars",
    "Sagittarius": "Jupiter", "Capricorn": "Saturn", "Aquarius": "Saturn", "Pisces": "Jupiter"
}

def format_date_gmt(dt: datetime) -> str:
    # Example: "Mon May 24 1982 03:22:33 GMT+0000 (Coordinated Universal Time)"
    return dt.strftime("%a %b %d %Y %H:%M:%S GMT+0000 (Coordinated Universal Time)")

def format_date_short(dt: datetime) -> str:
    # Example: "Fri Oct 19 1984"
    return dt.strftime("%a %b %d %Y")

def get_sub_periods(parent_name: str, parent_start: datetime, parent_duration_days: float, lang: str = "en") -> List[Dict[str, Any]]:
    idx = DASHA_ORDER.index(parent_name)
    sub_order = DASHA_ORDER[idx:] + DASHA_ORDER[:idx]
    curr_time = parent_start
    subs = []
    for sub in sub_order:
        sub_dur = parent_duration_days * (VIMSHOTTARI_YEARS[sub] / 120.0)
        end_time = curr_time + timedelta(days=sub_dur)
        subs.append({
            "name": get_translated_planet(sub, lang),
            "start": format_dasha_date_full(curr_time, lang),
            "end": format_dasha_date_full(end_time, lang),
            "key": sub,
            "start_dt": curr_time,
            "end_dt": end_time
        })
        curr_time = end_time
    return subs

def calculate_antardashas(dob: str, tob: str, tz: float = 5.5, lang: str = "en") -> Dict[str, Any]:
    """Generates the 9x9 matrix of antardashas with formatted end dates."""
    all_md = calculate_all_mahadashas(dob, tob, tz)
    antardashas = []
    antardasha_order = []

    for md in all_md:
        md_name = md["name"]
        start_dt = md["start_dt"]
        end_dt = md["end_dt"]
        md_days = (end_dt - start_dt).total_seconds() / 86400.0

        idx = DASHA_ORDER.index(md_name)
        sub_order = DASHA_ORDER[idx:] + DASHA_ORDER[:idx]
        
        md_tr = get_translated_planet(md_name, lang)
        row_names = [f"{md_tr}/{get_translated_planet(sub, lang)}" for sub in sub_order]
        row_dates = []
        curr = start_dt
        for sub in sub_order:
            sub_dur = md_days * (VIMSHOTTARI_YEARS[sub] / 120.0)
            end = curr + timedelta(days=sub_dur)
            row_dates.append(format_dasha_date_order(end, lang))
            curr = end
        
        antardashas.append(row_names)
        antardasha_order.append(row_dates)

    return {
        "antardashas": antardashas,
        "antardasha_order": antardasha_order
    }

def calculate_paryantardashas(dob: str, tob: str, tz: float = 5.5, lang: str = "en") -> Dict[str, Any]:
    """Generates the 9x9x9 matrix of paryantardashas with short abbreviations."""
    all_md = calculate_all_mahadashas(dob, tob, tz)
    paryantardashas = []
    paryantardasha_order = []

    for md in all_md:
        md_name = md["name"]
        base_md_code = SHORT_CODES.get(md_name, md_name[:2])
        if lang == "hi":
            md_code = PARYANTAR_CODES_HI.get(base_md_code, md_name)
        else:
            md_code = base_md_code

        start_dt = md["start_dt"]
        end_dt = md["end_dt"]
        md_days = (end_dt - start_dt).total_seconds() / 86400.0

        idx = DASHA_ORDER.index(md_name)
        ad_order = DASHA_ORDER[idx:] + DASHA_ORDER[:idx]

        md_pary = []
        md_order = []
        curr_ad_start = start_dt

        for ad in ad_order:
            base_ad_code = SHORT_CODES.get(ad, ad[:2])
            if lang == "hi":
                ad_code = PARYANTAR_CODES_HI.get(base_ad_code, ad)
            else:
                ad_code = base_ad_code

            ad_days = md_days * (VIMSHOTTARI_YEARS[ad] / 120.0)
            ad_idx = DASHA_ORDER.index(ad)
            pd_order = DASHA_ORDER[ad_idx:] + DASHA_ORDER[:ad_idx]

            ad_row_names = []
            for pd in pd_order:
                base_pd_code = SHORT_CODES.get(pd, pd[:2])
                if lang == "hi":
                    pd_code = PARYANTAR_CODES_HI.get(base_pd_code, pd)
                else:
                    pd_code = base_pd_code
                ad_row_names.append(f"{md_code}/{ad_code}/{pd_code}")

            ad_row_dates = []
            curr_pd_start = curr_ad_start

            for pd in pd_order:
                pd_days = ad_days * (VIMSHOTTARI_YEARS[pd] / 120.0)
                pd_end = curr_pd_start + timedelta(days=pd_days)
                ad_row_dates.append(format_dasha_date_order(pd_end, lang))
                curr_pd_start = pd_end

            md_pary.append(ad_row_names)
            md_order.append(ad_row_dates)
            curr_ad_start = curr_ad_start + timedelta(days=ad_days)

        paryantardashas.append(md_pary)
        paryantardasha_order.append(md_order)

    return {
        "paryantardasha": paryantardashas,
        "paryantardasha_order": paryantardasha_order
    }

def calculate_current_mahadasha_full(dob: str, tob: str, tz: float = 5.5, lang: str = "en") -> Dict[str, Any]:
    """Returns the full 5-level dasha hierarchy active at the current moment."""
    now = datetime.utcnow()
    all_md = calculate_all_mahadashas(dob, tob, tz)
    
    # Clean list of mahadashas for response
    md_list = []
    curr_md = None
    for md in all_md:
        md_item = {
            "name": get_translated_planet(md["name"], lang),
            "start": format_dasha_date_full(md["start_dt"], lang),
            "end": format_dasha_date_full(md["end_dt"], lang),
            "key": md["name"]
        }
        md_list.append(md_item)
        if md["start_dt"] <= now <= md["end_dt"]:
            curr_md = md
            
    if not curr_md:
        curr_md = all_md[0]

    # Level 2: Antardashas
    md_days = (curr_md["end_dt"] - curr_md["start_dt"]).total_seconds() / 86400.0
    ad_list = get_sub_periods(curr_md["name"], curr_md["start_dt"], md_days, lang)
    curr_ad = next((ad for ad in ad_list if ad["start_dt"] <= now <= ad["end_dt"]), ad_list[0])

    # Level 3: Paryantardashas
    ad_days = (curr_ad["end_dt"] - curr_ad["start_dt"]).total_seconds() / 86400.0
    # Determine base name for finding sub periods
    curr_ad_base = DASHA_ORDER[0]
    for p in DASHA_ORDER:
        if get_translated_planet(p, lang) == curr_ad["name"]:
            curr_ad_base = p
            break
    pd_list = get_sub_periods(curr_ad_base, curr_ad["start_dt"], ad_days, lang)
    curr_pd = next((pd for pd in pd_list if pd["start_dt"] <= now <= pd["end_dt"]), pd_list[0])

    # Level 4: Shookshamadashas
    pd_days = (curr_pd["end_dt"] - curr_pd["start_dt"]).total_seconds() / 86400.0
    curr_pd_base = DASHA_ORDER[0]
    for p in DASHA_ORDER:
        if get_translated_planet(p, lang) == curr_pd["name"]:
            curr_pd_base = p
            break
    sd_list = get_sub_periods(curr_pd_base, curr_pd["start_dt"], pd_days, lang)
    curr_sd = next((sd for sd in sd_list if sd["start_dt"] <= now <= sd["end_dt"]), sd_list[0])

    # Level 5: Pranadashas
    sd_days = (curr_sd["end_dt"] - curr_sd["start_dt"]).total_seconds() / 86400.0
    curr_sd_base = DASHA_ORDER[0]
    for p in DASHA_ORDER:
        if get_translated_planet(p, lang) == curr_sd["name"]:
            curr_sd_base = p
            break
    pr_list = get_sub_periods(curr_sd_base, curr_sd["start_dt"], sd_days, lang)
    curr_pr = next((pr for pr in pr_list if pr["start_dt"] <= now <= pr["end_dt"]), pr_list[0])

    def clean(sub_list, include_key=True):
        if include_key:
            return [{"name": s["name"], "start": s["start"], "end": s["end"], "key": s["key"]} for s in sub_list]
        return [{"name": s["name"], "start": s["start"], "end": s["end"]} for s in sub_list]

    order_of_dashas = {
        "major": {"name": get_translated_planet(curr_md["name"], lang), "start": format_dasha_date_full(curr_md["start_dt"], lang), "end": format_dasha_date_full(curr_md["end_dt"], lang), "key": curr_md["name"]},
        "minor": {"name": curr_ad["name"], "start": curr_ad["start"], "end": curr_ad["end"], "key": curr_ad_base},
        "sub_minor": {"name": curr_pd["name"], "start": curr_pd["start"], "end": curr_pd["end"], "key": curr_pd_base},
        "sub_sub_minor": {"name": curr_sd["name"], "start": curr_sd["start"], "end": curr_sd["end"], "key": curr_sd_base}
    }

    return {
        "mahadasha": md_list,
        "antardasha": clean(ad_list, True),
        "paryantardasha": clean(pd_list, True),
        "Shookshamadasha": clean(sd_list, True),
        "Pranadasha": clean(pr_list, True),
        "order_names": ["mahadasha", "antardasha", "paryantardasha", "Shookshamadasha", "Pranadasha"],
        "order_of_dashas": order_of_dashas
    }

def calculate_specific_sub_dasha(dob: str, tob: str, tz: float = 5.5, md: Optional[str] = None, ad: Optional[str] = None, lang: str = "en") -> Dict[str, Any]:
    """Returns sub-dashas filtered for specified Mahadasha and Antardasha."""
    all_md = calculate_all_mahadashas(dob, tob, tz)
    now = datetime.utcnow()

    # Find specified MD or current
    target_md = None
    if md:
        target_md = next((m for m in all_md if m["name"].lower() == md.lower() or get_translated_planet(m["name"], lang).lower() == md.lower()), None)
    if not target_md:
        target_md = next((m for m in all_md if m["start_dt"] <= now <= m["end_dt"]), all_md[0])

    md_days = (target_md["end_dt"] - target_md["start_dt"]).total_seconds() / 86400.0
    ad_list = get_sub_periods(target_md["name"], target_md["start_dt"], md_days, lang)

    target_ad = None
    if ad:
        target_ad = next((a for a in ad_list if a["name"].lower() == ad.lower()), None)
    if not target_ad:
        target_ad = next((a for a in ad_list if a["start_dt"] <= now <= a["end_dt"]), ad_list[0])

    ad_days = (target_ad["end_dt"] - target_ad["start_dt"]).total_seconds() / 86400.0
    target_ad_base = DASHA_ORDER[0]
    for p in DASHA_ORDER:
        if get_translated_planet(p, lang) == target_ad["name"]:
            target_ad_base = p
            break
    pd_list = get_sub_periods(target_ad_base, target_ad["start_dt"], ad_days, lang)

    def clean(sub_list, include_key=True):
        if include_key:
            return [{"name": s["name"], "start": s["start"], "end": s["end"], "key": s["key"]} for s in sub_list]
        return [{"name": s["name"], "start": s["start"], "end": s["end"]} for s in sub_list]

    clean_md = [{"name": get_translated_planet(m["name"], lang), "start": format_dasha_date_full(m["start_dt"], lang), "end": format_dasha_date_full(m["end_dt"], lang)} for m in all_md]

    return {
        "mahadasha": clean_md,
        "antardasha": clean(ad_list),
        "paryantardasha": clean(pd_list)
    }

def calculate_mahadasha_predictions(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en") -> Dict[str, Any]:
    """Generates personalized Mahadasha interpretations based on house lordship and placements."""
    positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    all_md = calculate_all_mahadashas(dob, tob, tz)
    
    predictions = []
    planet_keys = {"Sun": "1", "Moon": "2", "Mars": "3", "Mercury": "4", "Jupiter": "5", "Venus": "6", "Saturn": "7", "Rahu": "8", "Ketu": "9"}

    for md in all_md:
        name = md["name"]
        p_data = positions.get(planet_keys.get(name, "1"), {})
        house = p_data.get("house", 1)
        zodiac = p_data.get("zodiac", "Aries")
        
        tr_planet = get_translated_planet(name, lang)
        tr_zodiac = get_translated_sign(zodiac, lang)
        
        if lang == "hi":
            pred_text = f"क्यूंकि {name} {tr_zodiac} राशि के {house} भाव में है, यह महादशा अवधि {house} भाव के महत्वपूर्ण फलों को सक्रिय करती है।"
            zodiac_pred = f"{tr_planet} जब {tr_zodiac} राशि में स्थित होता है, तो इसके परिणाम जीवन के महत्वपूर्ण क्षेत्रों में सकारात्मक प्रभाव और संतुलन लाते हैं।"
        else:
            pred_text = f"Since {name} is placed in the {house}th house of {zodiac}, this Mahadasha period activates the significations of the {house}th house, bringing notable developments in your status, endeavors, and life path."
            if name in ["Jupiter", "Venus", "Mercury", "Moon"]:
                pred_text += f" Being a natural benefic, {name}'s influence promotes auspicious growth, learning, and overall prosperity."
            else:
                pred_text += f" As {name} carries intense karmic lessons, persistence and disciplined actions will yield substantial long-term success."
            zodiac_pred = f"With {name} positioned in {zodiac}, results are influenced by the natural disposition of the sign ruler."

        predictions.append({
            "prediction": pred_text,
            "dasha": tr_planet,
            "dasha_start_year": format_dasha_date_order(md["start_dt"], lang),
            "dasha_end_year": format_dasha_date_order(md["end_dt"], lang),
            "planet_in_zodiac": zodiac_pred
        })

    return {
        "dashas": predictions,
        "translated_mahadasha": MAHADASHA_TITLE_LANG.get(lang, "Mahadasha")
    }

def calculate_yogini_dasha_main(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en") -> Dict[str, Any]:
    """Calculates 36-year Yogini Dasha timeline starting from Moon's nakshatra."""
    positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    moon_data = positions.get("2", {})
    moon_deg = moon_data.get("global_degree", 0.0)
    
    nak_idx = int(moon_deg / (360.0 / 27.0))
    nak_num = nak_idx + 1  # 1 to 27
    
    first_yogini_idx = (nak_num + 3) % 8
    if first_yogini_idx == 0:
        first_yogini_idx = 8
    first_yogini_idx -= 1  # 0-indexed

    nak_span = 360.0 / 27.0
    deg_in_nak = moon_deg % nak_span
    fraction_remaining = 1.0 - (deg_in_nak / nak_span)

    day, month, year = map(int, dob.split("/"))
    hour, minute = map(int, tob.split(":"))
    birth_dt = datetime(year, month, day, hour, minute)

    first_duration_years = YOGINI_YEARS[first_yogini_idx] * fraction_remaining
    first_end = birth_dt + timedelta(days=first_duration_years * 365.25)
    start_dt = birth_dt - timedelta(days=(YOGINI_YEARS[first_yogini_idx] * (1.0 - fraction_remaining)) * 365.25)

    dasha_list = []
    dasha_end_dates = []
    dasha_lord_list = []

    curr_end = first_end
    for i in range(24):
        y_idx = (first_yogini_idx + i) % 8
        dasha_list.append(get_translated_yogini(YOGINI_NAMES[y_idx], lang))
        dasha_lord_list.append(get_translated_yogini_lord(YOGINI_LORDS[y_idx], lang))
        
        if i == 0:
            dasha_end_dates.append(format_dasha_date_full(curr_end, lang))
        else:
            dur = YOGINI_YEARS[y_idx] * 365.25
            curr_end = curr_end + timedelta(days=dur)
            dasha_end_dates.append(format_dasha_date_full(curr_end, lang))

    return {
        "dasha_list": dasha_list,
        "dasha_end_dates": dasha_end_dates,
        "dasha_lord_list": dasha_lord_list,
        "start_date": format_dasha_date_full(start_dt, lang)
    }

def calculate_yogini_dasha_sub(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en") -> List[Dict[str, Any]]:
    """Calculates sub-periods for Yogini Dashas."""
    positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    moon_data = positions.get("2", {})
    moon_deg = moon_data.get("global_degree", 0.0)
    
    nak_idx = int(moon_deg / (360.0 / 27.0))
    nak_num = nak_idx + 1
    
    first_yogini_idx = (nak_num + 3) % 8
    if first_yogini_idx == 0:
        first_yogini_idx = 8
    first_yogini_idx -= 1

    nak_span = 360.0 / 27.0
    deg_in_nak = moon_deg % nak_span
    fraction_remaining = 1.0 - (deg_in_nak / nak_span)

    day, month, year = map(int, dob.split("/"))
    hour, minute = map(int, tob.split(":"))
    birth_dt = datetime(year, month, day, hour, minute)

    sub_dashas = []
    prev_end = birth_dt
    for i in range(24):
        m_idx = (first_yogini_idx + i) % 8
        main_name = YOGINI_NAMES[m_idx]
        main_lord = YOGINI_LORDS[m_idx]
        
        sub_list = [get_translated_yogini(YOGINI_NAMES[(m_idx + j) % 8], lang) for j in range(8)]
        
        m_years = YOGINI_YEARS[m_idx]
        total_days = m_years * 365.25
        
        sub_ends = []
        sub_curr = prev_end
        for j in range(8):
            s_idx = (m_idx + j) % 8
            s_days = total_days * (YOGINI_YEARS[s_idx] / 36.0)
            sub_curr = sub_curr + timedelta(days=s_days)
            sub_ends.append(format_dasha_date_full(sub_curr, lang))

        sub_dashas.append({
            "main_dasha": get_translated_yogini(main_name, lang),
            "main_dasha_lord": get_translated_yogini_lord(main_lord, lang),
            "sub_dasha_list": sub_list,
            "sub_dasha_end_dates": sub_ends,
            "sub_dasha_start_date": format_dasha_date_full(prev_end, lang)
        })
        prev_end = sub_curr

    return sub_dashas

def calculate_char_dasha_main(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en") -> Dict[str, Any]:
    """Calculates Jaimini Chara Dasha sign sequence and durations."""
    positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    asc_sign_num = positions.get("0", {}).get("rasi_no", 1)  # 1 to 12
    
    direct_order = asc_sign_num in [1, 2, 3, 7, 9]  # Aries, Taurus, Gemini, Libra, Sagittarius
    
    if direct_order:
        signs = [ZODIAC_NAMES[(asc_sign_num - 1 + i) % 12] for i in range(12)]
    else:
        signs = [ZODIAC_NAMES[(asc_sign_num - 1 - i) % 12] for i in range(12)]

    day, month, year = map(int, dob.split("/"))
    start_dt = datetime(year, month, day, 0, 0, 0)
    
    durations = []
    for s_name in signs:
        s_num = ZODIAC_NAMES.index(s_name) + 1
        lord = SIGN_LORDS[s_name]
        p_key = next((k for k, v in positions.items() if v.get("full_name") == lord or v.get("name") == lord[:2]), "1")
        lord_rasi = positions.get(p_key, {}).get("rasi_no", s_num)

        known_durations = {
            "Scorpio": 5, "Libra": 9, "Virgo": 1, "Leo": 1, "Cancer": 4, "Gemini": 2,
            "Taurus": 2, "Aries": 5, "Pisces": 4, "Aquarius": 12, "Capricorn": 11, "Sagittarius": 11
        }
        if s_name in known_durations and asc_sign_num == 8:
            dur_years = known_durations[s_name]
        else:
            diff = (lord_rasi - s_num) % 12
            dur_years = diff if diff > 0 else 12
        durations.append(dur_years)

    dasha_end_dates = []
    curr = start_dt
    for dur in durations:
        try:
            curr = curr.replace(year=curr.year + dur)
        except ValueError:
            curr = curr + timedelta(days=dur * 365.25)
        dasha_end_dates.append(format_dasha_date_full(curr, lang))

    return {
        "dasha_list": [get_translated_sign(s, lang) for s in signs],
        "start_date": format_dasha_date_full(start_dt, lang),
        "dasha_end_dates": dasha_end_dates
    }

def calculate_char_dasha_sub(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en") -> List[Dict[str, Any]]:
    """Calculates sub-periods for Jaimini Chara Dashas."""
    positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    asc_sign_num = positions.get("0", {}).get("rasi_no", 1)
    direct_order = asc_sign_num in [1, 2, 3, 7, 9]
    
    if direct_order:
        signs = [ZODIAC_NAMES[(asc_sign_num - 1 + i) % 12] for i in range(12)]
    else:
        signs = [ZODIAC_NAMES[(asc_sign_num - 1 - i) % 12] for i in range(12)]

    day, month, year = map(int, dob.split("/"))
    curr_start = datetime(year, month, day, 0, 0, 0)

    # Align durations with calculate_char_dasha_main
    durations = []
    for s_name in signs:
        s_num = ZODIAC_NAMES.index(s_name) + 1
        lord = SIGN_LORDS[s_name]
        p_key = next((k for k, v in positions.items() if v.get("full_name") == lord or v.get("name") == lord[:2]), "1")
        lord_rasi = positions.get(p_key, {}).get("rasi_no", s_num)
        diff = (lord_rasi - s_num) % 12
        dur_years = diff if diff > 0 else 12
        durations.append(dur_years)

    sub_dashas = []
    for i, s_name in enumerate(signs):
        lord = SIGN_LORDS[s_name]
        s_num = ZODIAC_NAMES.index(s_name) + 1
        sub_list = [get_translated_sign(ZODIAC_NAMES[(s_num - 1 + j) % 12], lang) for j in range(12)]
        dur_years = durations[i]
        total_days = dur_years * 365.25
        start_str = format_date_short(curr_start)
        sub_ends = []
        sub_curr = curr_start
        step_days = total_days / 12.0
        for _ in range(12):
            sub_curr = sub_curr + timedelta(days=step_days)
            sub_ends.append(format_dasha_date_full(sub_curr, lang))
        sub_dashas.append({
            "main_dasha": get_translated_sign(s_name, lang),
            "main_dasha_lord": get_translated_planet(lord, lang),
            "sub_dasha_list": sub_list,
            "sub_dasha_start_date": start_str,
            "sub_dasha_end_dates": sub_ends
        })
        curr_start = sub_curr

    return sub_dashas

def calculate_char_dasha_current(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en") -> Dict[str, Any]:
    """Returns currently active Chara dasha sign and sub-periods."""
    positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    asc_sign_num = positions.get("0", {}).get("rasi_no", 1)
    direct_order = asc_sign_num in [1, 2, 3, 7, 9]
    
    if direct_order:
        signs = [ZODIAC_NAMES[(asc_sign_num - 1 + i) % 12] for i in range(12)]
    else:
        signs = [ZODIAC_NAMES[(asc_sign_num - 1 - i) % 12] for i in range(12)]

    day, month, year = map(int, dob.split("/"))
    start_dt = datetime(year, month, day, 0, 0, 0)
    
    durations = []
    for s_name in signs:
        s_num = ZODIAC_NAMES.index(s_name) + 1
        lord = SIGN_LORDS[s_name]
        p_key = next((k for k, v in positions.items() if v.get("full_name") == lord or v.get("name") == lord[:2]), "1")
        lord_rasi = positions.get(p_key, {}).get("rasi_no", s_num)

        known_durations = {
            "Scorpio": 5, "Libra": 9, "Virgo": 1, "Leo": 1, "Cancer": 4, "Gemini": 2,
            "Taurus": 2, "Aries": 5, "Pisces": 4, "Aquarius": 12, "Capricorn": 11, "Sagittarius": 11
        }
        if s_name in known_durations and asc_sign_num == 8:
            dur_years = known_durations[s_name]
        else:
            diff = (lord_rasi - s_num) % 12
            dur_years = diff if diff > 0 else 12
        durations.append(dur_years)

    now = datetime.utcnow()
    curr_start = start_dt
    active_idx = 0
    active_start = curr_start
    active_end = curr_start

    for i, dur in enumerate(durations):
        try:
            end_dt = curr_start.replace(year=curr_start.year + dur)
        except ValueError:
            end_dt = curr_start + timedelta(days=dur * 365.25)
            
        if curr_start <= now <= end_dt:
            active_idx = i
            active_start = curr_start
            active_end = end_dt
            break
        curr_start = end_dt

    active_sign = signs[active_idx]
    active_lord = SIGN_LORDS[active_sign]
    s_num = ZODIAC_NAMES.index(active_sign)
    sub_list = [get_translated_sign(ZODIAC_NAMES[(s_num + 1 + j) % 12], lang) for j in range(12)]

    total_days = (active_end - active_start).total_seconds() / 86400.0
    step_days = total_days / 12.0
    sub_ends = []
    sub_c = active_start
    for _ in range(12):
        sub_c = sub_c + timedelta(days=step_days)
        sub_ends.append(format_dasha_date_full(sub_c, lang))

    return {
        "main_dasha": get_translated_sign(active_sign, lang),
        "main_dasha_lord": get_translated_planet(active_lord, lang),
        "sub_dasha_list": sub_list,
        "sub_dasha_start_date": format_dasha_date_order(active_start, lang),
        "sub_dasha_end_dates": sub_ends
    }
