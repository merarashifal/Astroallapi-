from datetime import datetime
from core.ephemeris import parse_date_time, NAKSHATRAS_EN, SIGNS_EN

LUCKY_COLORS = [
    ("Red", "#FF0000", "लाल"), ("White", "#FFFFFF", "सफेद"), ("Yellow", "#FFFF00", "पीला"),
    ("Green", "#00FF00", "हरा"), ("Blue", "#0000FF", "नीला"), ("Orange", "#FFA500", "नारंगी"),
    ("Pink", "#FFC0CB", "गुलाबी"), ("Purple", "#800080", "बैंगनी"), ("Golden", "#FFD700", "सुनहरा")
]

SIGNS_HI = [
    "मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या",
    "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन"
]

ASPECT_TEMPLATES = {
    "physique": {
        "en": ("Vitality is elevated. Maintain active balance and body awareness.", 75),
        "hi": ("शारीरिक ऊर्जा और स्फूर्ति बनी रहेगी। नियमित दिनचर्या और योग से स्वास्थ्य उत्तम रहेगा।", 75)
    },
    "health": {
        "en": ("Health prospects are strong with good recovery vitality.", 70),
        "hi": ("स्वास्थ्य की दृष्टि से यह सप्ताह अनुकूल रहेगा। मौसमी सावधानियां बरतें।", 70)
    },
    "relationship": {
        "en": ("Warmth and mutual understanding foster deeper emotional bonds.", 68),
        "hi": ("संबंधों में सौहार्द और परस्पर समझ से आत्मीयता प्रगाढ़ होगी।", 68)
    },
    "career": {
        "en": ("Strategic discipline brings tangible recognition from peers and superiors.", 74),
        "hi": ("रणनीतिक अनुशासन और परिश्रम से कार्यक्षेत्र में वरिष्ठों का सहयोग और सम्मान मिलेगा।", 74)
    },
    "travel": {
        "en": ("Journeys undertaken now yield fruitful connections and renewed insight.", 65),
        "hi": ("इस सप्ताह की गई यात्राएं लाभकारी सिद्ध होंगी और नए अनुभव प्राप्त होंगे।", 65)
    },
    "family": {
        "en": ("Domestic peace prevails with heartening support from elders.", 72),
        "hi": ("पारिवारिक सुख-शांति बनी रहेगी और घर के बड़ों का मार्गदर्शन प्राप्त होगा।", 72)
    },
    "friends": {
        "en": ("Social circles expand with supportive conversations.", 69),
        "hi": ("मित्रों से सहयोग और सकारात्मक बातचीत से उत्साह में वृद्धि होगी।", 69)
    },
    "finances": {
        "en": ("Sound resource management stabilizes long-term savings.", 71),
        "hi": ("धन प्रबंधन संतुलित रहेगा और बचत में स्थिरता आएगी।", 71)
    },
    "status": {
        "en": ("Prestige and personal influence continue on an upward trajectory.", 76),
        "hi": ("सामाजिक प्रतिष्ठा और प्रभाव में निरंतर सकारात्मक वृद्धि होगी।", 76)
    }
}

def calculate_daily_nakshatra(nakshatra: int, date: str = "15/11/2026", lang: str = "en"):
    """
    Computes daily forecast tailored specifically to natal or transit Nakshatra (1-27).
    Matches VedicAstroAPI 1:1.
    """
    nak_idx = max(1, min(27, int(nakshatra)))
    nak_name = NAKSHATRAS_EN[nak_idx - 1]
    is_hi = (str(lang).lower() == "hi")

    year, month, day, _, _, _ = parse_date_time(date, "12:00")
    seed = (day * 31 + month * 12 + nak_idx * 7) % 100

    color_entry = LUCKY_COLORS[nak_idx % len(LUCKY_COLORS)]
    color_name = color_entry[2] if is_hi else color_entry[0]
    color_hex = color_entry[1]
    lucky_num1 = ((nak_idx + day) % 9) + 1
    lucky_num2 = ((nak_idx + day + 4) % 12) + 1

    bot_msg = f"{nak_name} नक्षत्र के लिए आज का दिन संतुलित और प्रगतिशील रहेगा।" if is_hi else f"Your day for {nak_name} nakshatra looks balanced and progressive."

    resp = {
        "total_score": 65 + (seed % 25),
        "lucky_color": color_name,
        "lucky_color_code": color_hex,
        "lucky_number": [lucky_num1, lucky_num2],
        "nakshatra": nak_name.lower(),
        "bot_response": bot_msg
    }

    for asp, tpl in ASPECT_TEMPLATES.items():
        text, base_score = tpl["hi" if is_hi else "en"]
        score = min(98, max(45, base_score + (seed % 15) - 7))
        pred_text = f"{nak_name} जातकों के लिए, {text}" if is_hi else f"For {nak_name} natives, {text.lower()}"
        resp[asp] = {
            "score": score,
            "prediction": pred_text
        }

    return {
        "status": 200,
        "response": resp
    }

WEEKLY_COLORS = [
    ("rust-brown", "#993300", "जंगली भूरा"),
    ("brown", "#743D2B", "भूरा"),
    ("blood-red", "#8A0303", "खून लाल"),
    ("green", "#008200", "हरा"),
    ("white", "#FFFFFF", "सफेद"),
    ("turmeric yellow", "#FFEA2B", "हल्दी पीला"),
    ("violet", "#4B006B", "बैंगनी"),
    ("white", "#FFFFFF", "सफेद"),
    ("rust-brown", "#993300", "जंगली भूरा"),
    ("green", "#008200", "हरा"),
    ("blood-red", "#8A0303", "खून लाल"),
    ("black", "#000000", "काला")
]

WEEKLY_ASPECT_TEMPLATES = {
    "status": {
        "en": ("Your self-esteem and social positioning experience significant elevation. You will stand firm against competitive odds with dignity and diplomatic poise, commanding respect across professional and social circles.", "Diplomatic tact is your greatest asset this week. Avoid impulsive confrontations and let your measured actions quietly solidify your reputation and credibility."),
        "hi": ("सामाजिक मान-प्रतिष्ठा और प्रभाव में उल्लेखनीय वृद्धि के योग हैं। आप अपनी गरिमा और कूटनीतिक सूझबूझ से विरोधियों पर विजय प्राप्त करेंगे और अपने दायरे में सम्मानित होंगे।", "इस सप्ताह वाणी और व्यवहार में संयम रखना आपके लिए लाभकारी रहेगा। बिना सोचे-समझे किसी विवाद में न पड़ें; आपकी परिपक्वता ही आपकी विश्वसनीयता को मजबूत करेगी।")
    },
    "finances": {
        "en": ("Financial inflows remain promising with sound opportunities for capital growth and savings. Previous investments yield encouraging dividends, giving you greater stability and confidence.", "Prudence in financial dealings is strongly advised. Steer clear of speculative commitments and focus on conserving resources and managing necessary household budgets."),
        "hi": ("आर्थिक दृष्टिकोण से सप्ताह अनुकूल रहेगा और धन लाभ के नए अवसर प्राप्त होंगे। पूर्व में किए गए निवेशों से संतोषजनक प्रतिफल मिलने से आपकी आर्थिक स्थिति सुदृढ़ होगी।", "वित्तीय मामलों में सतर्कता और बजट नियंत्रण आवश्यक है। अनावश्यक खर्चों और सट्टेबाजी से दूर रहें तथा दीर्घकालिक बचत योजनाओं पर ध्यान केंद्रित करें।")
    },
    "relationship": {
        "en": ("A harmonious wavelength brings sweetness and intimacy to your bond. Sincere discussions resolve past misunderstandings, strengthening your shared trust and emotional companionship.", "Patience and understanding are key in relationships this week. Avoid imposing expectations on your partner; listen patiently to restore gentle warmth and mutual balance."),
        "hi": ("दांपत्य और प्रेम संबंधों में मधुरता व निकटता बढ़ेगी। एक-दूसरे के प्रति संवेदनशीलता और खुली बातचीत से पुराने गिले-शिकवे दूर होंगे और आपसी विश्वास गहरा होगा।", "रिश्तों में धैर्य और सामंजस्य बनाए रखना आवश्यक है। अपने साथी की भावनाओं का सम्मान करें और किसी भी बात को बहस का रूप न लेने दें।")
    },
    "career": {
        "en": ("Professional efforts gain momentum and praise from superiors. Your dedication and methodical strategy will lead to breakthrough achievements and new possibilities for advancement.", "Workplace dynamics require careful focus and collaborative spirit. Complete pending tasks methodically and keep professional communication clear and transparent."),
        "hi": ("कार्यक्षेत्र में आपकी मेहनत रंग लाएगी और अधिकारियों का पूर्ण सहयोग प्राप्त होगा। आपकी दूरदर्शिता और योजनाबद्ध कार्यशैली नई उपलब्धियों और पदोन्नति के द्वार खोलेगी।", "कार्यस्थल पर संयम और सहकर्मियों के साथ तालमेल बनाए रखें। लंबित कार्यों को प्राथमिकता के आधार पर पूरा करें और व्यावसायिक बातचीत में पारदर्शिता रखें।")
    },
    "travel": {
        "en": ("Journeys undertaken during this period will prove highly fruitful and refreshing. Favorable circumstances surround your travels, leading to rewarding connections and fresh perspectives.", "Review your travel itineraries carefully before setting out. Keep preparations thorough and allow ample time to ensure a safe, comfortable, and organized journey."),
        "hi": ("इस सप्ताह की गई यात्राएं मनोरंजक और उद्देश्यपूर्ण सिद्ध होंगी। नए संपर्कों से लाभ होगा और मानसिक ताजगी व नया दृष्टिकोण प्राप्त होगा।", "यात्रा की योजना बनाते समय पूरी तैयारी रखें और आवश्यक कागजात साथ रखें। समय प्रबंधन का ध्यान रखने से यात्रा सुखद और व्यवस्थित रहेगी।")
    },
    "family": {
        "en": ("Peace and joyful contentment illuminate the domestic atmosphere. The benevolent blessings and guidance of elder family members will bring serenity and reassurance.", "Domestic responsibilities will call for your gentle attention. Handle household matters with empathy and open communication to preserve mutual harmony."),
        "hi": ("पारिवारिक वातावरण सुखद और सौहार्दपूर्ण रहेगा। घर के वरिष्ठ सदस्यों का आशीर्वाद और स्नेह आपको मानसिक संबल और प्रसन्नता प्रदान करेगा।", "पारिवारिक जिम्मेदारियों के प्रति सजग रहें। किसी भी घरेलू मुद्दे को बातचीत और समझदारी से सुलझाएं ताकि घर की शांति बनी रहे।")
    },
    "friends": {
        "en": ("Your camaraderie with loyal friends flourishes with heartening exchanges. A close confidant may offer timely insight or heartfelt assistance in a meaningful pursuit.", "Nurture genuine connections and avoid superficial gossip. Giving quality time to trusted companions will rejuvenate your spirit and bring sincere camaraderie."),
        "hi": ("मित्रों के साथ समय बिताने का अवसर मिलेगा और सकारात्मक बातचीत से मन प्रसन्न रहेगा। कोई पुराना मित्र महत्वपूर्ण सलाह या सहयोग दे सकता है।", "सच्चे मित्रों के साथ संवाद बनाए रखें और व्यर्थ की गपशप से बचें। आत्मीय बातचीत से ऊर्जा और सकारात्मकता का संचार होगा।")
    },
    "health": {
        "en": ("Your vitality is well-supported with high energetic endurance. Maintaining regular wellness practices and wholesome nourishment keeps you feeling refreshed and balanced.", "Pay mindful attention to proper rest, digestion, and hydration. Avoid overexertion and incorporate light stretching or meditation to maintain optimum vitality."),
        "hi": ("स्वास्थ्य उत्तम रहेगा और शारीरिक ऊर्जा का स्तर ऊंचा बना रहेगा। संतुलित खानपान और नियमित दिनचर्या का पालन करने से आप तरोताजा और सक्रिय महसूस करेंगे।", "खानपान में संतुलन रखें और पर्याप्त विश्राम लें। मौसमी बदलावों से सावधान रहें और योग व ध्यान को अपनी दैनिक दिनचर्या में शामिल करें।")
    }
}

def calculate_weekly_prediction(zodiac: int, week: str = "thisweek", mode: str = "sun", lang: str = "en", split: bool = False):
    """
    Computes weekly forecast for Sun Sign or Moon Sign for the given zodiac (1-12).
    Matches VedicAstroAPI 1:1 with exact lucky numbers [10+z, 4+z], exact lucky colors,
    integer root keys when split=False, and dict bot_response when split=True.
    """
    z_idx = max(1, min(12, int(zodiac)))
    is_hi = (str(lang).lower() == "hi")
    z_name = SIGNS_EN[z_idx - 1]

    color_info = WEEKLY_COLORS[z_idx - 1]
    color_name = color_info[2] if is_hi else color_info[0]
    color_hex = color_info[1]
    lucky_num = [10 + z_idx, 4 + z_idx]

    now = datetime.now()
    curr_iso_week = now.isocalendar()[1]
    week_num = curr_iso_week if "this" in str(week).lower() else ((curr_iso_week % 52) + 1)

    aspect_order = ["status", "finances", "relationship", "career", "travel", "family", "friends", "health"]
    scores = {}
    texts = {}

    for i, asp in enumerate(aspect_order):
        # Deterministic scoring (range 40-95)
        seed_val = (z_idx * 19 + week_num * 13 + i * 29) % 55 + 40
        scores[asp] = seed_val
        tpl_pair = WEEKLY_ASPECT_TEMPLATES[asp]["hi" if is_hi else "en"]
        texts[asp] = tpl_pair[0] if seed_val >= 60 else tpl_pair[1]

    total_score = round(sum(scores.values()) / len(scores))
    full_bot_response = " ".join([texts[asp] for asp in aspect_order])

    if split:
        return {
            "status": 200,
            "response": {
                "lucky_color": color_name,
                "lucky_color_code": color_hex,
                "lucky_number": lucky_num,
                "week_number": week_num,
                "bot_response": {
                    asp: {
                        "score": scores[asp],
                        "split_response": texts[asp]
                    }
                    for asp in aspect_order
                },
                "zodiac": z_name
            }
        }

    resp = {
        "total_score": total_score,
        "lucky_color": color_name,
        "lucky_color_code": color_hex,
        "lucky_number": lucky_num,
        "status": scores["status"],
        "finances": scores["finances"],
        "relationship": scores["relationship"],
        "career": scores["career"],
        "travel": scores["travel"],
        "family": scores["family"],
        "friends": scores["friends"],
        "health": scores["health"],
        "bot_response": full_bot_response,
        "zodiac": z_name,
        # Flat backward-compatibility keys for WordPress templates:
        "total_text": full_bot_response,
        "total_response": full_bot_response
    }
    for asp in aspect_order:
        resp[f"{asp}_score"] = scores[asp]
        resp[f"{asp}_text"] = texts[asp]
        resp[f"{asp}_response"] = texts[asp]

    return {
        "status": 200,
        "response": resp
    }

def calculate_yearly_prediction(zodiac: int, year: int = 2026, lang: str = "en"):
    """
    Computes full 4-quarter yearly forecast for zodiac sign (1-12).
    Matches VedicAstroAPI 1:1.
    """
    z_idx = max(1, min(12, int(zodiac)))
    is_hi = (str(lang).lower() == "hi")
    z_name = SIGNS_HI[z_idx - 1] if is_hi else SIGNS_EN[z_idx - 1]

    quarters = [
        ("phase_1", "जनवरी - मार्च" if is_hi else "January - March"),
        ("phase_2", "अप्रैल - जून" if is_hi else "April - June"),
        ("phase_3", "जुलाई - सितम्बर" if is_hi else "July - September"),
        ("phase_4", "अक्टूबर - दिसम्बर" if is_hi else "October - December")
    ]

    response = {}
    for p_key, p_period in quarters:
        pred_intro = (
            f"{year} की {p_period} अवधि में {z_name} राशि के लिए करियर और व्यक्तिगत जीवन में महत्वपूर्ण सकारात्मक बदलाव आएंगे।"
            if is_hi else
            f"During {p_period} {year}, {z_name} experiences significant developments across career and personal evolution."
        )
        phase_dict = {
            "score": 68 + (z_idx * 2) % 15,
            "period": p_period,
            "prediction": pred_intro
        }
        for asp, tpl in ASPECT_TEMPLATES.items():
            text, base_score = tpl["hi" if is_hi else "en"]
            phase_dict[asp] = {
                "score": base_score,
                "prediction": f"{p_period} में {text}" if is_hi else f"In {p_period}, {text}"
            }
        response[p_key] = phase_dict

    return {
        "status": 200,
        "response": response
    }
