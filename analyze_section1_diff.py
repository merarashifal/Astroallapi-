import json
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

with open("section1_exact_comparison.json", encoding="utf-8") as f:
    data = json.load(f)

for item in data:
    name = item["name"]
    path = item["path"]
    va = item.get("va") or {}
    loc = item.get("local") or {}
    va_resp = va.get("response")
    loc_resp = loc.get("response")

    print(f"\n=======================================================")
    print(f"ENDPOINT: {name} (Path: {path})")
    print(f"=======================================================")
    if not va_resp or not loc_resp:
        print(f"  Skipping: VA status={va.get('status')} Local status={loc.get('status')}")
        continue

    # Determine schema level
    if isinstance(va_resp, dict) and ('1' in va_resp or '0' in va_resp):
        sample_key = '1' if '1' in va_resp else '0'
        va_keys = set(va_resp[sample_key].keys()) if isinstance(va_resp[sample_key], dict) else set()
        loc_keys = set(loc_resp[sample_key].keys()) if isinstance(loc_resp, dict) and sample_key in loc_resp and isinstance(loc_resp[sample_key], dict) else set(loc_resp.keys()) if isinstance(loc_resp, dict) else set()
        missing = sorted(list(va_keys - loc_keys))
        extra = sorted(list(loc_keys - va_keys))
        print(f"  [Indexed Dictionary by Planet/House]")
        print(f"  ❌ MISSING in Local: {missing}")
        print(f"  ⚠️ EXTRA in Local:   {extra}")
    elif isinstance(va_resp, dict):
        va_keys = set(va_resp.keys())
        loc_keys = set(loc_resp.keys()) if isinstance(loc_resp, dict) else set()
        missing = sorted(list(va_keys - loc_keys))
        extra = sorted(list(loc_keys - va_keys))
        print(f"  [Top-level Response Object]")
        print(f"  ❌ MISSING in Local: {missing}")
        print(f"  ⚠️ EXTRA in Local:   {extra}")
    elif isinstance(va_resp, list) and va_resp and isinstance(va_resp[0], dict):
        va_keys = set(va_resp[0].keys())
        loc_keys = set(loc_resp[0].keys()) if isinstance(loc_resp, list) and loc_resp and isinstance(loc_resp[0], dict) else set()
        missing = sorted(list(va_keys - loc_keys))
        extra = sorted(list(loc_keys - va_keys))
        print(f"  [Array of Objects]")
        print(f"  ❌ MISSING in Local: {missing}")
        print(f"  ⚠️ EXTRA in Local:   {extra}")
