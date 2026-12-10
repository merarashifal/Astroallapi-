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

    # Lords of houses and planet->house / planet->rasi maps
    house_lords = {}
    for h in range(1, 13):
        h_sign = (asc_sign + (h - 1)) % 12
        house_lords[h] = SIGN_LORDS[h_sign]

    p_to_h = {
        "Sun": sun_house, "Moon": moon_house, "Mars": mars_house,
        "Mercury": mercury_house, "Jupiter": jupiter_house,
        "Venus": venus_house, "Saturn": saturn_house
    }
    p_to_sign = {
        p_data[str(i)]["full_name"]: p_data[str(i)]["rasi_no"] - 1
        for i in range(1, 8)
    }

    yogas_list = []
    raja_yoga_count = 0
    dhana_yoga_count = 0
    daridra_yoga_count = 0

    def _aspect_houses(p_name: str, p_h: int):
        res = {(p_h + 6) % 12 or 12}
        if p_name == "Mars":
            res.update({(p_h + 3) % 12 or 12, (p_h + 7) % 12 or 12})
        elif p_name == "Jupiter":
            res.update({(p_h + 4) % 12 or 12, (p_h + 8) % 12 or 12})
        elif p_name == "Saturn":
            res.update({(p_h + 2) % 12 or 12, (p_h + 9) % 12 or 12})
        return res

    def _in_relation(p1: str, p2: str) -> bool:
        if p1 == p2:
            return False
        h1, h2 = p_to_h[p1], p_to_h[p2]
        return h1 == h2 or (h2 in _aspect_houses(p1, h1) and h1 in _aspect_houses(p2, h2))

    # 1. Budha Aditya Yoga (Sun and Mercury conjunct)
    if sun_house == mercury_house:
        yogas_list.append({
            "yoga": "Budha Aditya Yoga",
            "meaning": "Budha Aditya Yoga signifies intelligence, skillfulness, and expertise in various endeavors.",
            "strength_in_percentage": 90,
            "planets_involved": ["Sun", "Mercury"],
            "houses_involved": [sun_house]
        })

    # 2. Vosi & Vesi Yogas (Planets in 12th / 2nd from Sun, excluding Moon/Rahu/Ketu)
    sun_12th = ((sun_house - 2) % 12) + 1
    sun_2nd = (sun_house % 12) + 1
    vosi_p = [p for p in house_planets[sun_12th] if p not in ["Moon", "Rahu", "Ketu"]]
    if vosi_p:
        yogas_list.append({
            "yoga": "Vosi Yoga",
            "meaning": "Vosi Yoga indicates skillfulness, charity, fame, knowledge, and physical strength.",
            "strength_in_percentage": 90,
            "planets_involved": ["Sun"] + vosi_p,
            "houses_involved": [sun_house, sun_12th]
        })
    vesi_p = [p for p in house_planets[sun_2nd] if p not in ["Moon", "Rahu", "Ketu"]]
    if vesi_p:
        yogas_list.append({
            "yoga": "Vesi Yoga",
            "meaning": "Vesi Yoga gives truthfulness, steady eloquence, balanced wisdom, and prosperity.",
            "strength_in_percentage": 85,
            "planets_involved": ["Sun"] + vesi_p,
            "houses_involved": [sun_house, sun_2nd]
        })

    # 3. Moon in Kendra from Sun
    angle_sun_moon = ((moon_house - sun_house) % 12) + 1
    if angle_sun_moon in [1, 4, 7, 10]:
        yogas_list.append({
            "yoga": "Moon is kendra from Sun",
            "meaning": "When the Moon is positioned in a kendra from the Sun, it typically results in moderate wealth, intelligence, and skills.",
            "strength_in_percentage": 90,
            "planets_involved": ["Sun", "Moon"],
            "houses_involved": [sun_house, moon_house]
        })

    # 4. Gajakesari Yoga (Jupiter in Kendra from Moon)
    angle_moon_jup = ((jupiter_house - moon_house) % 12) + 1
    if angle_moon_jup in [1, 4, 7, 10]:
        yogas_list.append({
            "yoga": "Gaja-Kesari Yoga",
            "meaning": "Gajakesari Yoga confers nobility, lasting fame, scholarly wisdom, and societal respect.",
            "strength_in_percentage": 95,
            "planets_involved": ["Moon", "Jupiter"],
            "houses_involved": [moon_house, jupiter_house]
        })

    # 5. Chandra-Mangala & Guru-Mangala Yogas (Conjunction or 7th mutual aspect)
    if mars_house == moon_house or ((moon_house - mars_house) % 12) == 6:
        yogas_list.append({
            "yoga": "Chandra-Mangala Yoga",
            "meaning": "Chandra-Mangala Yoga signifies material enterprise, financial drive, and sharp resourcefulness.",
            "strength_in_percentage": 80,
            "planets_involved": ["Moon", "Mars"],
            "houses_involved": list(dict.fromkeys([moon_house, mars_house]))
        })
    if jupiter_house == mars_house or ((jupiter_house - mars_house) % 12) == 6:
        yogas_list.append({
            "yoga": "Guru-Mangala Yoga",
            "meaning": "Guru-Mangala Yoga combines disciplined action with ethical wisdom and leadership.",
            "strength_in_percentage": 85,
            "planets_involved": ["Jupiter", "Mars"],
            "houses_involved": list(dict.fromkeys([jupiter_house, mars_house]))
        })

    # 6. Sunapha, Anapha, Duradhara Yogas (Planets excluding Sun/Rahu/Ketu in 2nd / 12th from Moon)
    moon_12th = ((moon_house - 2) % 12) + 1
    moon_2nd = (moon_house % 12) + 1
    m12_p = [p for p in house_planets[moon_12th] if p not in ["Sun", "Rahu", "Ketu"]]
    m2_p = [p for p in house_planets[moon_2nd] if p not in ["Sun", "Rahu", "Ketu"]]
    if m12_p and m2_p:
        yogas_list.append({
            "yoga": "Duradhara Yoga",
            "meaning": "Duradhara Yoga indicates comfort, charitable disposition, wealth accumulation, and supportive allies.",
            "strength_in_percentage": 85,
            "planets_involved": m2_p + m12_p,
            "houses_involved": [moon_2nd, moon_12th]
        })
        dhana_yoga_count += 1
    elif m12_p:
        yogas_list.append({
            "yoga": "Anaphaa Yoga",
            "meaning": "Anaphaa Yoga suggests good status, a pleasing appearance, reputation, and robust health.",
            "strength_in_percentage": 85,
            "planets_involved": m12_p,
            "houses_involved": [moon_12th]
        })
    elif m2_p:
        yogas_list.append({
            "yoga": "Sunaphaa Yoga",
            "meaning": "Sunaphaa Yoga bestows self-earned prosperity, intelligence, and respected standing.",
            "strength_in_percentage": 85,
            "planets_involved": m2_p,
            "houses_involved": [moon_2nd]
        })

    # 7. Pancha Mahapurusha Yogas (Mars, Mercury, Jupiter, Venus, Saturn in Own/Exalted sign in Kendra 1,4,7,10)
    PANCHA_RULES = [
        ("Ruchaka Yoga", "Mars", {0, 7, 9}),
        ("Bhadra Yoga", "Mercury", {2, 5}),
        ("Hamsa Yoga", "Jupiter", {8, 11, 3}),
        ("Malavya Yoga", "Venus", {1, 6, 11}),
        ("Sasa Yoga", "Saturn", {9, 10, 6}),
    ]
    for y_name, pl, signs_ok in PANCHA_RULES:
        if p_to_h[pl] in [1, 4, 7, 10] and p_to_sign[pl] in signs_ok:
            yogas_list.append({
                "yoga": y_name,
                "meaning": f"{y_name} is a Pancha Mahapurusha Yoga conferring command, stature, and lasting achievement.",
                "strength_in_percentage": 95,
                "planets_involved": [pl],
                "houses_involved": [p_to_h[pl]]
            })
            raja_yoga_count += 1

    # 8. Classical Nabhasa Sankhya Yogas based on distinct occupied houses (7 grahas)
    occ_7 = sorted(set(p_to_h.values()))
    sankhya_map = {
        7: ("Vallaki Yoga", "Vallaki Yoga confers artistic taste, learning, comforts, and cordial social grace."),
        6: ("Daama Yoga", "Daama Yoga signifies generosity, helpful nature, prosperous possessions, and broad mindedness."),
        5: ("Paasa Yoga", "Paasa Yoga brings enterprise, resourcefulness, large networks, and diligent work."),
        4: ("Kedaara Yoga", "Kedaara Yoga is associated with agricultural and productive ventures, contentment, and helpful nature."),
        3: ("Soola Yoga", "Soola Yoga signifies sharp analytical intellect, valour, and resilience through challenges."),
        2: ("Yuga Yoga", "Yuga Yoga gives concentrated focus on traditional ethics and disciplined livelihood."),
        1: ("Gola Yoga", "Gola Yoga indicates deep self-reliance and enduring karmic focus.")
    }
    if len(occ_7) in sankhya_map:
        sname, smeaning = sankhya_map[len(occ_7)]
        yogas_list.append({
            "yoga": sname,
            "meaning": smeaning,
            "strength_in_percentage": 85,
            "planets_involved": sorted(p_to_h.keys()),
            "houses_involved": occ_7
        })

    # 9. Bhaarathi & Chaamara Yogas
    if house_lords[2] and p_to_h[house_lords[2]] in [1, 4, 5, 7, 9, 10] and (
        jupiter_house in [1, 2, 5, 9, 10, 11] or mercury_house in [1, 4, 5, 7, 9, 10]
    ):
        yogas_list.append({
            "yoga": "Bhaarathi Yoga",
            "meaning": "Bhaarathi Yoga represents learning, eloquence, reputation, and cultural refinement.",
            "strength_in_percentage": 90,
            "planets_involved": list(dict.fromkeys([house_lords[2], "Jupiter", "Mercury"])),
            "houses_involved": [p_to_h[house_lords[2]], jupiter_house]
        })

    lagna_lord = house_lords[1]
    if p_to_h[lagna_lord] in [1, 2, 4, 5, 7, 9, 10] and (
        7 in _aspect_houses(lagna_lord, p_to_h[lagna_lord]) or jupiter_house in _aspect_houses(lagna_lord, p_to_h[lagna_lord])
        or sum(1 for bn in ["Jupiter", "Venus", "Mercury"] if p_to_h[bn] in [1, 7, 9, 10]) >= 2
    ):
        yogas_list.append({
            "yoga": "Chaamara Yoga",
            "meaning": "Chaamara Yoga signifies leadership, respect among peers, longevity, and scholarly command.",
            "strength_in_percentage": 85,
            "planets_involved": [lagna_lord],
            "houses_involved": [p_to_h[lagna_lord]]
        })

    # 10. Dynamic Raja Yogas (Kendra lords [1,4,7,10] connected with Trikona lords [5,9], plus Raja Sambandha & Yogakaraka)
    kendra_lords = {house_lords[h]: h for h in [1, 4, 7, 10]}
    trikona_lords = {house_lords[h]: h for h in [5, 9]}
    seen_ry = set()
    for kl, kh in kendra_lords.items():
        for tl, th in trikona_lords.items():
            if kl != tl and (kl, tl) not in seen_ry and _in_relation(kl, tl):
                seen_ry.add((kl, tl))
                seen_ry.add((tl, kl))
                yname = "Dharma-Karmadhipati Yoga" if {kh, th} == {9, 10} else "Raja Yoga"
                yogas_list.append({
                    "yoga": yname,
                    "meaning": f"{yname} arises from connection of Kendra ({kh}) and Trikona ({th}) lords, conferring authority and success.",
                    "strength_in_percentage": 85,
                    "planets_involved": [kl, tl],
                    "houses_involved": list(dict.fromkeys([p_to_h[kl], p_to_h[tl]]))
                })
                raja_yoga_count += 1

    if house_lords[9] != house_lords[10] and not any(y["yoga"] == "Dharma-Karmadhipati Yoga" for y in yogas_list):
        l9, l10 = house_lords[9], house_lords[10]
        if p_to_h[l9] in [1, 4, 5, 7, 9, 10] and p_to_h[l10] in [1, 4, 5, 7, 9, 10]:
            yogas_list.append({
                "yoga": "Dharma-Karmadhipati Yoga",
                "meaning": "Dharma-Karmadhipati Yoga arises from 9th and 10th lords occupying strong Kendra/Trikona positions.",
                "strength_in_percentage": 85,
                "planets_involved": [l9, l10],
                "houses_involved": [10, 9]
            })
            raja_yoga_count += 1

    # Single-factor Raaja Yoga (lord of 9 or 10 in Kendra/Trikona, and Yogakaraka shared Kendra+Trikona lord)
    YOGAKARAKA = {0: "Saturn", 1: "Saturn", 3: "Mars", 4: "Mars", 6: "Saturn", 7: "Venus", 9: "Venus", 10: "Venus"}
    yk_planet = YOGAKARAKA.get(asc_sign)
    for yh in [9, 10]:
        yl = house_lords[yh]
        if p_to_h[yl] in [1, 4, 5, 7, 9, 10]:
            yogas_list.append({
                "yoga": "Raaja Yoga",
                "meaning": f"Lord of house {yh} ({yl}) placed strongly in house {p_to_h[yl]} supports career stature and good fortune.",
                "strength_in_percentage": 80,
                "planets_involved": [yl],
                "houses_involved": [p_to_h[yl]]
            })
            raja_yoga_count += 1

    if p_to_h[house_lords[9]] in [1, 4, 5, 7, 9, 10] and (
        _in_relation(house_lords[9], house_lords[1]) or p_to_h[house_lords[9]] in [5, 9]
    ):
        yogas_list.append({
            "yoga": "Raja Sambandha Yoga",
            "meaning": "Raja Sambandha Yoga bestows strategic intelligence, high advisory standing, and fame.",
            "strength_in_percentage": 85,
            "planets_involved": [house_lords[9]],
            "houses_involved": [p_to_h[house_lords[9]]]
        })
        raja_yoga_count += 1

    if p_to_h[lagna_lord] in [2, 6, 8, 12] or _in_relation(lagna_lord, house_lords[8]):
        yogas_list.append({
            "yoga": "Raaja Yoga Bhanga",
            "meaning": "Affliction or dusthana placement moderates Raja Yoga results, calling for sustained persistence.",
            "strength_in_percentage": 60,
            "planets_involved": [lagna_lord],
            "houses_involved": [1, p_to_h[lagna_lord]]
        })

    # 11. Harsha / Sarala / Vimala & Vipareeta Raja Yoga (6th, 8th, or 12th lord in dusthana)
    if p_to_h[house_lords[6]] == 6:
        yogas_list.append({
            "yoga": "Harsha Yoga",
            "meaning": "Harsha Yoga gives resilience over adversity, good health, and contentment.",
            "strength_in_percentage": 85,
            "planets_involved": [house_lords[6]],
            "houses_involved": [6]
        })
        raja_yoga_count += 1
    for dh in [6, 8, 12]:
        dl = house_lords[dh]
        if p_to_h[dl] in [6, 8, 12] and not (dh == 6 and p_to_h[dl] == 6):
            yogas_list.append({
                "yoga": "Vipareeta Raaja Yoga",
                "meaning": "Vipareeta Raaja Yoga represents individuals who achieve success by overcoming obstacles.",
                "strength_in_percentage": 85,
                "planets_involved": [dl],
                "houses_involved": [dh, p_to_h[dl]]
            })
            raja_yoga_count += 1

    # 12. Dynamic Dhana Yogas (Wealth lords 2, 11 with Trikona lords 1, 5, 9 + Yogakaraka wealth + 2nd lord in Kendra/Trikona)
    seen_dy = set()
    for wh in [2, 11]:
        wl = house_lords[wh]
        for th in [1, 5, 9]:
            tl = house_lords[th]
            if wl != tl and (wl, tl) not in seen_dy and _in_relation(wl, tl):
                seen_dy.add((wl, tl))
                seen_dy.add((tl, wl))
                yogas_list.append({
                    "yoga": "Dhana Yoga",
                    "meaning": f"Wealth lord ({wh}) connects with auspicious lord ({th}), generating financial prosperity.",
                    "strength_in_percentage": 80,
                    "planets_involved": [wl, tl],
                    "houses_involved": list(dict.fromkeys([p_to_h[wl], p_to_h[tl]]))
                })
                dhana_yoga_count += 1
    if house_lords[2] != yk_planet and p_to_h[house_lords[2]] in [1, 2, 5, 7, 9, 10, 11] and not any(
        y["yoga"] == "Dhana Yoga" for y in yogas_list
    ):
        yogas_list.append({
            "yoga": "Dhana Yoga",
            "meaning": f"2nd lord ({house_lords[2]}) placed well in house {p_to_h[house_lords[2]]} strengthens accumulated wealth.",
            "strength_in_percentage": 80,
            "planets_involved": [house_lords[2]],
            "houses_involved": [p_to_h[house_lords[2]]]
        })
        dhana_yoga_count += 1
    if yk_planet and p_to_h[yk_planet] in [1, 2, 4, 5, 7, 9, 10, 11]:
        yogas_list.append({
            "yoga": "Dhana Yoga by Yogakaraka",
            "meaning": f"Yogakaraka planet ({yk_planet}) positioned in house {p_to_h[yk_planet]} bestows strong financial uplift.",
            "strength_in_percentage": 85,
            "planets_involved": [yk_planet],
            "houses_involved": [p_to_h[yk_planet]]
        })
        dhana_yoga_count += 1

    # 13. Dynamic Daridra Yogas (Wealth/Dharma lords placed in 6, 8, 12 OR afflicted by dusthana lords / nodes)
    for lh in [1, 2, 5, 9, 10, 11]:
        ll = house_lords[lh]
        in_dusthana = p_to_h[ll] in [6, 8, 12]
        with_node = p_to_h[ll] in (rahu_house, ketu_house) and lh in [1, 2, 9, 11]
        with_dusth = any(p_to_h[ll] == p_to_h[house_lords[dh]] and ll != house_lords[dh] for dh in [6, 8, 12]) and lh in [2, 9, 10, 11]
        if (in_dusthana and ll not in [house_lords[6], house_lords[8], house_lords[12]]) or with_node or with_dusth:
            yogas_list.append({
                "yoga": "Daridra Yoga",
                "meaning": f"Lord of house {lh} ({ll}) experiences dusthana/nodal affliction in house {p_to_h[ll]}, requiring financial prudence.",
                "strength_in_percentage": 60,
                "planets_involved": [ll],
                "houses_involved": [lh, p_to_h[ll]]
            })
            daridra_yoga_count += 1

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
