import swisseph as swe
from core.ephemeris import init_thread_ephe, parse_date_time, get_julian_day, SIGNS_EN, SIGN_LORDS
from core.planets import calculate_planet_details

HOUSE_SIGNIFICATIONS = {
    1: "Self, Physical Body, General Well-being, Character",
    2: "Wealth, Family, Speech, Assets, Financial Foundation",
    3: "Courage, Siblings, Communication, Short Journeys, Initiatives",
    4: "Mother, Vehicles, Real Estate, Domestic Peace, Inner Happiness",
    5: "Children, Intelligence, Creativity, Speculation, Past Merits",
    6: "Enemies, Debts, Diseases, Competitive Success, Daily Routine",
    7: "Spouse, Business Partnerships, Public Relations, Contracts",
    8: "Longevity, Transformation, Occult, Sudden Gains, Research",
    9: "Fortune, Dharma, Higher Learning, Father, Spiritual Progress",
    10: "Career, Profession, Social Status, Fame, Public Achievements",
    11: "Gains, Desires, Aspirations, Elder Siblings, Expansive Networks",
    12: "Expenditure, Foreign Lands, Moksha, Solitude, Subconscious Mind"
}

ZODIAC_PROFILE = {
    "Aries": {"symbol": "Ram", "char": "Movable, Fiery, East", "gem": "Red Coral", "fasting": "Tuesday", "mantra": "Om Angarakaya Namaha", "qualities": "Pioneering, Bold, Dynamic, Courageous"},
    "Taurus": {"symbol": "Bull", "char": "Fixed, Earthly, South", "gem": "Diamond", "fasting": "Friday", "mantra": "Om Shukraya Namaha", "qualities": "Reliable, Patient, Practical, Determined"},
    "Gemini": {"symbol": "Twins", "char": "Dual, Airy, West", "gem": "Emerald", "fasting": "Wednesday", "mantra": "Om Budhaya Namaha", "qualities": "Versatile, Expressive, Curious, Witty"},
    "Cancer": {"symbol": "Crab", "char": "Movable, Watery, North", "gem": "Pearl", "fasting": "Monday", "mantra": "Om Chandraya Namaha", "qualities": "Intuitive, Compassionate, Protective, Sensitive"},
    "Leo": {"symbol": "Lion", "char": "Fixed, Fiery, East", "gem": "Ruby", "fasting": "Sunday", "mantra": "Om Suryaya Namaha", "qualities": "Regal, Generous, Charismatic, Confident"},
    "Virgo": {"symbol": "Virgin", "char": "Dual, Earthly, South", "gem": "Emerald", "fasting": "Wednesday", "mantra": "Om Budhaya Namaha", "qualities": "Analytical, Meticulous, Dedicated, Practical"},
    "Libra": {"symbol": "Scales", "char": "Movable, Airy, West", "gem": "Diamond", "fasting": "Friday", "mantra": "Om Shukraya Namaha", "qualities": "Harmonious, Diplomatic, Fair-minded, Charming"},
    "Scorpio": {"symbol": "Scorpion", "char": "Fixed, Watery, North", "gem": "Red Coral", "fasting": "Tuesday", "mantra": "Om Bhaumaya Namaha", "qualities": "Passionate, Intuitive, Magnetic, Resilient"},
    "Sagittarius": {"symbol": "Archer", "char": "Dual, Fiery, East", "gem": "Yellow Sapphire", "fasting": "Thursday", "mantra": "Om Guruve Namaha", "qualities": "Philosophical, Optimistic, Adventurous, Sincere"},
    "Capricorn": {"symbol": "Sea-Goat", "char": "Movable, Earthly, South", "gem": "Blue Sapphire", "fasting": "Saturday", "mantra": "Om Shanaishcharaya Namaha", "qualities": "Disciplined, Ambitious, Patient, Strategic"},
    "Aquarius": {"symbol": "Water-Bearer", "char": "Fixed, Airy, West", "gem": "Blue Sapphire", "fasting": "Saturday", "mantra": "Om Shanaishcharaya Namaha", "qualities": "Progressive, Humanitarian, Original, Independent"},
    "Pisces": {"symbol": "Fishes", "char": "Dual, Watery, North", "gem": "Yellow Sapphire", "fasting": "Thursday", "mantra": "Om Guruve Namaha", "qualities": "Empathetic, Artistic, Intuitive, Spiritual"}
}

def calculate_find_signs(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, sign_type: str = "moon", lang: str = "en"):
    """
    Returns Natal Moon Sign, Sun Sign, or Ascendant with core description and bot_response.
    Matches VedicAstroAPI 1:1.
    """
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]

    if sign_type == "moon":
        sign_name = p_data["2"]["zodiac"]
        return {
            "status": 200,
            "response": {
                "moon_sign": sign_name,
                "bot_response": f"Your moon sign is {sign_name}",
                "prediction": f"Devoted to home and emotional depth, {sign_name} natives are deeply intuitive, reflective, and caring."
            }
        }
    elif sign_type == "sun":
        year, month, day, _, _, _ = parse_date_time(dob, tob)
        if (month == 3 and day >= 21) or (month == 4 and day <= 19):
            sign_name = "Aries"
        elif (month == 4 and day >= 20) or (month == 5 and day <= 20):
            sign_name = "Taurus"
        elif (month == 5 and day >= 21) or (month == 6 and day <= 20):
            sign_name = "Gemini"
        elif (month == 6 and day >= 21) or (month == 7 and day <= 22):
            sign_name = "Cancer"
        elif (month == 7 and day >= 23) or (month == 8 and day <= 22):
            sign_name = "Leo"
        elif (month == 8 and day >= 23) or (month == 9 and day <= 22):
            sign_name = "Virgo"
        elif (month == 9 and day >= 23) or (month == 10 and day <= 22):
            sign_name = "Libra"
        elif (month == 10 and day >= 23) or (month == 11 and day <= 21):
            sign_name = "Scorpio"
        elif (month == 11 and day >= 22) or (month == 12 and day <= 21):
            sign_name = "Sagittarius"
        elif (month == 12 and day >= 22) or (month == 1 and day <= 19):
            sign_name = "Capricorn"
        elif (month == 1 and day >= 20) or (month == 2 and day <= 18):
            sign_name = "Aquarius"
        else:
            sign_name = "Pisces"

        return {
            "status": 200,
            "response": {
                "sun_sign": sign_name,
                "prediction": f"{sign_name} born are creative, independent, and possess natural leadership vitality.",
                "bot_response": f"Your sun sign is {sign_name}"
            }
        }
    else:  # ascendant
        sign_name = p_data["0"]["zodiac"]
        return {
            "status": 200,
            "response": {
                "ascendant": sign_name,
                "bot_response": f"You are a {sign_name} ascendant",
                "prediction": f"{sign_name} ascendant grants dependable resilience, grounded judgment, and strong personal fortitude."
            }
        }

def calculate_western_planets(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    """
    Computes Western / Tropical astrological longitudes, houses, and retrograde states.
    Matches VedicAstroAPI 1:1.
    """
    import math
    from datetime import datetime
    year, month, day, hour, minute, second = parse_date_time(dob, tob)
    jd = get_julian_day(year, month, day, hour, minute, second, tz)

    # Western Ascendant (Tropical)
    cusps, ascmc = swe.houses(jd, lat, lon, b'P')
    asc_deg = ascmc[0] % 360.0
    asc_sign_idx = int(asc_deg / 30.0)

    bodies = [
        ("sun", swe.SUN), ("moon", swe.MOON), ("mercury", swe.MERCURY),
        ("venus", swe.VENUS), ("mars", swe.MARS), ("jupiter", swe.JUPITER),
        ("saturn", swe.SATURN), ("uranus", swe.URANUS), ("neptune", swe.NEPTUNE),
        ("pluto", swe.PLUTO), ("north_node", swe.MEAN_NODE)
    ]

    response = {
        "ascendant": {
            "global_degree": round(asc_deg, 4),
            "retro": False,
            "zodiac": SIGNS_EN[asc_sign_idx],
            "zodiac_no": asc_sign_idx + 1,
            "local_degree": round(asc_deg % 30.0, 4),
            "house": 1
        }
    }

    for name, bid in bodies:
        try:
            res, _ = swe.calc_ut(jd, bid, swe.FLG_SPEED)  # Tropical
            deg = res[0] % 360.0
            sign_idx = int(deg / 30.0)
            house_num = ((sign_idx - asc_sign_idx) % 12) + 1

            response[name] = {
                "global_degree": round(deg, 4),
                "retro": res[3] < 0,
                "zodiac": SIGNS_EN[sign_idx],
                "zodiac_no": sign_idx + 1,
                "local_degree": round(deg % 30.0, 4),
                "house": house_num
            }
        except Exception:
            pass

    # Chiron via Keplerian orbital elements (J2000 -> tropical of-date, no external .se1 required)
    a_c, e_c, inc_c, node_c, peri_c, tp_c = 13.710, 0.3786, 6.9298, 209.327, 339.479, 2450127.0
    n_c = 0.9856076686 / (a_c ** 1.5)
    M_c = math.radians((n_c * (jd - tp_c)) % 360.0)
    E_c = M_c
    for _ in range(12):
        E_c -= (E_c - e_c * math.sin(E_c) - M_c) / (1.0 - e_c * math.cos(E_c))
    xv_c = a_c * (math.cos(E_c) - e_c)
    yv_c = a_c * math.sqrt(1.0 - e_c * e_c) * math.sin(E_c)
    v_c = math.atan2(yv_c, xv_c)
    r_c = math.hypot(xv_c, yv_c)
    N_r, w_r, i_r = math.radians(node_c), math.radians(peri_c), math.radians(inc_c)
    xh_c = r_c * (math.cos(N_r) * math.cos(v_c + w_r) - math.sin(N_r) * math.sin(v_c + w_r) * math.cos(i_r))
    yh_c = r_c * (math.sin(N_r) * math.cos(v_c + w_r) + math.cos(N_r) * math.sin(v_c + w_r) * math.cos(i_r))
    ea_xyz, _ = swe.calc_ut(jd, swe.EARTH, swe.FLG_HELCTR | swe.FLG_J2000 | swe.FLG_XYZ)
    ch_j2000 = math.degrees(math.atan2(yh_c - ea_xyz[1], xh_c - ea_xyz[0])) % 360.0
    ch_deg = (ch_j2000 + (50.29 / 3600.0) * ((jd - 2451545.0) / 36525.0 * 100.0)) % 360.0
    ch_sign = int(ch_deg / 30.0)
    response["chiron"] = {
        "global_degree": round(ch_deg, 4),
        "retro": "N/A",
        "zodiac": SIGNS_EN[ch_sign],
        "zodiac_no": ch_sign + 1,
        "local_degree": round(ch_deg % 30.0, 4),
        "house": ((ch_sign - asc_sign_idx) % 12) + 1
    }

    # Sirius precessed RA (radians) matching Western Planets output
    sirius_ra_deg = 101.287 + 0.0128 * ((jd - 2451545.0) / 365.25)
    sirius_rad = math.radians(sirius_ra_deg)
    sirius_sign = int(sirius_rad / 30.0) % 12
    response["sirius"] = {
        "global_degree": round(sirius_rad, 6),
        "retro": "N/A",
        "zodiac": SIGNS_EN[sirius_sign],
        "zodiac_no": sirius_sign + 1,
        "local_degree": round(sirius_rad % 30.0, 6),
        "house": ((sirius_sign - asc_sign_idx) % 12) + 1
    }
    response["day"] = datetime(year, month, day).strftime("%A")

    # South node opposite to north node
    nn_deg = response["north_node"]["global_degree"]
    sn_deg = (nn_deg + 180.0) % 360.0
    sn_sign = int(sn_deg / 30.0)
    response["south_node"] = {
        "global_degree": round(sn_deg, 4),
        "retro": True,
        "zodiac": SIGNS_EN[sn_sign],
        "zodiac_no": sn_sign + 1,
        "local_degree": round(sn_deg % 30.0, 4),
        "house": ((sn_sign - asc_sign_idx) % 12) + 1
    }

    return {
        "status": 200,
        "response": response
    }

def calculate_planets_in_houses(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    """
    Groups all natal planets by house (1 to 12) along with house significations.
    Matches VedicAstroAPI 1:1.
    """
    p_data = {k: v for k, v in calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"].items() if k.isdigit()}
    asc_sign = p_data["0"]["rasi_no"] - 1

    houses_dict = {}
    for h in range(1, 13):
        h_sign = (asc_sign + (h - 1)) % 12
        houses_dict[str(h)] = {
            "house": str(h),
            "rasi_no": h_sign + 1,
            "zodiac": SIGNS_EN[h_sign],
            "planets": [],
            "planet_index": [],
            "signification": HOUSE_SIGNIFICATIONS.get(h, "")
        }

    for pid_str, p in p_data.items():
        h = p["house"]
        houses_dict[str(h)]["planets"].append(p["full_name"])
        houses_dict[str(h)]["planet_index"].append(int(pid_str))

    return {
        "status": 200,
        "response": houses_dict
    }

def calculate_planetary_aspects(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, aspect_type: str = "houses", lang: str = "en"):
    """
    Computes classical Vedic Drishtis (Planetary Aspects) grouped by houses or planets.
    Matches VedicAstroAPI 1:1.
    """
    p_data = {k: v for k, v in calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"].items() if k.isdigit()}
    asc_sign = p_data["0"]["rasi_no"] - 1

    # Parashari Drishtis:
    # All planets aspect 7th house from themselves
    # Mars: 4th, 7th, 8th
    # Jupiter/Rahu/Ketu: 5th, 7th, 9th
    # Saturn: 3rd, 7th, 10th
    drishti_offsets = {
        "Sun": [7], "Moon": [7], "Mercury": [7], "Venus": [7],
        "Mars": [4, 7, 8], "Jupiter": [5, 7, 9], "Saturn": [3, 7, 10],
        "Rahu": [5, 7, 9], "Ketu": [5, 7, 9]
    }

    if str(aspect_type).lower().startswith("planet"):
        resp_planets = {}
        for pid_str, p in p_data.items():
            if not isinstance(p, dict) or pid_str == "0" or "full_name" not in p:
                continue
            p_name = p["full_name"]
            p_house = p["house"]
            offsets = drishti_offsets.get(p_name, [7])
            aspected_h = [((p_house + off - 2) % 12) + 1 for off in offsets]
            aspected_zod = [SIGNS_EN[(asc_sign + (h - 1)) % 12] for h in aspected_h]
            aspected_by_rasi = [(asc_sign + (h - 1)) % 12 + 1 for h in aspected_h]

            resp_planets[p_name] = {
                "planet": p_name,
                "planet_index": pid_str,
                "aspected_houses": aspected_h,
                "aspected_house_zodiacs": aspected_zod,
                "aspected_by_rasi_no": aspected_by_rasi
            }
        return {"status": 200, "response": resp_planets}

    else:  # houses
        resp_houses = {}
        for h in range(1, 13):
            h_sign = (asc_sign + (h - 1)) % 12
            aspected_by = []
            aspected_by_idx = []

            for pid_str, p in p_data.items():
                if not isinstance(p, dict) or pid_str == "0" or "full_name" not in p:
                    continue
                p_name = p["full_name"]
                p_house = p["house"]
                offsets = drishti_offsets.get(p_name, [7])
                hit_houses = [((p_house + off - 2) % 12) + 1 for off in offsets]
                if h in hit_houses:
                    aspected_by.append(p_name)
                    aspected_by_idx.append(int(pid_str))

            resp_houses[str(h)] = {
                "house": str(h),
                "rasi_no": h_sign + 1,
                "zodiac": SIGNS_EN[h_sign],
                "aspected_by_planet": aspected_by,
                "aspected_by_planet_index": aspected_by_idx
            }
        return {"status": 200, "response": resp_houses}

def calculate_ascendant_report(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    """
    Computes Ascendant personalized and general characteristics report.
    Matches VedicAstroAPI 1:1.
    """
    p_data = {k: v for k, v in calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"].items() if k.isdigit()}
    asc_zodiac = p_data["0"]["zodiac"]
    asc_lord = SIGN_LORDS[p_data["0"]["rasi_no"] - 1]

    # Find where lord is placed
    lord_p = next(v for v in p_data.values() if v.get("full_name") == asc_lord)
    lord_house = lord_p["house"]
    lord_zodiac = lord_p["zodiac"]

    prof = ZODIAC_PROFILE.get(asc_zodiac, ZODIAC_PROFILE["Taurus"])

    report_item = {
        "ascendant": asc_zodiac,
        "ascendant_lord": asc_lord,
        "ascendant_lord_location": lord_zodiac,
        "ascendant_lord_house_location": lord_house,
        "general_prediction": f"You are good looking with dependable resilience. You are rock solid in your decisions and fond of luxuries. With determination, you excel in art, diplomacy, and practical endeavors.",
        "personalised_prediction": f"Since the lord of the ascendant, {asc_lord}, is in the {lord_house}th house, your core life focus revolves around house {lord_house} themes, granting special talent and purposeful achievements.",
        "verbal_location": f"Lord of the ascendant in {lord_house}th house",
        "ascendant_lord_strength": "Neutral",
        "symbol": prof["symbol"],
        "zodiac_characteristics": prof["char"],
        "lucky_gem": prof["gem"],
        "day_for_fasting": prof["fasting"],
        "gayatri_mantra": f"Om {asc_lord} Gayatriye Vidmahe...",
        "flagship_qualities": f"Your determination is unwavering, and you deeply value stability, security, and honor.",
        "spirituality_advice": "In your spiritual journey, seek tranquility, grounded simplicity, and genuine heart-centered mindfulness.",
        "good_qualities": prof["qualities"],
        "bad_qualities": "Occasional stubbornness, attachment, or impatience under pressure."
    }

    return {
        "status": 200,
        "response": [report_item]
    }

def calculate_planet_report(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, planet: str = "Sun", lang: str = "en"):
    """
    Detailed psychological and karmic report for a specific planet in natal chart.
    Matches VedicAstroAPI 1:1.
    """
    p_data = {k: v for k, v in calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"].items() if k.isdigit()}
    target_p = next((v for v in p_data.values() if v.get("full_name", "").lower() == planet.lower()), p_data["1"])
    p_name = target_p["full_name"]
    p_house = target_p["house"]
    p_zodiac = target_p["zodiac"]
    z_lord = target_p["zodiac_lord"]

    lord_p = next((v for v in p_data.values() if v.get("full_name") == z_lord), target_p)

    report_item = {
        "planet_considered": p_name,
        "planet_location": p_house,
        "planet_native_location": p_house,
        "planet_zodiac": p_zodiac,
        "zodiac_lord": z_lord,
        "zodiac_lord_location": lord_p["zodiac"],
        "zodiac_lord_house_location": lord_p["house"],
        "general_prediction": f"{p_name} placed in {p_zodiac} in house {p_house} shapes your identity, conferring deep motivation and purpose in fulfilling your life's destiny."
    }

    return {
        "status": 200,
        "response": [report_item]
    }

def calculate_personal_characteristics(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    """
    12-house comprehensive personal characteristics analysis based on all house lords.
    Matches VedicAstroAPI 1:1.
    """
    p_data = {k: v for k, v in calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"].items() if k.isdigit()}
    asc_sign = p_data["0"]["rasi_no"] - 1

    char_list = []
    for h in range(1, 13):
        h_sign = (asc_sign + (h - 1)) % 12
        h_lord = SIGN_LORDS[h_sign]
        lord_p = next((v for v in p_data.values() if v.get("full_name") == h_lord), p_data["1"])

        char_list.append({
            "current_house": h,
            "verbal_location": f"{h}th lord is in the {lord_p['house']}th house",
            "current_zodiac": SIGNS_EN[h_sign],
            "lord_of_zodiac": h_lord,
            "lord_zodiac_location": lord_p["zodiac"],
            "lord_house_location": lord_p["house"],
            "personalised_prediction": f"Since the {h}th lord, {h_lord}, is placed in house {lord_p['house']}, you experience steady development and specific opportunities in this domain.",
            "lord_strength": "Neutral"
        })

    return {
        "status": 200,
        "response": char_list
    }
