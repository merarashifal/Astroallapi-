from core.planets import calculate_planet_details

PERMANENT_TABLE = {
    "Sun": {
        "Friends": ["Moon", "Mars", "Jupiter"],
        "Neutral": ["Mercury", "Ketu"],
        "Enemies": ["Venus", "Saturn", "Rahu"]
    },
    "Moon": {
        "Friends": ["Sun", "Mercury"],
        "Neutral": ["Mars", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"],
        "Enemies": []
    },
    "Mars": {
        "Friends": ["Sun", "Moon", "Jupiter"],
        "Neutral": ["Venus", "Saturn", "Rahu", "Ketu"],
        "Enemies": ["Mercury"]
    },
    "Mercury": {
        "Friends": ["Venus", "Sun"],
        "Neutral": ["Saturn", "Jupiter", "Rahu", "Mars"],
        "Enemies": ["Moon", "Ketu"]
    },
    "Jupiter": {
        "Friends": ["Sun", "Moon", "Mars"],
        "Neutral": ["Saturn", "Ketu"],
        "Enemies": ["Venus", "Mercury", "Rahu"]
    },
    "Venus": {
        "Friends": ["Mercury", "Rahu", "Saturn"],
        "Neutral": ["Mars", "Jupiter", "Ketu"],
        "Enemies": ["Sun", "Moon"]
    },
    "Saturn": {
        "Friends": ["Mercury", "Venus", "Rahu"],
        "Neutral": ["Jupiter"],
        "Enemies": ["Sun", "Mars", "Moon", "Ketu"]
    },
    "Rahu": {
        "Friends": ["Venus", "Saturn"],
        "Neutral": ["Mercury", "Jupiter", "Ketu"],
        "Enemies": ["Sun", "Moon", "Mars"]
    },
    "Ketu": {
        "Friends": ["Sun", "Mars"],
        "Neutral": ["Venus", "Saturn"],
        "Enemies": ["Moon", "Jupiter", "Mercury", "Rahu"]
    }
}

ALL_PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]

def calculate_planetary_friendship(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes Permanent (Naisargika), Temporary (Tatkalika), and Five-Fold (Panchadha)
    Compound Friendship matrix for all 9 planets. Matches VedicAstroAPI 1:1.
    """
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    
    planet_signs = {
        "Sun": p_data["1"]["rasi_no"] - 1,
        "Moon": p_data["2"]["rasi_no"] - 1,
        "Mars": p_data["3"]["rasi_no"] - 1,
        "Mercury": p_data["4"]["rasi_no"] - 1,
        "Jupiter": p_data["5"]["rasi_no"] - 1,
        "Venus": p_data["6"]["rasi_no"] - 1,
        "Saturn": p_data["7"]["rasi_no"] - 1,
        "Rahu": p_data["8"]["rasi_no"] - 1,
        "Ketu": p_data["9"]["rasi_no"] - 1,
    }

    temporary_friendship = {}
    five_fold_friendship = {}

    for p1 in ALL_PLANETS:
        tf = {"Friends": [], "Enemies": []}
        ff = {"IntimateFriend": [], "Friends": [], "Neutral": [], "BitterEnemy": [], "Enemies": []}
        s1 = planet_signs[p1]

        for p2 in ALL_PLANETS:
            if p1 == p2:
                continue
            s2 = planet_signs[p2]
            # House difference (1-indexed)
            h = ((s2 - s1) % 12) + 1
            is_temp_friend = h in [2, 3, 4, 10, 11, 12]

            if is_temp_friend:
                tf["Friends"].append(p2)
                t_score = 1
            else:
                tf["Enemies"].append(p2)
                t_score = -1

            # Permanent score
            if p2 in PERMANENT_TABLE[p1]["Friends"]:
                p_score = 1
            elif p2 in PERMANENT_TABLE[p1]["Enemies"]:
                p_score = -1
            else:
                p_score = 0

            # Compound score
            comp = p_score + t_score
            if comp == 2:
                ff["IntimateFriend"].append(p2)
            elif comp == 1:
                ff["Friends"].append(p2)
            elif comp == 0:
                ff["Neutral"].append(p2)
            elif comp == -1:
                ff["Enemies"].append(p2)
            elif comp == -2:
                ff["BitterEnemy"].append(p2)

        temporary_friendship[p1] = tf
        five_fold_friendship[p1] = ff

    return {
        "status": 200,
        "response": {
            "permanent_table": PERMANENT_TABLE,
            "temporary_friendship": temporary_friendship,
            "five_fold_friendship": five_fold_friendship
        }
    }
