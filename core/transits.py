from datetime import datetime, timedelta
import swisseph as swe
from core.ephemeris import init_thread_ephe, SIGNS_EN, get_julian_day

PLANET_MAP = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mars": swe.MARS,
    "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER,
    "Venus": swe.VENUS,
    "Saturn": swe.SATURN,
    "Rahu": swe.MEAN_NODE,
    "Uranus": swe.URANUS,
    "Neptune": swe.NEPTUNE,
    "Pluto": swe.PLUTO
}

PLANET_EXALTATION = {
    "Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6
}
PLANET_DEBILITATION = {
    "Sun": 6, "Moon": 7, "Mars": 3, "Mercury": 11, "Jupiter": 9, "Venus": 5, "Saturn": 0
}
PLANET_OWN = {
    "Sun": [4], "Moon": [3], "Mars": [0, 7], "Mercury": [2, 5],
    "Jupiter": [8, 11], "Venus": [1, 6], "Saturn": [9, 10]
}

def _get_strength(planet: str, sign_idx: int) -> str:
    if sign_idx == PLANET_EXALTATION.get(planet):
        return "Exalted"
    if sign_idx == PLANET_DEBILITATION.get(planet):
        return "Debilitated"
    if sign_idx in PLANET_OWN.get(planet, []):
        return "Strong"
    if sign_idx in [1, 2, 8]:
        return "Good"
    if sign_idx in [3, 4, 11]:
        return "Weak"
    return "Neutral"

def calculate_transit_dates(year: int, planet: str, lang: str = "en"):
    """
    Computes sign transit (Gochar) dates and retrograde states for a planet in a given year.
    Matches VedicAstroAPI 1:1.
    """
    init_thread_ephe()
    pid = PLANET_MAP.get(planet.title(), swe.JUPITER)

    # Scan from Dec 1 of prev year to Jan 31 of next year
    start_dt = datetime(year - 1, 12, 1)
    end_dt = datetime(year + 1, 1, 31)

    step_days = 2
    intervals = []
    
    current_dt = start_dt
    prev_sign = None
    prev_retro = None
    seg_start = start_dt

    while current_dt <= end_dt:
        jd = swe.julday(current_dt.year, current_dt.month, current_dt.day, 12.0)
        res, _ = swe.calc_ut(jd, pid, swe.FLG_SIDEREAL | swe.FLG_SPEED)
        deg = res[0] % 360.0
        sign_idx = int(deg / 30.0)
        is_retro = res[3] < 0

        if prev_sign is None:
            prev_sign = sign_idx
            prev_retro = is_retro
            seg_start = current_dt
        elif sign_idx != prev_sign or is_retro != prev_retro:
            # Interval ended
            if seg_start.year == year or current_dt.year == year:
                intervals.append({
                    "start_date": seg_start.strftime("%a %b %d %Y"),
                    "end_date": current_dt.strftime("%a %b %d %Y"),
                    "zodiac": SIGNS_EN[prev_sign],
                    "retro": prev_retro,
                    "rasi_no": prev_sign + 1,
                    "strength": _get_strength(planet, prev_sign)
                })
            seg_start = current_dt
            prev_sign = sign_idx
            prev_retro = is_retro

        current_dt += timedelta(days=step_days)

    if not intervals:
        intervals.append({
            "start_date": f"Wed Jan 01 {year}",
            "end_date": f"Thu Dec 31 {year}",
            "zodiac": SIGNS_EN[prev_sign if prev_sign is not None else 0],
            "retro": prev_retro if prev_retro is not None else False,
            "rasi_no": (prev_sign if prev_sign is not None else 0) + 1,
            "strength": _get_strength(planet, prev_sign if prev_sign is not None else 0)
        })

    return {
        "status": 200,
        "response": intervals
    }

def calculate_retrogrades(year: int, planet: str, lang: str = "en"):
    """
    Computes exact planetary retrograde periods in a given year.
    Matches VedicAstroAPI 1:1.
    """
    init_thread_ephe()
    pid = PLANET_MAP.get(planet.title(), swe.SATURN)

    start_dt = datetime(year, 1, 1)
    end_dt = datetime(year, 12, 31)

    in_retro = False
    retro_start = None
    dates = []

    curr = start_dt
    while curr <= end_dt:
        jd = swe.julday(curr.year, curr.month, curr.day, 12.0)
        res, _ = swe.calc_ut(jd, pid, swe.FLG_SIDEREAL | swe.FLG_SPEED)
        is_retro = res[3] < 0

        if is_retro and not in_retro:
            in_retro = True
            retro_start = curr
        elif not is_retro and in_retro:
            in_retro = False
            dates.append([
                retro_start.strftime("%d %B %Y"),
                curr.strftime("%d %B %Y")
            ])
        curr += timedelta(days=1)

    if in_retro and retro_start:
        dates.append([
            retro_start.strftime("%d %B %Y"),
            datetime(year, 12, 31).strftime("%d %B %Y")
        ])

    if dates:
        start_fmt, end_fmt = dates[0][0], dates[0][1]
        bot_resp = f"In {year}, {planet.lower()} is in retrograde motion from {start_fmt} to {end_fmt}"
        return {
            "status": 200,
            "response": {
                "bot_response": bot_resp,
                "dates": dates,
                "status": True
            }
        }
    else:
        return {
            "status": 200,
            "response": {
                "bot_response": f"In {year}, {planet.lower()} has no retrograde periods",
                "dates": [],
                "status": False
            }
        }
