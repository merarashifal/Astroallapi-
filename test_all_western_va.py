import urllib.request
import json

NEW_KEY = '06b49eb1-a150-51a2-9374-11bd5aeb4d37'
VA_BASE = 'https://api.vedicastroapi.com/v3-json/'

# Western endpoints with proper parameters
western_tests = [
    ('western/aspects', 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/planet-details', 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/cusps-details', 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/natal-chart', 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/transit-planets', 'date=27/11/2026&time=12:00&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/transit-chart', 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&transit_date=27/11/2026&transit_time=12:00&house_type=placidus&zodiac_type=tropical'),
    ('western/synastry-aspects', 'p1_dob=15/08/1995&p1_tob=14:30&p1_lat=28.6139&p1_lon=77.2090&p1_tz=5.5&p2_dob=20/10/1997&p2_tob=10:15&p2_lat=28.6139&p2_lon=77.2090&p2_tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/synastry-chart', 'p1_dob=15/08/1995&p1_tob=14:30&p1_lat=28.6139&p1_lon=77.2090&p1_tz=5.5&p2_dob=20/10/1997&p2_tob=10:15&p2_lat=28.6139&p2_lon=77.2090&p2_tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/daily-transits', 'date=27/11/2026&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/daily-transit-prediction', 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&date=27/11/2026&house_type=placidus&zodiac_type=tropical'),
    ('western/weekly-transits', 'week=48&year=2026&tz=5.5'),
    ('western/monthly-transits', 'month=11&year=2026&tz=5.5'),
    ('western/daily-horoscope', 'zodiac=1&date=27/11/2026'),
    ('western/weekly-horoscope', 'zodiac=1&week=48&year=2026'),
    ('western/yearly-horoscope', 'zodiac=1&year=2026'),
    ('western/planet-transit-dates', 'year=2026&planet=Jupiter'),
    ('western/simple-compatibility', 'p1_zodiac=1&p2_zodiac=5'),
    ('western/detailed-planet-report', 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical')
]

print("=== TESTING ALL 18 WESTERN ENDPOINTS ON VEDICASTROAPI ===")
for ep, params in western_tests:
    url = f"{VA_BASE}{ep}?{params}&api_key={NEW_KEY}&lang=en"
    try:
        r = json.loads(urllib.request.urlopen(url).read())
        status = r.get("status")
        resp = r.get("response")
        print(f"{ep:<35} | Status {status} | Type: {type(resp).__name__}")
        if isinstance(resp, dict):
            print(f"   Keys: {list(resp.keys())[:8]}")
        elif isinstance(resp, list):
            print(f"   List len: {len(resp)} | Item 0 keys: {list(resp[0].keys()) if len(resp)>0 and isinstance(resp[0], dict) else 'non-dict'}")
        elif isinstance(resp, str):
            print(f"   String preview: {resp[:60]}")
    except Exception as e:
        print(f"{ep:<35} | Err: {e}")
