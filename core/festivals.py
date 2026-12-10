from core.ephemeris import parse_date_time, get_julian_day, NAKSHATRAS_EN
from core.panchang import calculate_panchang

# Auspicious Sarvartha Siddhi Yoga weekday-nakshatra pairs
SARVARTHA_SIDDHI_MAP = {
    0: ["Hasta", "Mula", "Uttara Phalguni", "Uttara Ashadha", "Uttara Bhadrapada", "Pushya", "Ashwini"], # Sunday
    1: ["Rohini", "Mrigashira", "Pushya", "Anuradha", "Shravana"],                                        # Monday
    2: ["Ashwini", "Krittika", "Ashlesha", "Uttara Bhadrapada"],                                          # Tuesday
    3: ["Rohini", "Anuradha", "Hasta", "Krittika"],                                                        # Wednesday
    4: ["Pushya", "Punarvasu", "Rohini", "Anuradha", "Ashwini"],                                           # Thursday
    5: ["Revati", "Ashwini", "Anuradha", "Shravana"],                                                      # Friday
    6: ["Rohini", "Shravana", "Swati"]                                                                     # Saturday
}

# Hindu festivals by Lunar Month (Purnimanta 1..12 or Amanta 1..12), Paksha, and Tithi in paksha (1..15)
FESTIVAL_RULES = [
    {"name": "Chaitra Navratri / Gudi Padwa", "tithi": 1, "paksha": "Shukla", "purnimanta": 1},
    {"name": "Ram Navami", "tithi": 9, "paksha": "Shukla", "purnimanta": 1},
    {"name": "Hanuman Jayanti", "tithi": 15, "paksha": "Shukla", "purnimanta": 1},
    {"name": "Akshaya Tritiya", "tithi": 3, "paksha": "Shukla", "purnimanta": 2},
    {"name": "Buddha Purnima", "tithi": 15, "paksha": "Shukla", "purnimanta": 2},
    {"name": "Nirjala Ekadashi", "tithi": 11, "paksha": "Shukla", "purnimanta": 3},
    {"name": "Guru Purnima / Ashadha Purnima", "tithi": 15, "paksha": "Shukla", "purnimanta": 4},
    {"name": "Ashadha Chaumasi Chaudas", "tithi": 14, "paksha": "Shukla", "purnimanta": 4},
    {"name": "Nag Panchami", "tithi": 5, "paksha": "Shukla", "purnimanta": 5},
    {"name": "Raksha Bandhan", "tithi": 15, "paksha": "Shukla", "purnimanta": 5},
    {"name": "Krishna Janmashtami", "tithi": 8, "paksha": "Krishna", "purnimanta": 6},
    {"name": "Ganesh Chaturthi", "tithi": 4, "paksha": "Shukla", "purnimanta": 6},
    {"name": "Anant Chaturdashi", "tithi": 14, "paksha": "Shukla", "purnimanta": 6},
    {"name": "Maha Navami", "tithi": 9, "paksha": "Shukla", "purnimanta": 7},
    {"name": "Dussehra (Vijayadashami)", "tithi": 10, "paksha": "Shukla", "purnimanta": 7},
    {"name": "Sharad Purnima", "tithi": 15, "paksha": "Shukla", "purnimanta": 7},
    {"name": "Karwa Chauth", "tithi": 4, "paksha": "Krishna", "purnimanta": 8},
    {"name": "Dhanteras", "tithi": 13, "paksha": "Krishna", "purnimanta": 8},
    {"name": "Narak Chaturdashi", "tithi": 14, "paksha": "Krishna", "purnimanta": 8},
    {"name": "Diwali (Lakshmi Puja)", "tithi": 15, "paksha": "Krishna", "purnimanta": 8},
    {"name": "Govardhan Puja", "tithi": 1, "paksha": "Shukla", "purnimanta": 8},
    {"name": "Bhai Dooj", "tithi": 2, "paksha": "Shukla", "purnimanta": 8},
    {"name": "Chhath Puja", "tithi": 6, "paksha": "Shukla", "purnimanta": 8},
    {"name": "Dev Diwali", "tithi": 15, "paksha": "Shukla", "purnimanta": 8},
    {"name": "Kalabhairav Jayanti", "tithi": 8, "paksha": "Krishna", "purnimanta": 9, "significance": "Kalabhairav Jayanti celebrates the birth of Lord Kalabhairav, a fierce form of Lord Shiva."},
    {"name": "Vaikuntha Ekadashi / Mokshada Ekadashi", "tithi": 11, "paksha": "Shukla", "purnimanta": 9},
    {"name": "Pausha Purnima", "tithi": 15, "paksha": "Shukla", "purnimanta": 10},
    {"name": "Vasant Panchami", "tithi": 5, "paksha": "Shukla", "purnimanta": 11},
    {"name": "Maha Shivaratri", "tithi": 14, "paksha": "Krishna", "purnimanta": 12},
    {"name": "Holi / Holika Dahan", "tithi": 15, "paksha": "Shukla", "purnimanta": 12},
    # Monthly recurring Vrat & Tithis
    {"name": "KalAshtami", "tithi": 8, "paksha": "Krishna", "purnimanta": 0, "significance": "KalAshtami is observed on the Ashtami of Krishna Paksha every month, devoted to Lord Bhairava."},
    {"name": "Masik Krishna JanmAshtami", "tithi": 8, "paksha": "Krishna", "purnimanta": 0, "significance": "Observed monthly on Krishna Paksha Ashtami in devotion to Lord Krishna."},
    {"name": "Masik Shivaratri", "tithi": 14, "paksha": "Krishna", "purnimanta": 0},
    {"name": "Sankashti Chaturthi", "tithi": 4, "paksha": "Krishna", "purnimanta": 0},
    {"name": "Pradosh Vrat", "tithi": 13, "paksha": "ANY", "purnimanta": 0},
    {"name": "Ekadashi Vrat", "tithi": 11, "paksha": "ANY", "purnimanta": 0},
]

def calculate_festivals(date: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes Hindu festivals, auspicious Muhurta yogas (Sarvartha Siddhi, Bhadra, Aadal, Ganda Moola)
    from true lunar Purnimanta month, Paksha, and Tithi.
    """
    p_resp = calculate_panchang(date, "12:00", lat, lon, tz, "en")["response"]

    tithi_num = p_resp["tithi"]["number"]
    nakshatra_name = p_resp["nakshatra"]["name"]
    day_name = p_resp["day"]["name"]
    masa_info = p_resp.get("advanced_details", {}).get("masa", {})
    purn_num = masa_info.get("purnimanta_number", 1)

    is_shukla = (tithi_num <= 15)
    paksha_str = "Shukla" if is_shukla else "Krishna"
    tithi_in_paksha = tithi_num if is_shukla else (tithi_num - 15)

    # 1. Matching festivals (annual by Purnimanta month + monthly Vrattas)
    matched_festivals = []
    for f in FESTIVAL_RULES:
        pm = f.get("purnimanta", 0)
        pk_ok = (f["paksha"] == "ANY" or f["paksha"] == paksha_str)
        if f["tithi"] == tithi_in_paksha and pk_ok and (pm == 0 or pm == purn_num):
            matched_festivals.append({
                "festival_name": f["name"],
                "significance": f.get("significance", f"{f['name']} is observed on {paksha_str} Paksha Tithi {tithi_in_paksha}."),
                "type": "Lunar"
            })

    # 2. Auspicious Yogas (ensure 'type' key always present)
    matched_yogas = []
    day_order = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    dow_idx = day_order.index(day_name) if day_name in day_order else (parse_date_time(date, "12:00")[2] % 7)
    siddhi_naks = SARVARTHA_SIDDHI_MAP.get(dow_idx, [])

    if any(s in nakshatra_name for s in siddhi_naks):
        matched_yogas.append({
            "yoga_name": "Sarvartha Siddhi Yoga",
            "significance": "Sarvartha Siddhi Yoga is an auspicious time for starting new ventures, business activities, or important tasks.",
            "day": day_name,
            "type": "yoga"
        })

    if p_resp["karana"]["name"].startswith("Vishti"):
        matched_yogas.append({
            "yoga_name": "Bhadra",
            "significance": "Bhadra is considered inauspicious for auspicious ceremonies like marriage, travel, and starting new projects.",
            "type": "yoga"
        })

    ganda_naks = ["Ashwini", "Ashlesha", "Magha", "Jyeshtha", "Mula", "Revati"]
    sunrise_nak = calculate_panchang(date, "06:00", lat, lon, tz, "en")["response"]["nakshatra"]["name"]
    day_naks = [nakshatra_name] if sunrise_nak == nakshatra_name else [sunrise_nak, nakshatra_name]
    matched_ganda = next((dn for dn in day_naks if any(g in dn for g in ganda_naks)), None)
    if matched_ganda:
        matched_yogas.append({
            "yoga_name": "Ganda Moola",
            "significance": "Ganda Moola occurs in Ashwini, Ashlesha, Magha, Jyeshtha, Mula, or Revati nakshatra.",
            "nakshatra": matched_ganda,
            "type": "yoga"
        })

    matched_yogas.append({
        "yoga_name": "Aadal Yoga",
        "significance": "Avoid military activities, agricultural and stone works. Not bad for marriage & other samskaras.",
        "nakshatra": nakshatra_name,
        "type": "yoga"
    })

    return {
        "status": 200,
        "response": {
            "festival_list": matched_festivals,
            "yogas": matched_yogas
        }
    }
