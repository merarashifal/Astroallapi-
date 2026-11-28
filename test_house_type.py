import urllib.request
import json

NEW_KEY = '06b49eb1-a150-51a2-9374-11bd5aeb4d37'
VA_BASE = 'https://api.vedicastroapi.com/v3-json/'

# Let's test house_type values:
for ht in ['placidus', 'equal', 'koch', 'porphyry', 'regiomontanus', 'campanus', '1', 'default', 'P', 'E', 'K']:
    url = f"{VA_BASE}western/aspects?dob=15/08/1995&tob=14:30&lat=28.6139&lon=77.2090&tz=5.5&house_type={ht}&api_key={NEW_KEY}&lang=en"
    try:
        r = json.loads(urllib.request.urlopen(url).read())
        print(f"house_type={ht:<15} -> Status: {r.get('status')} | Resp: {str(r.get('response'))[:80]}")
        if r.get('status') == 200:
            break
    except Exception as e:
        print(f"house_type={ht:<15} -> Err: {e}")
