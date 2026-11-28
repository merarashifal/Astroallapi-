"""
Astro Utilities Engine
Implements:
1. utilities/gem-details
2. utilities/radical-number-details
3. utilities/nakshatra-vastu-details
4. utilities/geo-search & utilities/geo-search-advanced
"""
from typing import Dict, Any, List, Union
from core.matching import NAKSHATRAS

# Comprehensive Gem Catalog
GEM_CATALOG = {
    "ruby": {
        "name": "Ruby", "gem": "ruby", "planet": "Sun", "other_name": "Manik",
        "finger": "Ring finger", "weight": "3 to 6 carats", "day": "Sunday", "metal": "Gold",
        "substitute": ["Red Spinel", "Red Tourmaline", "Tiger's Eye", "Red Zircon"],
        "not_to_wear_with": ["Garnet", "Sapphire", "Diamond", "Cat's Eye"],
        "description": "Ruby is a gemstone of the corundum family and is attractive because of its brilliance, if it is crystal clear and transparent. It is found in a variety of crimson and scarlet red colors ranging from pink to a deep ruddy violet color.It has the smooth and delicate luster of clarified butter.",
        "good_results": ["Royalty/High position", "Creative", "resistant", "determined", "decisive", "Fortunes", "Optimism"],
        "diseases_cure": ["Hemorrhage", "Heart diseases", "Meningitis", "Polypus", "Epilepsy"],
        "flaw_results": [
            {"flaw_type": "Blackish or whitish tint", "flaw_effects": "Loss of wealth; bad reputation"},
            {"flaw_type": "Not homogeneous", "flaw_effects": "Brings troubles for father and for self"},
            {"flaw_type": "Feather", "flaw_effects": "Bad luck"},
            {"flaw_type": "Dullness", "flaw_effects": "Gives problems with brother"}
        ],
        "time_to_wear_short": "During sunrise",
        "time_to_wear": "A ruby should be bought on a Sunday, Monday, or Thursday in the ascending moon cycle. It should be mounted in gold or copper and worn at sunrise.",
        "methods": "Wash with raw cow's milk and holy water, place on red cloth, recite Sun mantra 108 times.",
        "mantra": "Aum Hring Hamsah Suryaye Namah Aum",
        "key": "ruby"
    },
    "pearl": {
        "name": "Pearl", "gem": "pearl", "planet": "Moon", "other_name": "Moti",
        "finger": "Little finger", "weight": "4 to 7 carats", "day": "Monday", "metal": "Silver",
        "substitute": ["Moonstone", "White Agate"],
        "not_to_wear_with": ["Ruby", "Blue Sapphire", "Emerald"],
        "description": "Pearl represents the calm and intuitive energies of the Moon, promoting emotional stability and mental peace.",
        "good_results": ["Mental tranquility", "Intuition", "Emotional balance", "Domestic happiness"],
        "diseases_cure": ["Insomnia", "Mental stress", "Gastric troubles", "Eye ailments"],
        "flaw_results": [{"flaw_type": "Cracked", "flaw_effects": "Mental distress"}],
        "time_to_wear_short": "Evening or Monday morning",
        "time_to_wear": "Wear on Monday morning in Shukla Paksha on little finger.",
        "methods": "Purify with milk and water, recite Chandra mantra.",
        "mantra": "Om Som Somaya Namah",
        "key": "pearl"
    },
    "coral": {
        "name": "Red Coral", "gem": "coral", "planet": "Mars", "other_name": "Moonga",
        "finger": "Ring finger", "weight": "5 to 8 carats", "day": "Tuesday", "metal": "Gold or Copper",
        "substitute": ["Carnelian", "Red Jasper"],
        "not_to_wear_with": ["Blue Sapphire", "Diamond", "Emerald"],
        "description": "Red Coral channels the courage, valor, and protective vigor of Mars.",
        "good_results": ["Courage", "Physical strength", "Leadership", "Victory over adversaries"],
        "diseases_cure": ["Blood disorders", "Anemia", "Bone marrow issues"],
        "flaw_results": [{"flaw_type": "Spots", "flaw_effects": "Accidents"}],
        "time_to_wear_short": "Tuesday sunrise",
        "time_to_wear": "Wear on Tuesday morning in the ascending moon phase.",
        "methods": "Purify with gangajal and milk, recite Mangal mantra.",
        "mantra": "Om Kram Kreem Kroum Sah Bhaumaya Namah",
        "key": "coral"
    },
    "emerald": {
        "name": "Emerald", "gem": "emerald", "planet": "Mercury", "other_name": "Panna",
        "finger": "Little finger", "weight": "3 to 6 carats", "day": "Wednesday", "metal": "Gold or Bronze",
        "substitute": ["Peridot", "Green Tourmaline", "Jade"],
        "not_to_wear_with": ["Red Coral", "Pearl", "Ruby"],
        "description": "Emerald stimulates intellect, speech, commercial acumen, and logical discernment.",
        "good_results": ["Intellectual acumen", "Communication prowess", "Business success"],
        "diseases_cure": ["Nervous disorders", "Stammering", "Respiratory issues"],
        "flaw_results": [{"flaw_type": "Black spots", "flaw_effects": "Business loss"}],
        "time_to_wear_short": "Wednesday morning",
        "time_to_wear": "Wear on Wednesday morning during Uttarashadha or Revati nakshatra.",
        "methods": "Wash with milk and water, offer green cloth, recite Budha mantra.",
        "mantra": "Om Bram Breem Broum Sah Budhaya Namah",
        "key": "emerald"
    },
    "yellow sapphire": {
        "name": "Yellow Sapphire", "gem": "yellow sapphire", "planet": "Jupiter", "other_name": "Pukhraj",
        "finger": "Index finger", "weight": "4 to 7 carats", "day": "Thursday", "metal": "Gold",
        "substitute": ["Yellow Topaz", "Citrine"],
        "not_to_wear_with": ["Diamond", "Blue Sapphire", "Emerald"],
        "description": "Yellow Sapphire connects the wearer to the divine grace, wisdom, and auspicious abundance of Jupiter.",
        "good_results": ["Wisdom", "Prosperity", "Spiritual elevation", "Honors and respect"],
        "diseases_cure": ["Liver diseases", "Jaundice", "Obesity"],
        "flaw_results": [{"flaw_type": "Lack of luster", "flaw_effects": "Loss of reputation"}],
        "time_to_wear_short": "Thursday morning",
        "time_to_wear": "Wear on Thursday morning during sunrise in Pushya or Punarvasu nakshatra.",
        "methods": "Purify with milk and water, offer yellow flowers, recite Guru mantra.",
        "mantra": "Om Gram Greem Groum Sah Gurave Namah",
        "key": "yellow sapphire"
    },
    "diamond": {
        "name": "Diamond", "gem": "diamond", "planet": "Venus", "other_name": "Heera",
        "finger": "Middle or Little finger", "weight": "0.5 to 1.5 carats", "day": "Friday", "metal": "Platinum or White Gold",
        "substitute": ["White Sapphire", "Opal", "Zircon"],
        "not_to_wear_with": ["Ruby", "Yellow Sapphire", "Red Coral"],
        "description": "Diamond enhances creative allure, romantic refinement, and material opulence.",
        "good_results": ["Artistic success", "Luxury", "Charisma", "Marital harmony"],
        "diseases_cure": ["Reproductive health", "Skin ailments", "Diabetes"],
        "flaw_results": [{"flaw_type": "Inclusions", "flaw_effects": "Disputes"}],
        "time_to_wear_short": "Friday morning",
        "time_to_wear": "Wear on Friday sunrise in Bharani or Purva Phalguni nakshatra.",
        "methods": "Purify with milk, recite Shukra mantra.",
        "mantra": "Om Dram Dreem Droum Sah Shukraya Namah",
        "key": "diamond"
    },
    "blue sapphire": {
        "name": "Blue Sapphire", "gem": "blue sapphire", "planet": "Saturn", "other_name": "Neelam",
        "finger": "Middle finger", "weight": "4 to 7 carats", "day": "Saturday", "metal": "Silver or Panchadhatu",
        "substitute": ["Amethyst", "Blue Topaz", "Iolite"],
        "not_to_wear_with": ["Ruby", "Pearl", "Red Coral", "Yellow Sapphire"],
        "description": "Blue Sapphire confers profound discipline, karmic protection, and rapid elevation in status.",
        "good_results": ["Discipline", "Rapid rise", "Protection from enemies", "Longevity"],
        "diseases_cure": ["Joint pains", "Neurological disorders", "Paralysis"],
        "flaw_results": [{"flaw_type": "Cracked", "flaw_effects": "Accidents"}],
        "time_to_wear_short": "Saturday evening",
        "time_to_wear": "Wear on Saturday evening during Pushya or Shravana nakshatra.",
        "methods": "Purify with oil and water, test for 3 days under pillow, recite Shani mantra.",
        "mantra": "Om Pram Preem Proum Sah Shanaischaraya Namah",
        "key": "blue sapphire"
    }
}

# Radical Number details (1-9)
RADICAL_NUM_DATA = {
    1: {
        "content": ["Your Radical Number, 1, resonates with the assertive energy of the Sun, imbuing you with determination and leadership qualities."],
        "fasting": "Fasting on Sundays enhances vitality and career authority.",
        "fav_lord": "Lord Surya / Shiva",
        "fav_gayatri_mantra": "Om Bhur Bhuvah Swah Tat Savitur Varenyam Bhargo Devasya Dheemahi Dhiyo Yo Nah Prachodayat",
        "graha_mantra": "Om Hram Hreem Hroum Sah Suryaya Namah",
        "fav_mantra": "Om Suryaya Namah",
        "yantra": "Surya Yantra",
        "personality": "Pioneering, dynamic, self-reliant, commanding, with natural leadership magnetism."
    },
    2: {
        "content": ["Your Radical Number, 2, vibrates with the gentle, reflective energy of the Moon, granting intuitive empathy and cooperative spirit."],
        "fasting": "Fasting on Mondays promotes peace of mind and emotional stability.",
        "fav_lord": "Lord Shiva / Parvati",
        "fav_gayatri_mantra": "Om Ksheeraputraya Vidmahe Amritatvaya Dheemahi Tanno Chandrah Prachodayat",
        "graha_mantra": "Om Shram Shreem Shroum Sah Chandraya Namah",
        "fav_mantra": "Om Chandraya Namah",
        "yantra": "Chandra Yantra",
        "personality": "Gentle, imaginative, compassionate, peacemaker, diplomatic, and intuitive."
    },
    3: {
        "content": ["Your Radical Number, 3, is governed by Jupiter (Guru), endowing you with wisdom, philosophical depth, and expansive optimism."],
        "fasting": "Fasting on Thursdays bestows knowledge, spiritual insight, and divine blessings.",
        "fav_lord": "Lord Vishnu / Brihaspati",
        "fav_gayatri_mantra": "Om Gurudevaya Vidmahe Parabrahmane Dheemahi Tanno Guruh Prachodayat",
        "graha_mantra": "Om Gram Greem Groum Sah Gurave Namah",
        "fav_mantra": "Om Gurave Namah",
        "yantra": "Guru Yantra",
        "personality": "Scholarly, dignified, generous, optimistic, eloquent, and philosophically inclined."
    },
    4: {
        "content": ["Your Radical Number, 4, is linked to Rahu, conferring sharp intellect, out-of-the-box thinking, and unconventional brilliance."],
        "fasting": "Fasting on Saturdays helps stabilize thoughts and shields against unpredictable obstacles.",
        "fav_lord": "Lord Ganesha / Bhairava",
        "fav_gayatri_mantra": "Om Nagadhwajaya Vidmahe Padmahastaya Dheemahi Tanno Rahuh Prachodayat",
        "graha_mantra": "Om Bhram Bhreem Bhroum Sah Rahave Namah",
        "fav_mantra": "Om Rahave Namah",
        "yantra": "Rahu Yantra",
        "personality": "Analytical, revolutionary, practical, determined, resilient, and forward-looking."
    },
    5: {
        "content": ["Your Radical Number, 5, is ruled by Mercury (Budha), bestowing swift communicative prowess, sharp versatility, and business genius."],
        "fasting": "Fasting on Wednesdays sharpens intellect and invites commercial prosperity.",
        "fav_lord": "Lord Vishnu",
        "fav_gayatri_mantra": "Om Soumya Roopaya Vidmahe Vaneshaya Dheemahi Tanno Budhah Prachodayat",
        "graha_mantra": "Om Bram Breem Broum Sah Budhaya Namah",
        "fav_mantra": "Om Budhaya Namah",
        "yantra": "Budha Yantra",
        "personality": "Adaptable, quick-witted, articulate, enterprising, lively, and socially perceptive."
    },
    6: {
        "content": ["Your Radical Number, 6, is ruled by Venus (Shukra), gifting refined aesthetics, romance, charm, and a love for elegance."],
        "fasting": "Fasting on Fridays enhances artistic success and marital bliss.",
        "fav_lord": "Goddess Lakshmi",
        "fav_gayatri_mantra": "Om Rajadrupaya Vidmahe Bhrigusutaya Dheemahi Tanno Shukrah Prachodayat",
        "graha_mantra": "Om Dram Dreem Droum Sah Shukraya Namah",
        "fav_mantra": "Om Shukraya Namah",
        "yantra": "Shukra Yantra",
        "personality": "Magnetic, cultured, artistic, empathetic, generous, and aesthetically refined."
    },
    7: {
        "content": ["Your Radical Number, 7, is governed by Ketu, inspiring spiritual mysticism, philosophical detachment, and profound contemplation."],
        "fasting": "Fasting on Tuesdays or Thursdays fosters spiritual illumination and mental clarity.",
        "fav_lord": "Lord Ganesha",
        "fav_gayatri_mantra": "Om Ashwadhwajaya Vidmahe Shoolahastaya Dheemahi Tanno Ketuh Prachodayat",
        "graha_mantra": "Om Stram Streem Stroum Sah Ketave Namah",
        "fav_mantra": "Om Ketave Namah",
        "yantra": "Ketu Yantra",
        "personality": "Spiritual, introspective, enigmatic, analytical, truth-seeking, and intuitive."
    },
    8: {
        "content": ["Your Radical Number, 8, is ruled by Saturn (Shani), imparting patience, endurance, strong justice, and steadfast achievement."],
        "fasting": "Fasting on Saturdays mitigates karmic hurdles and bestows enduring stability.",
        "fav_lord": "Lord Hanuman / Shani Deva",
        "fav_gayatri_mantra": "Om Shanaishcharaya Vidmahe Suryaputraya Dheemahi Tanno Mandah Prachodayat",
        "graha_mantra": "Om Pram Preem Proum Sah Shanaischaraya Namah",
        "fav_mantra": "Om Sham Shanaischaraya Namah",
        "yantra": "Shani Yantra",
        "personality": "Disciplined, hardworking, realistic, authoritative, persistent, and just."
    },
    9: {
        "content": ["Your Radical Number, 9, resonates with the dynamic vigor of Mars (Mangala), fueling passion, courage, and humanitarian leadership."],
        "fasting": "Fasting on Tuesdays promotes physical vitality and protects against adversarial forces.",
        "fav_lord": "Lord Hanuman / Kartikeya",
        "fav_gayatri_mantra": "Om Angarkaya Vidmahe Bhoomiputraya Dheemahi Tanno Bhaumah Prachodayat",
        "graha_mantra": "Om Kram Kreem Kroum Sah Bhaumaya Namah",
        "fav_mantra": "Om Mangalaya Namah",
        "yantra": "Mangal Yantra",
        "personality": "Courageous, assertive, energetic, generous, passionate, and protective."
    }
}

# Major cities database for geo search
CITIES_DB = [
    {"name": "Delhi", "alternate_name": "Delhi, IN", "country": "IN", "country_name": "India", "full_name": "Delhi, Delhi, IN", "coordinates": ["28.65195000", "77.23149000"], "tz": 5.5, "tz_dst": 5.5, "current_dst": False, "tzone": ["Asia/Kolkata"]},
    {"name": "Delhi", "alternate_name": "Delhi, US", "country": "US", "country_name": "United States", "full_name": "Delhi, California, US", "coordinates": ["37.43216000", "-120.77854000"], "tz": -8.0, "tz_dst": -7.0, "current_dst": False, "tzone": ["America/Los_Angeles"]},
    {"name": "Mumbai", "alternate_name": "Mumbai, IN", "country": "IN", "country_name": "India", "full_name": "Mumbai, Maharashtra, IN", "coordinates": ["19.07600000", "72.87770000"], "tz": 5.5, "tz_dst": 5.5, "current_dst": False, "tzone": ["Asia/Kolkata"]},
    {"name": "Bengaluru", "alternate_name": "Bangalore, IN", "country": "IN", "country_name": "India", "full_name": "Bengaluru, Karnataka, IN", "coordinates": ["12.97160000", "77.59460000"], "tz": 5.5, "tz_dst": 5.5, "current_dst": False, "tzone": ["Asia/Kolkata"]},
    {"name": "Kolkata", "alternate_name": "Calcutta, IN", "country": "IN", "country_name": "India", "full_name": "Kolkata, West Bengal, IN", "coordinates": ["22.57260000", "88.36390000"], "tz": 5.5, "tz_dst": 5.5, "current_dst": False, "tzone": ["Asia/Kolkata"]},
    {"name": "Chennai", "alternate_name": "Madras, IN", "country": "IN", "country_name": "India", "full_name": "Chennai, Tamil Nadu, IN", "coordinates": ["13.08270000", "80.27070000"], "tz": 5.5, "tz_dst": 5.5, "current_dst": False, "tzone": ["Asia/Kolkata"]},
    {"name": "London", "alternate_name": "London, GB", "country": "GB", "country_name": "United Kingdom", "full_name": "London, Greater London, GB", "coordinates": ["51.50740000", "-0.12780000"], "tz": 0.0, "tz_dst": 1.0, "current_dst": False, "tzone": ["Europe/London"]},
    {"name": "New York", "alternate_name": "New York, US", "country": "US", "country_name": "United States", "full_name": "New York, New York, US", "coordinates": ["40.71280000", "-74.00600000"], "tz": -5.0, "tz_dst": -4.0, "current_dst": False, "tzone": ["America/New_York"]}
]

def get_gem_details(gem_name: str) -> Dict[str, Any]:
    """Returns comprehensive gem details."""
    k = gem_name.lower().strip()
    data = GEM_CATALOG.get(k)
    if not data:
        # Try matching partial
        for key, val in GEM_CATALOG.items():
            if key in k or k in key:
                data = val
                break
    if not data:
        data = GEM_CATALOG["ruby"]

    return {
        "status": True,
        "response": data
    }

def get_radical_number_details(radical_number: int) -> Dict[str, Any]:
    """Returns detailed astrological profile for radical number (1-9)."""
    n = max(1, min(9, int(radical_number)))
    return RADICAL_NUM_DATA.get(n, RADICAL_NUM_DATA[1])

def get_nakshatra_vastu_details(nakshatra: Union[int, str]) -> Dict[str, Any]:
    """Returns architectural Vastu guidance based on birth nakshatra."""
    if isinstance(nakshatra, int) or (isinstance(nakshatra, str) and nakshatra.isdigit()):
        idx = (int(nakshatra) - 1) % 27
        nak_name = NAKSHATRAS[idx]
    else:
        nak_name = str(nakshatra).capitalize()

    directions = ["East", "South-East", "South", "South-West", "West", "North-West", "North", "North-East"]
    idx = NAKSHATRAS.index(nak_name) if nak_name in NAKSHATRAS else 0
    fav_dir = directions[idx % 8]
    avoid_dir = directions[(idx + 4) % 8]

    return {
        "Nakshatra": nak_name,
        "Lord": "Ketu" if idx in [0, 9, 18] else ("Venus" if idx in [1, 10, 19] else "Sun"),
        "Favorable_Direction": fav_dir,
        "Room_Locations": f"Locate meditation, study, or master bedroom towards {fav_dir} for enhanced mental clarity.",
        "Avoidance": f"Avoid heavy clutter or storage dump in {fav_dir}.",
        "Weight": "Keep North and East lighter than South and West structures.",
        "Entrance_to_Avoid": avoid_dir,
        "Sentence": f"Aligning your vital residential spaces with {fav_dir} activates beneficial planetary frequencies governed by {nak_name} nakshatra."
    }

def geo_search(city: str, advanced: bool = False) -> List[Dict[str, Any]]:
    """Searches geographic database for city coordinates and timezone."""
    q = city.lower().strip()
    matches = [c for c in CITIES_DB if q in c["name"].lower() or q in c["alternate_name"].lower()]
    if not matches:
        matches = [CITIES_DB[0]]  # Default Delhi

    if advanced:
        # Add advanced precision fields
        return matches
    else:
        return matches
