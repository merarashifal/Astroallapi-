import json

data = json.load(open('endpoints.json'))
for plan_name, eps in data['plans'].items():
    print(f"\n=== {plan_name} ===")
    for ep in eps:
        ep_path = ep.get('endpoint', '')
        if any(term in ep_path.lower() for term in ['horoscope', 'chart', 'bala', 'bhav', 'kp', 'd1', 'planet']):
            print(f"  {ep_path:45} | {ep.get('title')}")
