import urllib.request
import json
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

VA_KEY = '8d9d828d-3f9b-531a-a640-88c00469c300'
LOCAL_KEY = 'dev_secret_key_123'
VA_BASE = 'https://api.vedicastroapi.com/v3-json/'
LOCAL_BASE = 'http://127.0.0.1:8000/v1/'

BIRTH_PARAMS = "dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5"

ENDPOINTS = [
    ("planet-details", "horoscope/planet-details", f"{BIRTH_PARAMS}&lang=en"),
    ("divisional-charts (D1)", "horoscope/divisional-charts", f"{BIRTH_PARAMS}&div=D1&lang=en"),
    ("divisional-charts (D9)", "horoscope/divisional-charts", f"{BIRTH_PARAMS}&div=D9&lang=en"),
    ("ashtakvarga", "horoscope/ashtakvarga", f"{BIRTH_PARAMS}&lang=en"),
    ("binnashtakvarga", "horoscope/binnashtakvarga", f"{BIRTH_PARAMS}&lang=en"),
    ("planetary-aspects", "horoscope/planetary-aspects", f"{BIRTH_PARAMS}&lang=en"),
    ("planets-in-houses", "horoscope/planets-in-houses", f"{BIRTH_PARAMS}&lang=en"),
    ("shad-bala", "extended-horoscope/shad-bala", f"{BIRTH_PARAMS}&lang=en"),
    ("kp-planets", "extended-horoscope/kp-planets", f"{BIRTH_PARAMS}&lang=en"),
    ("kp-houses", "extended-horoscope/kp-houses", f"{BIRTH_PARAMS}&lang=en"),
    ("friendship", "extended-horoscope/friendship", f"{BIRTH_PARAMS}&lang=en"),
    ("extended-kundli-details", "extended-horoscope/extended-kundli-details", f"{BIRTH_PARAMS}&lang=en"),
]

results = []

for name, path, q in ENDPOINTS:
    va_url = f"{VA_BASE}{path}?api_key={VA_KEY}&{q}"
    loc_url = f"{LOCAL_BASE}{path}?api_key={LOCAL_KEY}&{q}"
    print(f"\n--- Testing {name} ({path}) ---")
    va_resp = None
    loc_resp = None
    try:
        req = urllib.request.Request(va_url, headers={'User-Agent': 'Mozilla/5.0'})
        res = urllib.request.urlopen(req, timeout=5)
        va_resp = json.loads(res.read())
        print(f"  [VA] Status: {va_resp.get('status')}")
    except Exception as e:
        print(f"  [VA ERROR] {e}")

    try:
        res = urllib.request.urlopen(loc_url, timeout=5)
        loc_resp = json.loads(res.read())
        print(f"  [LOCAL] Status: {loc_resp.get('status')}")
    except Exception as e:
        print(f"  [LOCAL ERROR] {e}")

    results.append({
        "name": name,
        "path": path,
        "va": va_resp,
        "local": loc_resp
    })

with open("section1_exact_comparison.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("\nDone. Saved to section1_exact_comparison.json")
