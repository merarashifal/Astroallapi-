import urllib.request
import json

NEW_KEY = '06b49eb1-a150-51a2-9374-11bd5aeb4d37'
VA_BASE = 'https://api.vedicastroapi.com/v3-json/'

for ep in ['tarot/yes-no', 'tarot/daily', 'tarot/love-triangle', 'tarot/romantic-breakup', 'tarot/fortune-cookie']:
    url = f"{VA_BASE}{ep}?api_key={NEW_KEY}&lang=en"
    r = json.loads(urllib.request.urlopen(url).read())
    print(f"=== VA: {ep} ===")
    print(json.dumps(r.get("response"), indent=2)[:350])
    print()
