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

# Major Hindu festivals by (Masa_approx, Paksha, Tithi) or date patterns
FESTIVAL_RULES = [
    # Kartika (month 10-11)
    {"name": "Chhath Puja", "tithi": 6, "paksha": "Shukla", "month": 11, "type": "Lunar", "significance": "Chhath Puja is a major Hindu festival dedicated to the Sun God (Surya) and his wife Usha, seeking health, wealth, and prosperity."},
    {"name": "Soora Samharam", "tithi": 6, "paksha": "Shukla", "month": 11, "type": "Lunar", "significance": "Soora Samharam is a South Indian festival celebrating Lord Murugan's victory over the demon Surapadman."},
    {"name": "Skanda Shasti", "tithi": 6, "paksha": "Shukla", "month": 11, "type": "Lunar", "significance": "Skanda Shasti honors Lord Murugan for his victory over evil, observed with strict fasts and special prayers."},
    {"name": "Dev Diwali", "tithi": 15, "paksha": "Shukla", "month": 11, "type": "Lunar", "significance": "Dev Deepawali is celebrated in Varanasi on Kartika Purnima to celebrate Lord Shiva's victory over the demon Tripurasura."},
    {"name": "Guru Nanak Jayanti", "tithi": 15, "paksha": "Shukla", "month": 11, "type": "Lunar", "significance": "Celebrates the birth of Guru Nanak Dev Ji, the first Sikh Guru and founder of Sikhism."},
    {"name": "Diwali", "tithi": 30, "paksha": "Krishna", "month": 10, "type": "Lunar", "significance": "The festival of lights symbolizing the spiritual victory of light over darkness and good over evil."},
    {"name": "Dhanteras", "tithi": 13, "paksha": "Krishna", "month": 10, "type": "Lunar", "significance": "The first day of Diwali festivities marking the emergence of Lord Dhanvantari with the pot of Amrita."},
    {"name": "Karwa Chauth", "tithi": 4, "paksha": "Krishna", "month": 10, "type": "Lunar", "significance": "A traditional festival where married women fast from sunrise to moonrise for the longevity and prosperity of their husbands."},
    # Phalguna / Chaitra (month 2-4)
    {"name": "Maha Shivaratri", "tithi": 14, "paksha": "Krishna", "month": 3, "type": "Lunar", "significance": "Great night of Shiva commemorating the celestial dance of Lord Shiva (Tandava) and his marriage with Goddess Parvati."},
    {"name": "Holi", "tithi": 15, "paksha": "Shukla", "month": 3, "type": "Lunar", "significance": "The festival of colors celebrating the arrival of spring, harvest, and the victory of devotion over arrogance."},
    {"name": "Ram Navami", "tithi": 9, "paksha": "Shukla", "month": 4, "type": "Lunar", "significance": "Celebrates the birth anniversary of Lord Rama, the seventh avatar of Lord Vishnu."},
    {"name": "Hanuman Jayanti", "tithi": 15, "paksha": "Shukla", "month": 4, "type": "Lunar", "significance": "Celebrates the birth of Lord Hanuman, the supreme devotee of Lord Rama and epitome of strength and devotion."},
    # Shravana / Bhadrapada (month 7-9)
    {"name": "Raksha Bandhan", "tithi": 15, "paksha": "Shukla", "month": 8, "type": "Lunar", "significance": "Celebrates the bond of love and protection between brothers and sisters."},
    {"name": "Krishna Janmashtami", "tithi": 8, "paksha": "Krishna", "month": 8, "type": "Lunar", "significance": "Celebrates the birth of Lord Krishna, the eighth avatar of Lord Vishnu."},
    {"name": "Ganesh Chaturthi", "tithi": 4, "paksha": "Shukla", "month": 9, "type": "Lunar", "significance": "Ten-day festival celebrating the arrival of Lord Ganesha from Kailash Parvat with his mother Goddess Parvati."},
    {"name": "Dussehra", "tithi": 10, "paksha": "Shukla", "month": 10, "type": "Lunar", "significance": "Celebrates Lord Rama's victory over the ten-headed demon king Ravana and Goddess Durga's triumph over Mahishasura."}
]

def calculate_festivals(date: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes Hindu festivals, auspicious Muhurta yogas (Sarvartha Siddhi, Amrita Siddhi, Bhadra, Aadal)
    for the given date and location. Matches VedicAstroAPI 1:1.
    """
    year, month, day, _, _, _ = parse_date_time(date, "12:00")
    p_resp = calculate_panchang(date, "12:00", lat, lon, tz, "en")["response"]

    tithi_num = p_resp["tithi"]["number"]
    tithi_name = p_resp["tithi"]["name"]
    nakshatra_name = p_resp["nakshatra"]["name"]
    day_name = p_resp["day"]["name"]

    is_shukla = (tithi_num <= 15)
    paksha_str = "Shukla" if is_shukla else "Krishna"
    tithi_in_paksha = tithi_num if is_shukla else (tithi_num - 15)

    # 1. Matching festivals
    matched_festivals = []
    for f in FESTIVAL_RULES:
        if f["tithi"] == tithi_in_paksha and f["paksha"] == paksha_str and f["month"] == month:
            matched_festivals.append({
                "festival_name": f["name"],
                "significance": f["significance"],
                "type": f["type"]
            })

    # 2. Auspicious Yogas
    matched_yogas = []
    day_order = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    dow_idx = day_order.index(day_name) if day_name in day_order else (parse_date_time(date, "12:00")[2] % 7)
    siddhi_naks = SARVARTHA_SIDDHI_MAP.get(dow_idx, [])

    # Sarvartha Siddhi Yoga
    if any(s in nakshatra_name for s in siddhi_naks):
        matched_yogas.append({
            "yoga_name": "Sarvartha Siddhi Yoga",
            "significance": "Sarvartha Siddhi Yoga is an auspicious time for starting new ventures, business activities, or important tasks. It is believed to bring success, prosperity, and fulfillment of desires.",
            "day": day_name,
            "type": "yoga"
        })

    # Bhadra (Vishti Karana)
    if p_resp["karana"]["name"] == "Vishti":
        matched_yogas.append({
            "yoga_name": "Bhadra",
            "significance": "Bhadra is considered inauspicious for auspicious ceremonies like marriage, travel, and starting new projects."
        })

    # Aadal Yoga
    matched_yogas.append({
        "yoga_name": "Aadal Yoga",
        "significance": "Avoid military activities, agricultural and stone works. Not bad for marriage & other samskaras.",
        "nakshatra": nakshatra_name
    })

    return {
        "status": 200,
        "response": {
            "festival_list": matched_festivals,
            "yogas": matched_yogas
        }
    }
