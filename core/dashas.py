import swisseph as swe
from datetime import datetime, timedelta
from core.ephemeris import parse_date_time, get_julian_day, NAKSHATRA_LORDS
from core.i18n import translate_planet
from core.dasha_meta import get_translated_planet, format_dasha_date_order, format_dasha_date_full

DASHA_YEARS = {
    "Ketu": 7,
    "Venus": 20,
    "Sun": 6,
    "Moon": 10,
    "Mars": 7,
    "Rahu": 18,
    "Jupiter": 16,
    "Saturn": 19,
    "Mercury": 17,
}

DASHA_ORDER = [
    "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"
]

def calculate_vimshottari_timeline(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    year, month, day, hour, minute, second = parse_date_time(dob, tob)
    jd = get_julian_day(year, month, day, hour, minute, second, tz)

    # Moon position
    moon_res, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)
    moon_deg = moon_res[0] % 360.0

    nak_span = 360.0 / 27.0  # 13.333333°
    nak_idx = int(moon_deg / nak_span)
    deg_in_nak = moon_deg % nak_span

    # Fraction of nakshatra already elapsed vs remaining
    elapsed_frac = deg_in_nak / nak_span
    remaining_frac = 1.0 - elapsed_frac

    starting_lord = NAKSHATRA_LORDS[nak_idx]
    starting_order_idx = DASHA_ORDER.index(starting_lord)

    birth_dt = datetime(year, month, day, hour, minute, second)
    current_dt = birth_dt

    first_lord_total_yrs = DASHA_YEARS[starting_lord]
    first_lord_balance_yrs = first_lord_total_yrs * remaining_frac
    
    # Calculate balance breakdown string
    rem_y = int(first_lord_balance_yrs)
    rem_m = int((first_lord_balance_yrs - rem_y) * 12)
    rem_d = int((((first_lord_balance_yrs - rem_y) * 12) - rem_m) * 30.4375)
    rem_str = f"{rem_y} years {rem_m} months {rem_d} days"

    # Start date of first full dasha was before birth
    past_dasha_start = birth_dt - timedelta(days=(first_lord_total_yrs - first_lord_balance_yrs) * 365.25)

    mahadasha_names = []
    mahadasha_orders = []
    timeline = []

    # First Dasha
    first_end_dt = current_dt + timedelta(days=first_lord_balance_yrs * 365.25)
    t_name = get_translated_planet(starting_lord, lang)
    mahadasha_names.append(t_name)
    mahadasha_orders.append(format_dasha_date_order(first_end_dt, lang))

    timeline.append({
        "planet": t_name,
        "planet_name": starting_lord,
        "start": current_dt.strftime("%d/%m/%Y"),
        "end": first_end_dt.strftime("%d/%m/%Y"),
        "duration_years": round(first_lord_balance_yrs, 2)
    })
    current_dt = first_end_dt

    # Subsequent full Dashas (9 cycles = 120 years)
    for i in range(1, 10):
        idx = (starting_order_idx + i) % 9
        lord = DASHA_ORDER[idx]
        yrs = DASHA_YEARS[lord]
        end_dt = current_dt + timedelta(days=yrs * 365.25)

        t_name = get_translated_planet(lord, lang)
        mahadasha_names.append(t_name)
        mahadasha_orders.append(format_dasha_date_order(end_dt, lang))

        timeline.append({
            "planet": t_name,
            "planet_name": lord,
            "start": current_dt.strftime("%d/%m/%Y"),
            "end": end_dt.strftime("%d/%m/%Y"),
            "duration_years": yrs
        })
        current_dt = end_dt

    # 1:1 match with VedicAstroAPI maha-dasha schema
    return {
        "status": 200,
        "response": {
            "mahadasha": mahadasha_names,
            "mahadasha_order": mahadasha_orders,
            "start_year": past_dasha_start.year,
            "dasha_start_date": format_dasha_date_order(past_dasha_start, lang),
            "dasha_remaining_at_birth": rem_str,
            "timeline": timeline  # bonus structured array for internal use
        }
    }

def get_current_dasha_details(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    timeline_res = calculate_vimshottari_timeline(dob, tob, lat, lon, tz, lang)
    timeline = timeline_res.get("response", {}).get("timeline", [])

    now = datetime.now()
    active_mahadasha = None

    for d in timeline:
        s_dt = datetime.strptime(d["start"], "%d/%m/%Y")
        e_dt = datetime.strptime(d["end"], "%d/%m/%Y")
        if s_dt <= now <= e_dt:
            active_mahadasha = d
            break

    if not active_mahadasha and timeline:
        active_mahadasha = timeline[0]

    maha_lord = active_mahadasha["planet_name"]
    maha_start = datetime.strptime(active_mahadasha["start"], "%d/%m/%Y")
    maha_end = datetime.strptime(active_mahadasha["end"], "%d/%m/%Y")

    start_idx = DASHA_ORDER.index(maha_lord)
    curr_sub_start = maha_start
    active_antardasha = None
    sub_lord_found = maha_lord
    sub_start_found = curr_sub_start
    sub_end_found = maha_end

    for i in range(9):
        sub_lord = DASHA_ORDER[(start_idx + i) % 9]
        sub_days = (DASHA_YEARS[maha_lord] * DASHA_YEARS[sub_lord] / 120.0) * 365.25
        curr_sub_end = curr_sub_start + timedelta(days=sub_days)
        if curr_sub_start <= now <= curr_sub_end:
            sub_lord_found = sub_lord
            sub_start_found = curr_sub_start
            sub_end_found = curr_sub_end
            break
        curr_sub_start = curr_sub_end

    # Paryantardasha (sub-sub dasha)
    p_start_idx = DASHA_ORDER.index(sub_lord_found)
    p_curr_start = sub_start_found
    p_lord_found = sub_lord_found
    p_start_final = p_curr_start
    p_end_final = sub_end_found

    for j in range(9):
        p_lord = DASHA_ORDER[(p_start_idx + j) % 9]
        p_days = (DASHA_YEARS[maha_lord] * DASHA_YEARS[sub_lord_found] * DASHA_YEARS[p_lord] / (120.0 * 120.0)) * 365.25
        p_curr_end = p_curr_start + timedelta(days=p_days)
        if p_curr_start <= now <= p_curr_end:
            p_lord_found = p_lord
            p_start_final = p_curr_start
            p_end_final = p_curr_end
            break
        p_curr_start = p_curr_end

    fmt_date = "%a %b %d %Y %H:%M:%S GMT+0000 (Coordinated Universal Time)"
    
    major_obj = {
        "name": get_translated_planet(maha_lord, lang),
        "start": format_dasha_date_full(maha_start, lang),
        "end": format_dasha_date_full(maha_end, lang),
        "key": maha_lord
    }

    minor_obj = {
        "name": get_translated_planet(sub_lord_found, lang),
        "start": format_dasha_date_full(sub_start_found, lang),
        "end": format_dasha_date_full(sub_end_found, lang),
        "key": sub_lord_found
    }

    sub_minor_obj = {
        "name": get_translated_planet(p_lord_found, lang),
        "start": format_dasha_date_full(p_start_final, lang),
        "end": format_dasha_date_full(p_end_final, lang),
        "key": p_lord_found
    }

    # 1:1 match with VedicAstroAPI current-mahadasha schema
    return {
        "status": 200,
        "response": {
            "mahadasha": major_obj,
            "antardasha": minor_obj,
            "paryantardasha": sub_minor_obj,
            "Shookshamadasha": sub_minor_obj,
            "Pranadasha": sub_minor_obj,
            "order_names": [
                "mahadasha",
                "antardasha",
                "paryantardasha",
                "Shookshamadasha",
                "Pranadasha"
            ],
            "order_of_dashas": {
                "major": major_obj,
                "minor": minor_obj,
                "sub_minor": sub_minor_obj,
                "sub_sub_minor": sub_minor_obj
            }
        }
    }

VIMSHOTTARI_YEARS = DASHA_YEARS

def calculate_current_mahadasha(dob: str, tob: str = "12:00", tz: float = 5.5):
    return get_current_dasha_details(dob, tob, 28.6139, 77.2090, tz)["response"]

def calculate_all_mahadashas(dob: str, tob: str = "12:00", tz: float = 5.5):
    year, month, day, hour, minute, second = parse_date_time(dob, tob)
    jd = get_julian_day(year, month, day, hour, minute, second, tz)
    moon_res, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)
    moon_deg = moon_res[0] % 360.0

    nak_span = 360.0 / 27.0
    nak_idx = int(moon_deg / nak_span)
    deg_in_nak = moon_deg % nak_span
    remaining_frac = 1.0 - (deg_in_nak / nak_span)

    starting_lord = NAKSHATRA_LORDS[nak_idx]
    starting_order_idx = DASHA_ORDER.index(starting_lord)
    birth_dt = datetime(year, month, day, hour, minute, second)

    first_lord_total_yrs = DASHA_YEARS[starting_lord]
    first_lord_balance_yrs = first_lord_total_yrs * remaining_frac
    past_dasha_start = birth_dt - timedelta(days=(first_lord_total_yrs - first_lord_balance_yrs) * 365.25)
    first_end_dt = birth_dt + timedelta(days=first_lord_balance_yrs * 365.25)

    all_md = []
    all_md.append({
        "name": starting_lord,
        "start_dt": past_dasha_start,
        "end_dt": first_end_dt
    })
    curr = first_end_dt
    for i in range(1, 9):
        lord = DASHA_ORDER[(starting_order_idx + i) % 9]
        yrs = DASHA_YEARS[lord]
        end = curr + timedelta(days=yrs * 365.25)
        all_md.append({
            "name": lord,
            "start_dt": curr,
            "end_dt": end
        })
        curr = end
    return all_md

