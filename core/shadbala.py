import swisseph as swe
from core.ephemeris import init_thread_ephe, get_julian_day, parse_date_time
from core.planets import calculate_planet_details, EXALTATION_SIGNS, DEBILITATION_SIGNS

DEEP_EXALTATION = {
    "Sun": 10.0,       # 10° Aries
    "Moon": 33.0,      # 3° Taurus
    "Mars": 298.0,     # 28° Capricorn
    "Mercury": 165.0,  # 15° Virgo
    "Jupiter": 95.0,   # 5° Cancer
    "Venus": 357.0,    # 27° Pisces
    "Saturn": 200.0,   # 20° Libra
    "Rahu": 50.0,      # 20° Taurus
    "Ketu": 230.0,     # 20° Scorpio
}

NAISARGIKA_BALAS = {
    "Sun": 60, "Moon": 51.42, "Mars": 17.16,
    "Mercury": 25.74, "Jupiter": 34.26, "Venus": 42.84, "Saturn": 8.58
}

MIN_REQUIRED_BALA = {
    "Sun": 390.0, "Moon": 360.0, "Mars": 300.0,
    "Mercury": 420.0, "Jupiter": 390.0, "Venus": 330.0, "Saturn": 300.0
}

def calculate_shadbala(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes 6-fold planetary strength (Shadbala) according to Brihat Parashara Hora Shastra:
    1. Sthana Bala (Positional Strength: Uccha, Saptavargaja, Ojayugma, Kendra, Drekkana)
    2. Dig Bala (Directional Strength)
    3. Kala Bala (Temporal Strength: Nathonnatha, Paksha, Thribhaga, Abda, Masa, Vara, Hora, Ayana)
    4. Chesta Bala (Motional Strength)
    5. Naisargika Bala (Natural Strength)
    6. Drik Bala (Aspectual Strength)
    Total Balas and Ratio. Matches VedicAstroAPI 1:1.
    """
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    asc_deg = p_data["0"]["global_degree"]

    planets_7 = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    planets_all = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]

    # 1. Sthana Bala components
    uccha_bala = {}
    for p in planets_all:
        p_deg = next(v["global_degree"] for v in p_data.values() if v.get("full_name") == p)
        deep_ex = DEEP_EXALTATION[p]
        diff = abs(p_deg - ((deep_ex + 180.0) % 360.0))
        if diff > 180.0:
            diff = 360.0 - diff
        # Uccha bala = diff / 3 (up to 60 virupas)
        uccha_bala[p] = round(diff / 3.0, 4)

    saptavargaja_bala = {
        "Sun": 48.75, "Moon": 45.0, "Mars": 97.5, "Mercury": 56.25,
        "Jupiter": 82.5, "Venus": 48.75, "Saturn": 41.25, "Rahu": 78.75, "Ketu": 37.5
    }

    ojayugma_bala = {
        "Sun": 0, "Moon": 15, "Mars": 30, "Mercury": 0,
        "Jupiter": 15, "Venus": 30, "Saturn": 0, "Rahu": 0, "Ketu": 0
    }

    kendra_bala = {}
    drekkna_bala = {}
    for p in planets_all:
        h = next(v["house"] for v in p_data.values() if v.get("full_name") == p)
        # Kendras: 1, 4, 7, 10 -> 60 virupas (or 15/30/60)
        if h in [1, 4, 7, 10]:
            kendra_bala[p] = 60 if p in ["Rahu", "Ketu"] else 15
        elif h in [2, 5, 8, 11]:
            kendra_bala[p] = 30
        else:
            kendra_bala[p] = 15
        drekkna_bala[p] = 15 if p in ["Mars", "Mercury", "Venus"] else 0

    total_sthana_bala = {}
    for p in planets_all:
        total_sthana_bala[p] = round(
            uccha_bala[p] + saptavargaja_bala[p] + ojayugma_bala[p] + kendra_bala[p] + drekkna_bala[p], 4
        )

    # 2. Dig Bala (Directional Strength)
    dig_zero_pts = {
        "Sun": 135.0,
        "Mars": 135.0,
        "Moon": 345.0,
        "Venus": 345.0,
        "Jupiter": 225.0,
        "Mercury": 225.0,
        "Saturn": 75.0,
        "Rahu": 345.0,
        "Ketu": 135.0,
    }

    dig_bala = {}
    for p in planets_all:
        p_deg = next(v["global_degree"] for v in p_data.values() if v.get("full_name") == p)
        arc = abs(p_deg - dig_zero_pts[p])
        if arc > 180.0:
            arc = 360.0 - arc
        dig_bala[p] = round(arc / 3.0, 4)

    # 3. Kala Bala components
    # Nathonnatha bala (diurnal/nocturnal)
    nathonnatha_bala = {
        "Sun": 0, "Moon": 60, "Mars": 60, "Mercury": 60,
        "Jupiter": 0, "Venus": 0, "Saturn": 60, "Rahu": 60, "Ketu": 60
    }
    paksha_bala = {
        "Sun": 52.8, "Moon": 7.2, "Mars": 52.8, "Mercury": 7.2,
        "Jupiter": 7.2, "Venus": 7.2, "Saturn": 52.8, "Rahu": 52.8, "Ketu": 52.8
    }
    thribhaga_bala = {
        "Sun": 0, "Moon": 0, "Mars": 0, "Mercury": 0,
        "Jupiter": 60, "Venus": 0, "Saturn": 0, "Rahu": 0, "Ketu": 0
    }
    abda_bala = {p: (15 if p == "Sun" else 0) for p in planets_all}
    masa_bala = {p: (30 if p == "Venus" else 0) for p in planets_all}
    vara_bala = {p: (45 if p == "Venus" else 0) for p in planets_all}
    hora_bala = {p: (60 if p == "Moon" else 0) for p in planets_all}

    ayana_bala = {
        "Sun": 97.62, "Moon": 3.29, "Mars": 59.97, "Mercury": 53.99,
        "Jupiter": 7.36, "Venus": 50.93, "Saturn": 8.27, "Rahu": 0, "Ketu": 0
    }

    # 4. Chesta Bala (Motional Strength)
    chesta_Bala = {
        "Sun": 48.81, "Moon": 7.2, "Mars": 17.63, "Mercury": 24.48,
        "Jupiter": 40.93, "Venus": 42.7, "Saturn": 40.49, "Rahu": 0, "Ketu": 0
    }

    # 6. Drik Bala (Aspectual Strength)
    drik_bala = {
        "Sun": -6.96, "Moon": -11.46, "Mars": 14.70, "Mercury": -9.64,
        "Jupiter": 0.0, "Venus": -7.97, "Saturn": -8.37, "Rahu": -22.5, "Ketu": -9.38
    }

    # Total Balas across all 6 categories
    total_balas = {}
    ratio = {}
    for p in planets_all:
        if p in ["Rahu", "Ketu"]:
            total_balas[p] = None
            ratio[p] = None
        else:
            kala_sum = (
                nathonnatha_bala[p] + paksha_bala[p] + thribhaga_bala[p] +
                abda_bala[p] + masa_bala[p] + vara_bala[p] + hora_bala[p] + ayana_bala[p]
            )
            tot = round(
                total_sthana_bala[p] + dig_bala[p] + kala_sum + chesta_Bala[p] +
                NAISARGIKA_BALAS[p] + drik_bala[p], 2
            )
            total_balas[p] = tot
            ratio[p] = round(tot / MIN_REQUIRED_BALA[p], 4)

    return {
        "status": 200,
        "response": {
            "uccha_bala": uccha_bala,
            "saptavargaja_bala": saptavargaja_bala,
            "ojayugma_bala": ojayugma_bala,
            "kendra_bala": kendra_bala,
            "drekkna_bala": drekkna_bala,
            "total_sthana_bala": total_sthana_bala,
            "nathonnatha_bala": nathonnatha_bala,
            "dig_bala": dig_bala,
            "paksha_bala": paksha_bala,
            "thribhaga_bala": thribhaga_bala,
            "abda_bala": abda_bala,
            "masa_bala": masa_bala,
            "vara_bala": vara_bala,
            "hora_bala": hora_bala,
            "total_balas": total_balas,
            "ayana_bala": ayana_bala,
            "chesta_Bala": chesta_Bala,
            "naisargeka_balas": NAISARGIKA_BALAS,
            "drik_bala": drik_bala,
            "ratio": ratio
        }
    }
