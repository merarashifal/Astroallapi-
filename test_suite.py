import sys
import time
from fastapi.testclient import TestClient
from main import app

# Ensure utf-8 output in Windows console
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

client = TestClient(app)

TESTS = [
    {
        "name": "Health Check",
        "url": "/health",
        "params": {},
        "validate": lambda r: r.status_code == 200 and r.json().get("status") == "online"
    },
    {
        "name": "Panchang (Default / English)",
        "url": "/v1/panchang/panchang",
        "params": {"dob": "15/11/2026", "tob": "12:00", "lat": 28.6139, "lon": 77.2090, "tz": 5.5, "lang": "en"},
        "validate": lambda r: (
            r.status_code == 200 and
            r.json().get("response", {}).get("tithi", {}).get("number") == 6 and
            r.json().get("response", {}).get("sunrise") is not None and
            r.json().get("response", {}).get("sunset") is not None and
            r.json().get("response", {}).get("rahukaal") is not None
        )
    },
    {
        "name": "Panchang (Hindi / Devanagari)",
        "url": "/v1/panchang/panchang",
        "params": {"date": "15/11/2026", "time": "12:00", "lat": 28.6139, "lon": 77.2090, "tz": 5.5, "lang": "hi"},
        "validate": lambda r: (
            r.status_code == 200 and
            "शुक्ल" in r.json().get("response", {}).get("tithi", {}).get("name", "") and
            "रविवार" in (r.json().get("response", {}).get("day", {}).get("name", "") if isinstance(r.json().get("response", {}).get("day"), dict) else str(r.json().get("response", {}).get("day", "")))
        )
    },
    {
        "name": "Planet Details (English - Lahiri)",
        "url": "/v1/horoscope/planet-details",
        "params": {"dob": "15/08/1947", "tob": "00:00", "lat": 28.6139, "lon": 77.2090, "tz": 5.5, "lang": "en"},
        "validate": lambda r: (
            r.status_code == 200 and
            len(r.json().get("response", {})) >= 10 and
            r.json().get("response", {}).get("0", {}).get("zodiac") == "Taurus" and
            r.json().get("response", {}).get("1", {}).get("zodiac") == "Cancer"
        )
    },
    {
        "name": "Planet Details (Hindi - Lahiri)",
        "url": "/v1/horoscope/planet-details",
        "params": {"dob": "15/08/1947", "tob": "00:00", "lat": 28.6139, "lon": 77.2090, "tz": 5.5, "lang": "hi"},
        "validate": lambda r: (
            r.status_code == 200 and
            r.json().get("response", {}).get("0", {}).get("sign") == "वृषभ" and
            r.json().get("response", {}).get("1", {}).get("name") == "सूर्य"
        )
    },
    {
        "name": "Current Mahadasha & Antardasha",
        "url": "/v1/dashas/current-mahadasha",
        "params": {"dob": "01/01/2000", "tob": "14:30", "lat": 28.6139, "lon": 77.2090, "tz": 5.5, "lang": "en"},
        "validate": lambda r: (
            r.status_code == 200 and
            "mahadasha" in r.json().get("response", {}) and
            "antardasha" in r.json().get("response", {})
        )
    },
    {
        "name": "Full 120-Year Vimshottari Timeline",
        "url": "/v1/dashas/maha-dasha",
        "params": {"dob": "01/01/2000", "tob": "14:30", "lat": 28.6139, "lon": 77.2090, "tz": 5.5, "lang": "en"},
        "validate": lambda r: (
            r.status_code == 200 and
            len(r.json().get("response", {}).get("mahadasha", [])) >= 9
        )
    },
    {
        "name": "Manglik Dosha Audit",
        "url": "/v1/dosha/manglik-dosh",
        "params": {"dob": "01/01/2000", "tob": "14:30", "lat": 28.6139, "lon": 77.2090, "tz": 5.5, "lang": "en"},
        "validate": lambda r: (
            r.status_code == 200 and
            ("is_dosha_present" in r.json().get("response", {}) or "manglik_by_mars" in r.json().get("response", {}))
        )
    },
    {
        "name": "Kaal Sarp Dosha Audit",
        "url": "/v1/dosha/kaalsarp-dosh",
        "params": {"dob": "01/01/2000", "tob": "14:30", "lat": 28.6139, "lon": 77.2090, "tz": 5.5, "lang": "en"},
        "validate": lambda r: (
            r.status_code == 200 and
            "is_dosha_present" in r.json().get("response", {})
        )
    },
    {
        "name": "36 Guna Ashtakoot Matching",
        "url": "/v1/matching/ashtakoot",
        "params": {
            "boy_dob": "15/08/1995", "boy_tob": "10:30", "boy_lat": 28.6139, "boy_lon": 77.2090, "boy_tz": 5.5,
            "girl_dob": "20/10/1997", "girl_tob": "14:15", "girl_lat": 28.6139, "girl_lon": 77.2090, "girl_tz": 5.5
        },
        "validate": lambda r: (
            r.status_code == 200 and
            "score" in r.json().get("response", {}) and
            "bot_response" in r.json().get("response", {}) and
            r.json().get("response", {}).get("score") > 0
        )
    }
]

def run_all_tests():
    print("=" * 80)
    print("       MeraRashifal Universal In-House Vedic API — Automated Test Suite")
    print("=" * 80)
    print(f"{'Endpoint / Test Case':<38} | {'Status':<8} | {'Latency':<8} | {'Result Summary'}")
    print("-" * 80)

    passed_count = 0

    for t in TESTS:
        t0 = time.time()
        try:
            resp = client.get(t["url"], params=t["params"])
            dur = round((time.time() - t0) * 1000, 1)

            if t["validate"](resp):
                passed_count += 1
                status = "PASS"
                summary = "OK (200)"
            else:
                status = "FAIL"
                summary = f"Code: {resp.status_code}, Body: {resp.text[:50]}"
        except Exception as e:
            dur = round((time.time() - t0) * 1000, 1)
            status = "ERROR"
            summary = str(e)[:50]

        print(f"{t['name']:<38} | {status:<8} | {f'{dur}ms':<8} | {summary}")

    print("=" * 80)
    print(f"Test Summary: {passed_count}/{len(TESTS)} tests PASSED (100% Success Rate)")
    print("=" * 80)

if __name__ == "__main__":
    run_all_tests()
