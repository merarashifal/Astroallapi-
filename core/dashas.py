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

    # Subsequent full Dashas (9 total = 120 years)
    for i in range(1, 9):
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
    from core.alt_dashas import _compute_hierarchy

    _, _, _, _, _, order_of_dashas, prana_obj = _compute_hierarchy(dob, tob, tz, lang)
    return {
        "status": 200,
        "response": {
            "mahadasha": order_of_dashas["major"],
            "antardasha": order_of_dashas["minor"],
            "paryantardasha": order_of_dashas["sub_minor"],
            "Shookshamadasha": order_of_dashas["sub_sub_minor"],
            "Pranadasha": prana_obj,
            "order_names": [
                "mahadasha",
                "antardasha",
                "paryantardasha",
                "Shookshamadasha",
                "Pranadasha",
            ],
            "order_of_dashas": order_of_dashas,
        },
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

