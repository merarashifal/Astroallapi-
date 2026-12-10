import math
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
    venus_house = p_resp.get("6", {}).get("house", 0)
    saturn_house = p_resp["7"]["house"]
    rahu_house = p_resp["8"]["house"]
    ketu_house = p_resp["9"]["house"]

    is_m_lagna = mars_house in [1, 2, 4, 7, 8, 12]
    mars_from_moon = ((mars_house - moon_house) % 12) + 1
    is_m_moon = mars_from_moon in [1, 2, 4, 6, 7, 8, 12]

    # Mars associations via house conjunction / VA aspect geometry
    is_venus_assoc = bool(venus_house and ((venus_house - mars_house) % 12) in [0, 3, 5, 6, 7])
    is_saturn_assoc = bool(saturn_house and ((saturn_house - mars_house) % 12) in [0, 3, 6, 10])

    # Saturn in 1, 2, 4, 7, 8, 12 from Lagna
    manglik_by_saturn = saturn_house in [1, 2, 4, 7, 8, 12]

    # Rahu-Ketu in 1-7 or 2-8 axis from Lagna
    rk_axis = rahu_house in [1, 2, 7, 8]

    def _ord(h: int) -> str:
        if 11 <= h % 100 <= 13:
            suf = "th"
        else:
            suf = {1: "st", 2: "nd", 3: "rd"}.get(h % 10, "th")
        return f"{h}{suf}"

    score = 0.0
    if is_m_lagna and is_m_moon:
        score += 22.0 if is_venus_assoc else 22.5
    elif is_m_lagna or is_m_moon:
        score += 11.0 if is_venus_assoc else 11.5
    if is_venus_assoc:
        score += 6.0
    if is_saturn_assoc:
        score += 11.0
    if manglik_by_saturn:
        score += 25.0
    if rk_axis:
        score += 25.0

    score = int(score) if score == int(score) else round(score, 1)

    lang = (lang or "en").lower().strip()
    is_hi = (lang == "hi")
    factors = []
    if is_hi:
        mars_parts_hi = []
        if is_m_lagna:
            mars_parts_hi.append(f"मंगल {mars_house} लग्ना चार्ट गृह में ")
        if is_m_moon:
            mars_parts_hi.append(f"मंगल चन्द्रमा गृह चार्ट में  {mars_from_moon}")
        if is_venus_assoc:
            mars_parts_hi.append("मंगल-शुक्र की संगति ")
        if is_saturn_assoc:
            mars_parts_hi.append("मंगल-शनी की संगति ")
        if mars_parts_hi:
            factors.append(",".join(mars_parts_hi) + ", उपरोक्त कारकों के कारण मांगलिक दोष बनता है")
        extra_hi = []
        if manglik_by_saturn:
            extra_hi.append(f"शनि {saturn_house} वें भाव में")
        if rk_axis:
            extra_hi.append(f"राहु और केतु {rahu_house}-{ketu_house} अक्ष में")
        if extra_hi:
            factors.append(" , ".join(extra_hi) + " आपको मांगलिक बनता है |")
    else:
        mars_parts = []
        if is_m_lagna:
            mars_parts.append(f"Mars in the {_ord(mars_house)} house in Lagna chart")
        if is_m_moon:
            mars_parts.append(f"Mars in the {_ord(mars_from_moon)} house in Moon chart")
        if is_venus_assoc:
            mars_parts.append("Mars-Venus association")
        if is_saturn_assoc:
            mars_parts.append("Mars-Saturn association")
        if mars_parts:
            if len(mars_parts) == 1:
                m_str = mars_parts[0]
            else:
                m_str = ", ".join(mars_parts[:-1]) + ", and " + mars_parts[-1]
            factors.append(f"Manglik dosha is created by {m_str}.")
        if rk_axis and manglik_by_saturn:
            factors.append(f"manglik dosha is created by rahu-ketu in {rahu_house}-{ketu_house} axis and saturn in house {saturn_house}.")
        elif rk_axis:
            factors.append(f"manglik dosha is created by rahu-ketu in {rahu_house}-{ketu_house} axis.")
        elif manglik_by_saturn:
            factors.append(f"manglik dosha is created by saturn in house {saturn_house}.")

    # Aspects onto sensitive marriage houses [1, 4, 7, 8, 12]
    sensitive = {1, 4, 7, 8, 12}
    aspects = []
    aspect_specs = [
        ("Rahu", "राहु", rahu_house, [4, 6, 8]),
        ("Ketu", "केतु", ketu_house, [4, 6, 8]),
        ("Saturn", "शनि", saturn_house, [2, 6, 9]),
        ("Mars", "मंगल", mars_house, [3, 6, 7]),
    ]
    for p_en, p_hi, h_pos, offsets in aspect_specs:
        hits = [((h_pos - 1 + off) % 12) + 1 for off in offsets]
        hits = [x for x in hits if x in sensitive]
        if not hits:
            continue
        if is_hi:
            tgt_hi = ",".join(str(x) for x in hits)
            aspects.append(f"भाव {h_pos} से {p_hi} {tgt_hi} वें भाव को देखता है")
        else:
            ords = [_ord(x) for x in hits]
            if len(ords) == 1:
                t_str = ords[0]
            elif len(ords) == 2:
                t_str = f"{ords[0]} and {ords[1]}"
            else:
                t_str = f"{', '.join(ords[:-1])} and {ords[-1]}"
            aspects.append(f"{p_en} in the {_ord(h_pos)} is aspecting the {t_str}")

    tmpl = MANGLIK_BOT_RESPONSE.get(lang, MANGLIK_BOT_RESPONSE["en"])
    bot_response = tmpl.format(score=score)

    # 1:1 match with VedicAstroAPI dosha/manglik-dosh schema
    return {
        "status": 200,
        "response": {
            "rahu_ketu_axis": f"{rahu_house}-{ketu_house}",
            "manglik_by_mars": bool(is_m_lagna or is_m_moon or is_venus_assoc or is_saturn_assoc),
            "factors": factors,
            "bot_response": bot_response,
            "manglik_by_saturn": manglik_by_saturn,
            "manglik_by_rahuketu": rk_axis,
            "aspects": aspects,
            "score": score
        }
    }

def check_mangal_dosha(dob: str, tob: str = "12:00", lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5, lang: str = "en"):
    details = calculate_planet_details(dob, tob, lat, lon, tz, lang)
    p_resp = details["response"]

    mars_house = p_resp["3"]["house"]
    moon_house = p_resp["2"]["house"]
    venus_house = p_resp.get("6", {}).get("house", 0)
    saturn_house = p_resp.get("7", {}).get("house", 0)
    rahu_house = p_resp.get("8", {}).get("house", 0)
    mars_sign = p_resp["3"]["rasi_no"]
    rahu_sign = p_resp.get("8", {}).get("rasi_no", 0)

    is_m_lagna_factor = mars_house in [1, 2, 4, 6, 7, 8, 12]
    is_m_lagna = mars_house in [1, 4, 7, 8, 12]
    mars_from_moon = ((mars_house - moon_house) % 12) + 1
    is_m_moon = mars_from_moon in [1, 2, 4, 6, 7, 8, 12]

    is_venus_assoc = bool(venus_house and ((venus_house - mars_house) % 12) in [0, 3, 5, 6, 7])
    is_saturn_assoc = bool(
        saturn_house and ((saturn_house - mars_house) % 12) in [0, 3, 6, 10]
    )
    is_rahu_mars = rahu_house in [1, 7] and rahu_sign in [1, 8]

    is_hi = ((lang or "en").lower().strip() == "hi")
    sign_names_en = {
        1: "Aries", 2: "Taurus", 3: "Gemini", 4: "Cancer", 5: "Leo", 6: "Virgo",
        7: "Libra", 8: "Scorpio", 9: "Sagittarius", 10: "Capricorn", 11: "Aquarius", 12: "Pisces",
    }
    factors = {}
    pts = 0

    if is_m_lagna_factor:
        pts += 2
        h1, h2, h3 = (mars_house + 3) % 12 or 12, (mars_house + 6) % 12 or 12, (mars_house + 7) % 12 or 12
        factors["mars"] = (
            f"{mars_house} में मंगल उपस्थित है और {h1}, {h2}, {h3} घर की ओर देख रहा है, यह आपके लिए मंगल दोष बना रहा है।"
            if is_hi else
            f"Mangal dosh is created by, mars in house {mars_house}, aspecting the houses {h1}, {h2} and {h3}"
        )

    if is_m_moon:
        pts += 2
        m1, m2, m3 = (mars_from_moon + 3) % 12 or 12, (mars_from_moon + 6) % 12 or 12, (mars_from_moon + 7) % 12 or 12
        factors["moon"] = (
            f"चंद्रमा की स्थिति से गणना करने पर, {mars_from_moon} में मंगल मौजूद है, और {m1}, {m2}, {m3} घर की ओर देख रहा है, यह आपके लिए मंगल दोष बना रहा है।"
            if is_hi else
            f"Mangal dosh from moon lagna, mars in house {mars_from_moon}, aspecting the houses {m1}, {m2} and {m3}"
        )

    if is_venus_assoc:
        pts += 1
        factors["venus"] = (
            f"मंगल-शुक्र युति/दृष्टि: मंगल {mars_house} वें भाव में और शुक्र {venus_house} वें भाव में स्थित है।"
            if is_hi else
            f"mars-venus association/aspect, mars in house {mars_house} and venus in {venus_house}"
        )

    if is_saturn_assoc:
        pts += 2
        factors["saturn"] = (
            f"मंगल-शनि युति/दृष्टि: मंगल {mars_house} वें भाव में और शनि {saturn_house} वें भाव में स्थित है।"
            if is_hi else
            f"Mangal dosh along with mars-saturn association/aspect, mars in house {mars_house} and saturn in house {saturn_house}"
        )

    if is_rahu_mars:
        pts += 2
        rs_name = sign_names_en.get(rahu_sign, "")
        factors["rahu"] = (
            f"राहु {rahu_house} वें भाव में मंगल के समान फल दे रहा है।"
            if is_hi else
            f"Rahu transforming into mars in house {rahu_house} in the sign of {rs_name}"
        )

    score = math.ceil((pts * 100) / 9) if pts > 0 else 0
    is_dosha_present = pts > 0
    is_anshik = False

    if score == 0:
        bot_response = "आपकी कुंडली में मंगल दोष नहीं है।" if is_hi else "You are not manglik."
    elif score <= 45:
        bot_response = (
            f"आपका मंगल दोष स्कोर है {score}% आपको किसी ज्योतिषी से सलाह लेनी चाहिए"
            if is_hi else
            f"You are {score}% manglik, a little bit of manglik is good in today's world"
        )
    else:
        bot_response = (
            f"आपकी कुंडली में {score}% मंगल दोष है, किसी ज्योतिषी से सलाह लेना उचित रहेगा।"
            if is_hi else
            f"You are {score}% manglik, It is good to consult an astrologer"
        )

    cancellations = []
    ms_name = sign_names_en.get(mars_sign, "")
    if mars_house in [2, 3] and mars_sign == 3:
        cancellations.append("Mars is in 3rd house & is in Gemini")
    elif mars_house == 8 and mars_sign in [9, 10, 12]:
        cancellations.append(f"Mars is in 8th house & is in {ms_name}")
    elif mars_sign in [1, 5, 11]:
        cancellations.append(f"Mars is in it's own or friendly sign of {ms_name}")

    cancellation_score = 0.25 if cancellations else 0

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
