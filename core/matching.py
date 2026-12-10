import swisseph as swe
from core.ephemeris import parse_date_time, get_julian_day, SIGNS_EN, NAKSHATRAS_EN

VARNA_NAMES = ["Brahmin", "Kshatriya", "Vaishya", "Shudra"]
VARNA_ELEMENTS = {
    3: "Brahmin", 7: "Brahmin", 11: "Brahmin",   # Water signs (Cancer, Scorpio, Pisces)
    0: "Kshatriya", 4: "Kshatriya", 8: "Kshatriya", # Fire signs (Aries, Leo, Sagittarius)
    1: "Vaishya", 5: "Vaishya", 9: "Vaishya",     # Earth signs (Taurus, Virgo, Capricorn)
    2: "Shudra", 6: "Shudra", 10: "Shudra"        # Air signs (Gemini, Libra, Aquarius)
}
VARNA_RANK = {"Brahmin": 4, "Kshatriya": 3, "Vaishya": 2, "Shudra": 1}

VASHYA_NAMES = [
    "Chatushpada", "Chatushpada", "Manava", "Jalachara", "Vanachara",
    "Manava", "Manava", "Keeta", "Manava", "Jalachara", "Manava", "Jalachara"
]

GANA_NAMES = ["deva", "manushya", "rakshasa"]
GANA_MAP = [
    0, 1, 2, 1, 0, 1, 0, 0, 2, 2, 1, 1, 0, 2, 0, 2, 0, 2, 2, 1, 1, 0, 2, 2, 1, 1, 0
]

NADI_NAMES = ["Adi", "Madhya", "Antya"]
NADI_MAP = [
    0, 1, 2, 2, 1, 0, 0, 1, 2, 2, 1, 0, 0, 1, 2, 2, 1, 0, 0, 1, 2, 2, 1, 0, 0, 1, 2
]

YONI_ANIMALS = [
    "horse", "elephant", "sheep", "serpent", "serpent", "dog", "cat", "sheep", "cat",
    "rat", "rat", "cow", "buffalo", "tiger", "buffalo", "tiger", "deer", "deer",
    "dog", "monkey", "mongoose", "monkey", "lion", "horse", "lion", "cow", "elephant"
]

# Authentic 14x14 Ashtakoot Yoni Compatibility Matrix (0=Sworn Enemy, 1=Hostile, 2=Neutral, 3=Friendly, 4=Identical)
YONI_ORDER = [
    "horse", "elephant", "sheep", "serpent", "dog", "cat", "rat",
    "cow", "buffalo", "tiger", "deer", "monkey", "mongoose", "lion"
]
_YONI_ROWS = {
    "horse":    [4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 3, 3, 2, 1],
    "elephant": [2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 3, 2, 0],
    "sheep":    [2, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1],
    "serpent":  [3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2],
    "dog":      [2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1],
    "cat":      [2, 2, 2, 1, 2, 4, 0, 2, 2, 1, 3, 3, 2, 1],
    "rat":      [2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 1, 2],
    "cow":      [1, 2, 3, 1, 2, 2, 2, 4, 3, 0, 3, 2, 2, 1],
    "buffalo":  [0, 3, 3, 1, 2, 2, 2, 3, 4, 1, 2, 2, 2, 1],
    "tiger":    [1, 1, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 2, 1],
    "deer":     [3, 2, 2, 2, 0, 3, 2, 3, 2, 1, 4, 2, 2, 1],
    "monkey":   [3, 3, 0, 2, 2, 3, 2, 2, 2, 1, 2, 4, 3, 2],
    "mongoose": [2, 2, 3, 0, 1, 2, 1, 2, 2, 2, 2, 3, 4, 2],
    "lion":     [1, 0, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 2, 4],
}

def get_yoni_score(y1: str, y2: str) -> int:
    k1 = "sheep" if y1 == "goat" else y1
    k2 = "sheep" if y2 == "goat" else y2
    if k1 in _YONI_ROWS and k2 in YONI_ORDER:
        return _YONI_ROWS[k1][YONI_ORDER.index(k2)]
    return 4 if k1 == k2 else 2

PLANET_FRIENDS = {
    "Sun": {"friends": ["Moon", "Mars", "Jupiter"], "neutrals": ["Mercury"], "enemies": ["Venus", "Saturn"]},
    "Moon": {"friends": ["Sun", "Mercury"], "neutrals": ["Mars", "Jupiter", "Venus", "Saturn"], "enemies": []},
    "Mars": {"friends": ["Sun", "Moon", "Jupiter"], "neutrals": ["Venus", "Saturn"], "enemies": ["Mercury"]},
    "Mercury": {"friends": ["Sun", "Venus"], "neutrals": ["Mars", "Jupiter", "Saturn"], "enemies": ["Moon"]},
    "Jupiter": {"friends": ["Sun", "Moon", "Mars"], "neutrals": ["Saturn"], "enemies": ["Mercury", "Venus"]},
    "Venus": {"friends": ["Mercury", "Saturn"], "neutrals": ["Mars", "Jupiter"], "enemies": ["Sun", "Moon"]},
    "Saturn": {"friends": ["Mercury", "Venus"], "neutrals": ["Jupiter"], "enemies": ["Sun", "Moon", "Mars"]}
}

SIGN_LORDS_LIST = [
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"
]

NAKSHATRAS = NAKSHATRAS_EN
SIGN_LORDS = {SIGNS_EN[i]: SIGN_LORDS_LIST[i] for i in range(12)}
NAKSHATRA_DATA = {
    NAKSHATRAS_EN[i]: {
        "gana": GANA_NAMES[GANA_MAP[i]],
        "yoni": YONI_ANIMALS[i],
        "nadi": NADI_NAMES[NADI_MAP[i]],
        "lord": "Ketu"
    }
    for i in range(27)
}

TARA_NAMES = [
    "Janma", "Sampat", "Vipat", "Kshema", "Pratyak", "Sadhak", "Vadh", "Mitra", "Ati-Mitra"
]

def calculate_ashtakoot(*args, **kwargs):
    res = calculate_ashtakoot_matching(*args, **kwargs)
    return res["response"] if "response" in res else res


def calculate_ashtakoot_matching(boy_dob: str, boy_tob: str, boy_lat: float, boy_lon: float, boy_tz: float,
                                 girl_dob: str, girl_tob: str, girl_lat: float, girl_lon: float, girl_tz: float):
    # Boy Moon
    by, bm, bd, bh, bmin, bs = parse_date_time(boy_dob, boy_tob)
    b_jd = get_julian_day(by, bm, bd, bh, bmin, bs, boy_tz)
    b_res, _ = swe.calc_ut(b_jd, swe.MOON, swe.FLG_SIDEREAL)
    b_moon = b_res[0] % 360.0

    # Girl Moon
    gy, gm, gd, gh, gmin, gs = parse_date_time(girl_dob, girl_tob)
    g_jd = get_julian_day(gy, gm, gd, gh, gmin, gs, girl_tz)
    g_res, _ = swe.calc_ut(g_jd, swe.MOON, swe.FLG_SIDEREAL)
    g_moon = g_res[0] % 360.0

    b_sign = int(b_moon / 30.0)
    g_sign = int(g_moon / 30.0)

    b_nak = int(b_moon / (360.0 / 27.0))
    g_nak = int(g_moon / (360.0 / 27.0))

    # 1. Varna (Max: 1)
    b_v_name = VARNA_ELEMENTS[b_sign]
    g_v_name = VARNA_ELEMENTS[g_sign]
    varna_pts = 1 if VARNA_RANK[b_v_name] >= VARNA_RANK[g_v_name] else 0

    # 2. Vashya (Max: 2)
    b_vasya = VASHYA_NAMES[b_sign]
    g_vasya = VASHYA_NAMES[g_sign]
    VASYA_PAIRS = {
        0: [4, 7], 1: [3, 6], 2: [5], 3: [4, 7, 8], 4: [6], 5: [2, 11],
        6: [9, 5], 7: [3], 8: [11], 9: [0, 10], 10: [0], 11: [9]
    }
    if b_sign == g_sign:
        vasya_pts = 2
    elif g_sign in VASYA_PAIRS.get(b_sign, []) and b_sign in VASYA_PAIRS.get(g_sign, []):
        vasya_pts = 2
    elif g_sign in VASYA_PAIRS.get(b_sign, []) or b_sign in VASYA_PAIRS.get(g_sign, []):
        vasya_pts = 1
    elif b_vasya == g_vasya:
        vasya_pts = 1
    else:
        vasya_pts = 0

    # 3. Tara (Max: 3) — inclusive star count from partner's nakshatra (+1 mod 9)
    b_tara_idx = (g_nak - b_nak + 1) % 9
    g_tara_idx = (b_nak - g_nak + 1) % 9
    b_tara_name = TARA_NAMES[b_tara_idx]
    g_tara_name = TARA_NAMES[g_tara_idx]
    
    t1 = b_tara_idx % 2
    t2 = g_tara_idx % 2
    if t1 != 0 and t2 != 0:
        tara_pts = 3
    elif t1 != 0 or t2 != 0:
        tara_pts = 1.5
    else:
        tara_pts = 0

    # 4. Yoni (Max: 4)
    b_yoni = "goat" if b_nak == 7 else YONI_ANIMALS[b_nak]
    g_yoni = "goat" if g_nak == 7 else YONI_ANIMALS[g_nak]
    yoni_pts = get_yoni_score(b_yoni, g_yoni)

    # 5. Graha Maitri (Max: 5)
    b_lord = SIGN_LORDS_LIST[b_sign]
    g_lord = SIGN_LORDS_LIST[g_sign]
    if b_lord == g_lord:
        maitri_pts = 5
    else:
        b_friends = PLANET_FRIENDS.get(b_lord, {})
        g_friends = PLANET_FRIENDS.get(g_lord, {})
        is_b_friend = g_lord in b_friends.get("friends", [])
        is_g_friend = b_lord in g_friends.get("friends", [])
        if is_b_friend and is_g_friend:
            maitri_pts = 5
        elif (is_b_friend and g_lord in b_friends.get("neutrals", [])) or (is_g_friend and b_lord in g_friends.get("neutrals", [])):
            maitri_pts = 4
        elif g_lord in b_friends.get("neutrals", []) and b_lord in g_friends.get("neutrals", []):
            maitri_pts = 3
        else:
            maitri_pts = 0.5

    # 6. Gana (Max: 6)
    b_gana_idx = GANA_MAP[b_nak]
    g_gana_idx = GANA_MAP[g_nak]
    b_gana = GANA_NAMES[b_gana_idx]
    g_gana = GANA_NAMES[g_gana_idx]
    if b_gana_idx == g_gana_idx:
        gana_pts = 6
    elif (b_gana_idx == 0 and g_gana_idx == 1) or (b_gana_idx == 1 and g_gana_idx == 0):
        gana_pts = 5
    elif (b_gana_idx == 0 and g_gana_idx == 2):
        gana_pts = 1
    else:
        gana_pts = 0

    # 7. Bhakoot (Max: 7)
    diff = abs(b_sign - g_sign)
    rel_dist = diff + 1 if diff < 6 else 13 - diff
    if rel_dist in [2, 6, 5]:
        bhakoot_pts = 0
    else:
        bhakoot_pts = 7

    # 8. Nadi (Max: 8)
    b_nadi_idx = NADI_MAP[b_nak]
    g_nadi_idx = NADI_MAP[g_nak]
    b_nadi = NADI_NAMES[b_nadi_idx]
    g_nadi = NADI_NAMES[g_nadi_idx]
    nadi_pts = 0 if b_nadi_idx == g_nadi_idx else 8

    total_score = varna_pts + vasya_pts + tara_pts + yoni_pts + maitri_pts + gana_pts + bhakoot_pts + nadi_pts

    if total_score >= 28:
        bot_resp = f"Amazing! Your score as per ashtakoot match is {total_score} out of 36, great match."
    elif total_score >= 18:
        bot_resp = f"Good match! Your score as per ashtakoot match is {total_score} out of 36, auspicious match."
    else:
        bot_resp = f"Moderate match. Your score as per ashtakoot match is {total_score} out of 36. Remedial consultation recommended."

    # Structured interpretation highlights
    pillars = [
        ("Nadi", nadi_pts, 8),
        ("Bhakoot", bhakoot_pts, 7),
        ("Gana", gana_pts, 6),
        ("Grahamaitri", maitri_pts, 5),
        ("Yoni", yoni_pts, 4),
        ("Tara", tara_pts, 3),
        ("Vasya", vasya_pts, 2),
        ("Varna", varna_pts, 1),
    ]
    strong_pillars = [f"{name} ({pts}/{mx})" for name, pts, mx in pillars if pts >= mx * 0.6]
    watch_outs = [f"{name} ({pts}/{mx})" for name, pts, mx in pillars if pts <= mx * 0.5]

    # 1:1 match with VedicAstroAPI matching/ashtakoot schema
    return {
        "status": 200,
        "response": {
            "tara": {
                "boy_tara": b_tara_name,
                "girl_tara": g_tara_name,
                "tara": tara_pts,
                "description": "Comfort - Prosperity - Health",
                "name": "Tara",
                "full_score": 3
            },
            "gana": {
                "boy_gana": b_gana.capitalize(),
                "girl_gana": g_gana.capitalize(),
                "gana": gana_pts,
                "description": "Temperament",
                "name": "Gana",
                "full_score": 6
            },
            "yoni": {
                "boy_yoni": b_yoni.capitalize(),
                "girl_yoni": g_yoni.capitalize(),
                "yoni": yoni_pts,
                "description": "Intimacy",
                "name": "Yoni",
                "full_score": 4
            },
            "bhakoot": {
                "boy_rasi": b_sign + 1,
                "girl_rasi": g_sign + 1,
                "boy_rasi_name": SIGNS_EN[b_sign],
                "girl_rasi_name": SIGNS_EN[g_sign],
                "bhakoot": bhakoot_pts,
                "description": "Constructive Ability / Constructivism / Society and Couple",
                "name": "Rasi",
                "full_score": 7
            },
            "grahamaitri": {
                "boy_lord": b_lord,
                "girl_lord": g_lord,
                "grahamaitri": maitri_pts,
                "description": "Friendship",
                "name": "Rasi Adhipathi",
                "full_score": 5
            },
            "vasya": {
                "boy_vasya": b_vasya,
                "girl_vasya": g_vasya,
                "vasya": vasya_pts,
                "description": "Innate Giving / Attraction towards each other",
                "name": "Vasya",
                "full_score": 2
            },
            "nadi": {
                "boy_nadi": b_nadi,
                "girl_nadi": g_nadi,
                "nadi": nadi_pts,
                "description": "Progeny",
                "name": "Nadi",
                "full_score": 8
            },
            "varna": {
                "boy_varna": b_v_name,
                "girl_varna": g_v_name,
                "varna": varna_pts,
                "description": "Work",
                "name": "Varna",
                "full_score": 1
            },
            "score": int(total_score) if total_score == int(total_score) else round(total_score, 1),
            "bot_response": bot_resp,
            "highlights": {
                "strong_pillars": strong_pillars,
                "watch_outs": watch_outs
            }
        }
    }
