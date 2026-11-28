import urllib.request
import json
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

VA_KEY = '8d9d828d-3f9b-531a-a640-88c00469c300'
LOCAL_KEY = 'dev_secret_key_123'
VA_BASE = 'https://api.vedicastroapi.com/v3-json/'
LOCAL_BASE = 'http://127.0.0.1:8000/v1/'

# Endpoints in Section 1: Horoscope & Charts
SECTION1_ENDPOINTS = [
    {
        "name": "Planet Details",
        "path": "horoscope/planet-details",
        "params": "dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5"
    },
    {
        "name": "Panchang",
        "path": "panchang/panchang",
        "params": "date=15/11/2026&time=12:00&lat=28.6139&lon=77.2090&tz=5.5"
    },
    {
        "name": "Bhav Chalit",
        "path": "horoscope/bhav-chalit",
        "params": "dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5"
    },
    {
        "name": "Ashtakvarga",
        "path": "horoscope/ashtakvarga",
        "params": "dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5"
    },
    {
        "name": "Shadbala",
        "path": "horoscope/shadbala",
        "params": "dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5"
    },
    {
        "name": "Divisional Chart (D1)",
        "path": "horoscope/charts/d1",
        "params": "dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5"
    },
    {
        "name": "Divisional Chart (D9)",
        "path": "horoscope/charts/d9",
        "params": "dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5"
    },
    {
        "name": "Friendship",
        "path": "horoscope/friendship",
        "params": "dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5"
    },
    {
        "name": "KP Planets",
        "path": "horoscope/kp-planets",
        "params": "dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5"
    },
    {
        "name": "KP Houses",
        "path": "horoscope/kp-houses",
        "params": "dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5"
    }
]

audit_results = []

def get_keys(obj, prefix=""):
    keys = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            full = f"{prefix}.{k}" if prefix else str(k)
            keys.add(full)
            if isinstance(v, dict):
                keys.update(get_keys(v, full))
            elif isinstance(v, list) and v and isinstance(v[0], dict):
                keys.update(get_keys(v[0], f"{full}[]"))
    return keys

for ep in SECTION1_ENDPOINTS:
    path = ep["path"]
    params = ep["params"]
    print(f"\n==========================================")
    print(f"Auditing: {ep['name']} ({path})")
    print(f"==========================================")
    
    # 1. Fetch VedicAstroAPI
    va_data = None
    try:
        va_url = f"{VA_BASE}{path}?api_key={VA_KEY}&{params}&lang=en"
        req = urllib.request.Request(va_url, headers={'User-Agent': 'Mozilla/5.0'})
        res = urllib.request.urlopen(req, timeout=6)
        va_data = json.loads(res.read()).get("response", {})
    except Exception as e:
        print(f"  [VA ERROR] {e}")

    # 2. Fetch Local
    loc_data = None
    try:
        loc_url = f"{LOCAL_BASE}{path}?api_key={LOCAL_KEY}&{params}&lang=en"
        res = urllib.request.urlopen(loc_url, timeout=6)
        loc_data = json.loads(res.read()).get("response", {})
    except Exception as e:
        print(f"  [LOCAL ERROR] {e}")

    if va_data is not None and loc_data is not None:
        va_keys = get_keys(va_data)
        loc_keys = get_keys(loc_data)

        # For planet dictionaries indexed by '0', '1', etc., normalize to '0'
        va_sample_keys = set()
        loc_sample_keys = set()
        if isinstance(va_data, dict) and '1' in va_data and isinstance(va_data['1'], dict):
            va_sample_keys = set(va_data['1'].keys())
        else:
            va_sample_keys = set(va_data.keys()) if isinstance(va_data, dict) else set()

        if isinstance(loc_data, dict) and '1' in loc_data and isinstance(loc_data['1'], dict):
            loc_sample_keys = set(loc_data['1'].keys())
        else:
            loc_sample_keys = set(loc_data.keys()) if isinstance(loc_data, dict) else set()

        missing = va_sample_keys - loc_sample_keys
        extra = loc_sample_keys - va_sample_keys

        print(f"  VA Schema Keys: {sorted(list(va_sample_keys))}")
        print(f"  Local Schema Keys: {sorted(list(loc_sample_keys))}")
        print(f"  ❌ Missing Keys in Local: {sorted(list(missing))}")
        print(f"  ⚠️ Extra Keys in Local: {sorted(list(extra))}")

        audit_results.append({
            "name": ep["name"],
            "path": path,
            "va_keys": sorted(list(va_sample_keys)),
            "local_keys": sorted(list(loc_sample_keys)),
            "missing_in_local": sorted(list(missing)),
            "extra_in_local": sorted(list(extra)),
            "va_sample": va_data['1'] if isinstance(va_data, dict) and '1' in va_data else va_data,
            "loc_sample": loc_data['1'] if isinstance(loc_data, dict) and '1' in loc_data else loc_data
        })

with open("section1_audit_report.json", "w", encoding="utf-8") as f:
    json.dump(audit_results, f, ensure_ascii=False, indent=2)

print("\nSaved detailed audit to section1_audit_report.json")
