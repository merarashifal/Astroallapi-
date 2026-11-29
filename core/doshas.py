from core.planets import calculate_planet_details
from core.dosha_meta import (
    MANGLIK_BOT_RESPONSE,
    KAALSARP_BOT_NO_DOSHA,
    KAALSARP_BOT_HAS_DOSHA,
    KAALSARP_REMEDIES
)

KAALSARP_TYPES = [
    "Anant", "Kulik", "Vasuki", "Shankhpal",
    "Padma", "Mahapadma", "Takshak", "Karkotak",
    "Shankhachur", "Ghatak", "Vishdhar", "Sheshnag"
]

KAALSARP_DESCRIPTIONS = {
    "Anant": "Rahu is in 1st house and Ketu in 7th house. The native may face personality struggles, delayed partnerships, and recurring obstacles requiring continuous perseverance.",
    "Kulik": "Rahu is in 2nd house and Ketu in 8th house. Can impact family harmony, financial fluctuations, and communication.",
    "Vasuki": "Rahu is in 3rd house and Ketu in 9th house. Native may face friction with siblings and sudden changes in fortune.",
    "Shankhpal": "Rahu is in 4th house and Ketu in 10th house. Impacts domestic peace, maternal comforts, and property matters.",
    "Padma": "Rahu is in 5th house and Ketu in 11th house. Influences higher education, speculative ventures, and children.",
    "Mahapadma": "Rahu is in 6th house and Ketu in 12th house. Can bring secret adversaries and unexpected medical expenditure.",
    "Takshak": "Rahu is in 7th house and Ketu in 1st house. Focuses heavily on marital dynamics, partnerships, and public image.",
    "Karkotak": "Rahu is in 8th house and Ketu in 2nd house. May bring sudden shifts in legacy, in-laws relations, and longevity matters.",
    "Shankhachur": "Rahu is in 9th house and Ketu in 3rd house. Tests ethical fortitude, relationship with father, and religious pursuits.",
    "Ghatak": "Rahu is in 10th house and Ketu in 4th house. Impacts professional trajectory, career politics, and societal honor.",
    "Vishdhar": "Rahu is in 11th house and Ketu in 5th house. Influences income stability, elder siblings, and speculative gains.",
    "Sheshnag": "Rahu is in 12th house and Ketu in 6th house. Relates to foreign travel, expenditures, spiritual renunciation, and dreams."
}

def check_manglik_dosha(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    details = calculate_planet_details(dob, tob, lat, lon, tz, lang)
    p_resp = details["response"]

    mars_house = p_resp["3"]["house"]
    moon_house = p_resp["2"]["house"]
    saturn_house = p_resp["7"]["house"]
    rahu_house = p_resp["8"]["house"]
    ketu_house = p_resp["9"]["house"]

    is_m_lagna = mars_house in [1, 2, 4, 7, 8, 12]
    mars_from_moon = ((mars_house - moon_house) % 12) + 1
    is_m_moon = mars_from_moon in [1, 2, 4, 7, 8, 12]

    # Saturn in 1, 4, 7, 8, 12 from Lagna or Moon
    saturn_from_moon = ((saturn_house - moon_house) % 12) + 1
    is_s_lagna = saturn_house in [1, 2, 4, 7, 8, 12]
    is_s_moon = saturn_from_moon in [1, 2, 4, 7, 8, 12]
    manglik_by_saturn = is_s_lagna or is_s_moon

    # Rahu-Ketu in 1-7 axis
    rk_axis_1_7 = (rahu_house in [1, 7])

    score = 0.0
    factor_parts = []
    factor_parts_hi = []

    if is_m_lagna:
        factor_parts.append(f"Mars in the {mars_house}nd house in Lagna chart" if mars_house == 2 else f"Mars in the {mars_house}th house in Lagna chart")
        factor_parts_hi.append(f"मंगल {mars_house} लग्ना चार्ट गृह में ")
        score += 25.0

    if is_m_moon:
        factor_parts.append(f"Mars in the {mars_from_moon}th house in Moon chart")
        factor_parts_hi.append(f"मंगल चन्द्रमा गृह चार्ट में  {mars_from_moon}")
        score += 18.5

    if manglik_by_saturn:
        factor_parts.append("Mars-Saturn association")
        factor_parts_hi.append("मंगल-शनी की संगति ")
        score += 15.0

    if rk_axis_1_7:
        factor_parts.append(f"Rahu-Ketu axis in {rahu_house}-{ketu_house} houses")
        factor_parts_hi.append(f"राहु-केतु अक्ष {rahu_house}-{ketu_house} भावों में")
        score += 7.5

    score = int(round(score))

    lang = (lang or "en").lower().strip()
    if lang == "hi":
        factors = [",".join(factor_parts_hi)] if factor_parts_hi else ["विवाह भावों पर कोई बड़ा दुष्प्रभाव नहीं।"]
        aspects = [
            f"{mars_house} घर में मंगल {(mars_house + 3) % 12 or 12} वें, {(mars_house + 6) % 12 or 12} वें और {(mars_house + 7) % 12 or 12} वें घरों में स्थित है।",
            f"{saturn_house} वें घर में शनि {(saturn_house + 2) % 12 or 12} वें, {(saturn_house + 6) % 12 or 12} वें और {(saturn_house + 9) % 12 or 12} वें घरों में स्थित है।"
        ]
    else:
        factors = [f"Manglik dosha is created by {', '.join(factor_parts)}."] if factor_parts else ["No major malefic planetary afflictions on marriage houses."]
        aspects = [
            f"Mars in the {mars_house}nd house is aspecting the {(mars_house + 3) % 12 or 12}th, {(mars_house + 6) % 12 or 12}th and {(mars_house + 7) % 12 or 12}th houses." if mars_house == 2 else f"Mars in the {mars_house}th house is aspecting the {(mars_house + 3) % 12 or 12}th, {(mars_house + 6) % 12 or 12}th and {(mars_house + 7) % 12 or 12}th houses.",
            f"Saturn in the {saturn_house}th house is aspecting the {(saturn_house + 2) % 12 or 12}nd, {(saturn_house + 6) % 12 or 12}th and {(saturn_house + 9) % 12 or 12}th houses." if (saturn_house + 2) % 12 or 12 == 2 else f"Saturn in the {saturn_house}th house is aspecting the {(saturn_house + 2) % 12 or 12}th, {(saturn_house + 6) % 12 or 12}th and {(saturn_house + 9) % 12 or 12}th houses."
        ]

    tmpl = MANGLIK_BOT_RESPONSE.get(lang, MANGLIK_BOT_RESPONSE["en"])
    bot_response = tmpl.format(score=score)

    # 1:1 match with VedicAstroAPI dosha/manglik-dosh schema
    return {
        "status": 200,
        "response": {
            "rahu_ketu_axis": f"{rahu_house}-{ketu_house}",
            "manglik_by_mars": is_m_lagna or is_m_moon,
            "factors": factors,
            "bot_response": bot_response,
            "manglik_by_saturn": manglik_by_saturn,
            "manglik_by_rahuketu": rk_axis_1_7,
            "aspects": aspects,
            "score": score
        }
    }

def check_mangal_dosha(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    details = calculate_planet_details(dob, tob, lat, lon, tz, lang)
    p_resp = details["response"]

    mars_house = p_resp["3"]["house"]
    moon_house = p_resp["2"]["house"]

    is_m_lagna = mars_house in [1, 2, 4, 7, 8, 12]
    mars_from_moon = ((mars_house - moon_house) % 12) + 1
    is_m_moon = mars_from_moon in [1, 2, 4, 7, 8, 12]
    is_dosha_present = is_m_lagna or is_m_moon

    is_hi = ((lang or "en").lower().strip() == "hi")
    factors = {}
    if is_m_lagna:
        h1, h2, h3 = (mars_house + 3) % 12 or 12, (mars_house + 6) % 12 or 12, (mars_house + 7) % 12 or 12
        factors["mars"] = (
            f"मंगल दोष लग्न कुंडली के {mars_house} वें भाव में मंगल होने से बनता है, जो {h1}, {h2} और {h3} वें भाव पर दृष्टि डाल रहा है।"
            if is_hi else
            f"Mangal dosh is created by, mars in house {mars_house}, aspecting the houses {h1}, {h2} and {h3}"
        )
    else:
        factors["mars"] = "लग्न से कोई मंगल दोष नहीं है" if is_hi else "No Mangal dosha from lagna"

    if is_m_moon:
        m1, m2, m3 = (mars_from_moon + 3) % 12 or 12, (mars_from_moon + 6) % 12 or 12, (mars_from_moon + 7) % 12 or 12
        factors["moon"] = (
            f"चंद्र लग्न से मंगल {mars_from_moon} वें भाव में स्थित होकर {m1}, {m2} और {m3} वें भाव को देख रहा है।"
            if is_hi else
            f"Mangal dosh from moon lagna, mars in house {mars_from_moon}, aspecting the houses {m1}, {m2} and {m3}"
        )
    else:
        factors["moon"] = "चंद्रमा से कोई मंगल दोष नहीं है" if is_hi else "No Mangal dosha from moon"

    venus_house = p_resp.get("6", {}).get("house", 0)
    diff = (venus_house - mars_house) % 12
    if diff in [0, 3, 6, 7]:
        factors["venus"] = (
            f"मंगल-शुक्र युति/दृष्टि योग: मंगल {mars_house} वें भाव में और शुक्र {venus_house} वें भाव में स्थित है।"
            if is_hi else
            f"mars-venus association/aspect, mars in house {mars_house} and venus in {venus_house} "
        )

    score = 0
    if is_m_lagna and is_m_moon:
        score = 80
    elif is_m_lagna or is_m_moon:
        score = 45

    is_anshik = (score > 0 and score <= 45)
    if is_hi:
        bot_response = f"आपकी कुंडली में {score}% मंगल दोष है, आज के समय में आंशिक मंगल दोष सामान्य माना जाता है।" if score > 0 else "आपकी कुंडली में मंगल दोष नहीं है।"
    else:
        bot_response = f"You are {score}% manglik, a little bit of manglik is good in today's world" if score > 0 else "You are not manglik."

    cancellations = []
    mars_sign = p_resp["3"]["rasi_no"]
    if mars_house == 3 and mars_sign == 3:
        cancellations.append("Mars is in 3rd house & is in Gemini")
    elif mars_sign in [1, 8]:
        cancellations.append("Mars is in its own sign (Aries/Scorpio)")
    elif mars_sign == 10:
        cancellations.append("Mars is exalted in Capricorn")

    cancellation_score = 0.25 if cancellations else 0.0

    return {
        "status": 200,
        "response": {
            "factors": factors,
            "is_dosha_present_mars_from_lagna": is_m_lagna,
            "is_dosha_present_mars_from_moon": is_m_moon,
            "is_dosha_present": is_dosha_present,
            "is_anshik": is_anshik,
            "bot_response": bot_response,
            "score": score,
            "cancellation": {
                "cancellationScore": cancellation_score,
                "cancellationReason": cancellations
            }
        }
    }

def check_kaalsarp_dosha(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    details = calculate_planet_details(dob, tob, lat, lon, tz, lang)
    p_resp = details["response"]

    rahu_house = p_resp["8"]["house"]
    ketu_house = p_resp["9"]["house"]

    planet_houses = [
        p_resp[str(i)]["house"] for i in range(1, 8)
    ]

    def in_arc(h, start, end):
        if start <= end:
            return start <= h <= end
        else:
            return h >= start or h <= end

    arc_asc = all(in_arc(h, rahu_house, ketu_house) for h in planet_houses)
    arc_desc = all(in_arc(h, ketu_house, rahu_house) for h in planet_houses)

    has_kaalsarp = arc_asc or arc_desc
    direction = "Ascending" if arc_asc else ("Descending" if arc_desc else "None")
    
    ks_type = "None"
    lang = (lang or "en").lower().strip()
    if has_kaalsarp:
        ks_idx = (rahu_house - 1) % 12
        ks_type = KAALSARP_TYPES[ks_idx]
        desc = KAALSARP_DESCRIPTIONS.get(ks_type, "")
        tmpl = KAALSARP_BOT_HAS_DOSHA.get(lang, KAALSARP_BOT_HAS_DOSHA["en"])
        bot_msg = tmpl.format(dosha_name=ks_type, description=desc)
    else:
        bot_msg = KAALSARP_BOT_NO_DOSHA.get(lang, KAALSARP_BOT_NO_DOSHA["en"])

    remedies = KAALSARP_REMEDIES.get(lang, KAALSARP_REMEDIES["en"])

    # 1:1 match with VedicAstroAPI dosha/kaalsarp-dosh schema
    return {
        "status": 200,
        "response": {
            "is_dosha_present": has_kaalsarp,
            "dosha_direction": direction,
            "dosha_type": ks_type,
            "rahu_ketu_axis": f"{rahu_house}-{ketu_house}" if has_kaalsarp else "None",
            "bot_response": bot_msg,
            "remedies": remedies
        }
    }
