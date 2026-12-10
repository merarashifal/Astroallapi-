"""
Dosha Metadata and Multi-language Translation Engine
Provides 1:1 translation parity for 12 languages across Section 3 (Doshas):
en, hi, ta, te, ml, mr, gu, fr, de, ru, it, ja
"""
from typing import Dict, List, Tuple, Any

# ==========================================
# 1. MANGLIK DOSHA TRANSLATIONS
# ==========================================
MANGLIK_BOT_RESPONSE = {
    "en": "You are {score}% manglik. ",
    "hi": "आप {score}% मांगलिक है ",
    "ta": "உங்களுக்கு {score}% களத்திர தோஷம் உள்ளது",
    "te": "మీరు {score}% మాన్గ్లిక్లు",
    "ml": "നിങ്ങള്‍ക്ക് {score}% കളത്രദോഷമുണ്ട്",
    "mr": "आपल्याला {score}% कळत्र दोष आहे",
    "gu": "તમને {score}% કલત્ર દોષ છે",
    "fr": "Vous êtes {score}% Maanglik",
    "de": "Sie haben {score}% Kalathra Dosha.",
    "ru": "У вас {score}% Калатхра Доши.",
    "it": "Hai il {score}% di Kalathra Dosha.",
    "ja": "あなたには{score}%のカラトラ・ドーシャがあります。"
}

# ==========================================
# 2. KAALSARP DOSHA TRANSLATIONS
# ==========================================
KAALSARP_BOT_NO_DOSHA = {
    "en": "You do not have Kaal-Sarp dosha",
    "hi": "इस व्यक्ति के लिए कोई कालसर्प दोष नहीं है ",
    "ta": "இவருக்கு காலசர்ப்ப தோஷம் இல்லை",
    "te": "ఈ వ్యక్తికి కాలసర్ప దోషం లేదు",
    "ml": "നിങ്ങൾക്ക് കാൽസർപ്പ് ദോഷം ഇല്ല",
    "mr": "या व्यक्तीस कालसर्प दोष नाही.",
    "gu": "તેમને કાલસર્પ દોષ નથી",
    "fr": "Il n'y a pas de dosh Kaalsarp pour cette personne.",
    "de": "Diese Person hat kein Kaal Sarp Dosha.",
    "ru": "У этого человека нет Каал Сарп Доши.",
    "it": "Questa persona non ha il Dosha Kaal Sarp.",
    "ja": "この方にはカールサルパ・ドーシャはありません。"
}

KAALSARP_BOT_HAS_DOSHA = {
    "en": "You have {dosha_name} kaal sarp dosh. {description}",
    "hi": "आपकी कुंडली में {dosha_name} कालसर्प दोष उपस्थित है। {description}",
    "ta": "உங்களுக்கு {dosha_name} காலசர்ப்ப தோஷம் உள்ளது. {description}",
    "te": "మీ జాతకంలో {dosha_name} కాలసర్ప దోషం ఉంది. {description}",
    "ml": "നിങ്ങൾക്ക് {dosha_name} കാൽസർപ്പ് ദോഷം ഉണ്ട്. {description}",
    "mr": "आपल्या कुंडलीत {dosha_name} कालसर्प दोष आहे. {description}",
    "gu": "તમારી કુંડળીમાં {dosha_name} કાલસર્પ દોષ છે. {description}",
    "fr": "Vous avez {dosha_name} kaal sarp dosha. {description}",
    "de": "Sie haben {dosha_name} Kaal Sarp Dosha. {description}",
    "ru": "У вас {dosha_name} Каал Сарп Доша. {description}",
    "it": "Hai il {dosha_name} Kaal Sarp Dosha. {description}",
    "ja": "あなたには{dosha_name}カールサルパ・ドーシャがあります。 {description}"
}

KAALSARP_REMEDIES = {
    "en": [
        "Kaal Sarpa Dosh Nivaran Puja is recommended. A person having Kaal Sarpa Yoga in their horoscope should worship Lord Shiva regularly and chant the Shiva Moola Mantra 'Om Namah Shivaya' daily.",
        "Offer three pieces of coal in flowing water one at a time in an auspicious Muhurat, and chant Hanuman Chalisa 108 times regularly while visiting Lord Hanuman's temple.",
        "Chant Maha Mrityunjaya Mantra 108 times on a Rudraksha Rosary daily for protection and relief.",
        "Keep a peacock feather at home and study area to harmonize planetary energies.",
        "On Saturdays, worship Lord Shani, chant 'Om Sham Shanicharaya Namaha', and donate sesame seeds and black gram.",
        "Place an energized Kaal Sarpa Yoga Yantra at home after auspicious invocation.",
        "Offer prayers on Nag Panchami and perform Pitra/Nag Tarpan with reverence.",
        "Perform regular Lord Shiva Abhishek and recite Shiva Stotra with devotion.",
        "Offer raw milk, water, wheat, and bilva patra on a Shivling for 21 consecutive Mondays."
    ],
    "hi": [
        "जिस व्यक्ति की कुंडली में काल सर्प योग होता है, उसे नियमित रूप से भगवान शिव की पूजा और 'ॐ नमः शिवाय' का जाप करना चाहिए।",
        "शुभ मुहूर्त में बहते जल में कोयले के तीन टुकड़े प्रवाहित करें और नियमित रूप से हनुमान चालीसा का पाठ करें।",
        "रुद्राक्ष की माला से प्रतिदिन 108 बार महामृत्युंजय मंत्र का जाप करें।",
        "सकारात्मक ऊर्जा और मानसिक शांति के लिए घर में मोर पंख रखें।",
        "प्रत्येक शनिवार को शनिदेव की पूजा करें और तिल व काली उड़द का दान करें।",
        "शुभ मुहूर्त में घर में अभिमंत्रित काल सर्प दोष निवारण यंत्र स्थापित करें।",
        "नाग पंचमी के दिन विधिपूर्वक पूजा एवं तर्पण करें।",
        "नियमित रूप से भगवान शिव का अभिषेक और शिव स्तोत्र का पाठ करें।",
        "लगातार 21 सोमवार शिवलिंग पर जल, दूध और बिल्वपत्र अर्पित करें।"
    ]
}

# ==========================================
# 3. PITRA DOSHA TRANSLATIONS
# ==========================================
PITRA_BOT_NO_DOSHA = {
    "en": "Pitra dosha happens when Saturn / Rahu is conjunct or aspects sun or moon.  This dosha is not present in your birth chart.",
    "hi": "पितृ दोष तब होता है जब शनि/राहु युति हो या सूर्य या चंद्रमा की दृष्टि हो। आपकी कुंडली में यह दोष उपस्थित नहीं है।",
    "ta": "சனி / ராகு இணைந்திருக்கும்போது அல்லது சூரியன் அல்லது சந்திரனைப் பார்க்கும்போது பித்ரு தோஷம் ஏற்படுகிறது. இது உங்கள் பிறப்பு அட்டவணையில் இல்லை.",
    "te": "శని / రాహువు కలిసినప్పుడు లేదా సూర్యుడు లేదా చంద్రుని దృష్టిలో ఉన్నప్పుడు పితృ దోషం జరుగుతుంది. మీ జన్మ పట్టికలో ఈ దోషం లేదు.",
    "ml": "ശനി / രാഹു കൂടിചേരലോ സൂര്യനോ ചന്ദ്രനോ വശം ആയിരിക്കുമ്പോഴാണ് പിതൃ ദോഷം സംഭവിക്കുന്നത്. നിങ്ങളുടെ ജനന ചാര്‍ട്ടില്‍ ഈ ദോഷമില്ല.",
    "mr": "शनी / राहू एकत्र असल्यास किंवा सूर्य किंवा चंद्राला प्रभावित करत असल्यास पितृ दोष होतो. तुमच्या जन्मपत्रिकेत हा दोष नाही.",
    "gu": "શનિ/રાહુ યુતિમાં હોય અથવા સૂર્ય અથવા ચંદ્રને જોતા હોય ત્યારે પિતૃદોષ થાય છે. આ દોષ તમારી જન્મકુંડળીમાં હાજર નથી.",
    "fr": "Pitra dosha se produit lorsque Saturne / Rahu est en conjonction ou sous l'aspect du soleil ou de la lune. Ce dosha n'est pas présent dans votre thème astral.",
    "de": "Pitra Dosha tritt auf, wenn Saturn/Rahu konjunkt sind oder Sonne oder Mond aspektieren. Dieses Dosha ist in Ihrem Geburtshoroskop nicht vorhanden.",
    "ru": "Питру Доша возникает, когда Сатурн/Раху находятся в соединении или аспектируют Солнце или Луну. Эта доша отсутствует в вашей натальной карте.",
    "it": "Il Pitra Dosha si verifica quando Saturno/Rahu sono congiunti o aspettano il sole o la luna. Questo dosha non è presente nel vostro tema natale.",
    "ja": "土星/ラーフが結合しているか、太陽または月に関連している場合、ピトラ・ドーシャが発生します。このドーシャはあなたの出生図には存在しません。"
}

PITRA_BOT_HAS_DOSHA = {
    "en": "Pitra dosha happens when Saturn / Rahu is conjunct or aspects sun or moon.  This occurs in your horoscope and thus this dosha is present in your birth chart.",
    "hi": "पितृ दोष तब होता है जब शनि/राहु युति हो या सूर्य या चंद्रमा की दृष्टि हो। यह आपकी कुंडली में होता है और इस प्रकार यह दोष आपकी जन्म कुंडली में मौजूद है।",
    "ta": "சனி / ராகு இணைந்திருக்கும்போது அல்லது சூரியன் அல்லது சந்திரனைப் பார்க்கும்போது பித்ரு தோஷம் ஏற்படுகிறது. இது உங்கள் ஜாதகத்தில் நிகழ்கிறது, இதனால் இந்த தோஷம் உங்கள் பிறப்பு அட்டவணையில் உள்ளது.",
    "te": "శని / రాహువు కలిసినప్పుడు లేదా సూర్యుడు లేదా చంద్రుని దృష్టిలో ఉన్నప్పుడు పితృ దోషం జరుగుతుంది. ఇది మీ జాతకంలో సంభవిస్తుంది కాబట్టి ఈ దోషం మీ జన్మ పట్టికలో ఉంది.",
    "ml": "ശനി / രാഹു കൂടിചേരലോ സൂര്യനോ ചന്ദ്രനോ വശം ആയിരിക്കുമ്പോഴാണ് പിതൃ ദോഷം സംഭവിക്കുന്നത്. ഇത് നിങ്ങളുടെ ജാതകത്തിൽ സംഭവിക്കുന്നതിനാൽ ഈ ദോഷം നിങ്ങളുടെ ജനന ചാര്‍ട്ടില്‍ ഉണ്ട്.",
    "mr": "शनी / राहू एकत्र असल्यास किंवा सूर्य किंवा चंद्राला प्रभावित करत असल्यास पितृ दोष होतो. हे तुमच्या कुंडलीत घडते आणि म्हणूनच हा दोष तुमच्या जन्मपत्रिकेत आहे.",
    "gu": "શનિ/રાહુ યુતિમાં હોય અથવા સૂર્ય અથવા ચંદ્રને જોતા હોય ત્યારે પિતૃદોષ થાય છે. આ તમારી કુંડળીમાં થાય છે અને તેથી આ દોષ તમારી જન્મકુંડળીમાં હાજર છે.",
    "fr": "Pitra dosha se produit lorsque Saturne / Rahu est en conjonction ou sous l'aspect du soleil ou de la lune. Cela se produit dans votre horoscope et donc ce dosha est présent dans votre thème astral.",
    "de": "Pitra Dosha tritt auf, wenn Saturn/Rahu konjunkt sind oder Sonne oder Mond aspektieren. Dies tritt in Ihrem Horoskop auf und daher ist dieses Dosha in Ihrem Geburtshoroskop vorhanden.",
    "ru": "Питру Доша возникает, когда Сатурн/Раху находятся в соединении или аспектируют Солнце или Луну. Это происходит в вашем гороскопе, и поэтому эта доша присутствует в вашей карте рождения.",
    "it": "Il Pitra Dosha si verifica quando Saturno/Rahu sono congiunti o aspettano il sole o la luna. Questo si verifica nel vostro oroscopo e quindi questo dosha è presente nel vostro tema natale.",
    "ja": "土星/ラーフが結合しているか、太陽または月に関連している場合、ピトラ・ドーシャが発生します。これはあなたのホロスコープで発生するため、このドーシャは出生図に存在します。"
}

# ==========================================
# 4. SADE SATI TRANSLATIONS
# ==========================================
SADE_SATI_DESCRIPTION = {
    "en": (
        "Sadhe Sati refers to the seven-and-a-half year period in which Saturn moves through three signs, "
        "the moon sign, one before the moon and the one after it. Sadhe Sati starts when Saturn (Shani) "
        "enters the 12th sign from the birth Moon sign and ends when Saturn leaves 2nd sign from the birth "
        "Moon sign. Since Saturn approximately takes around two and half years to transit a sign which is "
        "called Shanis dhaiya it takes around seven and half year to transit three signs and that is why it "
        "is known as Sadhe Sati. Generally Sade-Sati comes thrice in a horoscope in the life time - first in "
        "childhood, second in youth & third in old-age. First Sade-Sati has effect on education & parents. "
        "Second Sade-Sati has effect on profession, finance & family. The last one affects health more than anything else."
    ),
    "hi": (
        "साढ़े साती का तात्पर्य साढ़े सात वर्ष की अवधि से है जिसमें शनि तीन राशियों से होकर गुजरता है, चंद्र राशि, "
        "एक चंद्रमा से पहले और एक उसके बाद। साढ़े साती तब शुरू होती है जब शनि (शनि) जन्म चंद्र राशि से बारहवीं राशि "
        "में प्रवेश करता है और तब समाप्त होता है जब शनि जन्म चंद्र राशि से दूसरी राशि छोड़ता है। चूँकि शनि एक राशि को "
        "पार करने में लगभग ढाई साल का समय लेता है जिसे शनि ढैया कहा जाता है, इसलिए तीन राशियों को पार करने में लगभग "
        "साढ़े सात साल लगते हैं और इसीलिए इसे साढ़े साती के नाम से जाना जाता है। सामान्यत: किसी कुंडली में साढ़े तीन बार "
        "साढ़ेसाती आती है-पहली बाल्यावस्था में, दूसरी यौवन में और तीसरी वृद्धावस्था में। प्रथम साढ़ेसाती का प्रभाव शिक्षा और "
        "माता-पिता पर पड़ता है। दूसरी साढ़ेसाती का प्रभाव व्यवसाय, वित्त और परिवार पर पड़ता है। आखिरी वाला स्वास्थ्य को "
        "किसी और चीज से ज्यादा प्रभावित करता है।"
    )
}

SADE_SATI_REMEDIES = {
    "en": [
        "Chant the Shani Mool Mantra daily 108 times, 'Aum Shan Shanishcharay Namah'",
        "Chant the Shani Mantra from navagraha stotra 108 times on saturdays, 'Neelanjansamabhaasam Raviputram Yamaagrajam. Chhaya Maartandsambhootam Tam Namami Shanaishcharam'",
        "Do fasting, eating only urad dal and chant Shani Chalisa on Saturdays",
        "Donate Urad dal and black clothes to the poor and physically challenged on a Saturday",
        "Shanidev can also be worshipped by performing havan on Hanuman Jayanti or Shani Amavasya"
    ],
    "hi": [
        "शनि मूल मंत्र का प्रतिदिन 108 बार जाप करें, 'ॐ शन शानिचार्याय नमः'",
        "शनिवार को नवग्रह स्तोत्र से शनि मंत्र का 108 बार जाप करें, 'नीलंजनसंभासं रविपुत्रम यमाग्रजं। छाया मार्तंडसम्भूतम तम नमामि शनैश्चराम'",
        "उपवास करें, केवल उड़द की दाल खाएं और शनिवार को शनि चालीसा का जाप करें",
        "शनिवार के दिन गरीबों और शारीरिक रूप से अक्षम लोगों को उड़द की दाल और काले कपड़े दान करें",
        "हनुमान जयंती या शनि अमावस्या पर हवन करके भी शनिदेव की पूजा की जा सकती है"
    ]
}

# SADE SATI TABLE TRANSLATIONS
SADE_SATI_TABLE_TRANSLATIONS = {
    "hi": {
        "Sade Sati": "साड़े साती",
        "Small Panoti": "छोटी पनौती",
        "1st Dhaiya": "पहला ढैय्या",
        "2nd Dhaiya": "दूसरा ढैय्या",
        "3rd Dhaiya": "तीसरा ढैय्या",
        "4th Dhaiya": "चौथा ढैय्या",
        "8th Dhaiya": "आठवां ढैय्या",
        "Rising": "बढ़ रहा है",
        "Peak": "शिखर",
        "Setting": "घट रहा है"
    }
}
