import urllib.request
import json

NEW_KEY = '06b49eb1-a150-51a2-9374-11bd5aeb4d37'
VA_BASE = 'https://api.vedicastroapi.com/v3-json/'
LOCAL_BASE = 'http://127.0.0.1:8000/v1/'
LOCAL_KEY = 'dev_secret_key_123'

params = 'dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&house_type=placidus&zodiac_type=tropical'

# 1. Planet details comparison
va_p = json.loads(urllib.request.urlopen(f'{VA_BASE}western/planet-details?{params}&api_key={NEW_KEY}&lang=en').read())['response']
loc_p = json.loads(urllib.request.urlopen(f'{LOCAL_BASE}western/planet-details?{params}&api_key={LOCAL_KEY}&lang=en').read())['response']

print("=== WESTERN PLANET DETAILS COMPARISON ===")
planets = ['sun', 'moon', 'mercury', 'venus', 'mars', 'jupiter', 'saturn']
for p in planets:
    va_data = va_p.get(p, {})
    loc_data = loc_p.get(p, {})
    va_deg = va_data.get('global_degree', va_data.get('degree'))
    loc_deg = loc_data.get('global_degree', loc_data.get('degree'))
    va_sign = va_data.get('sign', va_data.get('zodiac'))
    loc_sign = loc_data.get('sign', loc_data.get('zodiac'))
    diff = abs(va_deg - loc_deg) if (va_deg is not None and loc_deg is not None) else None
    print(f"  {p.upper():<8} | VA: {va_sign} {va_deg:.2f}° | LOC: {loc_sign} {loc_deg:.2f}° | Diff: {diff:.4f}°" if diff is not None else f"  {p.upper():<8} | Missing")

# 2. Cusps details comparison
va_c = json.loads(urllib.request.urlopen(f'{VA_BASE}western/cusps-details?{params}&api_key={NEW_KEY}&lang=en').read())['response']
loc_c = json.loads(urllib.request.urlopen(f'{LOCAL_BASE}western/cusps-details?{params}&api_key={LOCAL_KEY}&lang=en').read())['response']

print("\n=== WESTERN PLACIDUS HOUSE CUSPS COMPARISON ===")
for i in range(min(len(va_c), len(loc_c))):
    va_item = va_c[i]
    loc_item = loc_c[i]
    va_deg = va_item.get('global_degree', va_item.get('degree'))
    loc_deg = loc_item.get('global_degree', loc_item.get('degree'))
    diff = abs(va_deg - loc_deg) if (va_deg and loc_deg) else None
    print(f"  House {i+1:2d} | VA: {va_item.get('sign')} {va_deg:.2f}° | LOC: {loc_item.get('sign')} {loc_deg:.2f}° | Diff: {diff:.4f}°")
