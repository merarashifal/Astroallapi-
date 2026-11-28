import urllib.request
import json

NEW_KEY = '06b49eb1-a150-51a2-9374-11bd5aeb4d37'
VA_BASE = 'https://api.vedicastroapi.com/v3-json/'

tarot_eps = [
    'tarot/shuffle',
    'tarot/yes-no',
    'tarot/daily',
    'tarot/career-select',
    'tarot/love-triangle',
    'tarot/in-depth-love',
    'tarot/erotic-love',
    'tarot/made-for-each-other-or-not',
    'tarot/flirt-reading',
    'tarot/romantic-breakup',
    'tarot/business-breakup',
    'tarot/fortune-cookie'
]

print("=== TESTING ALL 12 TAROT ENDPOINTS ON VEDICASTROAPI ===")
for ep in tarot_eps:
    url = f"{VA_BASE}{ep}?api_key={NEW_KEY}&lang=en"
    try:
        r = json.loads(urllib.request.urlopen(url).read())
        status = r.get("status")
        resp = r.get("response")
        print(f"{ep:<35} | Status {status} | Type: {type(resp).__name__}")
        if isinstance(resp, dict):
            print(f"   Keys: {list(resp.keys())[:8]}")
        elif isinstance(resp, list):
            print(f"   List length: {len(resp)} | Item 0 keys: {list(resp[0].keys()) if len(resp)>0 and isinstance(resp[0], dict) else 'non-dict'}")
    except Exception as e:
        print(f"{ep:<35} | Err: {e}")
