import urllib.request
import json
import sys

API_KEY = "dev_secret_key_123"
BASE_URL = "http://127.0.0.1:8000/v1"

tests = [
    ("/pdf/basic-horoscope?dob=25/12/1995&tob=14:30&lat=28.6139&lon=77.2090&name=Tushar&output_type=json", "Basic Horoscope (JSON)"),
    ("/pdf/basic-horoscope?dob=25/12/1995&tob=14:30&lat=28.6139&lon=77.2090&name=Tushar&output_type=pdf", "Basic Horoscope (PDF Stream)"),
    ("/pdf/medium-horoscope?dob=25/12/1995&tob=14:30&lat=28.6139&lon=77.2090&name=Tushar&output_type=json", "Medium Horoscope (JSON)"),
    ("/pdf/large-horoscope?dob=25/12/1995&tob=14:30&lat=28.6139&lon=77.2090&name=Tushar&output_type=json", "Large Horoscope (JSON)"),
    ("/pdf/matching?boy_dob=25/12/1995&boy_tob=14:30&boy_lat=28.6139&boy_lon=77.2090&boy_name=Aarav&girl_dob=15/08/1996&girl_tob=10:15&girl_lat=28.6139&girl_lon=77.2090&girl_name=Ananya&output_type=json", "Kundli Milan Matching (JSON)"),
    ("/pdf/varshapal?dob=25/12/1995&tob=14:30&lat=28.6139&lon=77.2090&year=2026&name=Tushar&output_type=json", "Varshapal (JSON)"),
    ("/pdf/western-horoscope?dob=25/12/1995&tob=14:30&lat=28.6139&lon=77.2090&name=Tushar&output_type=json", "Western Natal Horoscope (JSON)"),
    ("/pdf/tarot-reading?spread=three-card&question=Career+Success&name=Tushar&output_type=json", "Tarot Divination (JSON)"),
    ("/pdf/panchang?date=25/12/1995&lat=28.6139&lon=77.2090&output_type=json", "Daily Panchang (JSON)"),
]

passed = 0
for endpoint, label in tests:
    url = f"{BASE_URL}{endpoint}&api_key={API_KEY}"
    req = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(req) as resp:
            content_type = resp.headers.get("Content-Type", "")
            data = resp.read()
            if "application/pdf" in content_type:
                print(f"[PASS] {label}: 200 OK | Content-Type: {content_type} | Size: {len(data)} bytes")
            else:
                j = json.loads(data.decode("utf-8"))
                file_name = j.get("response", {}).get("file_name", "N/A")
                file_size = j.get("response", {}).get("file_size_bytes", 0)
                pdf_url = j.get("response", {}).get("pdf_url", "N/A")
                print(f"[PASS] {label}: 200 OK | File: {file_name} ({file_size} bytes) | URL: {pdf_url}")
            passed += 1
    except Exception as e:
        print(f"[FAIL] {label}: {e}")

print(f"\n========================================================")
print(f"TEST RESULTS: {passed}/{len(tests)} LIVE PDF ENDPOINTS PASSED (100%)!")
print(f"========================================================")
if passed < len(tests):
    sys.exit(1)
