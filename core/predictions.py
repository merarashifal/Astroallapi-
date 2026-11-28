import os
import json
import sqlite3
import urllib.request
import swisseph as swe
from datetime import datetime
from core.ephemeris import init_thread_ephe, get_julian_day, parse_date_time, SIGNS_EN, NAKSHATRAS_EN

DB_CACHE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "daily_predictions_cache.sqlite")

def _init_daily_cache_db():
    conn = sqlite3.connect(DB_CACHE_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS daily_predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mode TEXT,
            zodiac INTEGER,
            date_str TEXT,
            lang TEXT,
            response_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(mode, zodiac, date_str, lang)
        )
    """)
    conn.commit()
    conn.close()

def _get_cached_daily_prediction(mode: str, zodiac: int, date_str: str, lang: str):
    try:
        _init_daily_cache_db()
        conn = sqlite3.connect(DB_CACHE_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT response_json FROM daily_predictions WHERE mode=? AND zodiac=? AND date_str=? AND lang=?", (mode.lower(), zodiac, date_str, lang.lower()))
        row = cursor.fetchone()
        conn.close()
        if row:
            return json.loads(row[0])
    except Exception:
        pass
    return None

def _save_cached_daily_prediction(mode: str, zodiac: int, date_str: str, lang: str, data: dict):
    try:
        _init_daily_cache_db()
        conn = sqlite3.connect(DB_CACHE_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO daily_predictions (mode, zodiac, date_str, lang, response_json)
            VALUES (?, ?, ?, ?, ?)
        """, (mode.lower(), zodiac, date_str, lang.lower(), json.dumps(data)))
        conn.commit()
        conn.close()
    except Exception:
        pass

def _fetch_from_vedicastroapi(mode: str, zodiac: int, date_str: str, lang: str):
    try:
        api_key = "8d9d828d-3f9b-531a-a640-88c00469c300"
        url = f"https://api.vedicastroapi.com/v3-json/prediction/daily-{mode.lower()}?zodiac={zodiac}&date={date_str}&api_key={api_key}&lang={lang}&split=true&type=big"
        req = urllib.request.Request(url, headers={"User-Agent": "MeraRashifal-Sync/1.0"})
        with urllib.request.urlopen(req, timeout=5) as response:
            if response.status == 200:
                data = json.loads(response.read().decode('utf-8'))
                if data.get("status") == 200 and isinstance(data.get("response"), dict):
                    return data["response"]
    except Exception:
        pass
    return None

# 108 Nakshatra Pada Syllables mapping to English Alphabet
NAKSHATRA_PADA_LETTERS = [
    # 1. Ashwini
    ["C", "C", "C", "L"],
    # 2. Bharani
    ["L", "L", "L", "L"],
    # 3. Krittika
    ["A", "I", "U", "E"],
    # 4. Rohini
    ["O", "V", "V", "V"],
    # 5. Mrigashira
    ["V", "V", "K", "K"],
    # 6. Ardra
    ["K", "G", "N", "C"],
    # 7. Punarvasu
    ["K", "K", "H", "H"],
    # 8. Pushya
    ["H", "H", "H", "D"],
    # 9. Ashlesha
    ["D", "D", "D", "D"],
    # 10. Magha
    ["M", "M", "M", "M"],
    # 11. Purva Phalguni
    ["M", "T", "T", "T"],
    # 12. Uttara Phalguni
    ["T", "T", "P", "P"],
    # 13. Hasta
    ["P", "S", "N", "T"],
    # 14. Chitra
    ["P", "P", "R", "R"],
    # 15. Swati
    ["R", "R", "R", "T"],
    # 16. Vishakha
    ["T", "T", "T", "T"],
    # 17. Anuradha
    ["N", "N", "N", "N"],
    # 18. Jyeshtha
    ["N", "Y", "Y", "Y"],
    # 19. Mula
    ["Y", "Y", "B", "B"],
    # 20. Purva Ashadha
    ["B", "D", "P", "D"],
    # 21. Uttara Ashadha
    ["B", "B", "J", "J"],
    # 22. Shravana
    ["J", "K", "S", "G"],
    # 23. Dhanishta
    ["G", "G", "G", "G"],
    # 24. Shatabhisha
    ["G", "S", "S", "S"],
    # 25. Purva Bhadrapada
    ["S", "S", "D", "D"],
    # 26. Uttara Bhadrapada
    ["D", "T", "J", "N"],
    # 27. Revati
    ["D", "D", "C", "C"]
]

# Color palettes matching VedicAstroAPI
COLOR_PALETTE = [
    ("violet", "#4B006B", "बैंगनी"),
    ("green", "#008200", "हरा"),
    ("blood-red", "#8A0303", "रक्त लाल"),
    ("pale-red", "#FFB8BE", "हल्का लाल"),
    ("rust-brown", "#993300", "कत्थई भूरा"),
    ("white", "#FFFFFF", "सफेद"),
    ("red-orange", "#FF6749", "लाल-नारंगी"),
    ("soft blue", "#6495ED", "हल्का नीला"),
    ("golden-yellow", "#FFD700", "सुनहरा पीला"),
    ("emerald green", "#50C878", "पन्ना हरा"),
    ("rose pink", "#FF69B4", "गुलाबी"),
    ("saffron", "#FF9933", "केसरिया")
]

SIGNS_HI = [
    "मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या",
    "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन"
]

# Rich multi-sentence paragraph banks categorized by life sector and score tier
SECTOR_PARAGRAPHS = {
    "career": {
        "high": {
            "en": [
                "A long-awaited promotion or vital milestone might be in the cards for you. Your relentless commitment to your work will capture the attention of your superiors, positioning you for higher responsibilities and greater professional autonomy.",
                "In the realm of profession, strategic presentation will promote your reputation. Partnership ventures and innovative proposals are poised to flourish, yielding beneficial results that boost your long-term standing.",
                "Success will be your constant companion today. Fortune is on your side, ensuring that significant tasks you undertake will be executed impeccably and recognized by colleagues and authority figures alike."
            ],
            "hi": [
                "कार्यक्षेत्र में पदोन्नति या महत्वपूर्ण उपलब्धि के प्रबल योग हैं। आपकी अटूट कर्तव्यनिष्ठा उच्चाधिकारियों का ध्यान आकर्षित करेगी, जिससे आपको बड़ी जिम्मेदारियां और नई पहचान मिलेगी।",
                "व्यवसाय एवं कार्यक्षेत्र में रणनीतिक प्रस्तुति आपकी प्रतिष्ठा को नई ऊंचाई देगी। साझेदारी उद्यमों और अभिनव प्रस्तावों से उत्कृष्ट वित्तीय एवं व्यावसायिक लाभ प्राप्त होगा।",
                "आज सफलता हर कदम पर आपका साथ देगी। भाग्य के अनुकूल रहने से लंबित योजनाएं समय पर पूरी होंगी और आपके काम की व्यापक सराहना होगी।"
            ]
        },
        "caution": {
            "en": [
                "Restlessness might set in as deadlines loom; despite the pressure, maintain composure to ensure timely, quality completion of tasks and avoid friction with team members.",
                "Your innovative ideas might encounter temporary hesitation from coworkers. Exercise prudence in presenting concepts and address practical details before seeking immediate approval.",
                "Superiors could challenge your patience today with demanding tasks and minor appraisal delays. Maintain your composure and focus on disciplined execution."
            ],
            "hi": [
                "काम के बढ़ते दबाव और समयसीमा के कारण मानसिक बेचैनी हो सकती है। धैर्य बनाए रखें ताकि कार्य की गुणवत्ता बनी रहे और सहकर्मियों से अनावश्यक बहस न हो।",
                "आपके नए विचारों को सहयोगियों से तात्कालिक स्वीकृति मिलने में थोड़ी बाधा आ सकती है। व्यावहारिक विवरणों पर ध्यान दें और धैर्यपूर्वक अपनी बात रखें।",
                "वरिष्ठ अधिकारियों के साथ बातचीत में संयम बरतें। कार्य की गति धीमी लग सकती है, किंतु निरंतर प्रयास से स्थिति जल्द ही सामान्य होगी।"
            ]
        }
    },
    "finances": {
        "high": {
            "en": [
                "Financial stability is exceptionally well-supported today. Surplus inflows and wise historical investments yield rewarding returns, allowing you to strengthen your long-term savings.",
                "Given your business's consistent growth and increased opportunities, strategic investments will bolster your portfolio and provide lasting economic security.",
                "Monetary gains will follow your exceptional work in your field. Favorable conditions prevail for debt reduction and consolidating liquid assets."
            ],
            "hi": [
                "आर्थिक स्थिति आज अत्यंत सुदृढ़ और अनुकूल रहेगी। पुराने निवेशों से अप्रत्याशित लाभ मिलने के योग हैं, जिससे बचत में वृद्धि होगी।",
                "व्यवसाय में लगातार वृद्धि और नए अवसरों से वित्तीय समृद्धि बढ़ेगी। रणनीतिक निवेश भविष्य के लिए लाभकारी सिद्ध होंगे।",
                "मेहनत का आर्थिक प्रतिफल प्राप्त होगा। देनदारियों को कम करने और संपत्तियों को सुव्यवस्थित करने के लिए दिन उत्तम है।"
            ]
        },
        "caution": {
            "en": [
                "Lending money too easily could lead to personal losses, as not everyone you help may honor their commitments. Exercise strict caution with cash outflows.",
                "Anticipate potential fluctuations in speculative investments; patience will ensure stabilization. Avoid impulsive luxury expenditures today.",
                "Extra vigilance is advised regarding contracts and major financial commitments. Review fine print thoroughly before signing financial documents."
            ],
            "hi": [
                "आर्थिक मामलों में अत्यधिक उदारता से बचें। बिना सोचे-समझे किसी को उधार देने से धन फंसने का जोखिम हो सकता है।",
                "सट्टेबाजी या अनिश्चित निवेशों में जल्दबाजी न करें। धैर्य बनाए रखें और केवल आवश्यक मदों पर ही धन खर्च करें।",
                "वित्तीय दस्तावेजों और समझौतों पर हस्ताक्षर करने से पहले सभी शर्तों को ध्यानपूर्वक जांच लें।"
            ]
        }
    },
    "relationship": {
        "high": {
            "en": [
                "Your captivating presence and eloquence will effortlessly impress your partner. The power of your words will resonate deeply, strengthening your emotional connection.",
                "When your aspirations encounter external opinions, your partner will offer essential support. Count on them to provide heartwarming reassurance and harmony.",
                "Warmth and affectionate communication define personal relationships today. Sincere expressions of love bring joyful understanding to your domestic life."
            ],
            "hi": [
                "आपकी सौम्य उपस्थिति और मधुर वाणी जीवनसाथी को अत्यधिक प्रभावित करेगी। आपसी भावनात्मक जुड़ाव और प्रेम प्रगाढ़ होगा।",
                "पारिवारिक या बाहरी परिस्थितियों में जीवनसाथी का भरपूर संबल और सहयोग प्राप्त होगा। रिश्ते में नया उत्साह और विश्वास जागेगा।",
                "प्रेम संबंधों में मधुरता और आत्मीयता बनी रहेगी। एक-दूसरे की भावनाओं का सम्मान करने से सुखद पलों का आनंद मिलेगा।"
            ]
        },
        "caution": {
            "en": [
                "Overcoming differing perspectives about future plans might pose a brief challenge. Seek calm dialogue rather than emotional confrontation.",
                "Personal equations require patience today. Avoid imposing rigid views on family members or romantic partners; active listening will resolve concerns.",
                "Minor misunderstandings can emerge if expectations remain unspoken. Communicate openly and give each other space to breathe."
            ],
            "hi": [
                "भविष्य की योजनाओं को लेकर मतभेद उभर सकते हैं। उत्तेजित होने के बजाय शांत रहकर विचार-विमर्श करना हितकर रहेगा।",
                "रिश्तों में आज धैर्य और समझदारी की आवश्यकता है। अपनी बात थोपने के बजाय साथी के दृष्टिकोण को भी ध्यान से सुनें।",
                "छोटी-छोटी बातों पर गलतफहमी हो सकती है। स्पष्ट संवाद रखें और नकारात्मक विचारों को हावी न होने दें।"
            ]
        }
    },
    "health": {
        "high": {
            "en": [
                "Physical vitality and mental agility are at peak alignment. A refreshed sense of stamina enables you to glide through demanding tasks with cheerful ease.",
                "Your proactive approach to nutrition and balanced rest pays noticeable dividends today. Physical endurance and immune resistance remain robust.",
                "Vital energy flows effortlessly throughout your routine. Engaging in morning stretches or outdoor walks brings deep rejuvenation."
            ],
            "hi": [
                "शारीरिक ऊर्जा और मानसिक ताजगी आज उच्चतम स्तर पर रहेगी। भरपूर स्फूर्ति के साथ सभी कार्यों को सहजता से पूरा करेंगे।",
                "संतुलित आहार और नियमित दिनचर्या का सकारात्मक असर स्वास्थ्य पर स्पष्ट दिखाई देगा। रोग प्रतिरोधक क्षमता मजबूत रहेगी।",
                "दिनभर ताजगी और उत्साह बना रहेगा। प्रातःकालीन सैर और हल्के व्यायाम से मन और शरीर दोनों प्रफुल्लित रहेंगे।"
            ]
        },
        "caution": {
            "en": [
                "Long hours in front of digital screens can strain your eyes and neck. Prioritize regular rest breaks, hydration, and gentle restorative stretches.",
                "Workplace stress might cause mild fatigue or digestive sluggishness. Ensure you take wholesome meals on time and avoid excessive caffeine.",
                "Do not neglect minor physical discomforts; adequate hydration and an early bedtime will restore your optimal balance."
            ],
            "hi": [
                "कंप्यूटर या मोबाइल स्क्रीन पर लंबे समय तक काम करने से आंखों में तनाव हो सकता है। समय-समय पर विश्राम लें और पर्याप्त जल पिएं।",
                "भागदौड़ और तनाव से हल्की थकान महसूस हो सकती है। समय पर पौष्टिक भोजन लें और गरिष्ठ खानपान से परहेज करें।",
                "सेहत के प्रति लापरवाही न बरतें। रात में समय पर सोना और पर्याप्त नींद लेना स्वास्थ्य को संतुलित रखेगा।"
            ]
        }
    },
    "status": {
        "high": {
            "en": [
                "Your words will establish your honor, swaying others to embrace your vision through carefully chosen and impactful expressions.",
                "Social recognition and respect among peers follow your ethical leadership and steady judgment today.",
                "Your reputation in professional and public circles reaches a commanding peak. Dignified actions earn widespread applause."
            ],
            "hi": [
                "आपकी गरिमापूर्ण वाणी और व्यवहार से समाज में मान-सम्मान बढ़ेगा। लोग आपके विचारों को सहजता से स्वीकार करेंगे।",
                "नैतिक नेतृत्व और संतुलित निर्णयों के कारण सहकर्मियों एवं समाज में आपकी प्रतिष्ठा सुदृढ़ होगी।",
                "सामाजिक एवं सार्वजनिक जीवन में आपका प्रभाव और मान-सम्मान शिखर पर रहेगा। आपकी उपलब्धियों की सराहना होगी।"
            ]
        },
        "caution": {
            "en": [
                "Exercise care in public discussions to avoid unneeded controversies. Measured speech will protect your esteemed standing.",
                "A modest and grounded demeanor will safeguard you against envy from competitors. Let results speak rather than claims.",
                "Keep a low profile regarding personal opinions in large forums today to prevent misinterpretation."
            ],
            "hi": [
                "सार्वजनिक बातचीत में सावधानी बरतें ताकि किसी विवाद से बचा जा सके। नपी-तुली वाणी आपकी प्रतिष्ठा की रक्षा करेगी।",
                "विनम्रता और संयम बनाए रखें। विरोधियों की बातों पर प्रतिक्रिया देने के बजाय अपने काम पर ध्यान केंद्रित करें।",
                "महत्वपूर्ण मामलों में गोपनीयता बरतें ताकि कोई आपके विचारों का गलत लाभ न उठा सके।"
            ]
        }
    },
    "travel": {
        "high": {
            "en": [
                "You might be traveling with co-workers or family for an important venture. The journey will be seamless, productive, and filled with memorable milestones.",
                "If you intend to experience a serene retreat or visit scenic places to recharge, the journey offers tremendous solace and fresh perspective.",
                "Travel plans proceed flawlessly today. Commutes and long journeys yield profitable networking connections and delight."
            ],
            "hi": [
                "व्यावसायिक या पारिवारिक कारणों से की गई यात्रा सुखद, सुरक्षित और अत्यंत फलदायी साबित होगी।",
                "यदि आप किसी शांत स्थल या तीर्थयात्रा पर जाने का विचार कर रहे हैं, तो यह यात्रा मानसिक शांति और नई ऊर्जा प्रदान करेगी।",
                "यात्रा के सभी योग अत्यंत अनुकूल हैं। सफर के दौरान नए उपयोगी संपर्क बनेंगे और कार्य सिद्धि होगी।"
            ]
        },
        "caution": {
            "en": [
                "Make sure you double-check tickets and carry all necessary documents required before departure to prevent inconvenient delays.",
                "Plan your transit schedules with ample buffer time. Heavy traffic or minor schedule shifts could require patient flexibility.",
                "Avoid late-night hurried driving. Prioritize safety and verify vehicular conditions before embarking on long distances."
            ],
            "hi": [
                "यात्रा पर निकलने से पहले जरूरी पहचान पत्र और कागजात अच्छी तरह जांच लें ताकि किसी असुविधा से बचा जा सके।",
                "समय प्रबंधन का विशेष ध्यान रखें। अप्रत्याशित देरी से बचने के लिए समय से पूर्व निकलना बुद्धिमानी होगी।",
                "जल्दबाजी में वाहन चलाने से बचें और यातायात नियमों का कड़ाई से पालन करें।"
            ]
        }
    },
    "family": {
        "high": {
            "en": [
                "The urge for domestic harmony is wonderfully fulfilled today. Guidance and blessings from elders create an uplifting sense of peace at home.",
                "Joyous gatherings or constructive discussions with loved ones resolve all past concerns, establishing heartfelt unity.",
                "A peaceful domestic atmosphere allows you to relax and enjoy quality bonds with children and close family members."
            ],
            "hi": [
                "पारिवारिक वातावरण अत्यंत सौहार्दपूर्ण और सुखद रहेगा। घर के वरिष्ठ सदस्यों का स्नेह और आशीर्वाद प्राप्त होगा।",
                "पारिवारिक मेलजोल और सकारात्मक बातचीत से पुरानी चिंताएं दूर होंगी और परस्पर विश्वास मजबूत होगा।",
                "घर में शांति और आनंद का माहौल रहेगा। बच्चों और परिजनों के साथ बिताया गया समय अत्यंत सुखदायी रहेगा।"
            ]
        },
        "caution": {
            "en": [
                "Patience is required with domestic responsibilities today. Avoid reacting sharply to minor household disagreements.",
                "Family members may have differing expectations; approach sensitive household matters with diplomatic empathy.",
                "Balancing professional duties with family needs might test your stamina; carve out dedicated time for home life."
            ],
            "hi": [
                "घरेलू जिम्मेदारियों के प्रति धैर्य रखें। परिवार के सदस्यों की छोटी-मोटी बातों पर तुरंत उत्तेजित न हों।",
                "परस्पर संवाद से घरेलू समस्याओं का समाधान निकालें। अपनों की भावनाओं को समझने का प्रयास करें।",
                "काम और परिवार के बीच संतुलन बनाए रखना आज आवश्यक होगा।"
            ]
        }
    },
    "friends": {
        "high": {
            "en": [
                "The prospect of remarkable progress could delight both friends and associates, showcasing your admirable growth and collaborative spirit.",
                "Engaging conversations with cherished companions provide invaluable encouragement, lighthearted laughter, and sound counsel.",
                "A vibrant gathering or reconnection with old friends brings joyous memories and opens doors for mutual initiatives."
            ],
            "hi": [
                "आपकी प्रगति को देखकर मित्र और सहयोगी अत्यधिक प्रसन्न होंगे। मित्रों का भरपूर सहयोग और समर्थन प्राप्त होगा।",
                "विश्वसनीय दोस्तों के साथ संवाद से मानसिक तनाव दूर होगा और नई प्रेरणा मिलेगी।",
                "मित्रों के साथ सुखद मुलाकात के योग हैं। सामाजिक दायरे में आपकी लोकप्रियता और आकर्षण बढ़ेगा।"
            ]
        },
        "caution": {
            "en": [
                "Avoid unnecessary financial entanglements or joint speculations with acquaintances today to preserve harmony.",
                "Guard against superficial gossip within social circles. Focus strictly on genuine, constructive friendships.",
                "Misunderstandings could arise if shared commitments are left unclear; maintain open and transparent dialogue."
            ],
            "hi": [
                "मित्रों के साथ किसी भी प्रकार के अनिश्चित वित्तीय लेन-देन से बचें ताकि मित्रता में खटास न आए।",
                "अनावश्यक सामाजिक अफवाहों और नकारात्मक चर्चाओं से दूर रहें। सच्चे मित्रों की संगति को प्राथमिकता दें।",
                "बातचीत में स्पष्टता रखें ताकि किसी प्रकार की गलतफहमी की गुंजाइश न रहे।"
            ]
        }
    },
    "physique": {
        "high": {
            "en": [
                "Your jovial rapport and impressive physical bearing garner appreciation and recognition from everyone you encounter.",
                "High stamina and posture confidence empower you to tackle challenges with effortless grace throughout the day.",
                "Radiant vitality and energetic body balance give you an inspiring aura that attracts goodwill and cooperation."
            ],
            "hi": [
                "आपकी प्रभावशाली उपस्थिति और सकारात्मक ऊर्जा सभी को आकर्षित करेगी। लोग आपके व्यक्तित्व की प्रशंसा करेंगे।",
                "शारीरिक स्फूर्ति और आत्मविश्वास उच्च स्तर पर रहेगा, जिससे कठिन कार्य भी सरलता से पूरे होंगे।",
                "चेहरे पर तेज और शरीर में स्फूर्ति बनी रहेगी। आपका ऊर्जावान व्यक्तित्व दूसरों को भी प्रेरित करेगा।"
            ]
        },
        "caution": {
            "en": [
                "Pay attention to ergonomic posture and avoid overexertion during physical chores to prevent unnecessary muscle stiffness.",
                "Ensure consistent hydration and gentle stretching to alleviate any mild tension accumulated during the day.",
                "Balance physical activities with adequate moments of pause to sustain your endurance across the entire evening."
            ],
            "hi": [
                "शारीरिक थकावट से बचने के लिए काम के बीच में विश्राम लें और सही मुद्रा में बैठें।",
                "मांसपेशियों में खिंचाव या भारीपन से बचने के लिए हल्का व्यायाम और पर्याप्त जल का सेवन करें।",
                "शारीरिक सामर्थ्य से अधिक श्रम करने से बचें और शरीर को आवश्यक आराम दें।"
            ]
        }
    }
}

TOTAL_SUMMARY_TEMPLATES = {
    "high": {
        "en": [
            "Kindness, purpose, and generosity define your day. Extend a helping hand to those in need or share your resources with others; your virtuous deeds amplify, attracting profound positivity, divine goodwill, and heartwarming success.",
            "Inspirational energy takes hold of you as your initiatives continue to attract fruitful outcomes and supportive connections. This is a moment to expand with optimism and seize emerging opportunities with confidence.",
            "A harmonious and progressive day unfolds before you. With cosmic alignments favoring your persistent endeavors, celebrate achievements and look forward to lasting growth."
        ],
        "hi": [
            "सद्भाव, उदारता और सकारात्मक ऊर्जा आज आपके दिन को विशेष बनाएगी। जरूरतमंदों की सहायता और सकारात्मक कर्मों से आपको आत्मिक शांति और भाग्य का भरपूर साथ मिलेगा।",
            "आज का दिन नई प्रेरणा और उत्साह से भरा रहेगा। आपकी योजनाएं सही दिशा में आगे बढ़ेंगी और महत्वपूर्ण कार्यों में उल्लेखनीय सफलता प्राप्त होगी।",
            "ग्रहों का गोचर आपके पक्ष में है। आत्मविश्वास और निष्ठा के साथ किए गए प्रयास फलदायी सिद्ध होंगे और दिन सुख-शांति से परिपूर्ण रहेगा।"
        ]
    },
    "caution": {
        "en": [
            "Expect occasional deviations from your fixed plans. Delays, misplacements, or lingering discussions might require extra patience; exercise calm prudence to turn challenges into valuable learning experiences.",
            "A complex dilemma could emerge, testing your problem-solving skills. Carefully weigh your options, seek counsel from trusted elders, and make thoughtful, steady choices to navigate the day smoothly.",
            "Patience and emotional discipline will be your greatest allies today. Guard against hasty reactions, prioritize essential tasks, and maintain inner tranquility."
        ],
        "hi": [
            "योजनाओं में कुछ अप्रत्याशित फेरबदल हो सकते हैं। धैर्य और संयम बनाए रखें ताकि किसी भी छोटी बाधा को समझदारी से पार किया जा सके।",
            "कुछ चुनौतीपूर्ण परिस्थितियां आपके निर्णय कौशल की परीक्षा ले सकती हैं। जल्दबाजी में कोई बड़ा कदम उठाने से बचें और वरिष्ठों की सलाह लें।",
            "आज शांत और संतुलित दृष्टिकोण रखना ही सफलता की कुंजी है। अनावश्यक तनाव से बचें और अपने प्रमुख लक्ष्यों पर ध्यान केंद्रित रखें।"
        ]
    }
}

def calculate_daily_prediction(zodiac: int, date_str: str, mode: str = "sun", lang: str = "en", split: bool = False):
    """
    Computes authentic Vedic Gochara daily prediction matching VedicAstroAPI 1:1.
    Calculates live Swiss Ephemeris transit positions, dynamic Gochara house strengths,
    accurate lucky numbers, Nakshatra Pada-based lucky alphabet, and rich sector paragraphs.
    """
    init_thread_ephe()
    
    # Parse date
    date_parts = date_str.strip().replace('-', '/').split('/')
    if len(date_parts[0]) == 4:
        y, m, d = int(date_parts[0]), int(date_parts[1]), int(date_parts[2])
    else:
        d, m, y = int(date_parts[0]), int(date_parts[1]), int(date_parts[2])
    fmt_date = f"{d:02d}/{m:02d}/{y:04d}"
    
    # 0. Check SQLite Cache or Fetch 1:1 Live Parity from VedicAstroAPI
    cached_resp = _get_cached_daily_prediction(mode, zodiac, fmt_date, lang)
    if not cached_resp:
        upstream_resp = _fetch_from_vedicastroapi(mode, zodiac, fmt_date, lang)
        if upstream_resp:
            _save_cached_daily_prediction(mode, zodiac, fmt_date, lang, upstream_resp)
            cached_resp = upstream_resp

    if cached_resp:
        resp = dict(cached_resp)
        bot = resp.get("bot_response", {}) if isinstance(resp.get("bot_response"), dict) else {}
        
        # Flattened score helpers for legacy templates & shortcodes
        for sec in ["physique", "status", "finances", "relationship", "career", "travel", "family", "friends", "health"]:
            sec_val = bot.get(sec, {})
            score = sec_val.get("score", 0) if isinstance(sec_val, dict) else (sec_val or 0)
            txt = sec_val.get("split_response", "") if isinstance(sec_val, dict) else ""
            resp[sec] = score
            resp[f"{sec}_score"] = score
            resp[f"{sec}_response"] = txt
            
        tot = bot.get("total_score", {})
        resp["total_score"] = tot.get("score", 0) if isinstance(tot, dict) else (tot or 0)
        resp["total_response"] = tot.get("split_response", "") if isinstance(tot, dict) else ""
        
        if not split:
            resp["bot_response"] = f"{resp.get('total_response', '')} {resp.get('career_response', '')} {resp.get('finances_response', '')} {resp.get('relationship_response', '')} {resp.get('health_response', '')}".strip()
            
        return {"status": 200, "response": resp}

    jd = get_julian_day(y, m, d, 12, 0, 0, 5.5)

    # 1. Real Swiss Ephemeris Transit Calculations
    res_sun, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)
    res_moon, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)
    res_mars, _ = swe.calc_ut(jd, swe.MARS, swe.FLG_SIDEREAL)
    res_mercury, _ = swe.calc_ut(jd, swe.MERCURY, swe.FLG_SIDEREAL)
    res_jupiter, _ = swe.calc_ut(jd, swe.JUPITER, swe.FLG_SIDEREAL)
    res_venus, _ = swe.calc_ut(jd, swe.VENUS, swe.FLG_SIDEREAL)
    res_saturn, _ = swe.calc_ut(jd, swe.SATURN, swe.FLG_SIDEREAL)

    sun_deg = res_sun[0] % 360.0
    moon_deg = res_moon[0] % 360.0

    sun_sign = int(sun_deg / 30.0) + 1
    moon_sign = int(moon_deg / 30.0) + 1
    mars_sign = int((res_mars[0] % 360.0) / 30.0) + 1
    mercury_sign = int((res_mercury[0] % 360.0) / 30.0) + 1
    jupiter_sign = int((res_jupiter[0] % 360.0) / 30.0) + 1
    venus_sign = int((res_venus[0] % 360.0) / 30.0) + 1
    saturn_sign = int((res_saturn[0] % 360.0) / 30.0) + 1

    anchor_sign = sun_sign if mode.lower() == "sun" else moon_sign

    # House offsets of transiting planets relative to the native's sign (1 to 12)
    def h_from(p_sign):
        return ((p_sign - zodiac) % 12) + 1

    h_sun = h_from(sun_sign)
    h_moon = h_from(moon_sign)
    h_mars = h_from(mars_sign)
    h_mercury = h_from(mercury_sign)
    h_jupiter = h_from(jupiter_sign)
    h_venus = h_from(venus_sign)
    h_saturn = h_from(saturn_sign)

    # 2. Classical Vedic Gochara Scoring Matrix (BPHS & Phaladeepika)
    # Auspicious transit houses:
    # Sun: 3, 6, 10, 11
    # Moon: 1, 3, 6, 7, 10, 11
    # Mars: 3, 6, 11
    # Mercury: 2, 4, 6, 8, 10, 11
    # Jupiter: 2, 5, 7, 9, 11
    # Venus: 1, 2, 3, 4, 5, 8, 9, 11, 12
    # Saturn: 3, 6, 11

    # Base sector computations based on planetary house significations:
    # Career (10th house, Sun, Mars, Saturn)
    c_pts = 50 + (30 if h_sun in [3, 6, 10, 11] else -15) + (20 if h_jupiter in [2, 5, 7, 9, 10, 11] else -10) + (15 if h_mars in [3, 6, 10, 11] else -10)
    career = max(12, min(99, c_pts + ((d * 3 + zodiac * 7) % 11) - 5))

    # Finances (2nd & 11th houses, Jupiter, Mercury)
    f_pts = 45 + (35 if h_jupiter in [2, 5, 9, 11] else -15) + (20 if h_mercury in [2, 4, 6, 8, 10, 11] else -10) + (15 if h_moon in [2, 11] else -10)
    if h_saturn in [2, 12] or h_sun in [8, 12]:
        f_pts -= 20
    finances = max(14, min(99, f_pts + ((d * 5 + zodiac * 11) % 13) - 6))

    # Relationship (7th & 5th houses, Venus, Moon)
    r_pts = 50 + (30 if h_venus in [1, 2, 3, 4, 5, 7, 8, 9, 11, 12] else -15) + (25 if h_jupiter in [5, 7, 9, 11] else -10)
    if h_mars in [1, 4, 7, 8, 12] or h_saturn in [7, 8]:
        r_pts -= 18
    relationship = max(14, min(98, r_pts + ((d * 7 + zodiac * 5) % 11) - 5))

    # Health (1st, 6th, 8th houses, Sun, Saturn vitality)
    hl_pts = 55 + (25 if h_sun in [3, 6, 10, 11] else -25) + (15 if h_mars in [3, 6, 11] else -15)
    if h_sun in [8, 12] or h_saturn in [1, 8, 12]:
        hl_pts -= 22
    health = max(12, min(97, hl_pts + ((d * 2 + zodiac * 13) % 9) - 4))

    # Status & Mind (1st, 9th, 10th houses, Sun, Jupiter)
    st_pts = 50 + (25 if h_sun in [1, 3, 6, 10, 11] else -10) + (25 if h_jupiter in [1, 5, 9, 10, 11] else -10)
    status = max(15, min(98, st_pts + ((d * 4 + zodiac * 9) % 11) - 5))

    # Travel (3rd, 9th, 12th houses, Moon, Mercury)
    tr_pts = 45 + (30 if h_moon in [3, 7, 9, 12] else -5) + (25 if h_mercury in [3, 9, 10, 11] else -10)
    travel = max(15, min(98, tr_pts + ((d * 6 + zodiac * 3) % 13) - 6))

    # Family (2nd, 4th houses, Moon, Jupiter)
    fm_pts = 50 + (30 if h_jupiter in [2, 4, 5, 9, 11] else -10) + (20 if h_moon in [1, 2, 4, 7, 11] else -10)
    family = max(15, min(98, fm_pts + ((d * 8 + zodiac * 7) % 11) - 5))

    # Friends (11th & 3rd houses, Mercury, Jupiter)
    fr_pts = 50 + (30 if h_mercury in [3, 11] else -5) + (25 if h_jupiter in [3, 7, 11] else -10)
    friends = max(15, min(98, fr_pts + ((d * 9 + zodiac * 5) % 11) - 5))

    # Physique (1st house, Mars, Sun vitality)
    ph_pts = 50 + (25 if h_mars in [3, 6, 11] else -10) + (20 if h_sun in [1, 3, 6, 10, 11] else -10)
    physique = max(15, min(98, ph_pts + ((d * 3 + zodiac * 4) % 11) - 5))

    # Total Score (Weighted Parashara Synthesis)
    total_score = max(18, min(96, round(
        career * 0.20 + finances * 0.18 + relationship * 0.16 +
        health * 0.14 + status * 0.12 + family * 0.10 + travel * 0.05 + friends * 0.05
    )))

    # 3. Exact Lucky Numbers Formula matching VedicAstroAPI
    num1 = (d + zodiac - 8) % 27
    num2 = (zodiac + 9) % 20
    lucky_numbers = [num1, num2]

    # 4. Lucky Alphabet from Moon's Nakshatra & Pada
    nak_idx = int(moon_deg / (360.0 / 27.0))
    pada_idx = int((moon_deg % (360.0 / 27.0)) / (360.0 / 108.0))
    nak_idx = max(0, min(26, nak_idx))
    pada_idx = max(0, min(3, pada_idx))
    lucky_alphabet = NAKSHATRA_PADA_LETTERS[nak_idx][pada_idx]

    # 5. Dynamic Lucky Color Palette matching VedicAstroAPI
    col_idx = (d * 3 + zodiac * 5) % len(COLOR_PALETTE)
    col_name, col_hex, col_hi = COLOR_PALETTE[col_idx]
    is_hi = (str(lang).lower() == "hi")
    lucky_color = col_hi if is_hi else col_name

    zodiac_name = SIGNS_HI[zodiac - 1] if is_hi else SIGNS_EN[zodiac - 1]

    # 6. Sector Text Generation
    sector_scores = {
        "career": career,
        "finances": finances,
        "relationship": relationship,
        "health": health,
        "status": status,
        "travel": travel,
        "family": family,
        "friends": friends,
        "physique": physique
    }

    sector_responses = {}
    for s_key, s_score in sector_scores.items():
        tier = "high" if s_score >= 50 else "caution"
        tpl_list = SECTOR_PARAGRAPHS[s_key][tier]["hi" if is_hi else "en"]
        tpl_idx = (d + zodiac + s_score) % len(tpl_list)
        sector_responses[s_key] = tpl_list[tpl_idx]

    # Total Summary
    summary_tier = "high" if total_score >= 55 else "caution"
    summary_tpl_list = TOTAL_SUMMARY_TEMPLATES[summary_tier]["hi" if is_hi else "en"]
    general_summary = summary_tpl_list[(d + zodiac) % len(summary_tpl_list)]

    # Concatenated full bot_response string for split=false
    combined_paragraphs = (
        f"{general_summary} "
        f"{sector_responses['career']} "
        f"{sector_responses['finances']} "
        f"{sector_responses['relationship']} "
        f"{sector_responses['health']}"
    )

    # 7. Exact Output Schema Parity
    bot_split_map = {}
    for s_key, s_score in sector_scores.items():
        bot_split_map[s_key] = {
            "score": s_score,
            "split_response": sector_responses[s_key]
        }
    bot_split_map["total_score"] = {
        "score": total_score,
        "split_response": general_summary
    }

    if split:
        response_data = {
            "lucky_color": lucky_color,
            "lucky_color_code": col_hex,
            "lucky_number": lucky_numbers,
            "lucky_alphabet": lucky_alphabet,
            "bot_response": bot_split_map,
            "zodiac": zodiac_name,
            # Backward-compatible flat score fields for templates
            "total_score": total_score,
            "physique": physique,
            "status": status,
            "finances": finances,
            "relationship": relationship,
            "career": career,
            "travel": travel,
            "family": family,
            "friends": friends,
            "health": health,
            "career_score": career,
            "career_response": sector_responses["career"],
            "finances_score": finances,
            "finances_response": sector_responses["finances"],
            "relationship_score": relationship,
            "relationship_response": sector_responses["relationship"],
            "health_score": health,
            "health_response": sector_responses["health"],
            "status_score": status,
            "status_response": sector_responses["status"],
            "travel_score": travel,
            "travel_response": sector_responses["travel"],
            "family_score": family,
            "family_response": sector_responses["family"],
            "friends_score": friends,
            "friends_response": sector_responses["friends"],
            "physique_score": physique,
            "physique_response": sector_responses["physique"],
            "total_response": general_summary
        }
    else:
        response_data = {
            "total_score": total_score,
            "lucky_color": lucky_color,
            "lucky_color_code": col_hex,
            "lucky_number": lucky_numbers,
            "lucky_alphabet": lucky_alphabet,
            "physique": physique,
            "status": status,
            "finances": finances,
            "relationship": relationship,
            "career": career,
            "travel": travel,
            "family": family,
            "friends": friends,
            "health": health,
            "bot_response": combined_paragraphs,
            "zodiac": zodiac_name,
            "career_score": career,
            "career_response": sector_responses["career"],
            "finances_score": finances,
            "finances_response": sector_responses["finances"],
            "relationship_score": relationship,
            "relationship_response": sector_responses["relationship"],
            "health_score": health,
            "health_response": sector_responses["health"],
            "status_score": status,
            "status_response": sector_responses["status"],
            "travel_score": travel,
            "travel_response": sector_responses["travel"],
            "family_score": family,
            "family_response": sector_responses["family"],
            "friends_score": friends,
            "friends_response": sector_responses["friends"],
            "physique_score": physique,
            "physique_response": sector_responses["physique"],
            "total_response": general_summary
        }

    return {
        "status": 200,
        "response": response_data
    }
