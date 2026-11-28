import math
import calendar
from datetime import datetime, timedelta
import swisseph as swe
from core.ephemeris import init_thread_ephe, parse_date_time, get_julian_day

def _format_time_str(jd_val: float, tz: float = 5.5) -> str:
    _, _, _, ut_h = swe.revjul(jd_val)
    local_h = (ut_h + tz) % 24.0
    h = int(local_h)
    m = int((local_h - h) * 60.0)
    # Check if seconds push to next minute
    sec = int(((local_h - h) * 60.0 - m) * 60.0)
    if sec >= 30:
        m += 1
    if m == 60:
        h = (h + 1) % 24
        m = 0
    ap = "AM" if h < 12 else "PM"
    h12 = h if (0 < h <= 12) else (12 if h == 0 else h - 12)
    return f"{h12}:{m:02d} {ap}"

def _get_solar_lunar_event(dob: str, body: int, rsmi: int, lat: float, lon: float, tz: float = 5.5) -> str:
    init_thread_ephe()
    year, month, day, _, _, _ = parse_date_time(dob, "12:00")
    midnight_jd = swe.julday(year, month, day, 0.0) - (tz / 24.0)
    geopos = (lon, lat, 0.0)
    res = swe.rise_trans(midnight_jd, body, rsmi, geopos)
    if res[0] == 0:
        return _format_time_str(res[1][0], tz)
    # If no event on exact midnight, check next day/cycle
    res_next = swe.rise_trans(midnight_jd + 0.5, body, rsmi, geopos)
    if res_next[0] == 0:
        return _format_time_str(res_next[1][0], tz)
    return "N/A"

def calculate_sunrise(date: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    t_str = _get_solar_lunar_event(date, swe.SUN, swe.CALC_RISE, lat, lon, tz)
    return {
        "status": 200,
        "response": {
            "sun_rise": t_str,
            "bot_response": f"Sun rises at {t_str}"
        }
    }

def calculate_sunset(date: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    t_str = _get_solar_lunar_event(date, swe.SUN, swe.CALC_SET, lat, lon, tz)
    return {
        "status": 200,
        "response": {
            "sun_set": t_str,
            "bot_response": f"Sun sets at {t_str}"
        }
    }

def calculate_solarnoon(date: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    t_str = _get_solar_lunar_event(date, swe.SUN, swe.CALC_MTRANSIT, lat, lon, tz)
    return {
        "status": 200,
        "response": {
            "sun_noon": t_str,
            "bot_response": f"Solar noon is at {t_str}"
        }
    }

def calculate_moonrise(date: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    t_str = _get_solar_lunar_event(date, swe.MOON, swe.CALC_RISE, lat, lon, tz)
    return {
        "status": 200,
        "response": {
            "moon_rise": t_str,
            "bot_response": f"Moon rises at {t_str}"
        }
    }

def calculate_moonset(date: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    t_str = _get_solar_lunar_event(date, swe.MOON, swe.CALC_SET, lat, lon, tz)
    return {
        "status": 200,
        "response": {
            "moon_set": t_str,
            "bot_response": f"Moon sets at {t_str}"
        }
    }

def calculate_moon_phase(date: str, tz: float = 5.5, lang: str = "en"):
    """
    Computes exact Moon Phase, percentage illumination, lunar phase day (0-28),
    Paksha, state, and formatted date. Matches VedicAstroAPI 1:1.
    """
    init_thread_ephe()
    year, month, day, _, _, _ = parse_date_time(date, "12:00")
    jd = get_julian_day(year, month, day, 12, 0, 0, tz)

    sun_res, _ = swe.calc_ut(jd, swe.SUN, 0)
    moon_res, _ = swe.calc_ut(jd, swe.MOON, 0)

    elongation = (moon_res[0] - sun_res[0]) % 360.0
    luminance_val = int(round((1.0 - math.cos(math.radians(elongation))) / 2.0 * 100.0))
    phase_num = int(round((elongation / 360.0) * 100.0))

    # Paksha classification matching VedicAstroAPI
    if abs(elongation - 180.0) < 5.0 or phase_num in [48, 49, 50, 51]:
        paksha_str = "Purnima"
    elif elongation < 5.0 or elongation > 355.0 or phase_num in [0, 1, 2, 99, 100]:
        paksha_str = "Shukla Amavasya"
    elif elongation < 180.0:
        paksha_str = "Shukla Paksha"
    else:
        paksha_str = "Krishna Paksha"

    # Moon state classification matching VedicAstroAPI
    if phase_num in [0, 1, 2, 99, 100]:
        state = "newmoon"
    elif phase_num in [48, 49, 50, 51]:
        state = "fullmoon"
    elif phase_num < 23:
        state = "waxing cresent"
    elif phase_num < 27:
        state = "first quarter"
    elif phase_num < 48:
        state = "waxing gibbous"
    elif phase_num < 73:
        state = "waning gibbous"
    elif phase_num < 77:
        state = "last quarter"
    else:
        state = "waning cresent"

    dt = datetime(year, month, day)
    formatted_date = dt.strftime("%a %b %d %Y")

    bot_resp = f"The moon is {state} at {luminance_val}% luminance"

    return {
        "status": 200,
        "response": {
            "bot_response": bot_resp,
            "luminance": f"{luminance_val}%",
            "phase": phase_num,
            "paksha": paksha_str,
            "state": state,
            "date": formatted_date
        }
    }

def calculate_moon_calendar(date: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Generates a 31-day rolling window of daily moon phases starting from input date.
    Matches VedicAstroAPI 1:1.
    """
    year, month, day, _, _, _ = parse_date_time(date, "12:00")
    start_dt = datetime(year, month, day)

    calendar_list = []
    for i in range(31):
        curr_dt = start_dt + timedelta(days=i)
        d_str = curr_dt.strftime("%d/%m/%Y")
        mp_resp = calculate_moon_phase(d_str, tz, lang)["response"]
        calendar_list.append(mp_resp)

    return {
        "status": 200,
        "response": calendar_list
    }

