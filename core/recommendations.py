from core.planets import calculate_planet_details

GEM_DATABASE = {
    "Sun": {
        "name": "Ruby",
        "gem": "ruby",
        "other_name": "Manikya",
        "planet": "Sun",
        "description": "Ruby (Manikya) is the gem of the Sun, the king of all planets. It bestows vitality, leadership, executive power, high social standing, and self-confidence. A natural unheated ruby with fine pigeon-blood hue radiates solar prana.",
        "good_results": ["Vitality", "Leadership", "Government Favor", "Fame & Honor", "Confidence"],
        "diseases_cure": ["Heart problems", "Low blood pressure", "Eye ailments", "Lack of energy"],
        "finger": "Ring finger",
        "weight": "3 to 5 carat",
        "day": "Sunday",
        "metal": "Gold/Copper",
        "substitute": ["Red Garnet", "Red Spinel", "Star Ruby"],
        "not_to_wear_with": ["Blue Sapphire", "Diamond", "Gomedhaka"],
        "time_to_wear_short": "Sunday morning at sunrise",
        "time_to_wear": "Wear on Sunday morning during Shukla Paksha within one hour after sunrise, reciting the Surya Gayatri mantra.",
        "methods": "Wash with raw cow milk and Gangajal, place in copper plate, chant Surya Mantra 108 times and wear on ring finger.",
        "mantra": "Om Hram Hreem Hroum Sah Suryaya Namah",
        "key": "ruby"
    },
    "Moon": {
        "name": "Pearl",
        "gem": "pearl",
        "other_name": "Moti",
        "planet": "Moon",
        "description": "Pearl (Moti) is the natural organic gem of the Moon. It cools the mind, calms emotions, eliminates stress and depression, and nurtures inner peace, creativity, and maternal affection.",
        "good_results": ["Mental Peace", "Emotional Balance", "Creativity", "Memory Retention", "Family Harmony"],
        "diseases_cure": ["Insomnia", "Anxiety", "Depression", "Digestive and water retention issues"],
        "finger": "Little finger",
        "weight": "4 to 6 carat",
        "day": "Monday",
        "metal": "Silver",
        "substitute": ["Moonstone", "White Agate"],
        "not_to_wear_with": ["Blue Sapphire", "Gomedhaka", "Cat's Eye"],
        "time_to_wear_short": "Monday morning at sunrise",
        "time_to_wear": "Wear on Monday morning during Shukla Paksha in silver ring on the little finger.",
        "methods": "Purify with milk and Gangajal, offer white flowers, chant Chandra mantra 108 times and wear.",
        "mantra": "Om Shram Shreem Shroum Sah Chandraya Namah",
        "key": "pearl"
    },
    "Mars": {
        "name": "Red Coral",
        "gem": "red_coral",
        "other_name": "Moonga",
        "planet": "Mars",
        "description": "Red Coral (Moonga) represents Mangal (Mars), the celestial commander. It infuses physical stamina, courage, rapid decision-making ability, athletic prowess, and victory over adversaries.",
        "good_results": ["Courage", "Physical Stamina", "Land & Property Success", "Overcoming Debts", "Administrative Power"],
        "diseases_cure": ["Blood disorders", "Bone marrow deficiency", "Muscular weakness", "Lack of drive"],
        "finger": "Ring finger",
        "weight": "5 to 8 carat",
        "day": "Tuesday",
        "metal": "Gold/Copper",
        "substitute": ["Carnelian", "Red Agate"],
        "not_to_wear_with": ["Emerald", "Blue Sapphire", "Diamond"],
        "time_to_wear_short": "Tuesday morning at sunrise",
        "time_to_wear": "Wear on Tuesday morning within 2 hours of sunrise during Shukla Paksha.",
        "methods": "Immerse in Gangajal, chant Mangal Gayatri 108 times and wear on the ring finger.",
        "mantra": "Om Kram Kreem Kroum Sah Bhaumaya Namah",
        "key": "red_coral"
    },
    "Mercury": {
        "name": "Emerald",
        "gem": "emerald",
        "other_name": "Panna",
        "planet": "Mercury",
        "description": "Emerald (Panna) is the brilliant green gem of Mercury (Budha), the lord of intellect, commerce, accounting, logic, speech, and communication. It sharpens intellect and business acumen.",
        "good_results": ["Sharp Intellect", "Business Growth", "Eloquence in Speech", "Analytical Skills", "Academic Excellence"],
        "diseases_cure": ["Nervous disorders", "Stammering", "Respiratory allergies", "Mental fatigue"],
        "finger": "Little finger",
        "weight": "3 to 5 carat",
        "day": "Wednesday",
        "metal": "Gold/Bronze",
        "substitute": ["Green Tourmaline", "Peridot"],
        "not_to_wear_with": ["Red Coral", "Pearl", "Yellow Sapphire"],
        "time_to_wear_short": "Wednesday morning at sunrise",
        "time_to_wear": "Wear on Wednesday morning after bathing during Shukla Paksha in Gold/Bronze on little finger.",
        "methods": "Clean with Gangajal and unboiled milk, chant Budha mantra 108 times and wear.",
        "mantra": "Om Bram Breem Broum Sah Budhaya Namah",
        "key": "emerald"
    },
    "Jupiter": {
        "name": "Yellow Sapphire",
        "gem": "yellow_sapphire",
        "other_name": "Pukhraj",
        "planet": "Jupiter",
        "description": "Yellow Sapphire (Pukhraj) embodies the divine grace of Brihaspati (Jupiter), the preceptor of the Gods. It brings higher wisdom, spiritual inclination, wealth, matrimonial happiness, and virtuous offspring.",
        "good_results": ["Spiritual Wisdom", "Wealth & Abundance", "Marital Bliss", "Healthy Offspring", "Professional Honor"],
        "diseases_cure": ["Liver problems", "Obesity", "Jaundice", "Circulatory sluggishness"],
        "finger": "Index finger",
        "weight": "3 to 5 carat",
        "day": "Thursday",
        "metal": "Gold",
        "substitute": ["Yellow Topaz", "Citrine"],
        "not_to_wear_with": ["Blue Sapphire", "Diamond", "Emerald"],
        "time_to_wear_short": "Thursday morning during sunrise",
        "time_to_wear": "Wear on Thursday morning during Shukla Paksha on index finger in gold ring.",
        "methods": "Wash with Gangajal, offer yellow flowers and turmeric, chant Guru mantra 108 times and wear.",
        "mantra": "Om Gram Greem Groum Sah Gurave Namah",
        "key": "yellow_sapphire"
    },
    "Venus": {
        "name": "Diamond",
        "gem": "diamond",
        "other_name": "Heera / White Zircon",
        "planet": "Venus",
        "description": "Diamond (Heera) or fine White Opal/Zircon channels the luxurious frequency of Shukra (Venus). It brings glamour, artistic talent, romantic fulfillment, marital charm, and luxury lifestyle.",
        "good_results": ["Artistic Success", "Luxury & Vehicles", "Charisma", "Marital Happiness", "Sensory Refinement"],
        "diseases_cure": ["Reproductive ailments", "Skin disorders", "Kidney and urinary issues"],
        "finger": "Middle or Little finger",
        "weight": "0.5 to 1.5 carat (Diamond) or 4 to 6 carat (Opal)",
        "day": "Friday",
        "metal": "Platinum/White Gold/Silver",
        "substitute": ["White Opal", "White Zircon"],
        "not_to_wear_with": ["Ruby", "Pearl", "Red Coral"],
        "time_to_wear_short": "Friday morning at sunrise",
        "time_to_wear": "Wear on Friday morning during Shukla Paksha on middle or little finger.",
        "methods": "Purify with milk and water, chant Shukra mantra 108 times and wear with devotion.",
        "mantra": "Om Dram Dreem Droum Sah Shukraya Namah",
        "key": "diamond"
    },
    "Saturn": {
        "name": "Blue Sapphire",
        "gem": "blue_sapphire",
        "other_name": "Neelam",
        "planet": "Saturn",
        "description": "Guided by the mighty planet Saturn, Blue Sapphire (Neelam), is one of the central gems within the Navratna (9 grahas). Associated with loyalty and clarity, these powerful gemstones are a key part of the corundum family where the name sapphire represents only the timeless midnight blue variety. Colored by the presence of titanium and iron, these elegant hues are most attractive when they come with velvety, slightly violetish blue hues.",
        "good_results": ["Creativity", "Awareness", "Political Success", "Stability in all aspects", "Prevents Financial losses"],
        "diseases_cure": ["Tensions", "Neurological disorders", "Perinnial diseases"],
        "finger": "Middle finger",
        "weight": "3 to 4 carat",
        "day": "Saturday",
        "metal": "Silver/Platinum",
        "substitute": ["Amethyst", "Iolite", "Blue Topaz"],
        "not_to_wear_with": ["Pearl", "Coral", "Ruby"],
        "time_to_wear_short": "On a Saturday, 2 hours after sunset",
        "time_to_wear": "The ring should be worn on a Saturday, More auspicious when any of the Saturn nakshatras are also on the horizon - Pushya, Anuradha & Uttara Bhadrapada. two hours before the sunset if not, on a Saturday morning on a Shukla paksha.",
        "methods": "The ring made of silver or platinum should hold the gem and should be kept in a copper bowl full of water on Saturday. It should be worn after pouring the water on the roots of a peepal tree continoously reciting the Shani mantra",
        "mantra": "Om Aim Hreem Shanecharaya Namah",
        "key": "blue_sapphire"
    },
    "Rahu": {
        "name": "Gomedhaka",
        "gem": "hessonite",
        "other_name": "Hessonite",
        "planet": "Rahu",
        "description": "Hessonite (Gomedhaka) is the honey-colored gemstone of Rahu. It shields against psychic attacks, unexpected reversals, legal hurdles, addiction, and grants rapid unconventional breakthroughs and political mastery.",
        "good_results": ["Protection from Illusions", "Political Mastery", "Foreign Travel Success", "Victory in Competition", "Sudden Wealth"],
        "diseases_cure": ["Skin allergies", "Mental confusion", "Phobias", "Undiagnosable illnesses"],
        "finger": "Middle finger",
        "weight": "4 to 6 carat",
        "day": "Saturday",
        "metal": "Silver",
        "substitute": ["Brown Tourmaline", "Spessartine Garnet"],
        "not_to_wear_with": ["Ruby", "Pearl", "Coral", "Yellow Sapphire"],
        "time_to_wear_short": "Saturday evening after sunset",
        "time_to_wear": "Wear on Saturday evening during Krishna Paksha or early morning Shukla Paksha.",
        "methods": "Clean with Gangajal, chant Rahu mantra 108 times and wear on middle finger.",
        "mantra": "Om Bhram Bhreem Bhroum Sah Rahave Namah",
        "key": "hessonite"
    },
    "Ketu": {
        "name": "Cat's Eye",
        "gem": "cats_eye",
        "other_name": "Lehsuniya",
        "planet": "Ketu",
        "description": "Chrysoberyl Cat's Eye (Lehsuniya) exhibits a distinct chatoyancy beam. Governed by Ketu, it gives spiritual detachment, psychic intuition, protection against hidden enemies, and unexpected windfall gains.",
        "good_results": ["Spiritual Liberation (Moksha)", "Psychic Intuition", "Protection from Hidden Enemies", "Windfall Gains", "Recovery from Loss"],
        "diseases_cure": ["Paralysis", "Nerve debility", "Skin infections", "Sudden trauma"],
        "finger": "Middle or Ring finger",
        "weight": "3 to 5 carat",
        "day": "Thursday/Tuesday",
        "metal": "Silver/Gold",
        "substitute": ["Tiger Eye", "Apatite Cat's Eye"],
        "not_to_wear_with": ["Ruby", "Pearl", "Emerald"],
        "time_to_wear_short": "Tuesday or Thursday midnight or early sunrise",
        "time_to_wear": "Wear on Tuesday or Thursday during Shukla Paksha.",
        "methods": "Purify with milk and water, chant Ketu mantra 108 times and wear.",
        "mantra": "Om Stram Streem Stroum Sah Ketave Namah",
        "key": "cats_eye"
    }
}

RUDRAKSHA_DATABASE = {
    "Sun": {
        "name": "Ek Mukhi Rudraksha",
        "mukhi_for_disease_cure": [1],
        "mukhi_for_money": [1, 12],
        "mukhi_description": "Ek Mukhi Rudraksha (1 Faced) is ruled by Sun and symbolizes pure consciousness, divine awareness, and supreme authority.",
        "bot_response": "You are recommended to wear 1 mukhi rudraksh for vitality and health. You can wear 1 and 12 mukhi rudraksh for authority, wealth & prosperity."
    },
    "Moon": {
        "name": "Do Mukhi Rudraksha",
        "mukhi_for_disease_cure": [2],
        "mukhi_for_money": [2, 16],
        "mukhi_description": "Do Mukhi Rudraksha (2 Faced) is ruled by Moon and symbolizes Ardhanarishvara, blessing the wearer with emotional balance and loving relationships.",
        "bot_response": "You are recommended to wear 2 mukhi rudraksh for emotional stability. You can wear 2 and 16 mukhi rudraksh for domestic bliss and prosperity."
    },
    "Mars": {
        "name": "Agni Rudraksha",
        "mukhi_for_disease_cure": [3],
        "mukhi_for_money": [3, 2],
        "mukhi_description": "Teen Mukhi Rudraksha (3 Faced) represents the energy of Agni (Fire) and is associated with revitalizing one’s life and providing freedom from past actions; it may benefit digestive health and bring comfort and vitality.",
        "bot_response": "You are recommended to wear 3 mukhi rudraksh for your health . You can wear 3 and 2 mukhi rudraksh for wealth & prosperity"
    },
    "Mercury": {
        "name": "Char Mukhi Rudraksha",
        "mukhi_for_disease_cure": [4],
        "mukhi_for_money": [4, 10],
        "mukhi_description": "Char Mukhi Rudraksha (4 Faced) represents Lord Brahma and Mercury, expanding memory power, vocal clarity, and intellectual discernment.",
        "bot_response": "You are recommended to wear 4 mukhi rudraksh for mental focus. You can wear 4 and 10 mukhi rudraksh for commerce, business growth & prosperity."
    },
    "Jupiter": {
        "name": "Panch Mukhi Rudraksha",
        "mukhi_for_disease_cure": [5],
        "mukhi_for_money": [5, 11],
        "mukhi_description": "Panch Mukhi Rudraksha (5 Faced) represents Lord Shiva as Kalagni Rudra and Jupiter, promoting all-round well-being, peace, and spiritual growth.",
        "bot_response": "You are recommended to wear 5 mukhi rudraksh for general health. You can wear 5 and 11 mukhi rudraksh for wisdom, financial growth & prosperity."
    },
    "Venus": {
        "name": "Chhah Mukhi Rudraksha",
        "mukhi_for_disease_cure": [6],
        "mukhi_for_money": [6, 13],
        "mukhi_description": "Chhah Mukhi Rudraksha (6 Faced) represents Lord Kartikeya and Venus, conferring willpower, artistic charisma, and magnetic attraction.",
        "bot_response": "You are recommended to wear 6 mukhi rudraksh for vitality. You can wear 6 and 13 mukhi rudraksh for luxury, charm, wealth & prosperity."
    },
    "Saturn": {
        "name": "Saat Mukhi Rudraksha",
        "mukhi_for_disease_cure": [7],
        "mukhi_for_money": [7, 8],
        "mukhi_description": "Saat Mukhi Rudraksha (7 Faced) represents Goddess Mahalakshmi and Saturn, liberating the wearer from financial misery and Saturnian hurdles.",
        "bot_response": "You are recommended to wear 7 mukhi rudraksh for relief from stress. You can wear 7 and 8 mukhi rudraksh for enduring stability & wealth."
    },
    "Rahu": {
        "name": "Aath Mukhi Rudraksha",
        "mukhi_for_disease_cure": [8],
        "mukhi_for_money": [8, 9],
        "mukhi_description": "Aath Mukhi Rudraksha (8 Faced) represents Lord Ganesha and Rahu, removing obstacles from all ventures and guarding against misfortune.",
        "bot_response": "You are recommended to wear 8 mukhi rudraksh for safety and health. You can wear 8 and 9 mukhi rudraksh for overcoming obstacles & sudden wealth."
    },
    "Ketu": {
        "name": "Nau Mukhi Rudraksha",
        "mukhi_for_disease_cure": [9],
        "mukhi_for_money": [9, 10],
        "mukhi_description": "Nau Mukhi Rudraksha (9 Faced) represents Goddess Durga and Ketu, giving fearlessness, high energy, and protection against negative spirits.",
        "bot_response": "You are recommended to wear 9 mukhi rudraksh for fearlessness and health. You can wear 9 and 10 mukhi rudraksh for protection and spiritual prosperity."
    }
}

from core.gems_data import GEMS_DATA_EN, GEMS_DATA_HI

GEM_DATABASE = GEMS_DATA_EN

def calculate_gem_suggestion(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Suggests the primary life gemstone based on birth Janma Nakshatra Lord.
    Matches VedicAstroAPI 1:1.
    """
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, "en")["response"]
    # Natal Moon Nakshatra Lord
    moon_nak_lord = p_data["2"]["nakshatra_lord"]
    if lang == "hi":
        gem_data = GEMS_DATA_HI.get(moon_nak_lord, GEMS_DATA_HI["Saturn"])
    else:
        gem_data = GEMS_DATA_EN.get(moon_nak_lord, GEMS_DATA_EN["Saturn"])
    
    return {
        "status": 200,
        "response": gem_data
    }

def get_gem_recommendation(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    from core.ephemeris import SIGN_LORDS
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    asc_sign = p_data["0"]["rasi_no"] - 1
    lagna_lord = SIGN_LORDS[asc_sign]
    fifth_lord = SIGN_LORDS[(asc_sign + 4) % 12]
    ninth_lord = SIGN_LORDS[(asc_sign + 8) % 12]
    return {
        "life_stone": GEM_DATABASE.get(lagna_lord, GEM_DATABASE["Mars"]),
        "lucky_stone": GEM_DATABASE.get(ninth_lord, GEM_DATABASE["Jupiter"]),
        "fortune_stone": GEM_DATABASE.get(fifth_lord, GEM_DATABASE["Moon"])
    }


RUDRAKSHA_NAMED_MAP = {
    1: ("Ek Mukhi Rudraksha", "Ek Mukhi Rudraksha (1 Faced) is ruled by Sun and symbolizes pure consciousness, divine awareness, and supreme authority."),
    2: ("Do Mukhi Rudraksha", "Do Mukhi Rudraksha (2 Faced) is ruled by Moon and symbolizes Ardhanarishvara, blessing the wearer with emotional balance and loving relationships."),
    3: ("Agni Rudraksha", "Teen Mukhi Rudraksha (3 Faced) represents the energy of Agni (Fire) and is associated with revitalizing one’s life and providing freedom from past actions; it may benefit digestive health and bring comfort and vitality."),
    4: ("Brahma Rudraksha", "Chaar Mukhi Rudraksha (4 Faced) symbolizes knowledge and intellect, said to support health and strengthen focus, enhancing skills in communication and studies, especially religious texts, and may also help in seeking forgiveness for past mistakes."),
    5: ("Panch Mukhi Rudraksha", "Panch Mukhi Rudraksha (5 Faced) represents Lord Shiva as Kalagni Rudra and Jupiter, promoting all-round well-being, peace, and spiritual growth."),
    6: ("Kartikeya Rudraksha", "Chhah Mukhi Rudraksha (6 Faced) represents Lord Kartikeya and Venus, conferring willpower, artistic charisma, and magnetic attraction."),
    7: ("Saat Mukhi Rudraksha", "Saat Mukhi Rudraksha (7 Faced) represents Goddess Mahalakshmi and Saturn, liberating the wearer from financial misery and Saturnian hurdles."),
    8: ("Aath Mukhi Rudraksha", "Aath Mukhi Rudraksha (8 Faced) represents Lord Ganesha and Rahu, removing obstacles from all ventures and guarding against misfortune."),
    9: ("Nau Mukhi Rudraksha", "Nau Mukhi Rudraksha (9 Faced) represents Goddess Durga and Ketu, giving fearlessness, high energy, and protection against negative spirits.")
}

PLANET_MUKHI_MAP = {
    "Sun": 1, "Moon": 2, "Mars": 3, "Mercury": 4,
    "Jupiter": 5, "Venus": 6, "Saturn": 7, "Rahu": 8, "Ketu": 9
}

MOON_RASI_RUDRAKSHA = {
    1:  ([1, 12, 12], [3, 5], "Agni Rudraksha"),
    2:  ([2],         [4, 6, 7], "Brahma Rudraksha"),
    3:  ([2],         [4, 6], "Brahma Rudraksha"),
    4:  ([3],         [3, 2], "Agni Rudraksha"),
    5:  ([4],         [12, 3], "Dwadash Aditya"),
    6:  ([5],         [4, 6], "Brahma Rudraksha"),
    7:  ([5],         [6, 7], "Kartikeya Rudraksha"),
    8:  ([6],         [2, 5], "Ardhnareshwar(Gauri-Shankar) Rudraksha"),
    9:  ([7, 14],     [12, 5], "Dwadash Aditya"),
    10: ([8],         [6, 7], "Kartikeya Rudraksha"),
    11: ([8],         [6, 7], "Kartikeya Rudraksha"),
    12: ([9],         [5, 3], "Brahma-Saraswati Rudraksha"),
}

def calculate_rudraksh_suggestion(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Suggests Rudraksha mukhis based on Moon Rasi and classical planetary significations.
    Matches VedicAstroAPI 1:1.
    """
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    moon_rasi_no = p_data["2"]["rasi_no"]
    disease_mukhis, money_mukhis, rudra_name = MOON_RASI_RUDRAKSHA.get(moon_rasi_no, ([4], [12, 3], "Dwadash Aditya"))

    prim_mukhi = money_mukhis[0] if money_mukhis[0] in RUDRAKSHA_NAMED_MAP else 4
    _, rudra_desc = RUDRAKSHA_NAMED_MAP.get(prim_mukhi, RUDRAKSHA_NAMED_MAP[4])
    d_str = " and ".join(str(x) for x in disease_mukhis)
    m_str = " and ".join(str(x) for x in money_mukhis)
    bot_msg = f"You are recommended to wear {d_str} mukhi rudraksh for your health . You can wear {m_str} mukhi rudraksh for wealth & prosperity"

    return {
        "status": 200,
        "response": {
            "mukhi_for_disease_cure": list(disease_mukhis),
            "mukhi_for_money": list(money_mukhis),
            "mukhi_description": rudra_desc,
            "bot_response": bot_msg,
            "name": rudra_name
        }
    }
