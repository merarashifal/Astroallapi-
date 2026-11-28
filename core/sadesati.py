import swisseph as swe
from datetime import datetime
from core.ephemeris import init_thread_ephe, get_julian_day, parse_date_time, SIGNS_EN
from core.planets import calculate_planet_details
from core.dasha_meta import format_dasha_date_order
from core.dosha_meta import SADE_SATI_DESCRIPTION, SADE_SATI_REMEDIES

def calculate_sade_sati(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes current Sade Sati / Dhaiya status of the native based on current Saturn transit relative to natal Moon.
    Matches VedicAstroAPI 1:1.
    """
    init_thread_ephe()
    
    # 1. Get Natal Moon sign
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    natal_moon_sign = p_data["2"]["rasi_no"]  # 1 to 12

    # 2. Get current date & age
    now = datetime.now()
    now_jd = get_julian_day(now.year, now.month, now.day, now.hour, now.minute, now.second, tz)
    
    b_year, b_month, b_day, _, _, _ = parse_date_time(dob, tob)
    age = now.year - b_year - ((now.month, now.day) < (b_month, b_day))

    # 3. Calculate Current Saturn position in Sidereal Zodiac
    res, _ = swe.calc_ut(now_jd, swe.SATURN, swe.FLG_SIDEREAL | swe.FLG_SPEED)
    current_sat_deg = res[0] % 360.0
    current_sat_speed = res[3]
    current_sat_sign = int(current_sat_deg / 30.0) + 1  # 1 to 12
    is_retrograde = current_sat_speed < 0

    # 4. House from Natal Moon to Current Saturn
    house_from_moon = ((current_sat_sign - natal_moon_sign) % 12) + 1

    is_sade_sati = house_from_moon in [12, 1, 2]
    lang = (lang or "en").lower().strip()

    cycle_words_en = ["first", "second", "third", "fourth"]
    cycle_words_hi = ["पहला", "दूसरा", "तीसरा", "चौथा"]
    c_idx = min(max(0, int(age / 28)), 3)

    if is_sade_sati:
        shani_period_type = cycle_words_hi[c_idx] if lang == "hi" else cycle_words_en[c_idx]
        if lang == "hi":
            bot_response = f"यह आपकी {cycle_words_hi[c_idx]} साढ़े साती की अवधि है, इस अवधि में यदि आप सही मात्रा में काम करेंगे तो आप प्रसिद्धि पाएंगे। यदि आप थोड़े से भी लापरवाह या गैर-जिम्मेदार हैं, तो आप अपने साथियों के बीच अनादर और अपमान के साथ समाप्त होंगे"
        else:
            bot_response = f"This is your {cycle_words_en[c_idx]} Sade Sati period, In this period you will rise to fame if you put the right amount of work. If you are careless or irresponsible even in the slightest way, you will end up with disrespect and humiliation amongst your peers"
    elif house_from_moon == 4:
        shani_period_type = "चौथा" if lang == "hi" else "Ardhastama"
        bot_response = "आप अर्धस्तमा शनि अवधि पर चल रहे हैं, ऐसा तब होता है जब शनि चतुर्थ भाव में गोचर करता है, इससे परिवार और घर में तनावपूर्ण अवधि पैदा होगी।" if lang == "hi" else "You are running on Ardhastama Shani period, this occurs when saturn transits 4th house, This will create stressful period in the family and home."
    elif house_from_moon == 8:
        shani_period_type = "आठवां" if lang == "hi" else "Ashtama"
        bot_response = "आप अष्टम शनि काल पर चल रहे हैं, ऐसा तब होता है जब शनि जन्म के चंद्रमा से 8 वें भाव में गोचर करता है। करियर और शारीरिक सुरक्षा में सावधानी बरतने की जरूरत है।" if lang == "hi" else "You are running on Ashtama Shani period, this occurs when saturn transits 8th house from natal moon. Precaution is needed in career and physical safety."
    else:
        shani_period_type = False
        bot_response = "आप किसी शनि (शनि) काल में नहीं हैं" if lang == "hi" else "You are not on any shani(saturn) period"

    description = SADE_SATI_DESCRIPTION.get(lang, SADE_SATI_DESCRIPTION["en"])
    remedies = SADE_SATI_REMEDIES.get(lang, SADE_SATI_REMEDIES["en"])

    if lang == "hi":
        date_considered = format_dasha_date_order(now, lang)
    else:
        date_considered = now.strftime("%b %d %Y")

    # 1:1 match with VedicAstroAPI extended-horoscope/current-sade-sati schema
    return {
        "status": 200,
        "response": {
            "date_considered": date_considered,
            "is_sade_sati_period": is_sade_sati,
            "shani_period_type": shani_period_type,
            "bot_response": bot_response,
            "description": description,
            "saturn_retrograde": is_retrograde,
            "age": age,
            "remedies": remedies
        }
    }
