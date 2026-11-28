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

SECTION2_ENDPOINTS = [
    ("maha-dasha", "dashas/maha-dasha", f"{BIRTH_PARAMS}&lang=en"),
    ("current-mahadasha", "dashas/current-mahadasha", f"{BIRTH_PARAMS}&lang=en"),
    ("maha-dasha-predictions", "dashas/maha-dasha-predictions", f"{BIRTH_PARAMS}&lang=en"),
    ("char-dasha", "dashas/char-dasha", f"{BIRTH_PARAMS}&lang=en"),
    ("yogini-dasha", "dashas/yogini-dasha", f"{BIRTH_PARAMS}&lang=en"),
    ("jaimini-karakas", "extended-horoscope/jaimini-karakas", f"{BIRTH_PARAMS}&lang=en")
]

results = []

for name, path, q in SECTION2_ENDPOINTS:
    va_url = f"{VA_BASE}{path}?api_key={VA_KEY}&{q}"
    loc_url = f"{LOCAL_BASE}{path}?api_key={LOCAL_KEY}&{q}"
    print(f"\n--- Testing Section 2: {name} ({path}) ---")
    va_data = None
    loc_data = None
    try:
        req = urllib.request.Request(va_url, headers={'User-Agent': 'Mozilla/5.0'})
        res = urllib.request.urlopen(req, timeout=6)
        va_data = json.loads(res.read())
        print(f"  [VA] Status: {va_data.get('status')} | Keys: {list(va_data.get('response', {}).keys())[:6] if isinstance(va_data.get('response'), dict) else len(va_data.get('response', []))}")
    except Exception as e:
        print(f"  [VA ERROR] {e}")

    try:
        res = urllib.request.urlopen(loc_url, timeout=6)
        loc_data = json.loads(res.read())
        print(f"  [LOCAL] Status: {loc_data.get('status')} | Keys: {list(loc_data.get('response', {}).keys())[:6] if isinstance(loc_data.get('response'), dict) else len(loc_data.get('response', []))}")
    except Exception as e:
        print(f"  [LOCAL ERROR] {e}")

    results.append({
        "name": name,
        "path": path,
        "va": va_data,
        "local": loc_data
    })

with open("section2_audit_report.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("\nSection 2 audit saved to section2_audit_report.json")
