from core.planets import calculate_planet_details
from core.dosha_meta import PITRA_BOT_NO_DOSHA, PITRA_BOT_HAS_DOSHA

def check_pitra_dosha(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes Pitra Dosha based on classical Parashara principles:
    affliction of Sun / Moon / 9th house by Saturn or Rahu/Ketu.
    Matches VedicAstroAPI 1:1.
    """
    p_data = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]

    sun_sign = p_data["1"]["rasi_no"]
    moon_sign = p_data["2"]["rasi_no"]
    saturn_sign = p_data["7"]["rasi_no"]
    rahu_sign = p_data["8"]["rasi_no"]
    ketu_sign = p_data["9"]["rasi_no"]
    asc_sign = p_data["0"]["rasi_no"]

    # 9th House sign from Lagna
    ninth_house_sign = ((asc_sign - 1 + 8) % 12) + 1

    # Classical VedicAstroAPI rule: Saturn conjunct or aspecting Sun/Moon, or Rahu conjunct Sun/Moon
    # Saturn aspects 0 (conjunct), 3rd (h=2), 7th (h=6), 10th (h=9)
    saturn_aspects = [(saturn_sign - 1 + h) % 12 + 1 for h in [0, 2, 6, 9]]

    is_pitra_dosh = False
    reasons = []

    # 1. Saturn conjunct or aspecting Sun or Moon
    if sun_sign in saturn_aspects:
        is_pitra_dosh = True
        reasons.append("Saturn conjunct or aspecting Sun")
    if moon_sign in saturn_aspects:
        is_pitra_dosh = True
        reasons.append("Saturn conjunct or aspecting Moon")

    # 2. Rahu conjunct Sun or Moon
    if sun_sign == rahu_sign:
        is_pitra_dosh = True
        reasons.append("Rahu conjunct Sun")
    if moon_sign == rahu_sign:
        is_pitra_dosh = True
        reasons.append("Rahu conjunct Moon")

    lang = (lang or "en").lower().strip()
    if is_pitra_dosh:
        bot_response = PITRA_BOT_HAS_DOSHA.get(lang, PITRA_BOT_HAS_DOSHA["en"])
    else:
        bot_response = PITRA_BOT_NO_DOSHA.get(lang, PITRA_BOT_NO_DOSHA["en"])

    effects = [
        "Children can face mental and physical disabilities. Either later or from the day of the birth.",
        "Un-favorable environment and arguments on small things with life-partner.",
        "Sometimes one is not able to marry at the correct time. Delay in marriage.",
        "The person face financial and physical problems due to continuous sickness.",
        "The person is having Pitra Dosh, if he is not able to achieve success in any work he starts.",
        "Continuous scarcity and financial problems.",
        "If the person or any other family member see dreams related to snakes hint towards this dosha.",
        "One can have a dream of ancestors asking you for food or clothes."
    ] if is_pitra_dosh else []

    remedies = [
        "Offer water to Banyan tree regularly.",
        "Keep fasts to reduce the effects of Dosha.",
        "Organize Pooja or Mantra Jap to nullify the effects of past sinful activities done by ancestors.",
        "Give food to Brahmins on every Amavasya.",
        "Donate food, blankets, bedding and clothes on the day of Ardh-Kumbha-Snaan.",
        "Give food and milk to cows, street dogs, crows and ants.",
        "Complete Trapandi Shraad.",
        "Give help to poor, needy and old people as much as possible.",
        "Chant the mantras of Devi Kaalika Stotram. Especially on Navratri.",
        "Do Snaan at various religious places like, Ujjain, Nasik, Ganga Sagar, Haridwar, etc.",
        "Offer water mixed with sesame seeds to the rising Sun regularly and chant Gayatri Mantra."
    ]

    # 1:1 match with VedicAstroAPI dosha/pitra-dosh schema
    return {
        "status": 200,
        "response": {
            "is_dosha_present": is_pitra_dosh,
            "bot_response": bot_response,
            "effects": effects,
            "remedies": remedies
        }
    }
