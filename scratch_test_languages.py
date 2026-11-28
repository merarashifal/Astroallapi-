import urllib.request
import json
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

VA_KEY = '8d9d828d-3f9b-531a-a640-88c00469c300'
langs = ['en', 'hi', 'ta', 'te', 'kn', 'ml', 'mr', 'bn', 'gu', 'pa', 'or', 'es', 'fr', 'de', 'ru', 'it', 'ja', 'zh']
results = {}

for l in langs:
    try:
        url = f'https://api.vedicastroapi.com/v3-json/horoscope/planet-details?api_key={VA_KEY}&dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&tz=5.5&lang={l}'
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        res = urllib.request.urlopen(req, timeout=6)
        data = json.loads(res.read())
        sun = data.get('response', {}).get('1', {})
        results[l] = {
            'status': data.get('status'),
            'sun_name': sun.get('name'),
            'sun_full_name': sun.get('full_name'),
            'sun_zodiac': sun.get('zodiac'),
            'basic_avastha': sun.get('basic_avastha'),
            'lord_status': sun.get('lord_status')
        }
        print(f"[{l}] -> {results[l]}")
    except Exception as e:
        print(f"[{l}] -> Failed: {e}")

with open('supported_languages.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("\nDone language testing.")
