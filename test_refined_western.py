import urllib.request
import json

NEW_KEY = '06b49eb1-a150-51a2-9374-11bd5aeb4d37'
VA_BASE = 'https://api.vedicastroapi.com/v3-json/'

refined_tests = [
    ('western/natal-chart', 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/transit-chart', 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&transit_date=27/11/2026&transit_time=12:00&transit_lat=28.6139&transit_lon=77.2090&transit_tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/synastry-chart', 'p1_dob=15/08/1995&p1_tob=14:30&p1_lat=28.6139&p1_lon=77.2090&p1_tz=5.5&p2_dob=20/10/1997&p2_tob=10:15&p2_lat=28.6139&p2_lon=77.2090&p2_tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/simple-compatibility', 'boy_sign=1&girl_sign=5'),
    ('western/daily-transits', 'date=27/11/2026&planet=Jupiter&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical'),
    ('western/weekly-transits', 'week=48&year=2026&planet=Jupiter&tz=5.5'),
    ('western/monthly-transits', 'month=11&year=2026&planet=Jupiter&tz=5.5'),
    ('western/transit-planets', 'date=27/11/2026&time=12:00&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical&planet=Sun'),
    ('western/daily-transit-prediction', 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&date=27/11/2026&transit_date=27/11/2026&house_type=placidus&zodiac_type=tropical'),
    ('western/detailed-planet-report', 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical&planet=Sun')
]

print("=== REFINED WESTERN ENDPOINTS TEST ===")
for ep, params in refined_tests:
    url = f"{VA_BASE}{ep}?{params}&api_key={NEW_KEY}&lang=en"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as r:
            code = r.status
            content_type = r.headers.get("Content-Type", "")
            body = r.read()
            if "image" in content_type or "svg" in content_type or body.startswith(b"<svg"):
                print(f"{ep:<35} | Status {code} | RAW SVG IMAGE (length {len(body)} bytes)")
            else:
                data = json.loads(body.decode('utf-8'))
                status = data.get("status")
                resp = data.get("response")
                print(f"{ep:<35} | Status {status} | Type: {type(resp).__name__} | Preview: {str(resp)[:70]}")
    except urllib.error.HTTPError as e:
        print(f"{ep:<35} | HTTP {e.code}: {e.read().decode('utf-8')[:60]}")
    except Exception as e:
        print(f"{ep:<35} | Err: {e}")
