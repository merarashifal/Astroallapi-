import urllib.request
import json
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

VA_KEY = '8d9d828d-3f9b-531a-a640-88c00469c300'
VA_BASE = 'https://api.vedicastroapi.com/v3-json/'
BIRTH_PARAMS = "dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5"

ENDPOINTS = [
    ("maha-dasha", "dashas/maha-dasha"),
    ("current-mahadasha", "dashas/current-mahadasha"),
    ("antar-dasha", "dashas/antar-dasha"),
    ("paryantar-dasha", "dashas/paryantar-dasha"),
    ("char-dasha-main", "dashas/char-dasha-main"),
    ("char-dasha-current", "dashas/char-dasha-current"),
    ("yogini-dasha-main", "dashas/yogini-dasha-main"),
    ("jaimini-karakas", "extended-horoscope/jaimini-karakas")
]

schemas = {}

for name, path in ENDPOINTS:
    schemas[name] = {}
    for lang in ["en", "hi"]:
        url = f"{VA_BASE}{path}?api_key={VA_KEY}&{BIRTH_PARAMS}&lang={lang}"
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            res = urllib.request.urlopen(req, timeout=6)
            data = json.loads(res.read())
            schemas[name][lang] = data.get("response")
            print(f"[{name}] ({lang}) -> OK")
        except Exception as e:
            print(f"[{name}] ({lang}) -> Error: {e}")

with open("va_section2_schemas.json", "w", encoding="utf-8") as f:
    json.dump(schemas, f, ensure_ascii=False, indent=2)

print("\nSection 2 schemas successfully dumped to va_section2_schemas.json")
