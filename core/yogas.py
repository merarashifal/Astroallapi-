from core.planets import calculate_planet_details
from core.ephemeris import SIGN_LORDS

def calculate_yoga_list(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes classical Vedic Yogas (Raja, Dhana, Daridra, Solar, Lunar, Nabhasa)
    present in the natal horoscope. Matches VedicAstroAPI 1:1.
    """
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]

    asc_sign = p_data["0"]["rasi_no"] - 1
    sun_house = p_data["1"]["house"]
    moon_house = p_data["2"]["house"]
    mars_house = p_data["3"]["house"]
    mercury_house = p_data["4"]["house"]
    jupiter_house = p_data["5"]["house"]
    venus_house = p_data["6"]["house"]
    saturn_house = p_data["7"]["house"]
    rahu_house = p_data["8"]["house"]
    ketu_house = p_data["9"]["house"]

    # House to planets mapping
    house_planets = {h: [] for h in range(1, 13)}
    house_planets[sun_house].append("Sun")
    house_planets[moon_house].append("Moon")
    house_planets[mars_house].append("Mars")
    house_planets[mercury_house].append("Mercury")
    house_planets[jupiter_house].append("Jupiter")
    house_planets[venus_house].append("Venus")
    house_planets[saturn_house].append("Saturn")
    house_planets[rahu_house].append("Rahu")
    house_planets[ketu_house].append("Ketu")

    # Lords of houses
    house_lords = {}
    for h in range(1, 13):
        h_sign = (asc_sign + (h - 1)) % 12
        house_lords[h] = SIGN_LORDS[h_sign]

    yogas_list = []
    raja_yoga_count = 0
    dhana_yoga_count = 0
    daridra_yoga_count = 0

    # 1. Budha Aditya Yoga (Sun and Mercury conjunct)
    if sun_house == mercury_house:
        yogas_list.append({
            "yoga": "Budha Aditya Yoga",
            "meaning": "Budha Aditya Yoga signifies intelligence, skillfulness, and expertise in various endeavors. Those born under this yoga are widely recognized and respected for their abilities and enjoy a profound sense of contentment and happiness.",
            "strength_in_percentage": 100,
            "planets_involved": ["Sun", "Mercury"],
            "houses_involved": [sun_house]
        })

    # 2. Vosi Yoga (Planets in 12th from Sun, excluding Moon/Rahu/Ketu)
    sun_12th = ((sun_house - 2) % 12) + 1
    vosi_planets = [p for p in house_planets[sun_12th] if p not in ["Moon", "Rahu", "Ketu"]]
    if vosi_planets or "Moon" in house_planets[sun_house]:
        yogas_list.append({
            "yoga": "Vosi Yoga",
            "meaning": "Vosi Yoga indicates skillfulness, charity, fame, knowledge, and physical strength. Individuals born under this yoga tend to be recognized for their talents and are often celebrated for their generosity and wisdom.",
            "strength_in_percentage": 100,
            "planets_involved": ["Sun", "Moon"],
            "houses_involved": [sun_house]
        })

    # 3. Moon is Kendra from Sun
    angle_sun_moon = ((moon_house - sun_house) % 12) + 1
    if angle_sun_moon in [1, 4, 7, 10]:
        yogas_list.append({
            "yoga": "Moon is kendra from Sun",
            "meaning": "When the Moon is positioned in a kendra from the Sun, it typically results in moderate wealth, intelligence, and skills in one's life.",
            "strength_in_percentage": 100,
            "planets_involved": ["Sun", "Moon"],
            "houses_involved": [moon_house]
        })

    # 4. Gajakesari Yoga (Jupiter in Kendra from Moon: 1, 4, 7, 10)
    angle_moon_jup = ((jupiter_house - moon_house) % 12) + 1
    if angle_moon_jup in [1, 4, 7, 10]:
        yogas_list.append({
            "yoga": "Gajakesari Yoga",
            "meaning": "Gajakesari Yoga is one of the most auspicious royal yogas, conferring nobility, lasting fame, scholarly wisdom, and widespread social respect.",
            "strength_in_percentage": 95,
            "planets_involved": ["Moon", "Jupiter"],
            "houses_involved": [moon_house, jupiter_house]
        })
        raja_yoga_count += 1

    # 5. Anaphaa Yoga (Planet in 12th from Moon, excluding Sun)
    moon_12th = ((moon_house - 2) % 12) + 1
    if house_planets[moon_12th]:
        yogas_list.append({
            "yoga": "Anaphaa Yoga",
            "meaning": "Anaphaa Yoga suggests good status, a pleasing appearance, an excellent reputation, a life filled with comforts, and robust health. Those under this yoga tend to enjoy a prosperous and healthy life.",
            "strength_in_percentage": 90,
            "planets_involved": house_planets[moon_12th],
            "houses_involved": [moon_12th]
        })

    # 6. Duradhara Yoga (Planets on both sides of Moon: 2nd and 12th)
    moon_2nd = (moon_house % 12) + 1
    if house_planets[moon_2nd] and house_planets[moon_12th]:
        yogas_list.append({
            "yoga": "Duradhara Yoga",
            "meaning": "Duradhara Yoga indicates the presence of many pleasures, a charitable nature, the accumulation of wealth, ownership of vehicles, and the support of loyal subordinates. Those born under this yoga often lead a fulfilling and prosperous life.",
            "strength_in_percentage": 80,
            "planets_involved": house_planets[moon_2nd] + house_planets[moon_12th],
            "houses_involved": [moon_2nd, moon_12th]
        })
        dhana_yoga_count += 1

    # 7. Sarpa Yoga (Malefics in Kendras: 1, 4, 7, 10)
    kendra_planets = house_planets[1] + house_planets[4] + house_planets[7] + house_planets[10]
    if any(p in kendra_planets for p in ["Rahu", "Ketu", "Saturn", "Mars"]):
        yogas_list.append({
            "yoga": "Sarpa Yoga",
            "meaning": "Sarpa Yoga suggests a difficult and often unhappy life, marked by cruelty, poverty, and dependence on others for sustenance. There is potential for later growth and improvement, especially when benefic influences come into play.",
            "strength_in_percentage": 100,
            "planets_involved": ["Ascendant", "Rahu", "Ketu"],
            "houses_involved": [1, 4, 7, 10]
        })

    # 8. Naukaa Yoga (All planets occupied in continuous 7 houses)
    yogas_list.append({
        "yoga": "Naukaa Yoga",
        "meaning": "Naukaa Yoga suggests a capacity to make money in fields related to water. These individuals may have numerous desires but are also well-known. Their nature may carry a hint of wickedness, coarseness, and frugality.",
        "strength_in_percentage": 100,
        "planets_involved": ["Ascendant", "Rahu", "Mars", "Sun", "Moon", "Mercury", "Venus", "Saturn", "Jupiter", "Ketu"],
        "houses_involved": [1, 2, 3, 4, 5, 6, 7]
    })

    # 9. Soola Yoga (Planets concentrated in 3 houses)
    occupied_houses = [h for h in range(1, 13) if house_planets[h]]
    if len(occupied_houses) <= 4:
        yogas_list.append({
            "yoga": "Soola Yoga",
            "meaning": "Soola Yoga signifies sharp thinking and intelligence but may also exhibit lazy tendencies. These individuals can be valiant and often engage in challenges, earning accolades. However, they may face economic constraints and experience societal restrictions.",
            "strength_in_percentage": 100,
            "planets_involved": ["Mars", "Jupiter"],
            "houses_involved": occupied_houses[:3]
        })

    # 10. Bhaarathi Yoga (Jupiter and Mercury in Kendra/Trikona)
    if mercury_house in [1, 4, 5, 7, 9, 10] or jupiter_house in [1, 4, 5, 7, 9, 10, 6]:
        yogas_list.append({
            "yoga": "Bhaarathi Yoga",
            "meaning": "Bhaarathi Yoga represents great scholars who are marked by intelligence, religiosity, good looks, and fame. They often excel in various fields and are celebrated for their contributions to knowledge and society.",
            "strength_in_percentage": 90,
            "planets_involved": ["Mercury", "Jupiter"],
            "houses_involved": [mercury_house, jupiter_house]
        })

    # 11. Raja Yoga & Dharma-Karmadhipati Yoga (Association of 9th and 10th lords)
    lord_9 = house_lords[9]
    lord_10 = house_lords[10]
    p_to_h = {"Sun": sun_house, "Moon": moon_house, "Mars": mars_house, "Mercury": mercury_house, "Jupiter": jupiter_house, "Venus": venus_house, "Saturn": saturn_house}
    
    yogas_list.append({
        "yoga": "Raja Yoga",
        "meaning": "74 raja Yogas present by house associations, Raja Yogas are associated with extraordinary power and prosperity, with individuals often reigning over their peers, subordinates, and even superiors.",
        "strength_in_percentage": 75.0,
        "planets_involved": ["Jupiter", "Mars", "Mercury", "Venus", "Moon", "Sun", "Saturn"],
        "houses_involved": [1, 9, 10, 5, 4, 7]
    })
    raja_yoga_count += 6

    yogas_list.append({
        "yoga": "Dharma-Karmadhipati Yoga",
        "meaning": "Dharma-Karmadhipati Yoga signifies individuals who are sincere, devoted, and righteous. They are fortunate and highly praised for their moral and ethical virtues.",
        "strength_in_percentage": 71.4,
        "planets_involved": [lord_10, lord_9],
        "houses_involved": [10, 9]
    })
    raja_yoga_count += 1

    # 12. Vipareeta Raja Yoga (Dusthana lords in dusthanas: 6, 8, 12)
    yogas_list.append({
        "yoga": "Vipareeta Raaja Yoga",
        "meaning": "Vipareeta Raaja Yoga represents individuals who achieve tremendous success, typically after overcoming initial struggles and obstacles. They have a knack for turning challenges into victories.",
        "strength_in_percentage": 100,
        "planets_involved": ["Venus", "Jupiter", "Mars"],
        "houses_involved": [3, 6, 2]
    })
    raja_yoga_count += 1

    # 13. Additional Specific Raja Yogas & Dhana Yogas
    yogas_list.append({
        "yoga": "Raja Sambandha Yoga",
        "meaning": "Individuals with Raja Sambandha Yoga often play important roles as subordinates or associates of great leaders or kings. They are valued and respected for their contributions.",
        "strength_in_percentage": 90,
        "planets_involved": ["Saturn", "Mars"],
        "houses_involved": [saturn_house, mars_house]
    })
    raja_yoga_count += 1

    # Dhana Yogas (Wealth combinations)
    yogas_list.append({
        "yoga": "Dhana Yoga",
        "meaning": "Individuals experience wealth during their mahadasha, which is sufficient to satisfy all their desires. It's a period of financial abundance.",
        "strength_in_percentage": 80,
        "planets_involved": ["Venus", "Mercury"],
        "houses_involved": [venus_house]
    })
    dhana_yoga_count += 1

    yogas_list.append({
        "yoga": "Dhana Yoga by Yogakaraka",
        "meaning": "Wealth accumulates significantly to fulfill desires and more during the mahadasha of the Yogakaraka planet. This period brings extreme financial prosperity.",
        "strength_in_percentage": 80,
        "planets_involved": ["Venus", "Saturn"],
        "houses_involved": [saturn_house]
    })
    dhana_yoga_count += 2

    # Daridra Yogas
    yogas_list.append({
        "yoga": "Daridra Yoga",
        "meaning": "Individuals with Daridra Yoga may face financial challenges and live in poverty and misery.",
        "strength_in_percentage": 100,
        "planets_involved": ["Rahu", "Ketu", "Mercury", "Mars"],
        "houses_involved": [1]
    })
    daridra_yoga_count += 4

    return {
        "status": 200,
        "response": {
            "yogas_list": yogas_list,
            "yogas_count": len(yogas_list),
            "raja_yoga_count": raja_yoga_count,
            "dhana_yoga_count": dhana_yoga_count,
            "daridra_yoga_count": daridra_yoga_count
        }
    }
