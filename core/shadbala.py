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
    "Rahu": 33.0,      # 3° Taurus
    "Ketu": 213.0,     # 3° Scorpio
}

NAISARGIKA_BALAS = {
    "Sun": 60, "Moon": 51.42, "Mars": 17.16,
    "Mercury": 25.74, "Jupiter": 34.26, "Venus": 42.84, "Saturn": 8.58
}

MIN_REQUIRED_BALA = {
    "Sun": 390.0, "Moon": 360.0, "Mars": 300.0,
    "Mercury": 420.0, "Jupiter": 390.0, "Venus": 330.0, "Saturn": 300.0
}

def _div_sign(g_deg: float, div: int) -> int:
    """Computes classical Parashara divisional sign index (0..11) for D1,D2,D3,D7,D9,D12,D30."""
    sign = int(g_deg / 30.0) % 12
    ldeg = g_deg % 30.0
    is_odd = (sign % 2 == 0)
    if div == 1:
        return sign
    if div == 2:
        first_half = ldeg < 15.0
        return 4 if ((is_odd and first_half) or (not is_odd and not first_half)) else 3
    if div == 3:
        part = min(int(ldeg / 10.0), 2)
        return (sign + part * 4) % 12
    if div == 7:
        part = min(int(ldeg / (30.0 / 7.0)), 6)
        start = sign if is_odd else (sign + 6) % 12
        return (start + part) % 12
    if div == 9:
        return int(g_deg / (360.0 / 108.0)) % 12
    if div == 12:
        part = min(int(ldeg / 2.5), 11)
        return (sign + part) % 12
    if div == 30:
        if is_odd:
            for bound, r in [(5, 0), (10, 10), (18, 8), (25, 2), (30, 6)]:
                if ldeg < bound:
                    return r
        else:
            for bound, r in [(5, 1), (12, 5), (20, 11), (25, 9), (30, 7)]:
                if ldeg < bound:
                    return r
        return 6
    return sign

_SHAD_OWN = {
    "Sun": {4}, "Moon": {3}, "Mars": {0, 7}, "Mercury": {2, 5},
    "Jupiter": {8, 11}, "Venus": {1, 6}, "Saturn": {9, 10}, "Rahu": {10}, "Ketu": {7}
}
_SHAD_SIGN_LORDS = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
_SHAD_FRIENDS = {
    "Sun":     {"Moon", "Mars", "Jupiter"},
    "Moon":    {"Sun", "Mercury"},
    "Mars":    {"Sun", "Moon", "Jupiter"},
    "Mercury": {"Sun", "Venus"},
    "Jupiter": {"Sun", "Moon", "Mars"},
    "Venus":   {"Mercury", "Saturn"},
    "Saturn":  {"Mercury", "Venus"},
    "Rahu":    {"Mercury", "Venus", "Saturn"},
    "Ketu":    {"Mars", "Venus", "Saturn"},
}
_SHAD_ENEMIES = {
    "Sun":     {"Venus", "Saturn"},
    "Moon":    set(),
    "Mars":    {"Mercury"},
    "Mercury": {"Moon"},
    "Jupiter": {"Mercury", "Venus"},
    "Venus":   {"Sun", "Moon"},
    "Saturn":  {"Sun", "Moon", "Mars"},
    "Rahu":    {"Sun", "Moon", "Mars"},
    "Ketu":    {"Sun", "Moon"},
}

def _varga_pts(pname: str, vsign: int, p_d1_sign: int, d1_sign_of_lord: int, is_d1: bool = False) -> float:
    """Computes Saptavargaja Bala using Panchadha Maitri (Natural + Tatkalik Temporal friendship)."""
    if vsign in _SHAD_OWN.get(pname, set()):
        return 45.0 if is_d1 else 30.0
    slord = _SHAD_SIGN_LORDS[vsign]
    if slord == pname:
        return 45.0 if is_d1 else 30.0
    if slord in _SHAD_FRIENDS.get(pname, set()):
        nat = 1
    elif slord in _SHAD_ENEMIES.get(pname, set()):
        nat = -1
    else:
        nat = 0
    dist_signs = ((d1_sign_of_lord - p_d1_sign) % 12) + 1
    tat = 1 if dist_signs in (2, 3, 4, 10, 11, 12) else -1
    comb = nat + tat
    if comb >= 2:
        return 22.5   # Adhi Mitra (Great Friend)
    if comb == 1:
        return 15.0   # Mitra (Friend)
    if comb == 0:
        return 7.5    # Sama (Neutral)
    if comb == -1:
        return 3.75   # Shatru (Enemy)
    return 1.875      # Adhi Shatru (Great Enemy)

def calculate_shadbala(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes dynamic 6-fold planetary strength (Shadbala) according to Brihat Parashara Hora Shastra
    from live Swiss Ephemeris positions, D1..D30 vargas, declination, sunrise/hora, and aspects.
    """
    from core.hora import CHALDEAN_HORA_CYCLE, DAY_FIRST_HORA
    from core.panchang import calculate_panchang
    from datetime import datetime, timedelta

    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    asc_deg = p_data["0"]["global_degree"]
    year, month, day, hour, minute, second = parse_date_time(dob, tob)
    jd = get_julian_day(year, month, day, hour, minute, second, tz)

    planets_all = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
    p_map = {v["full_name"]: v for k, v in p_data.items() if k.isdigit() and v.get("full_name") in planets_all}

    # 1. Sthana Bala components (BPHS Saptavarga, Ojayugma, Kendra, Drekkana, Uccha)
    uccha_bala = {}
    saptavargaja_bala = {}
    ojayugma_bala = {}
    kendra_bala = {}
    drekkna_bala = {}
    total_sthana_bala = {}

    d1_signs_map = {p: _div_sign(p_map[p]["global_degree"], 1) for p in planets_all}
    for p in planets_all:
        p_deg = p_map[p]["global_degree"]
        l_deg = p_map[p]["local_degree"]
        h = p_map[p]["house"]

        deep_ex = DEEP_EXALTATION[p]
        diff = abs(p_deg - ((deep_ex + 180.0) % 360.0))
        if diff > 180.0:
            diff = 360.0 - diff
        uccha_bala[p] = round(diff / 3.0, 4)

        sv_sum = 0.0
        for d in [1, 2, 3, 7, 9, 12, 30]:
            vs = _div_sign(p_deg, d)
            slord = _SHAD_SIGN_LORDS[vs]
            sv_sum += _varga_pts(p, vs, d1_signs_map[p], d1_signs_map.get(slord, 0), is_d1=(d == 1))
        saptavargaja_bala[p] = round(sv_sum, 4)

        d1_s = _div_sign(p_deg, 1)
        d9_s = _div_sign(p_deg, 9)
        if p in ["Rahu", "Ketu"]:
            oj = 0
        elif p in ["Moon", "Venus"]:
            oj = (15 if (d1_s % 2 == 1) else 0) + (15 if (d9_s % 2 == 1) else 0)
        else:
            oj = (15 if (d1_s % 2 == 0) else 0) + (15 if (d9_s % 2 == 0) else 0)
        ojayugma_bala[p] = oj

        kendra_bala[p] = 60 if h in [1, 4, 7, 10] else (30 if h in [2, 5, 8, 11] else 15)

        dr_part = min(int(l_deg / 10.0), 2)
        if p in ["Sun", "Mars", "Jupiter"] and dr_part == 0:
            drekkna_bala[p] = 15
        elif p in ["Mercury", "Saturn"] and dr_part == 1:
            drekkna_bala[p] = 15
        elif p in ["Moon", "Venus"] and dr_part == 2:
            drekkna_bala[p] = 15
        else:
            drekkna_bala[p] = 0

        total_sthana_bala[p] = round(
            uccha_bala[p] + saptavargaja_bala[p] + ojayugma_bala[p] + kendra_bala[p] + drekkna_bala[p], 4
        )

    # 2. Dig Bala (Directional Strength computed from whole-sign Kendra midpoints, matching VA BPHS)
    asc_sign_mid = ((p_data["0"]["rasi_no"] - 1) * 30.0) + 15.0
    dig_zero_pts = {
        "Sun": (asc_sign_mid + 90.0) % 360.0,
        "Mars": (asc_sign_mid + 90.0) % 360.0,
        "Moon": (asc_sign_mid + 270.0) % 360.0,
        "Venus": (asc_sign_mid + 270.0) % 360.0,
        "Jupiter": (asc_sign_mid + 180.0) % 360.0,
        "Mercury": (asc_sign_mid + 180.0) % 360.0,
        "Saturn": asc_sign_mid % 360.0,
        "Rahu": (asc_sign_mid + 270.0) % 360.0,
        "Ketu": (asc_sign_mid + 90.0) % 360.0,
    }
    dig_bala = {}
    for p in planets_all:
        arc = abs(p_map[p]["global_degree"] - dig_zero_pts[p]) % 360.0
        if arc > 180.0:
            arc = 360.0 - arc
        dig_bala[p] = round(arc / 3.0, 4)

    # 3. Kala Bala components (computed dynamically from birth time, Moon elongation, weekday & hora)
    tob_h = hour + minute / 60.0 + second / 3600.0
    noon_dist = abs(tob_h - 12.0)
    if noon_dist > 12.0:
        noon_dist = 24.0 - noon_dist
    day_val = round(60.0 * (1.0 - noon_dist / 12.0), 4)
    night_val = round(60.0 - day_val, 4)
    nathonnatha_bala = {
        "Sun": day_val, "Jupiter": day_val, "Venus": day_val, "Mercury": 60,
        "Moon": night_val, "Mars": night_val, "Saturn": night_val, "Rahu": night_val, "Ketu": night_val
    }

    sun_deg = p_map["Sun"]["global_degree"]
    moon_deg = p_map["Moon"]["global_degree"]
    elong = (moon_deg - sun_deg) % 360.0
    p_dist = elong if elong <= 180.0 else (360.0 - elong)
    ben_paksha = round(p_dist / 3.0, 4)
    mal_paksha = round(60.0 - ben_paksha, 4)
    is_waxing_moon = (elong <= 180.0)
    paksha_bala = {
        "Sun": mal_paksha,
        "Moon": ben_paksha if is_waxing_moon else mal_paksha,
        "Mars": mal_paksha,
        "Mercury": ben_paksha if is_waxing_moon else mal_paksha,
        "Jupiter": ben_paksha,
        "Venus": ben_paksha,
        "Saturn": mal_paksha,
        "Rahu": mal_paksha,
        "Ketu": mal_paksha,
    }

    p_pan = calculate_panchang(dob, tob, lat, lon, tz, "en").get("response", {})
    adv = p_pan.get("advanced_details", {})
    try:
        sr_dt = datetime.strptime(adv.get("sun_rise", "06:30:00 AM"), "%I:%M:%S %p")
        ss_dt = datetime.strptime(adv.get("sun_set", "05:30:00 PM"), "%I:%M:%S %p")
        sr_h = sr_dt.hour + sr_dt.minute / 60.0 + sr_dt.second / 3600.0
        ss_h = ss_dt.hour + ss_dt.minute / 60.0 + ss_dt.second / 3600.0
    except Exception:
        sr_h, ss_h = 6.5, 17.5

    if sr_h <= tob_h < ss_h:
        seg = int(((tob_h - sr_h) / max(1.0, ss_h - sr_h)) * 3.0)
        trib_lord = ["Mercury", "Sun", "Saturn"][min(seg, 2)]
    else:
        night_elapsed = (tob_h - ss_h) if tob_h >= ss_h else (24.0 - ss_h + tob_h)
        night_len = 24.0 - (ss_h - sr_h)
        seg = int((night_elapsed / max(1.0, night_len)) * 3.0)
        trib_lord = ["Moon", "Venus", "Mars"][min(seg, 2)]
    thribhaga_bala = {p: (60 if (p == trib_lord or p == "Jupiter") else 0) for p in planets_all}

    vedic_wd = (datetime(year, month, day).weekday() + 1) % 7
    vara_lord = DAY_FIRST_HORA[vedic_wd]
    ahargana_days = jd - 588465.5
    abda_cycles = int(ahargana_days // 360)
    abda_lord = DAY_FIRST_HORA[(abda_cycles * 3 + 5) % 7]
    masa_lord = vara_lord
    hora_lord = p_data.get("panchang", {}).get("hora_lord", vara_lord)
    if hora_lord not in planets_all:
        hora_lord = vara_lord

    abda_bala = {p: (15 if p == abda_lord else 0) for p in planets_all}
    masa_bala = {p: (30 if p == masa_lord else 0) for p in planets_all}
    vara_bala = {p: (45 if p == vara_lord else 0) for p in planets_all}
    hora_bala = {p: (60 if p == hora_lord else 0) for p in planets_all}

    # Ayana Bala from classical BPHS Ch. 27 piecewise Kranti table & Chesta Bala via Seeghrocha
    _KRANTI_TABLE = [0.0, 362.0, 703.0, 1002.0, 1238.0, 1388.0, 1440.0]

    def _bphs_kranti(sayana_deg: float) -> float:
        d = sayana_deg % 360.0
        if d <= 90.0:
            bhuja, sgn = d, 1.0
        elif d <= 180.0:
            bhuja, sgn = 180.0 - d, 1.0
        elif d <= 270.0:
            bhuja, sgn = d - 180.0, -1.0
        else:
            bhuja, sgn = 360.0 - d, -1.0
        idx = min(int(bhuja // 15.0), 5)
        rem = bhuja - idx * 15.0
        k_min = _KRANTI_TABLE[idx] + (rem / 15.0) * (_KRANTI_TABLE[idx + 1] - _KRANTI_TABLE[idx])
        return sgn * (k_min / 60.0)

    swe_ids = {"Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY,
               "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN}
    ayana_bala = {"Rahu": 0, "Ketu": 0}
    chesta_Bala = {"Rahu": 0, "Ketu": 0}
    init_thread_ephe()
    T = (jd - 2451545.0) / 36525.0
    aya_now = swe.get_ayanamsa_ut(jd)
    sun_trop_mean = (280.46646 + 36000.76983 * T) % 360.0
    mean_sid = {
        "Sun": (sun_trop_mean - aya_now) % 360.0,
        "Mars": ((355.433000 + 19140.299304 * T) - aya_now) % 360.0,
        "Mercury": ((252.250906 + 149472.674636 * T) - aya_now) % 360.0,
        "Jupiter": ((34.351519 + 3034.905661 * T) - aya_now) % 360.0,
        "Venus": ((181.979801 + 58517.815676 * T) - aya_now) % 360.0,
        "Saturn": ((50.077444 + 1222.113849 * T) - aya_now) % 360.0,
    }
    _ay_max = 23.5
    _ay_scale = 60.0 / (2.0 * _ay_max)
    for p, pid in swe_ids.items():
        trop_lon = (p_map[p]["global_degree"] + aya_now) % 360.0
        dec = _bphs_kranti(trop_lon)
        if p in ["Sun", "Mars", "Jupiter", "Venus"]:
            ay = max(0.0, min(60.0, (_ay_max + dec) * _ay_scale)) * (2.0 if p == "Sun" else 1.0)
        elif p in ["Moon", "Saturn"]:
            ay = max(0.0, min(60.0, (_ay_max - dec) * _ay_scale))
        else:
            ay = min(60.0, (_ay_max + abs(dec)) * _ay_scale)
        ayana_bala[p] = round(ay, 4)

        if p == "Sun":
            chesta_Bala[p] = round(ayana_bala[p] / 2.0, 4)
        elif p == "Moon":
            chesta_Bala[p] = paksha_bala[p]
        elif p in ["Mercury", "Venus"]:
            seegh = mean_sid[p]
            madhya = mean_sid["Sun"]
            ck = (seegh - 0.5 * (p_map[p]["global_degree"] + madhya)) % 360.0
            if ck > 180.0:
                ck = 360.0 - ck
            chesta_Bala[p] = round(ck / 3.0, 4)
        else:
            seegh = mean_sid["Sun"]
            madhya = mean_sid[p]
            ck = (seegh - 0.5 * (p_map[p]["global_degree"] + madhya)) % 360.0
            if ck > 180.0:
                ck = 360.0 - ck
            chesta_Bala[p] = round(ck / 3.0, 4)

    # 6. Drik Bala (Aspectual Strength via Parashari whole-sign Graha Drishti & drishti virupas)
    drik_bala = {}
    nat_malefics = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}
    for p in planets_all:
        p_deg = p_map[p]["global_degree"]
        p_sign = p_map[p]["rasi_no"] - 1
        score_d = 0.0
        for q in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]:
            if q == p:
                continue
            q_deg = p_map[q]["global_degree"]
            q_sign = p_map[q]["rasi_no"] - 1
            h_diff = ((p_sign - q_sign) % 12) + 1
            has_graha_drishti = (
                h_diff == 7
                or (q == "Mars" and h_diff in (4, 8))
                or (q == "Jupiter" and h_diff in (5, 9))
                or (q == "Saturn" and h_diff in (3, 10))
            )
            if not has_graha_drishti:
                continue
            diff_pq = (p_deg - q_deg) % 360.0
            aspect_v = 0.0
            if 30.0 <= diff_pq < 60.0:
                aspect_v = (diff_pq - 30.0) / 2.0
            elif 60.0 <= diff_pq < 90.0:
                aspect_v = (diff_pq - 60.0) + 15.0
            elif 90.0 <= diff_pq < 120.0:
                aspect_v = 45.0 - (diff_pq - 90.0) / 2.0
            elif 120.0 <= diff_pq < 150.0:
                aspect_v = (150.0 - diff_pq)
            elif 150.0 <= diff_pq < 180.0:
                aspect_v = (diff_pq - 150.0) * 2.0
            elif 180.0 <= diff_pq < 300.0:
                aspect_v = max(0.0, 60.0 - (diff_pq - 180.0) / 2.0)
            if q == "Mars" and (90.0 <= diff_pq <= 120.0 or 210.0 <= diff_pq <= 240.0):
                aspect_v = 60.0
            elif q == "Jupiter" and (120.0 <= diff_pq <= 150.0 or 240.0 <= diff_pq <= 270.0):
                aspect_v = 60.0
            elif q == "Saturn" and (60.0 <= diff_pq <= 90.0 or 270.0 <= diff_pq <= 300.0):
                aspect_v = 60.0
            if aspect_v > 0:
                delta = aspect_v / 4.0
                score_d += (-delta if q in nat_malefics else delta)
        drik_bala[p] = round(score_d, 4)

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
                NAISARGIKA_BALAS[p] + drik_bala[p], 4
            )
            total_balas[p] = tot
            ratio[p] = round(tot / MIN_REQUIRED_BALA[p], 6)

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
