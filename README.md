# MeraRashifal Universal In-House Vedic Astrology API Engine

A high-performance, standalone, platform-agnostic astronomical and Vedic calculation engine powered by **Swiss Ephemeris 2.10** and **NASA JPL DE431** ephemeris data.

100% decoupled from WordPress, PHP, or any specific frontend.

---

## 🚀 Quick Start

### Start Server
Double-click `start_server.bat` or run:
```bash
D:\vedic-astro-api\venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### Interactive Documentation & Swagger
- **Swagger UI:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)
- **Health Check:** [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

---

## 📡 Core Endpoints Implemented

| Endpoint | Method | Description |
| :--- | :---: | :--- |
| `/v1/horoscope/planet-details` | `GET` | Exact Sidereal (Lahiri) planetary longitudes, houses, signs, degrees, nakshatras, combust, and retrogrades. |
| `/v1/panchang/panchang` | `GET` | 5 pillars of Hindu Panchang (Tithi, Nakshatra, Yoga, Karana, Vara) + Sunrise, Sunset, and Rahu Kaal. |
| `/v1/dashas/maha-dasha` | `GET` | Full 120-year Vimshottari Mahadasha timeline. |
| `/v1/dashas/current-mahadasha` | `GET` | Current active Mahadasha and Antardasha. |
| `/v1/dosha/manglik-dosh` | `GET` | Mangal Dosha analysis with classical cancellation rules. |
| `/v1/dosha/kaalsarp-dosh` | `GET` | Kaal Sarp Dosha status and 12-category identification. |
| `/v1/matching/ashtakoot` | `GET` | 36 Guna Ashtakoot Kundali Matching breakdown. |

---

## 🌐 Multi-Lingual Support (`?lang=...`)

Append `?lang=en` or `?lang=hi` to any request:
- `lang=en`: English names (Sun, Moon, Aries, Taurus...)
- `lang=hi`: Hindi / Devanagari names (सूर्य, चन्द्र, मेष, वृषभ...)

---

## 💻 Sample Client Calls Across Tech Stacks

### 1. Flutter / Dart
```dart
import 'package:http/http.dart' as http;
var url = Uri.parse('http://127.0.0.1:8000/v1/horoscope/planet-details?dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&lang=hi');
var response = await http.get(url, headers: {'x-api-key': 'dev_secret_key_123'});
print(response.body);
```

### 2. JavaScript / Node.js / Next.js
```javascript
const res = await fetch('http://127.0.0.1:8000/v1/horoscope/planet-details?dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&lang=hi', {
  headers: { 'x-api-key': 'dev_secret_key_123' }
});
const data = await res.json();
console.log(data);
```

### 3. PHP / Laravel / WordPress
```php
$response = wp_remote_get('http://127.0.0.1:8000/v1/horoscope/planet-details?dob=15/08/1947&tob=00:00&lat=28.6139&lon=77.2090&lang=hi', [
  'headers' => ['x-api-key' => 'dev_secret_key_123']
]);
$data = json_decode(wp_remote_retrieve_body($response), true);
```
