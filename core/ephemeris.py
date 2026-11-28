import swisseph as swe
from datetime import datetime
from pathlib import Path

EPHE_PATH = str(Path(__file__).resolve().parent.parent / "ephe")
swe.set_ephe_path(EPHE_PATH)
# Standard Indian Vedic Astrology: Lahiri Ayanamsha (Chitra Paksha)
swe.set_sid_mode(swe.SIDM_LAHIRI)

SIGNS_EN = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

SIGN_LORDS = [
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"
]

NAKSHATRAS_EN = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu",
    "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta",
    "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha",
    "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
    "Uttara Bhadrapada", "Revati"
]

NAKSHATRA_LORDS = [
    "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter",
    "Saturn", "Mercury", "Ketu", "Venus", "Sun", "Moon", "Mars",
    "Rahu", "Jupiter", "Saturn", "Mercury", "Ketu", "Venus", "Sun",
    "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"
]

def parse_date_time(dob_str: str, tob_str: str):
    """
    Accepts DOB in DD/MM/YYYY or YYYY-MM-DD, TOB in HH:MM or HH:MM:SS
    """
    dob_str = dob_str.strip().replace('-', '/')
    parts = dob_str.split('/')
    if len(parts[0]) == 4:
        # YYYY/MM/DD
        year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
    else:
        # DD/MM/YYYY
        day, month, year = int(parts[0]), int(parts[1]), int(parts[2])

    tparts = tob_str.strip().split(':')
    hour = int(tparts[0])
    minute = int(tparts[1]) if len(tparts) > 1 else 0
    second = int(tparts[2]) if len(tparts) > 2 else 0

    return year, month, day, hour, minute, second

def set_lahiri_ayanamsa():
    """Ensure current thread has Swiss Ephemeris path and Lahiri Ayanamsha set."""
    swe.set_ephe_path(EPHE_PATH)
    swe.set_sid_mode(swe.SIDM_LAHIRI)

def get_ayanamsa(jd: float) -> float:
    return swe.get_ayanamsa_ut(jd)

def init_thread_ephe():
    set_lahiri_ayanamsa()

def get_julian_day(*args, **kwargs) -> float:
    """
    Flexible Julian Day calculator:
    Accepts (dob: str, tob: str, tz: float) or (year, month, day, hour, minute, second, tz)
    """
    init_thread_ephe()
    if len(args) >= 2 and isinstance(args[0], str):
        dob_str = args[0]
        tob_str = args[1]
        tz_offset = args[2] if len(args) > 2 else kwargs.get("tz_offset", 5.5)
        year, month, day, hour, minute, second = parse_date_time(dob_str, tob_str)
    elif len(args) >= 6:
        year, month, day, hour, minute, second = args[0], args[1], args[2], args[3], args[4], args[5]
        tz_offset = args[6] if len(args) > 6 else kwargs.get("tz_offset", 5.5)
    else:
        raise ValueError("Invalid arguments to get_julian_day")

    # Decimal hours in local time
    local_decimal_hours = hour + (minute / 60.0) + (second / 3600.0)
    # Convert to UTC decimal hours
    utc_decimal_hours = local_decimal_hours - tz_offset
    
    # Adjust day if UTC crosses midnight
    if utc_decimal_hours < 0:
        utc_decimal_hours += 24.0
        # Compute previous day via swe
        jd_local = swe.julday(year, month, day, 12.0)
        y, m, d, _ = swe.revjul(jd_local - 1.0)
        year, month, day = y, m, d
    elif utc_decimal_hours >= 24.0:
        utc_decimal_hours -= 24.0
        jd_local = swe.julday(year, month, day, 12.0)
        y, m, d, _ = swe.revjul(jd_local + 1.0)
        year, month, day = y, m, d

    return swe.julday(year, month, day, utc_decimal_hours)

def format_degrees_dms(deg_float: float):
    """
    Formats float degrees into standard D° M' S"
    """
    d = int(deg_float)
    rem = (deg_float - d) * 60.0
    m = int(rem)
    s = round((rem - m) * 60.0)
    if s == 60:
        m += 1
        s = 0
    if m == 60:
        d += 1
        m = 0
    return d, m, s
