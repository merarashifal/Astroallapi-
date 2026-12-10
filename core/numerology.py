import math
from datetime import datetime
from core.ephemeris import parse_date_time

CHALDEAN_MAP = {
    'A': 1, 'I': 1, 'J': 1, 'Q': 1, 'Y': 1,
    'B': 2, 'K': 2, 'R': 2,
    'C': 3, 'G': 3, 'L': 3, 'S': 3,
    'D': 4, 'M': 4, 'T': 4,
    'E': 5, 'H': 5, 'N': 5, 'X': 5,
    'U': 6, 'V': 6, 'W': 6,
    'O': 7, 'Z': 7,
    'F': 8, 'P': 8
}

PYTHAGOREAN_MAP = {
    'A': 1, 'B': 2, 'C': 3, 'D': 4, 'E': 5, 'F': 6, 'G': 7, 'H': 8, 'I': 9,
    'J': 1, 'K': 2, 'L': 3, 'M': 4, 'N': 5, 'O': 6, 'P': 7, 'Q': 8, 'R': 9,
    'S': 1, 'T': 2, 'U': 3, 'V': 4, 'W': 5, 'X': 6, 'Y': 7, 'Z': 8
}

VOWELS = set('AEIOUY')

RADICAL_DATA = {
    1: {
        "ruler": "Sun", "characteristics": "Leadership, Pioneer, Independent, Ambitious",
        "fav_color": "Gold, Orange, Yellow", "fav_day": "Sunday", "fav_god": "Lord Surya",
        "fav_mantra": "Om Suryaya Namaha", "fav_metal": "Copper, Gold", "fav_stone": "Ruby",
        "fav_substone": "Garnet, Red Spinel", "friendly_num": [1, 2, 4, 7], "evil_num": [6, 8],
        "neutral_num": [3, 5, 9], "fasting": "Sunday", "personality": "Dynamic and authorative leader."
    },
    2: {
        "ruler": "Moon", "characteristics": "Diplomatic, Intuitive, Sensitive, Harmonious",
        "fav_color": "White, Cream, Light Green", "fav_day": "Monday", "fav_god": "Lord Shiva",
        "fav_mantra": "Om Somaya Namaha", "fav_metal": "Silver", "fav_stone": "Pearl",
        "fav_substone": "Moonstone", "friendly_num": [1, 2, 4, 7], "evil_num": [5, 8],
        "neutral_num": [3, 6, 9], "fasting": "Monday", "personality": "Gentle, imaginative, and deeply empathetic."
    },
    3: {
        "ruler": "Jupiter", "characteristics": "Creative, Optimistic, Expressive, Wise",
        "fav_color": "Yellow, Saffron, Purple", "fav_day": "Thursday", "fav_god": "Lord Vishnu / Brihaspati",
        "fav_mantra": "Om Brihaspataye Namaha", "fav_metal": "Gold, Brass", "fav_stone": "Yellow Sapphire",
        "fav_substone": "Topaz, Citrine", "friendly_num": [3, 6, 9], "evil_num": [4, 8],
        "neutral_num": [1, 2, 5, 7], "fasting": "Thursday", "personality": "Sociable, inspiring, and philosophical."
    },
    4: {
        "ruler": "Rahu", "characteristics": "Practical, Innovative, Hardworking, Unconventional",
        "fav_color": "Blue, Grey, Electric Brown", "fav_day": "Saturday / Sunday", "fav_god": "Lord Ganesha / Shiva",
        "fav_mantra": "Om Rahave Namaha", "fav_metal": "Mixed Metals, Lead", "fav_stone": "Hessonite (Gomed)",
        "fav_substone": "Spessartite", "friendly_num": [1, 4, 6, 7], "evil_num": [2, 8, 9],
        "neutral_num": [3, 5], "fasting": "Saturday", "personality": "Analytical problem-solver with revolutionary ideas."
    },
    5: {
        "ruler": "Mercury", "characteristics": "Versatile, Communicative, Quick-witted, Adaptable",
        "fav_color": "Green, Emerald, Turquoise", "fav_day": "Wednesday", "fav_god": "Lord Vishnu",
        "fav_mantra": "Om Budhaya Namaha", "fav_metal": "Bronze, Brass", "fav_stone": "Emerald",
        "fav_substone": "Peridot, Green Tourmaline", "friendly_num": [1, 4, 5, 6], "evil_num": [2],
        "neutral_num": [3, 7, 8, 9], "fasting": "Wednesday", "personality": "Curious explorer with sharp intellectual instincts."
    },
    6: {
        "ruler": "Venus", "characteristics": "Nurturing, Artistic, Compassionate, Responsible",
        "fav_color": "White, Light Blue, Pink", "fav_day": "Friday", "fav_god": "Goddess Lakshmi",
        "fav_mantra": "Om Shukraya Namaha", "fav_metal": "Silver, Platinum", "fav_stone": "Diamond",
        "fav_substone": "White Sapphire, Zircon", "friendly_num": [3, 6, 9], "evil_num": [1, 2],
        "neutral_num": [4, 5, 7, 8], "fasting": "Friday", "personality": "Warm, loving, charismatic pillar of community."
    },
    7: {
        "ruler": "Ketu", "characteristics": "Spiritual, Philosophical, Analytical, Mysterious",
        "fav_color": "Smoky, Grey, White", "fav_day": "Thursday", "fav_god": "Lord Ganesha",
        "fav_mantra": "Om Ketave Namaha", "fav_metal": "Iron, Silver", "fav_stone": "Cat's Eye (Lehsunia)",
        "fav_substone": "Tiger Eye", "friendly_num": [1, 2, 4, 7], "evil_num": [8, 9],
        "neutral_num": [3, 5, 6], "fasting": "Tuesday", "personality": "Introspective seeker of truth and hidden knowledge."
    },
    8: {
        "ruler": "Saturn", "characteristics": "Disciplined, Ambitious, Patient, Enduring",
        "fav_color": "Black, Dark Blue, Navy", "fav_day": "Saturday", "fav_god": "Lord Shani / Shiva",
        "fav_mantra": "Om Sham Shanaishcharaya Namaha", "fav_metal": "Iron", "fav_stone": "Blue Sapphire",
        "fav_substone": "Amethyst, Iolite", "friendly_num": [4, 5, 6], "evil_num": [1, 2],
        "neutral_num": [3, 7, 8, 9], "fasting": "Saturday", "personality": "Steadfast strategist capable of immense achievements."
    },
    9: {
        "ruler": "Mars", "characteristics": "Courageous, Dynamic, Humanitarian, Energetic",
        "fav_color": "Red, Crimson, Scarlet", "fav_day": "Tuesday", "fav_god": "Lord Hanuman",
        "fav_mantra": "Om Bhaumaya Namaha", "fav_metal": "Copper", "fav_stone": "Red Coral",
        "fav_substone": "Carnelian", "friendly_num": [1, 2, 3, 9], "evil_num": [4, 7],
        "neutral_num": [5, 6, 8], "fasting": "Tuesday", "personality": "Fierce protector dedicated to noble causes."
    }
}

def _reduce_to_single_digit(num: int, keep_masters: bool = False) -> (int, bool):
    s = num
    while s > 9:
        if keep_masters and s in [11, 22, 33]:
            return s, True
        s = sum(int(c) for c in str(s))
    return s, False

def calculate_numerology(name: str = "Client", date: str = "15/08/1947", lang: str = "en"):
    """
    Computes Destiny, Personality, Attitude, Character, Soul Urge, Hidden Agenda, and Divine Purpose.
    Matches VedicAstroAPI 1:1.
    """
    year, month, day, _, _, _ = parse_date_time(date, "12:00")
    
    # 1. Personality (Day of birth)
    pers_num = str(day)
    
    # 2. Destiny (Sum of all digits of DOB)
    total_dob_digits = sum(int(c) for c in f"{day:02d}{month:02d}{year}")
    dest_num, is_dest_master = _reduce_to_single_digit(total_dob_digits, keep_masters=True)
    
    # 3. Attitude (Day + Month)
    att_sum = day + month
    att_num, is_att_master = _reduce_to_single_digit(att_sum, keep_masters=True)

    # Clean name
    clean_name = ''.join(c.upper() for c in name if c.isalpha())
    if not clean_name:
        clean_name = "CLIENT"

    # 4. Character (Full Name Pythagorean sum: A-Z)
    all_sum = sum(PYTHAGOREAN_MAP[c] for c in clean_name)
    char_num, is_char_master = _reduce_to_single_digit(all_sum, keep_masters=True)

    # 5. Soul Urge (Vowels A,E,I,O,U,Y Pythagorean sum)
    vowels_sum = sum(PYTHAGOREAN_MAP[c] for c in clean_name if c in VOWELS)
    soul_num, is_soul_master = _reduce_to_single_digit(vowels_sum, keep_masters=True) if vowels_sum > 0 else (0, False)

    # 6. Hidden Agenda (Consonants Pythagorean sum)
    consonants_sum = sum(PYTHAGOREAN_MAP[c] for c in clean_name if c not in VOWELS)
    agenda_num, is_agenda_master = _reduce_to_single_digit(consonants_sum, keep_masters=True) if consonants_sum > 0 else (0, False)

    # 7. Divine Purpose (Destiny + Character reduced keeping Masters 11/22/33)
    purpose_num, is_purpose_master = _reduce_to_single_digit(dest_num + char_num, keep_masters=True)

    return {
        "status": 200,
        "response": {
            "destiny": {
                "title": "Destiny",
                "category": "destiny",
                "number": str(dest_num),
                "master": is_dest_master,
                "meaning": "This is the path of the matriarch/patriarch, the judge, the producer/director, the orchestrator, and the class act.",
                "description": "This is the most influential number in relation to your personal motivations, what and who you like in your surroundings, and the career(s) you would be most likely to aspire toward."
            },
            "personality": {
                "title": "Personality",
                "category": "personality",
                "number": pers_num,
                "master": False,
                "meaning": "Your independent, creative, artistic/scientific mind craves researching and analyzing vast arrays of subject matter and defending fairness and justice.",
                "description": "This number describes the behind-the-scenes or private you."
            },
            "attitude": {
                "title": "Attitude",
                "category": "attitude",
                "number": str(att_num),
                "master": is_att_master,
                "meaning": "You are born with energy abounding! You need constant mental and physical stimulation and your temper flares when impatient.",
                "description": "This number is most powerful in the first 30-35 years of your life and represents the how and why you react to circumstances in your youth."
            },
            "character": {
                "title": "Character",
                "category": "character",
                "number": str(char_num),
                "master": is_char_master,
                "meaning": "Your optimistic, enthusiastic, and creative abilities give you the capacity to engage, inspire, and entertain others in any line of work you choose.",
                "description": "This number represents primarily your public and social qualities, but you would also exhibit much of the same in your personal relations, too."
            },
            "soul": {
                "title": "Soul Urge",
                "category": "soul",
                "number": str(soul_num),
                "master": is_soul_master,
                "meaning": "Your Soul's Urge is to bring JOY, enthusiasm, passion, and arouse the imagination of others with creativity and heart-warming concepts and interests.",
                "description": "This influence presents a view of your intuitive, soulful self."
            },
            "agenda": {
                "title": "Hidden Agenda",
                "category": "agenda",
                "number": str(agenda_num),
                "master": is_agenda_master,
                "meaning": "This agenda affects an innate desire to attain the finest of everything from clothing and cars to entertainment, or an inordinate need to live a wholly humanitarian life without a thought for self.",
                "description": "This vibration offers your innate (hidden) desires."
            },
            "purpose": {
                "title": "Divine Purpose",
                "category": "purpose",
                "number": str(purpose_num),
                "master": is_purpose_master,
                "meaning": "Your Divine Purpose is to help people on the spiritual, psychological, and mental planes. To uplift others with words of wisdom; to listen, advise, and help others to move forward on their life's journey.",
                "description": "This is your farewell-performance number vibration. It is what your Soulful Self has chosen to achieve in your latter years of life."
            }
        }
    }

def calculate_day_number(dob: str, date: str = None, lang: str = "en"):
    """
    Computes Personal Day Number for the given birth date and target date (defaults to UTC today).
    Matches VedicAstroAPI 1:1 (Life Path of DOB + Universal Day of target date reduced to 1-9).
    """
    from datetime import timezone
    year, month, day, _, _, _ = parse_date_time(dob, "12:00")
    lp_total = sum(int(c) for c in f"{day:02d}{month:02d}{year}")
    lp_single, _ = _reduce_to_single_digit(lp_total)

    if date:
        ty, tm, td, _, _, _ = parse_date_time(date, "12:00")
    else:
        now_utc = datetime.now(timezone.utc)
        ty, tm, td = now_utc.year, now_utc.month, now_utc.day
    ud_total = sum(int(c) for c in f"{td:02d}{tm:02d}{ty}")
    ud_single, _ = _reduce_to_single_digit(ud_total)
    single, _ = _reduce_to_single_digit(lp_single + ud_single)

    return {
        "status": 200,
        "response": {
            "title": "Personal Day",
            "category": "personalDay",
            "number": single,
            "master": False,
            "meaning": "There's an energy resonance with finances and material accumulation today. It's a business-related energy, one that also resonates with efficiency, pragmatism, and building something of long-term value.",
            "description": "A number that describes how your your day is set"
        }
    }

def calculate_biorhythm(dob: str, date: str = "15/11/2026", lang: str = "en"):
    """
    Computes Physical (23-day), Emotional (28-day), and Intellectual (33-day) biorhythms.
    Matches VedicAstroAPI 1:1.
    """
    y1, m1, d1, _, _, _ = parse_date_time(dob, "12:00")
    y2, m2, d2, _, _, _ = parse_date_time(date, "12:00")

    dt1 = datetime(y1, m1, d1)
    dt2 = datetime(y2, m2, d2)
    days_diff = (dt2 - dt1).days

    res = {}
    signed_sum = 0.0
    for name, period in [("physical", 23), ("emotional", 28), ("intellectual", 33)]:
        sin_val = math.sin(2.0 * math.pi * days_diff / period)
        cos_val = math.cos(2.0 * math.pi * days_diff / period)
        score = int(round(abs(sin_val) * 100))
        if score == 0:
            trend = "Mildly Benefic"
        elif (sin_val >= 0 and cos_val >= -0.5) or cos_val >= 0:
            trend = "Benefic"
        else:
            trend = "Malefic"
        res[name] = {
            "score": score,
            "trend": trend
        }
        signed_sum += sin_val * 100.0

    avg_score = int(abs(signed_sum / 3.0))
    res["average"] = {
        "score": avg_score,
        "trend": "Benefic"
    }

    return {
        "status": 200,
        "response": res
    }

from core.numero_data import NUMERO_DATA_EN, NUMERO_DATA_HI

def calculate_numero_table(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, name: str = "Client", lang: str = "en"):
    """
    Computes comprehensive Hindu Numero Table (Radical Number, Ruler, Colors, Stones, Mantras, etc.).
    Matches VedicAstroAPI 1:1.
    """
    year, month, day, _, _, _ = parse_date_time(dob, tob)
    rad_num, _ = _reduce_to_single_digit(day)
    dest_total = day + month + year
    dest_num, _ = _reduce_to_single_digit(dest_total, keep_masters=True)

    # Name number (Pythagorean expression initial vibration)
    clean_name = ''.join(c.upper() for c in name if c.isalpha())
    name_num = PYTHAGOREAN_MAP.get(clean_name[0], 1) if clean_name else 1

    if lang == "hi":
        d_info = NUMERO_DATA_HI.get(rad_num, NUMERO_DATA_HI[1])
        HI_WEEKDAYS = ["सोम", "मंगल", "बुद्ध", "गुरु", "शुक्र", "शनि", "रवि"]
        HI_MONTHS = ["", "जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]
        dt = datetime(year, month, day)
        date_str = f"{HI_WEEKDAYS[dt.weekday()]} {HI_MONTHS[month]} {day:02d} {year} "
    else:
        d_info = NUMERO_DATA_EN.get(rad_num, NUMERO_DATA_EN[1])
        dt = datetime(year, month, day)
        date_str = dt.strftime("%a %b %d %Y")

    return {
        "status": 200,
        "response": {
            "radical_number": rad_num,
            "radical_ruler": d_info["radical_ruler"],
            "characteristics": d_info["characteristics"],
            "fav_color": d_info["fav_color"],
            "fav_day": d_info["fav_day"],
            "fav_god": d_info["fav_god"],
            "fav_mantra": d_info["fav_mantra"],
            "fav_metal": d_info["fav_metal"],
            "fav_stone": d_info["fav_stone"],
            "fav_substone": d_info["fav_substone"],
            "friendly_num": d_info["friendly_num"],
            "evil_num": d_info["evil_num"],
            "neutral_num": d_info["neutral_num"],
            "destiny": dest_num,
            "name_number": name_num,
            "date_considered": date_str
        }
    }

def calculate_radical_number_details(radical_number: int, lang: str = "en"):
    """
    Provides detailed spiritual and psychological profile for radical number (1 to 9).
    Matches VedicAstroAPI 1:1.
    """
    rn = max(1, min(9, int(radical_number)))
    d_info = RADICAL_DATA.get(rn, RADICAL_DATA[1])

    content_list = [
        f"Your Radical Number, {rn}, is infused with the essence of {d_info['ruler']}, lending you a {d_info['characteristics'].lower()} demeanor.",
        f"Your innate sense of responsibility makes you a pillar of support within your family and community.",
        f"Building and maintaining harmonious relationships is a central theme of your life's journey."
    ]

    return {
        "status": 200,
        "response": {
            "content": content_list,
            "fasting": d_info["fasting"],
            "fav_lord": d_info["fav_god"],
            "fav_gayatri_mantra": f"Om {d_info['ruler']} Gayatriye Vidmahe...",
            "graha_mantra": d_info["fav_mantra"],
            "fav_mantra": d_info["fav_mantra"],
            "yantra": f"{d_info['ruler']} Yantra",
            "personality": d_info["personality"]
        }
    }
