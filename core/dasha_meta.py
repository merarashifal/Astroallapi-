"""
Dasha Metadata and Multi-language Translation Engine
Provides 1:1 translation parity for 12 languages:
en, hi, ta, te, ml, mr, gu, fr, de, ru, it, ja
"""
from datetime import datetime
from typing import Dict, Tuple, List, Optional, Any

# Weekdays across 12 languages
WEEKDAYS_MAP = {
    "en": {"Mon": "Mon", "Tue": "Tue", "Wed": "Wed", "Thu": "Thu", "Fri": "Fri", "Sat": "Sat", "Sun": "Sun"},
    "hi": {"Mon": "सोम", "Tue": "मंगल", "Wed": "बुद्ध", "Thu": "गुरु", "Fri": "शुक्र", "Sat": "शनि", "Sun": "रवि"},
    "ta": {"Mon": "திங்கள்", "Tue": "செவ்வாய்", "Wed": "புதன்", "Thu": "வியாழன்", "Fri": "வெள்ளி", "Sat": "சனி", "Sun": "ஞாயிறு"},
    "te": {"Mon": "సోమ", "Tue": "మంగళ", "Wed": "బుధ", "Thu": "గురు", "Fri": "శుక్ర", "Sat": "శని", "Sun": "ఆది"},
    "ml": {"Mon": "തിങ്കള്‍", "Tue": "ചൊവ്വ", "Wed": "ബുധന്‍", "Thu": "വ്യാഴം", "Fri": "വെള്ളി", "Sat": "ശനി", "Sun": "ഞായര്‍"},
    "mr": {"Mon": "सोमवार", "Tue": "मंगळवार", "Wed": "बुधवार", "Thu": "गुरुवार", "Fri": "शुक्रवार", "Sat": "शनिवार", "Sun": "रविवार"},
    "gu": {"Mon": "સોમ", "Tue": "મંગળ", "Wed": "બુધ", "Thu": "ગુરુ", "Fri": "શુક્ર", "Sat": "શનિ", "Sun": "રવિ"},
    "fr": {"Mon": "lun", "Tue": "mar", "Wed": "mer", "Thu": "jeu", "Fri": "ven", "Sat": "sam", "Sun": "dim"},
    "de": {"Mon": "Mon", "Tue": "Die", "Wed": "Mit", "Thu": "Don", "Fri": "Fre", "Sat": "Sam", "Sun": "Son"},
    "ru": {"Mon": "Пн", "Tue": "Вт", "Wed": "Ср", "Thu": "Чт", "Fri": "Пт", "Sat": "Сб", "Sun": "Вс"},
    "it": {"Mon": "Lun", "Tue": "Mar", "Wed": "Mer", "Thu": "Gio", "Fri": "Ven", "Sat": "Sab", "Sun": "Dom"},
    "ja": {"Mon": "月", "Tue": "火", "Wed": "水", "Thu": "木", "Fri": "金", "Sat": "土", "Sun": "日"}
}

# Months across 12 languages
MONTHS_MAP = {
    "en": {"Jan": "Jan", "Feb": "Feb", "Mar": "Mar", "Apr": "Apr", "May": "May", "Jun": "Jun", "Jul": "Jul", "Aug": "Aug", "Sep": "Sep", "Oct": "Oct", "Nov": "Nov", "Dec": "Dec"},
    "hi": {"Jan": "जनवरी", "Feb": "फरवरी", "Mar": "मार्च", "Apr": "अप्रैल", "May": "मई", "Jun": "जून", "Jul": "जुलाई", "Aug": "अगस्त", "Sep": "सितंबर", "Oct": "अक्टूबर", "Nov": "नवंबर", "Dec": "दिसंबर"},
    "ta": {"Jan": "ஜனவரி", "Feb": "பிப்ரவரி", "Mar": "மார்ச்", "Apr": "ஏப்ரல்", "May": "மே", "Jun": "ஜூன்", "Jul": "ஜூலை", "Aug": "ஆகஸ்ட்", "Sep": "செப்டம்பர்", "Oct": "அக்டோபர்", "Nov": "நவம்பர்", "Dec": "டிசம்பர்"},
    "te": {"Jan": "జనవరి", "Feb": "ఫిబ్రవరి", "Mar": "మార్చి", "Apr": "ఏప్రిల్", "May": "మే", "Jun": "జూన్", "Jul": "జూలై", "Aug": "ఆగస్టు", "Sep": "సెప్టెంబర్", "Oct": "అక్టోబర్", "Nov": "నవంబర్", "Dec": "డిసెంబర్"},
    "ml": {"Jan": "ജനുവരി", "Feb": "ഫെബ്രുവരി", "Mar": "മാര്‍ച്ച്", "Apr": "ഏപ്രില്‍", "May": "മേയ്", "Jun": "ജൂണ്‍", "Jul": "ജൂലൈ", "Aug": "ആഗസ്റ്റ്", "Sep": "സെപ്റ്റംബര്‍", "Oct": "ഒക്ടോബര്‍", "Nov": "നവംബര്‍", "Dec": "ഡിസംബര്‍"},
    "mr": {"Jan": "जानेवारी", "Feb": "फेब्रुवारी", "Mar": "मार्च", "Apr": "एप्रिल", "May": "मे", "Jun": "जून", "Jul": "जुलै", "Aug": "ऑगस्ट", "Sep": "सप्टेंबर", "Oct": "ऑक्टोबर", "Nov": "नोव्हेंबर", "Dec": "डिसेंबर"},
    "gu": {"Jan": "જાન્યુઆરી", "Feb": "ફેબ્રુઆરી", "Mar": "માર્ચ", "Apr": "એપ્રિલ", "May": "મે", "Jun": "જૂન", "Jul": "જુલાઇ", "Aug": "ઓગસ્ટ", "Sep": "સપ્ટેમ્બર", "Oct": "ઓક્ટોબર", "Nov": "નવેમ્બર", "Dec": "ડિસેમ્બર"},
    "fr": {"Jan": "janv", "Feb": "févr", "Mar": "mars", "Apr": "avr", "May": "mai", "Jun": "juin", "Jul": "juil", "Aug": "août", "Sep": "sept", "Oct": "oct", "Nov": "nov", "Dec": "déc"},
    "de": {"Jan": "Januar", "Feb": "Februar", "Mar": "März", "Apr": "April", "May": "Mai", "Jun": "Juni", "Jul": "Juli", "Aug": "August", "Sep": "September", "Oct": "Oktober", "Nov": "November", "Dec": "Dezember"},
    "ru": {"Jan": "Январь", "Feb": "Февраль", "Mar": "Март", "Apr": "Апрель", "May": "Май", "Jun": "Июнь", "Jul": "Июль", "Aug": "Август", "Sep": "Сентябрь", "Oct": "Октябрь", "Nov": "Ноябрь", "Dec": "Декабрь"},
    "it": {"Jan": "Gennaio", "Feb": "Febbraio", "Mar": "Marzo", "Apr": "Aprile", "May": "Maggio", "Jun": "Giugno", "Jul": "Luglio", "Aug": "Agosto", "Sep": "Settembre", "Oct": "Ottobre", "Nov": "Novembre", "Dec": "Dicembre"},
    "ja": {"Jan": "1月", "Feb": "2月", "Mar": "3月", "Apr": "4月", "May": "5月", "Jun": "6月", "Jul": "7月", "Aug": "8月", "Sep": "9月", "Oct": "10月", "Nov": "11月", "Dec": "12月"}
}

# Planets across 12 languages
PLANET_LANG_MAP = {
    "en": {"Sun": "Sun", "Moon": "Moon", "Mars": "Mars", "Mercury": "Mercury", "Jupiter": "Jupiter", "Venus": "Venus", "Saturn": "Saturn", "Rahu": "Rahu", "Ketu": "Ketu", "Ascendant": "Ascendant"},
    "hi": {"Sun": "सूर्य", "Moon": "चंद्रमा", "Mars": "मंगल", "Mercury": "बुध", "Jupiter": "बृहस्पति", "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु", "Ascendant": "लग्न"},
    "ta": {"Sun": "சூரியன்", "Moon": "சந்திரன்", "Mars": "செவ்வாய்", "Mercury": "புதன்", "Jupiter": "குரு", "Venus": "சுக்கிரன்", "Saturn": "சனி", "Rahu": "ராகு", "Ketu": "கேது", "Ascendant": "லக்னம்"},
    "te": {"Sun": "సూర్యుడు", "Moon": "చంద్రుడు", "Mars": "కుజుడు", "Mercury": "బుధుడు", "Jupiter": "గురుడు", "Venus": "శుక్రుడు", "Saturn": "శని", "Rahu": "రాహువు", "Ketu": "కేతువు", "Ascendant": "లగ్నము"},
    "ml": {"Sun": "സൂര്യന്‍", "Moon": "ചന്ദ്രന്‍", "Mars": "ചൊവ്വ", "Mercury": "ബുധന്‍", "Jupiter": "വ്യാഴം", "Venus": "ശുക്രന്‍", "Saturn": "ശനി", "Rahu": "രാഹു", "Ketu": "കേതു", "Ascendant": "ലഗ്നം"},
    "mr": {"Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगळ", "Mercury": "बुध", "Jupiter": "गुरु", "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहू", "Ketu": "केतू", "Ascendant": "लग्न"},
    "gu": {"Sun": "સૂર્ય", "Moon": "ચંદ્ર", "Mars": "મંગળ", "Mercury": "બુધ", "Jupiter": "ગુરુ", "Venus": "શુક્ર", "Saturn": "શનિ", "Rahu": "રાહુ", "Ketu": "કેતુ", "Ascendant": "લગ્ન"},
    "fr": {"Sun": "soleil", "Moon": "lune", "Mars": "mars", "Mercury": "mercure", "Jupiter": "jupiter", "Venus": "venus", "Saturn": "saturne", "Rahu": "rahu", "Ketu": "ketu", "Ascendant": "ascendant"},
    "de": {"Sun": "Sonne", "Moon": "Mond", "Mars": "Mars", "Mercury": "Merkur", "Jupiter": "Jupiter", "Venus": "Venus", "Saturn": "Saturn", "Rahu": "Rahu", "Ketu": "Ketu", "Ascendant": "Aszendent"},
    "ru": {"Sun": "Солнце", "Moon": "Луна", "Mars": "Марс", "Mercury": "Меркурий", "Jupiter": "Юпитер", "Venus": "Венера", "Saturn": "Сатурн", "Rahu": "Раху", "Ketu": "Кету", "Ascendant": "Асцендент"},
    "it": {"Sun": "Sole", "Moon": "Luna", "Mars": "Marte", "Mercury": "Mercurio", "Jupiter": "Giove", "Venus": "Venere", "Saturn": "Saturno", "Rahu": "Rahu", "Ketu": "Ketu", "Ascendant": "Ascendente"},
    "ja": {"Sun": "太陽", "Moon": "月", "Mars": "火星", "Mercury": "水星", "Jupiter": "木星", "Venus": "金星", "Saturn": "土星", "Rahu": "ラーフ", "Ketu": "ケートゥ", "Ascendant": "アセンダント"}
}

# Paryantar short code to full planet name
SHORT_CODE_TO_NAME = {
    "Su": "Sun", "Mo": "Moon", "Ma": "Mars", "Me": "Mercury",
    "Ju": "Jupiter", "Ve": "Venus", "Sa": "Saturn", "Ra": "Rahu", "Ke": "Ketu"
}

# Hindi short codes for Paryantardasha matching VedicAstroAPI
PARYANTAR_CODES_HI = {
    "Sa": "शनि", "Me": "बुध", "Ke": "केतु", "Ve": "शुक्र",
    "Su": "सूर्य", "Mo": "चंद्र", "Ma": "मं", "Ra": "राहु", "Ju": "गुरु"
}

# Signs across 12 languages
SIGN_LANG_MAP = {
    "en": {"Aries": "Aries", "Taurus": "Taurus", "Gemini": "Gemini", "Cancer": "Cancer", "Leo": "Leo", "Virgo": "Virgo", "Libra": "Libra", "Scorpio": "Scorpio", "Sagittarius": "Sagittarius", "Capricorn": "Capricorn", "Aquarius": "Aquarius", "Pisces": "Pisces"},
    "hi": {"Aries": "मेष", "Taurus": "वृषभ", "Gemini": "मिथुन", "Cancer": "कर्क", "Leo": "सिंह", "Virgo": "कन्या", "Libra": "तुला", "Scorpio": "वृश्चिक", "Sagittarius": "धनु", "Capricorn": "मकर", "Aquarius": "कुंभ", "Pisces": "मीन"},
    "ta": {"Aries": "மேஷம்", "Taurus": "ரிஷபம்", "Gemini": "மிதுனம்", "Cancer": "கடகம்", "Leo": "சிம்மம்", "Virgo": "கன்னி", "Libra": "துலாம்", "Scorpio": "விருச்சிகம்", "Sagittarius": "தனுசு", "Capricorn": "மகரம்", "Aquarius": "கும்பம்", "Pisces": "மீனம்"},
    "te": {"Aries": "మేషం", "Taurus": "వృషభం", "Gemini": "మిథునం", "Cancer": "కర్కాటకం", "Leo": "సింహం", "Virgo": "కన్య", "Libra": "తుల", "Scorpio": "వృశ్చికం", "Sagittarius": "ధనుస్సు", "Capricorn": "మకరం", "Aquarius": "కుంభం", "Pisces": "మీనం"},
    "ml": {"Aries": "മേടം", "Taurus": "ഇടവം", "Gemini": "മിഥുനം", "Cancer": "കര്‍ക്കിടകം", "Leo": "ചിങ്ങം", "Virgo": "കന്നി", "Libra": "തുലാം", "Scorpio": "വൃശ്ചികം", "Sagittarius": "ധനു", "Capricorn": "മകരം", "Aquarius": "കുംഭം", "Pisces": "മീനം"},
    "mr": {"Aries": "मेष", "Taurus": "वृष", "Gemini": "मिथुन", "Cancer": "कर्क", "Leo": "सिंह", "Virgo": "कन्या", "Libra": "तुला", "Scorpio": "वृश्चिक", "Sagittarius": "धनु", "Capricorn": "मकर", "Aquarius": "कुंभ", "Pisces": "मीन"},
    "gu": {"Aries": "મેષ", "Taurus": "વૃષભ", "Gemini": "મિથુન", "Cancer": "કર્ક", "Leo": "સિંહ", "Virgo": "કન્યા", "Libra": "તુલા", "Scorpio": "વૃશ્ચિક", "Sagittarius": "ધન", "Capricorn": "મકર", "Aquarius": "કુંભ", "Pisces": "મીન"},
    "fr": {"Aries": "Bélier", "Taurus": "Taureau", "Gemini": "gémeaux", "Cancer": "cancer", "Leo": "Lion", "Virgo": "Vierge", "Libra": "Balance", "Scorpio": "scorpion", "Sagittarius": "sagittaire", "Capricorn": "capricorne", "Aquarius": "Verseau", "Pisces": "Poissons"},
    "de": {"Aries": "Widder", "Taurus": "Stier", "Gemini": "Zwillinge", "Cancer": "Krebs", "Leo": "Löwe", "Virgo": "Jungfrau", "Libra": "Waage", "Scorpio": "Skorpion", "Sagittarius": "Schütze", "Capricorn": "Steinbock", "Aquarius": "Wassermann", "Pisces": "Fische"},
    "ru": {"Aries": "Овен", "Taurus": "Телец", "Gemini": "Близнецы", "Cancer": "Рак", "Leo": "Лев", "Virgo": "Дева", "Libra": "Весы", "Scorpio": "Скорпион", "Sagittarius": "Стрелец", "Capricorn": "Козерог", "Aquarius": "Водолей", "Pisces": "Рыбы"},
    "it": {"Aries": "Ariete", "Taurus": "Toro", "Gemini": "Gemelli", "Cancer": "Cancro", "Leo": "Leone", "Virgo": "Vergine", "Libra": "Bilancia", "Scorpio": "Scorpione", "Sagittarius": "Sagittario", "Capricorn": "Capricorno", "Aquarius": "Acquario", "Pisces": "Pesci"},
    "ja": {"Aries": "牡羊座", "Taurus": "牡牛座", "Gemini": "双子座", "Cancer": "蟹座", "Leo": "獅子座", "Virgo": "乙女座", "Libra": "天秤座", "Scorpio": "蠍座", "Sagittarius": "射手座", "Capricorn": "山羊座", "Aquarius": "水瓶座", "Pisces": "魚座"}
}

# Yogini Dashas across 12 languages
YOGINI_LANG_MAP = {
    "en": {"Mangala": "Mangala", "Pingala": "Pingala", "Dhanya": "Dhanya", "Bhramari": "Bhramari", "Bhadrika": "Bhadrika", "Ulka": "Ulka", "Siddha": "Siddha", "Sankata": "Sankata"},
    "hi": {"Mangala": "मंगला", "Pingala": "पिंगला", "Dhanya": "धन्या", "Bhramari": "भ्रामरी", "Bhadrika": "भद्रिका", "Ulka": "उल्का", "Siddha": "सिद्ध", "Sankata": "संकट"},
    "ta": {"Mangala": "மங்கள", "Pingala": "பிங்கல", "Dhanya": "தன்யா", "Bhramari": "பிரமாரி", "Bhadrika": "பத்ரிகா", "Ulka": "உல்கா", "Siddha": "சித்தா", "Sankata": "சங்கட"},
    "te": {"Mangala": "మంగళ", "Pingala": "పింగల", "Dhanya": "ధన్య", "Bhramari": "భ్రమరి", "Bhadrika": "భద్రిక", "Ulka": "ఉల్క", "Siddha": "సిద్ధ", "Sankata": "సంకట"},
    "ml": {"Mangala": "മംഗള", "Pingala": "പിംഗള", "Dhanya": "ധന്യ", "Bhramari": "ഭ്രമരി", "Bhadrika": "ഭദ്രിക", "Ulka": "ഉല്‍ക്ക", "Siddha": "സിദ്ദ", "Sankata": "സങ്കട"},
    "mr": {"Mangala": "मंगला", "Pingala": "पिंगला", "Dhanya": "धन्य", "Bhramari": "भ्रमरी", "Bhadrika": "भद्रिका", "Ulka": "उल्का", "Siddha": "सिद्ध", "Sankata": "संकट"},
    "gu": {"Mangala": "મંગલ", "Pingala": "પિંગલા", "Dhanya": "ધન્ય", "Bhramari": "ભ્રમરી", "Bhadrika": "ભદ્રિકા", "Ulka": "ઉલ્કા", "Siddha": "સિદ્ધ", "Sankata": "સંકટ"},
    "fr": {"Mangala": "mangala", "Pingala": "pingala", "Dhanya": "dhanya", "Bhramari": "bhramari", "Bhadrika": "bhadrika", "Ulka": "ulka", "Siddha": "siddha", "Sankata": "sankata"},
    "de": {"Mangala": "Mangala", "Pingala": "Pingala", "Dhanya": "Dhanya", "Bhramari": "Bhramari", "Bhadrika": "Bhadrika", "Ulka": "Ulka", "Siddha": "Siddha", "Sankata": "Sankata"},
    "ru": {"Mangala": "Мангала", "Pingala": "Пингала", "Dhanya": "Дханья", "Bhramari": "Бхрамари", "Bhadrika": "Бхадрика", "Ulka": "Улка", "Siddha": "Сиддха", "Sankata": "Санката"},
    "it": {"Mangala": "Mangala", "Pingala": "Pingala", "Dhanya": "Dhanya", "Bhramari": "Bhramari", "Bhadrika": "Bhadrika", "Ulka": "Ulka", "Siddha": "Siddha", "Sankata": "Sankata"},
    "ja": {"Mangala": "マンガラ", "Pingala": "ピンガラ", "Dhanya": "ダニャ", "Bhramari": "ブラマリ", "Bhadrika": "バドラ", "Ulka": "ウルカ", "Siddha": "シッダ", "Sankata": "サンカタ"}
}

# Yogini Lords across 12 languages
YOGINI_LORDS_LANG_MAP = {
    "en": {"Moon": "Moon", "Sun": "Sun", "Jupiter": "Jupiter", "Mars": "Mars", "Mercury": "Mercury", "Saturn": "Saturn", "Venus": "Venus", "Rahu/Ketu": "Rahu/Ketu"},
    "hi": {"Moon": "चंद्रमा", "Sun": "सूर्य", "Jupiter": "बृहस्पति", "Mars": "मंगल", "Mercury": "बुध", "Saturn": "शनि", "Venus": "शुक्र", "Rahu/Ketu": "राहु/केतु"},
    "ta": {"Moon": "சந்திரன்", "Sun": "சூரியன்", "Jupiter": "குரு", "Mars": "செவ்வாய்", "Mercury": "புதன்", "Saturn": "சனி", "Venus": "சுக்கிரன்", "Rahu/Ketu": "ராகு/கேது"},
    "te": {"Moon": "చంద్రుడు", "Sun": "సూర్యుడు", "Jupiter": "గురుడు", "Mars": "కుజుడు", "Mercury": "బుధుడు", "Saturn": "శని", "Venus": "శుక్రుడు", "Rahu/Ketu": "రాహు/కేతు"},
    "ml": {"Moon": "ചന്ദ്രന്‍", "Sun": "സൂര്യന്‍", "Jupiter": "വ്യാഴം", "Mars": "ചൊവ്വ", "Mercury": "ബുധന്‍", "Saturn": "ശനി", "Venus": "ശുക്രന്‍", "Rahu/Ketu": "രാഹു/കേതു"},
    "mr": {"Moon": "चंद्र", "Sun": "सूर्य", "Jupiter": "गुरु", "Mars": "मंगळ", "Mercury": "बुध", "Saturn": "शनि", "Venus": "शुक्र", "Rahu/Ketu": "राहू/केतू"},
    "gu": {"Moon": "ચંદ્ર", "Sun": "સૂર્ય", "Jupiter": "ગુરુ", "Mars": "મંગળ", "Mercury": "બુધ", "Saturn": "શનિ", "Venus": "શુક્ર", "Rahu/Ketu": "રાહુ/કેતુ"},
    "fr": {"Moon": "lune", "Sun": "soleil", "Jupiter": "jupiter", "Mars": "mars", "Mercury": "mercure", "Saturn": "saturne", "Venus": "venus", "Rahu/Ketu": "rahu/ketu"},
    "de": {"Moon": "Mond", "Sun": "Sonne", "Jupiter": "Jupiter", "Mars": "Mars", "Mercury": "Merkur", "Saturn": "Saturn", "Venus": "Venus", "Rahu/Ketu": "Rahu/Ketu"},
    "ru": {"Moon": "Луна", "Sun": "Солнце", "Jupiter": "Юпитер", "Mars": "Марс", "Mercury": "Меркурий", "Saturn": "Сатурн", "Venus": "Венера", "Rahu/Ketu": "Раху/Кету"},
    "it": {"Moon": "Luna", "Sun": "Sole", "Jupiter": "Giove", "Mars": "Marte", "Mercury": "Mercurio", "Saturn": "Saturno", "Venus": "Venere", "Rahu/Ketu": "Rahu/Ketu"},
    "ja": {"Moon": "月", "Sun": "太陽", "Jupiter": "木星", "Mars": "火星", "Mercury": "水星", "Saturn": "土星", "Venus": "金星", "Rahu/Ketu": "ラーフ/ケートゥ"}
}

# Jaimini Karakas across 12 languages
KARAKA_LANG_MAP = {
    "en": {"Atma": ("Atmakaraka", "Self"), "Amatya": ("Amatyakaraka", "Wealth"), "Bhratru": ("Bhratrukaraka", "Siblings"), "Matri": ("Matrikaraka", "Mother"), "Putra": ("Putrakaraka", "Children"), "Gnati": ("Gnatikaraka", "Relatives"), "Dara": ("Darakaraka", "Spouse")},
    "hi": {"Atma": ("आत्मकारक", "स्वयं"), "Amatya": ("आमात्यकारक", "धन"), "Bhratru": ("भ्रातृकारक", "भाई-बहन"), "Matri": ("मातृकारक", "माता"), "Putra": ("पुत्रकारक", "बच्चे"), "Gnati": ("ज्ञातिकारक", "रिश्तेदार"), "Dara": ("दारकारक", "पति-पत्नी")},
    "ta": {"Atma": ("ஆத்மாகாரகன்", "சுயம்"), "Amatya": ("அமத்யகாரகன்", "பணம்"), "Bhratru": ("பிரத்ருகாரகன்", "சகோதரர்கள்"), "Matri": ("மாத்ருகாரகன்", "தாய்"), "Putra": ("புத்ரகாரகன்", "குழந்தைகள்"), "Gnati": ("க்னாதிகாரகன்", "உறவியல்"), "Dara": ("தாரகாரகன்", "கணவன்")},
    "te": {"Atma": ("ఆత్మకారక", "స్వయం"), "Amatya": ("అమాత్యకారక", "ధనం"), "Bhratru": ("భ్రాతృకారక", "సోదరులు"), "Matri": ("మాతృకారక", "తల్లి"), "Putra": ("పుత్రకారక", "పిల్లలు"), "Gnati": ("గ్నాతికారక", "బంధువులు"), "Dara": ("దారకారక", "భార్య")},
    "ml": {"Atma": ("ആത്മകാരക", "സ്വന്തം"), "Amatya": ("അമാത്യകാരക", "ധനം"), "Bhratru": ("ഭ്രാതൃകാരക", "സഹോദരന്‍"), "Matri": ("മാതൃകാരക", "അമ്മ"), "Putra": ("പുത്രകാരക", "മക്കള്‍"), "Gnati": ("ജ്ഞാതികാരക", "ബന്ധുക്കള്‍"), "Dara": ("ദാരകാരക", "ഭാര്യ")},
    "mr": {"Atma": ("आत्मकारक", "स्वयं"), "Amatya": ("अमत्यकारक", "धन"), "Bhratru": ("भ्रातृकारक", "भाई-बहन"), "Matri": ("मातृकारक", "माँ"), "Putra": ("पुत्रकारक", "बच्चे"), "Gnati": ("ग्नातिकारक", "रिश्तेदार"), "Dara": ("दाराकारक", "जीवनसाथी")},
    "gu": {"Atma": ("આત્મકારક", "આત્મા"), "Amatya": ("અમાત્યકારક", "ધન"), "Bhratru": ("ભ્રાતૃકારક", "ભાઈ-બહેન"), "Matri": ("માતૃકારક", "માતા"), "Putra": ("પુત્રકારક", "બાળકો"), "Gnati": ("ગ્નાતિકારક", "સગા-સંબંધીઓ"), "Dara": ("દારાકારક", "પત્ની/પતિ")},
    "fr": {"Atma": ("Atmakaraka", "Soi"), "Amatya": ("Amatyakaraka", "Richesse"), "Bhratru": ("Bhratrukaraka", "Frères et sœurs"), "Matri": ("Matrikaraka", "Mère"), "Putra": ("Putrakaraka", "Enfants"), "Gnati": ("Gnatikaraka", "Parents"), "Dara": ("Darakaraka", "Conjoint")},
    "de": {"Atma": ("Atmakaraka", "Selbst"), "Amatya": ("Amatyakaraka", "Wohlstand"), "Bhratru": ("Bhratrukaraka", "Geschwister"), "Matri": ("Matrikaraka", "Mutter"), "Putra": ("Putrakaraka", "Kinder"), "Gnati": ("Gnatikaraka", "Verwandte"), "Dara": ("Darakaraka", "Ehepartner")},
    "ru": {"Atma": ("атмакарака", "я"), "Amatya": ("аматьякарака", "богатство"), "Bhratru": ("бхратрикарака", "братья/сестры"), "Matri": ("матрикарака", "мать"), "Putra": ("путракарака", "дети"), "Gnati": ("гнатикарака", "родственники"), "Dara": ("даракарака", "супруг(а)")},
    "it": {"Atma": ("Atmakaraka", "Sé"), "Amatya": ("Amatyakaraka", "Ricchezza"), "Bhratru": ("Bhratrukaraka", "Fratelli/sorelle"), "Matri": ("Matrikaraka", "Madre"), "Putra": ("Putrakaraka", "Figli"), "Gnati": ("Gnatikaraka", "Parenti"), "Dara": ("Darakaraka", "Coniuge")},
    "ja": {"Atma": ("アートマカーラカ", "自己"), "Amatya": ("アマティヤカーラカ", "富"), "Bhratru": ("ブラートゥルカーラカ", "兄弟姉妹"), "Matri": ("マートゥリカールカ", "母"), "Putra": ("プトラカーラカ", "子供"), "Gnati": ("ギャーティカーラカ", "親戚"), "Dara": ("ダーラカーラカ", "配偶者")}
}

# Translated word for 'Mahadasha' in predictions
MAHADASHA_TITLE_LANG = {
    "en": "Mahadasha", "hi": "महादशा", "ta": "மகாதிசை", "te": "మహాదశ",
    "ml": "മഹാദശ", "mr": "महादशा", "gu": "મહાદશા", "fr": "Mahadasha",
    "de": "Mahadasha", "ru": "Махадаша", "it": "Mahadasha", "ja": "マハーダシャー"
}

def get_translated_planet(name: str, lang: str = "en") -> str:
    lang = (lang or "en").lower().strip()
    return PLANET_LANG_MAP.get(lang, PLANET_LANG_MAP["en"]).get(name, name)

def get_translated_sign(name: str, lang: str = "en") -> str:
    lang = (lang or "en").lower().strip()
    return SIGN_LANG_MAP.get(lang, SIGN_LANG_MAP["en"]).get(name, name)

def get_translated_yogini(name: str, lang: str = "en") -> str:
    lang = (lang or "en").lower().strip()
    return YOGINI_LANG_MAP.get(lang, YOGINI_LANG_MAP["en"]).get(name, name)

def get_translated_yogini_lord(name: str, lang: str = "en") -> str:
    lang = (lang or "en").lower().strip()
    return YOGINI_LORDS_LANG_MAP.get(lang, YOGINI_LORDS_LANG_MAP["en"]).get(name, name)

def get_translated_karaka(code: str, lang: str = "en") -> Tuple[str, str]:
    lang = (lang or "en").lower().strip()
    karakas = KARAKA_LANG_MAP.get(lang, KARAKA_LANG_MAP["en"])
    return karakas.get(code, (f"{code}karaka", "Self"))

def format_dasha_date_order(dt: datetime, lang: str = "en") -> str:
    """
    Formats dates for dasha orders (e.g. mahadasha_order, antardasha_order).
    English: 'Sun Jun 01 2003'
    Non-English: 'रवि जून 01 2003 ' (with trailing space)
    """
    lang = (lang or "en").lower().strip()
    if lang == "en":
        return dt.strftime("%a %b %d %Y")
    
    wk_map = WEEKDAYS_MAP.get(lang, WEEKDAYS_MAP["en"])
    mo_map = MONTHS_MAP.get(lang, MONTHS_MAP["en"])
    
    w = wk_map.get(dt.strftime("%a"), dt.strftime("%a"))
    m = mo_map.get(dt.strftime("%b"), dt.strftime("%b"))
    return f"{w} {m} {dt.day:02d} {dt.year} "

def format_dasha_date_full(dt: datetime, lang: str = "en") -> str:
    """
    Formats full timestamp dates for current-mahadasha and char-dasha.
    English: 'Sun Sep 07 2025 21:33:39 GMT+0000 (Coordinated Universal Time)'
    Hindi: 'रवि सितंबर 07 2025 रात 9:33 बजे'
    """
    lang = (lang or "en").lower().strip()
    if lang != "hi":
        return dt.strftime("%a %b %d %Y %H:%M:%S GMT+0000 (Coordinated Universal Time)")
    
    wk_map = WEEKDAYS_MAP["hi"]
    mo_map = MONTHS_MAP["hi"]
    w = wk_map.get(dt.strftime("%a"), dt.strftime("%a"))
    m = mo_map.get(dt.strftime("%b"), dt.strftime("%b"))
    
    h = dt.hour
    m_int = dt.minute
    if 0 <= h < 5:
        period = "रात"
    elif 5 <= h < 12:
        period = "सुबह"
    elif 12 <= h < 17:
        period = "दोपहर"
    elif 17 <= h < 20:
        period = "शाम"
    else:
        period = "रात"
        
    h12 = h % 12
    if h12 == 0:
        h12 = 12
        
    return f"{w} {m} {dt.day:02d} {dt.year} {period} {h12}:{m_int:02d} बजे"
