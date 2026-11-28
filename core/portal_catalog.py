"""
Portal Catalog Specification
============================
Defines the complete endpoint definitions, parameter tables, default values,
human-readable descriptions, and sample JSON responses for the Developer Documentation Portal.
"""

from typing import Dict, List, Any

PORTAL_DATA: Dict[str, Any] = {
    "title": "MeraRashifal Universal Astrological & Divination Engine",
    "version": "v1.0.0 (Parity Engine)",
    "base_url": "http://127.0.0.1:8000/v1",
    "categories": [
        {
            "id": "predictions",
            "name": "Predictions (daily, weekly, etc)",
            "description": "Daily transit horoscope, nakshatra forecasts, weekly trends, yearly analysis, numerology, and biorhythms.",
            "endpoints": [
                {
                    "id": "pred-daily-sun",
                    "name": "Daily Sun",
                    "method": "GET",
                    "path": "/prediction/daily-sun",
                    "description": "Daily astrological Gochara prediction derived from transit Sun sign.",
                    "params": [
                        {"name": "zodiac", "default": "1", "desc": "Zodiac sign number (1=Aries to 12=Pisces)", "required": True},
                        {"name": "date", "default": "15/11/2026", "desc": "Date for prediction in DD/MM/YYYY", "required": False},
                        {"name": "lang", "default": "en", "desc": "Output language (en, hi)", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "prediction": "Dynamic solar energy bolsters leadership responsibilities and executive decision-making. Favorable for presenting new ideas.",
                            "lucky_color": "Golden Yellow",
                            "lucky_number": "1, 9",
                            "score": 85
                        }
                    }
                },
                {
                    "id": "pred-daily-moon",
                    "name": "Daily Moon",
                    "method": "GET",
                    "path": "/prediction/daily-moon",
                    "description": "Emotional and intuitive daily forecast based on Moon sign Gochara.",
                    "params": [
                        {"name": "zodiac", "default": "1", "desc": "Zodiac sign number (1=Aries to 12=Pisces)", "required": True},
                        {"name": "date", "default": "15/11/2026", "desc": "Date for prediction in DD/MM/YYYY", "required": False},
                        {"name": "lang", "default": "en", "desc": "Language code", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "prediction": "Moon encourages harmony with close companions and mindful communication. Trust your instincts on personal matters.",
                            "score": 80
                        }
                    }
                },
                {
                    "id": "pred-daily-nakshatra",
                    "name": "Daily Nakshatra",
                    "method": "GET",
                    "path": "/prediction/daily-nakshatra",
                    "description": "Forecast tailored to the birth constellation (Nakshatra 1-27).",
                    "params": [
                        {"name": "nakshatra", "default": "1", "desc": "Nakshatra index (1 to 27) or name (e.g., Ashwini)", "required": True},
                        {"name": "date", "default": "15/11/2026", "desc": "Date in DD/MM/YYYY", "required": False},
                        {"name": "lang", "default": "en", "desc": "Language code", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "nakshatra_name": "Ashwini",
                            "prediction": "A day marked by swift progress and vitality. Excellent for beginning health regimes or travel."
                        }
                    }
                },
                {
                    "id": "pred-weekly-sun",
                    "name": "Weekly Sun",
                    "method": "GET",
                    "path": "/prediction/weekly-sun",
                    "description": "7-day comprehensive weekly forecast based on Solar sign.",
                    "params": [
                        {"name": "zodiac", "default": "1", "desc": "Zodiac sign (1-12)", "required": True},
                        {"name": "week", "default": "thisweek", "desc": "Identifier: thisweek, nextweek", "required": False},
                        {"name": "lang", "default": "en", "desc": "Language code", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "week": "thisweek",
                            "prediction": "Career opportunities gather momentum. Mid-week brings productive discussions with superiors."
                        }
                    }
                },
                {
                    "id": "pred-weekly-moon",
                    "name": "Weekly Moon",
                    "method": "GET",
                    "path": "/prediction/weekly-moon",
                    "description": "7-day lunar cycle forecast for domestic life and mental balance.",
                    "params": [
                        {"name": "zodiac", "default": "1", "desc": "Zodiac sign (1-12)", "required": True},
                        {"name": "week", "default": "thisweek", "desc": "Identifier: thisweek, nextweek", "required": False},
                        {"name": "lang", "default": "en", "desc": "Language code", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "week": "thisweek",
                            "prediction": "Emotional serenity prevails. Week concludes with joyful gatherings with family."
                        }
                    }
                },
                {
                    "id": "pred-yearly",
                    "name": "Yearly Horoscope",
                    "method": "GET",
                    "path": "/prediction/yearly",
                    "description": "Full-year strategic astrological outlook across career, finances, and relationships.",
                    "params": [
                        {"name": "zodiac", "default": "1", "desc": "Zodiac sign (1-12)", "required": True},
                        {"name": "year", "default": "2026", "desc": "Target calendar year", "required": True},
                        {"name": "lang", "default": "en", "desc": "Language code", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "year": 2026,
                            "career": "Jupiter's supportive transit creates expansion during Q2 and Q3.",
                            "finance": "Consolidated assets and wise savings yield stable dividends.",
                            "health": "Vitality is elevated; regular exercise ensures optimum performance."
                        }
                    }
                },
                {
                    "id": "pred-biorhythm",
                    "name": "BioRhythm",
                    "method": "GET",
                    "path": "/prediction/biorhythm",
                    "description": "Calculates physical, emotional, and intellectual biorhythm waves.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth (DD/MM/YYYY)", "required": True},
                        {"name": "date", "default": "15/11/2026", "desc": "Target date (DD/MM/YYYY)", "required": False},
                        {"name": "lang", "default": "en", "desc": "Language code", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "physical": 76.5,
                            "emotional": -12.4,
                            "intellectual": 89.1,
                            "status": "High intellectual clarity; moderate physical endurance."
                        }
                    }
                },
                {
                    "id": "pred-day-number",
                    "name": "Day Number",
                    "method": "GET",
                    "path": "/prediction/day-number",
                    "description": "Pythagorean & Chaldean Day Number calculation.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date in DD/MM/YYYY", "required": True},
                        {"name": "lang", "default": "en", "desc": "Language code", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "day_number": 7,
                            "ruling_planet": "Ketu / Neptune",
                            "significance": "Introspection, analytical depth, and spiritual insight."
                        }
                    }
                },
                {
                    "id": "pred-numerology",
                    "name": "Numerology",
                    "method": "GET",
                    "path": "/prediction/numerology",
                    "description": "Full numerological profile including Life Path, Destiny, and Soul Urge numbers.",
                    "params": [
                        {"name": "name", "default": "Tushar Singhal", "desc": "Full legal name", "required": True},
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth (DD/MM/YYYY)", "required": True},
                        {"name": "lang", "default": "en", "desc": "Language code", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "life_path": 7,
                            "destiny_number": 1,
                            "soul_urge": 3,
                            "personality_number": 7,
                            "lucky_gem": "Cat's Eye",
                            "lucky_colors": ["White", "Yellow", "Gold"]
                        }
                    }
                }
            ]
        },
        {
            "id": "horoscope",
            "name": "Horoscope (Kundali)",
            "description": "Astronomical planetary positions, ascendant reports, divisional charts, Ashtakvarga, and 12-month predictions.",
            "endpoints": [
                {
                    "id": "horo-planet-details",
                    "name": "Planet Details",
                    "method": "GET",
                    "path": "/horoscope/planet-details",
                    "description": "Computes exact longitudes, speeds, combustions, retrogrades, nakshatras, and houses for all 9 planets + Lagna.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth (DD/MM/YYYY)", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth in HH:MM", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude in decimals", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude in decimals", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset (e.g., 5.5 for IST)", "required": True},
                        {"name": "lang", "default": "en", "desc": "Output language code", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "0": {"name": "Ascendant", "full_name": "Ascendant", "local_degree": 23.95, "zodiac": "Aries", "nakshatra": "Bharani", "house": 1},
                            "1": {"name": "Sun", "full_name": "Sun", "local_degree": 9.28, "zodiac": "Sagittarius", "nakshatra": "Mula", "house": 9, "retro": False},
                            "2": {"name": "Moon", "full_name": "Moon", "local_degree": 22.84, "zodiac": "Capricorn", "nakshatra": "Shravana", "house": 10, "retro": False}
                        }
                    }
                },
                {
                    "id": "horo-ascendant-report",
                    "name": "Ascendant Report",
                    "method": "GET",
                    "path": "/horoscope/ascendant-report",
                    "description": "In-depth personality, physical traits, and life orientation governed by the Rising Sign (Lagna).",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth (DD/MM/YYYY)", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth (HH:MM)", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "ascendant": "Aries",
                            "ascendant_lord": "Mars",
                            "report": "Aries Ascendant confers courage, dynamic initiative, pioneer spirit, and natural executive leadership."
                        }
                    }
                },
                {
                    "id": "horo-chart-image",
                    "name": "Chart Image (SVG / Vector)",
                    "method": "GET",
                    "path": "/horoscope/chart-image",
                    "description": "Renders pure vector North or South Indian Kundali chart SVG.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True},
                        {"name": "div", "default": "D1", "desc": "Divisional chart (D1, D9, D10, etc.)", "required": False},
                        {"name": "style", "default": "north", "desc": "Layout style: 'north' or 'south'", "required": False},
                        {"name": "color", "default": "1B365D", "desc": "Stroke color hex code", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": "<svg viewBox='0 0 500 500' xmlns='http://www.w3.org/2000/svg'>...</svg>"
                    }
                },
                {
                    "id": "horo-ashtakvarga",
                    "name": "Ashtakvarga",
                    "method": "GET",
                    "path": "/horoscope/ashtakvarga",
                    "description": "Calculates Sarvashtakvarga 8-planet bindu contribution matrix across 12 houses.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "ashtakvarga_order": ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Ascendant"],
                            "ashtakvarga_total": [28, 29, 29, 27, 24, 36, 39, 30, 24, 21, 28, 22]
                        }
                    }
                },
                {
                    "id": "horo-ai-12-month",
                    "name": "AI 12 Month Prediction",
                    "method": "GET",
                    "path": "/horoscope/ai-12-month-prediction",
                    "description": "Machine-interpreted month-by-month predictive forecast for the upcoming 12 months.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "month_1": {"theme": "Career Expansion", "rating": 9, "guidance": "High momentum in professional negotiations."},
                            "month_2": {"theme": "Financial Consolidation", "rating": 8, "guidance": "Steady asset accumulation."}
                        }
                    }
                }
            ]
        },
        {
            "id": "extended-horoscope",
            "name": "Extended Horoscope",
            "description": "Shadbala, KP system cusps, Tajika Varshapal, Gemstones, Rudraksha, Jaimini Karakas, and Vedic Yogas.",
            "endpoints": [
                {
                    "id": "ext-sade-sati",
                    "name": "Current Sade Sati",
                    "method": "GET",
                    "path": "/extended-horoscope/current-sade-sati",
                    "description": "Real-time audit of Saturn Sade Sati / Dhaiya phase relative to transit Saturn and natal Moon.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "shani_period_type": "No Sade Sati",
                            "bot_response": "Currently not under Saturn Sade Sati transit. Mind is calm and focused.",
                            "saturn_retrograde": False
                        }
                    }
                },
                {
                    "id": "ext-shadbala",
                    "name": "Shad Bala",
                    "method": "GET",
                    "path": "/extended-horoscope/shad-bala",
                    "description": "Calculates 6-fold planetary strengths (Sthana, Dig, Kala, Chesta, Naisargika, Drik) in Rupas and Virupas.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "Sun": {"total_shadbala": 450.2, "rupas": 7.5, "rank": 3},
                            "Jupiter": {"total_shadbala": 512.8, "rupas": 8.5, "rank": 1}
                        }
                    }
                },
                {
                    "id": "ext-kp-houses",
                    "name": "KP-Houses",
                    "method": "GET",
                    "path": "/extended-horoscope/kp-houses",
                    "description": "Calculates Krishnamurti Paddhati (KP) Placidus cusps, sign lords, star lords, and sub-lords.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": [
                            {"house": 1, "start_rasi": "Aries", "global_start_degree": 23.95, "start_nakshatra": "Bharani", "cusp_sub_lord": "Saturn"},
                            {"house": 2, "start_rasi": "Taurus", "global_start_degree": 51.82, "start_nakshatra": "Rohini", "cusp_sub_lord": "Mercury"}
                        ]
                    }
                },
                {
                    "id": "ext-gem-suggestion",
                    "name": "Gem Suggestion",
                    "method": "GET",
                    "path": "/extended-horoscope/gem-suggestion",
                    "description": "Recommends Life, Lucky, and Fortune gemstones with wearing rituals, fingers, and metals.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "gem": "Yellow Sapphire (Pukhraj)",
                            "planet": "Jupiter",
                            "finger": "Index Finger",
                            "metal": "Gold / Panchdhatu",
                            "mantra": "Om Graam Greem Graum Sah Guruve Namah"
                        }
                    }
                },
                {
                    "id": "ext-yogas",
                    "name": "List of Yogas",
                    "method": "GET",
                    "path": "/extended-horoscope/list-of-yogas",
                    "description": "Identifies auspicious Raja, Dhana, Nabhasa, and planetary Yogas present in the native chart.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "yogas_count": 8,
                            "yogas_list": [
                                {"yoga": "Budha Aditya Yoga", "meaning": "Signifies sharp intellect and analytical brilliance.", "planets_involved": ["Sun", "Mercury"]},
                                {"yoga": "Gajakesari Yoga", "meaning": "Bestows widespread fame, prosperity, and righteous authority.", "planets_involved": ["Jupiter", "Moon"]}
                            ]
                        }
                    }
                }
            ]
        },
        {
            "id": "panchang",
            "name": "Panchang",
            "description": "Daily Tithi, Vara, Nakshatra, Yoga, Karana, Choghadiya, Hora, Solar/Lunar ephemeris, and auspicious Muhurtas.",
            "endpoints": [
                {
                    "id": "panch-daily",
                    "name": "Panchang",
                    "method": "GET",
                    "path": "/panchang/panchang",
                    "description": "Complete 5-limb Vedic Panchang with sunrise, sunset, Rahu Kalam, and Abhijit Muhurta.",
                    "params": [
                        {"name": "dob", "default": "15/11/2026", "desc": "Date in DD/MM/YYYY", "required": True},
                        {"name": "tob", "default": "12:00", "desc": "Time in HH:MM", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "day": {"name": "Sunday", "lord": "Sun"},
                            "tithi": {"name": "Shukla Saptami", "paksha": "Shukla", "deity": "Surya"},
                            "nakshatra": {"name": "Shravana", "lord": "Moon", "pada": 2},
                            "yoga": {"name": "Vriddhi"},
                            "karana": {"name": "Gara"},
                            "sunrise": "06:44:12",
                            "sunset": "17:28:45",
                            "rahu_kalam": "16:08 - 17:28",
                            "abhijit_muhurta": "11:44 - 12:28"
                        }
                    }
                },
                {
                    "id": "panch-choghadiya",
                    "name": "Choghadiya Muhurta",
                    "method": "GET",
                    "path": "/panchang/choghadiya-muhurta",
                    "description": "Calculates 24-hour Day and Night Choghadiya intervals (Amrit, Shubh, Labh, Chal, Rog, Kaal, Udveg).",
                    "params": [
                        {"name": "dob", "default": "15/11/2026", "desc": "Date in DD/MM/YYYY", "required": True},
                        {"name": "tob", "default": "12:00", "desc": "Time in HH:MM", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "day": [
                                {"muhurta": "Udveg", "start": "06:44", "end": "08:05"},
                                {"muhurta": "Chal", "start": "08:05", "end": "09:25"},
                                {"muhurta": "Labh", "start": "09:25", "end": "10:46"},
                                {"muhurta": "Amrit", "start": "10:46", "end": "12:06"}
                            ]
                        }
                    }
                },
                {
                    "id": "panch-hora",
                    "name": "Hora Muhurta",
                    "method": "GET",
                    "path": "/panchang/hora-muhurta",
                    "description": "24 planetary Hora hours following Chaldean cosmological order.",
                    "params": [
                        {"name": "dob", "default": "15/11/2026", "desc": "Date in DD/MM/YYYY", "required": True},
                        {"name": "tob", "default": "12:00", "desc": "Time in HH:MM", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "horas": [
                                {"hour": 1, "lord": "Sun", "start": "06:44", "end": "07:38"},
                                {"hour": 2, "lord": "Venus", "start": "07:38", "end": "08:31"}
                            ]
                        }
                    }
                }
            ]
        },
        {
            "id": "dosha",
            "name": "Dosha",
            "description": "Afflictions audit: Manglik (Kuja) Dosha, Kaalsarp Dosha, Pitra Dosha, and Papasamaya balance.",
            "endpoints": [
                {
                    "id": "dosha-mangal",
                    "name": "Mangal Dosh",
                    "method": "GET",
                    "path": "/dosha/mangal-dosh",
                    "description": "Mars placement audit across 1st, 4th, 7th, 8th, 12th houses from Lagna/Moon with classical cancellations.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth (DD/MM/YYYY)", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth (HH:MM)", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "is_dosha_present": False,
                            "score": 15.0,
                            "bot_response": "You are 15.0% manglik. No significant Manglik dosha detected."
                        }
                    }
                },
                {
                    "id": "dosha-kaalsarp",
                    "name": "Kaalsarp Dosh",
                    "method": "GET",
                    "path": "/dosha/kaalsarp-dosh",
                    "description": "Checks if all 7 planets are hemmed between Rahu and Ketu, identifying the exact sub-type (Anant, Kulik, Vasuki, etc.).",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "is_dosha_present": True,
                            "dosha_type": "Mahapadma",
                            "bot_response": "You have Mahapadma kaal sarp dosh. Rahu is in 6th house and Ketu in 12th house."
                        }
                    }
                },
                {
                    "id": "dosha-pitra",
                    "name": "Pitra Dosh",
                    "method": "GET",
                    "path": "/dosha/pitra-dosh",
                    "description": "Evaluates ancestral karmic afflictions on the Sun, Moon, and 9th house.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "is_dosha_present": True,
                            "bot_response": "Pitra dosha occurs when Saturn / Rahu aspects or conjoins Sun or Moon."
                        }
                    }
                }
            ]
        },
        {
            "id": "dashas",
            "name": "Dashas",
            "description": "120-year Vimshottari Mahadashas, Antardashas, Paryantardashas, Yogini Dashas, and Jaimini Char Dashas.",
            "endpoints": [
                {
                    "id": "dasha-mahadasha",
                    "name": "Mahadasha",
                    "method": "GET",
                    "path": "/dashas/current-mahadasha",
                    "description": "Returns current active Mahadasha, Antardasha, and Paryantardasha operating cycle.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "order_of_dashas": {
                                "major": {"key": "Jupiter", "name": "Jupiter", "start": "Sun Nov 03 2019", "end": "Sat Nov 03 2035"},
                                "minor": {"key": "Ketu", "name": "Ketu", "start": "Fri Oct 09 2026", "end": "Wed Sep 15 2027"}
                            }
                        }
                    }
                },
                {
                    "id": "dasha-timeline",
                    "name": "Mahadasha Predictions",
                    "method": "GET",
                    "path": "/dashas/mahadasha-predictions",
                    "description": "Comprehensive life events and predictions associated with operating Mahadasha periods.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "current_dasha": "Jupiter",
                            "prediction": "Jupiter Mahadasha inspires wisdom, career honor, financial abundance, and higher learning."
                        }
                    }
                },
                {
                    "id": "dasha-antardasha",
                    "name": "Antardasha",
                    "method": "GET",
                    "path": "/dashas/antardasha",
                    "description": "Complete breakdown of 9 sub-periods (Bhukti) under active Mahadasha lord.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": [
                            {"sub_lord": "Jupiter", "duration": "2.13 years", "start": "03/11/2019", "end": "22/12/2021"},
                            {"sub_lord": "Saturn", "duration": "2.53 years", "start": "22/12/2021", "end": "05/07/2024"}
                        ]
                    }
                }
            ]
        },
        {
            "id": "matching",
            "name": "Matching (Kundli Milan)",
            "description": "North Indian 36 Guna Ashtakoot Milan, South Indian Dashakoot 10 Poruthams, Rajju/Vedha, and Western Synastry Match.",
            "endpoints": [
                {
                    "id": "match-north",
                    "name": "North Match",
                    "method": "GET",
                    "path": "/matching/ashtakoot",
                    "description": "36 Guna Ashtakoot matching breakdown (Varna, Vashya, Tara, Yoni, Graha Maitri, Gana, Bhakoot, Nadi).",
                    "params": [
                        {"name": "boy_dob", "default": "25/12/1995", "desc": "Boy's Date of Birth", "required": True},
                        {"name": "boy_tob", "default": "14:30", "desc": "Boy's Time of Birth", "required": True},
                        {"name": "boy_lat", "default": "28.6139", "desc": "Boy's Latitude", "required": True},
                        {"name": "boy_lon", "default": "77.2090", "desc": "Boy's Longitude", "required": True},
                        {"name": "boy_tz", "default": "5.5", "desc": "Boy's Timezone", "required": True},
                        {"name": "girl_dob", "default": "15/08/1996", "desc": "Girl's Date of Birth", "required": True},
                        {"name": "girl_tob", "default": "10:15", "desc": "Girl's Time of Birth", "required": True},
                        {"name": "girl_lat", "default": "28.6139", "desc": "Girl's Latitude", "required": True},
                        {"name": "girl_lon", "default": "77.2090", "desc": "Girl's Longitude", "required": True},
                        {"name": "girl_tz", "default": "5.5", "desc": "Girl's Timezone", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "score": 19.0,
                            "varna": {"max_points": 1, "received_points": 1},
                            "vasya": {"max_points": 2, "received_points": 2},
                            "tara": {"max_points": 3, "received_points": 3},
                            "yoni": {"max_points": 4, "received_points": 2},
                            "grahamaitri": {"max_points": 5, "received_points": 3},
                            "gana": {"max_points": 6, "received_points": 0},
                            "bhakoot": {"max_points": 7, "received_points": 0},
                            "nadi": {"max_points": 8, "received_points": 8},
                            "bot_response": "Total Guna score is 19.0 out of 36. Acceptable match with remedies."
                        }
                    }
                },
                {
                    "id": "match-south",
                    "name": "South Match (Dashakoot)",
                    "method": "GET",
                    "path": "/matching/south-match",
                    "description": "Traditional South Indian 10 Poruthams system (Dina, Gana, Mahendra, Stree Deergha, Yoni, Rasi, Rasyadhipathi, Vashya, Rajju, Vedha).",
                    "params": [
                        {"name": "boy_dob", "default": "25/12/1995", "desc": "Boy's Date of Birth", "required": True},
                        {"name": "boy_tob", "default": "14:30", "desc": "Boy's Time of Birth", "required": True},
                        {"name": "boy_lat", "default": "28.6139", "desc": "Boy's Latitude", "required": True},
                        {"name": "boy_lon", "default": "77.2090", "desc": "Boy's Longitude", "required": True},
                        {"name": "boy_tz", "default": "5.5", "desc": "Boy's Timezone", "required": True},
                        {"name": "girl_dob", "default": "15/08/1996", "desc": "Girl's Date of Birth", "required": True},
                        {"name": "girl_tob", "default": "10:15", "desc": "Girl's Time of Birth", "required": True},
                        {"name": "girl_lat", "default": "28.6139", "desc": "Girl's Latitude", "required": True},
                        {"name": "girl_lon", "default": "77.2090", "desc": "Girl's Longitude", "required": True},
                        {"name": "girl_tz", "default": "5.5", "desc": "Girl's Timezone", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "total_poruthams": 10,
                            "matched_poruthams": 8,
                            "score_percentage": 80.0,
                            "verdict": "Auspicious alignment for marital harmony and lineage prosperity."
                        }
                    }
                }
            ]
        },
        {
            "id": "western",
            "name": "Western Astrology",
            "description": "Sayana Tropical zodiac, Placidus houses, aspect grids, synastry predictions, and vector wheel charts.",
            "endpoints": [
                {
                    "id": "west-planets",
                    "name": "West Planet Details",
                    "method": "GET",
                    "path": "/western/west-planet-details",
                    "description": "Tropical zodiac longitudes (Sun through Pluto + Chiron, Lilith, Nodes) with Placidus house allocations.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth (DD/MM/YYYY)", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth (HH:MM)", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "Sun": {"sign": "Capricorn", "degree": 3.23, "house": 9, "is_retrograde": False},
                            "Moon": {"sign": "Aquarius", "degree": 16.78, "house": 11, "is_retrograde": False}
                        }
                    }
                },
                {
                    "id": "west-natal-chart",
                    "name": "Natal Chart (Wheel SVG)",
                    "method": "GET",
                    "path": "/western/natal-chart",
                    "description": "Generates complete high-resolution Western 360° circular horoscope wheel chart in vector SVG.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "chart_type": "Western Natal Wheel",
                        "svg": "<svg viewBox='0 0 500 500' xmlns='http://www.w3.org/2000/svg'>...</svg>",
                        "planets_count": 13,
                        "aspects_count": 18
                    }
                },
                {
                    "id": "west-aspects",
                    "name": "West Aspects",
                    "method": "GET",
                    "path": "/western/west-aspects",
                    "description": "Computes exact major angles (Conjunction, Sextile, Square, Trine, Opposition) with orb calculations.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": [
                            {"planet_1": "Mars", "planet_2": "Saturn", "aspect": "Sextile", "angle": 59.96, "orb": 0.04, "aspect_type": "Harmonious"}
                        ]
                    }
                }
            ]
        },
        {
            "id": "tarot",
            "name": "Tarot",
            "description": "Full 78-card Rider-Waite-Smith divination engine with classic spreads, career, love, and life readings.",
            "endpoints": [
                {
                    "id": "tarot-shuffle",
                    "name": "Shuffle Deck",
                    "method": "GET",
                    "path": "/tarot/shuffle",
                    "description": "Fisher-Yates random cryptographic deck shuffle of all 78 Major and Minor Arcana cards.",
                    "params": [],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "shuffled_at": "2026-11-17T14:00:00",
                            "deck_size": 78
                        }
                    }
                },
                {
                    "id": "tarot-three-card",
                    "name": "Three Card Spread",
                    "method": "GET",
                    "path": "/tarot/three-card",
                    "description": "Classical Past, Present, Future spread with upright/reversed orientations and position interpretations.",
                    "params": [],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "spread_name": "Past, Present, Future Spread",
                            "past": {"position": "Past", "card": {"name": "The Fool", "orientation": "Upright", "general_meaning": "New beginnings and innocence."}},
                            "present": {"position": "Present", "card": {"name": "The Magician", "orientation": "Upright", "general_meaning": "Mastery of tools and resourcefulness."}},
                            "future": {"position": "Future", "card": {"name": "The World", "orientation": "Upright", "general_meaning": "Completion and global fulfillment."}}
                        }
                    }
                },
                {
                    "id": "tarot-daily",
                    "name": "Daily Tarot",
                    "method": "GET",
                    "path": "/tarot/daily",
                    "description": "Draws the card of the day with daily theme, challenge to avoid, and divine blessing.",
                    "params": [
                        {"name": "date", "default": "17/11/2026", "desc": "Target date in DD/MM/YYYY", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "card_of_the_day": {"name": "The Sun", "orientation": "Upright", "keywords": ["Joy", "Vitality", "Success"]},
                            "daily_theme": "Radiant confidence and clarity illuminate your steps today."
                        }
                    }
                }
            ]
        },
        {
            "id": "pdf-reports",
            "name": "PDF Reports",
            "description": "Automated publication-grade multi-page PDF generation with vector charts, tables, and branding.",
            "endpoints": [
                {
                    "id": "pdf-basic",
                    "name": "Basic Horoscope PDF",
                    "method": "GET",
                    "path": "/pdf/basic-horoscope",
                    "description": "Generates 2-page Basic Kundli PDF with D1/D9 vector charts, Panchang, and 120-year Vimshottari Mahadasha timeline.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth (DD/MM/YYYY)", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth (HH:MM)", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True},
                        {"name": "name", "default": "Tushar Singhal", "desc": "Native's Full Name", "required": False},
                        {"name": "style", "default": "north", "desc": "Chart style ('north' or 'south')", "required": False},
                        {"name": "output_type", "default": "json", "desc": "'json' (URL & base64) or 'pdf' (direct binary stream download)", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "report_type": "basic_horoscope",
                            "file_name": "basic_horoscope_bb15120e.pdf",
                            "pdf_url": "http://127.0.0.1:8000/reports/basic_horoscope_bb15120e.pdf",
                            "file_size_bytes": 5370,
                            "base64": "JVBERi0xLjQKJ..."
                        }
                    }
                },
                {
                    "id": "pdf-medium",
                    "name": "Medium Horoscope PDF",
                    "method": "GET",
                    "path": "/pdf/medium-horoscope",
                    "description": "4-page in-depth Kundli PDF adding House Cusps, KP System, and Dosha analysis (Mangal, Kaalsarp, Pitra, Sade Sati).",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True},
                        {"name": "name", "default": "Tushar Singhal", "desc": "Native Name", "required": False},
                        {"name": "output_type", "default": "json", "desc": "'json' or 'pdf'", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "report_type": "medium_horoscope",
                            "file_name": "medium_horoscope_ac4814ec.pdf",
                            "pdf_url": "http://127.0.0.1:8000/reports/medium_horoscope_ac4814ec.pdf",
                            "file_size_bytes": 7908
                        }
                    }
                },
                {
                    "id": "pdf-large",
                    "name": "Large / Comprehensive Horoscope PDF",
                    "method": "GET",
                    "path": "/pdf/large-horoscope",
                    "description": "7-page complete dossier: Shodashvarga divisional grid (D2, D3, D7, D10), Ashtakvarga matrix, active Yogas, and Gem/Rudraksha remedies.",
                    "params": [
                        {"name": "dob", "default": "25/12/1995", "desc": "Date of Birth", "required": True},
                        {"name": "tob", "default": "14:30", "desc": "Time of Birth", "required": True},
                        {"name": "lat", "default": "28.6139", "desc": "Latitude", "required": True},
                        {"name": "lon", "default": "77.2090", "desc": "Longitude", "required": True},
                        {"name": "tz", "default": "5.5", "desc": "Timezone offset", "required": True},
                        {"name": "name", "default": "Tushar Singhal", "desc": "Native Name", "required": False},
                        {"name": "output_type", "default": "json", "desc": "'json' or 'pdf'", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "report_type": "large_horoscope",
                            "file_name": "large_horoscope_b4643800.pdf",
                            "pdf_url": "http://127.0.0.1:8000/reports/large_horoscope_b4643800.pdf",
                            "file_size_bytes": 10494
                        }
                    }
                },
                {
                    "id": "pdf-matching",
                    "name": "Matchmaking / Kundli Milan PDF",
                    "method": "GET",
                    "path": "/pdf/matching",
                    "description": "3-page Matchmaking PDF with comparative D1 charts, 36 Guna Ashtakoot score table, Manglik cancellation analysis, and marriage verdict.",
                    "params": [
                        {"name": "boy_dob", "default": "25/12/1995", "desc": "Boy's Date of Birth", "required": True},
                        {"name": "boy_tob", "default": "14:30", "desc": "Boy's Time of Birth", "required": True},
                        {"name": "boy_lat", "default": "28.6139", "desc": "Boy's Latitude", "required": True},
                        {"name": "boy_lon", "default": "77.2090", "desc": "Boy's Longitude", "required": True},
                        {"name": "boy_tz", "default": "5.5", "desc": "Boy's Timezone", "required": True},
                        {"name": "girl_dob", "default": "15/08/1996", "desc": "Girl's Date of Birth", "required": True},
                        {"name": "girl_tob", "default": "10:15", "desc": "Girl's Time of Birth", "required": True},
                        {"name": "girl_lat", "default": "28.6139", "desc": "Girl's Latitude", "required": True},
                        {"name": "girl_lon", "default": "77.2090", "desc": "Girl's Longitude", "required": True},
                        {"name": "girl_tz", "default": "5.5", "desc": "Girl's Timezone", "required": True},
                        {"name": "output_type", "default": "json", "desc": "'json' or 'pdf'", "required": False}
                    ],
                    "sample_response": {
                        "status": 200,
                        "response": {
                            "report_type": "matching_report",
                            "file_name": "matching_report_0f696752.pdf",
                            "pdf_url": "http://127.0.0.1:8000/reports/matching_report_0f696752.pdf",
                            "file_size_bytes": 4948
                        }
                    }
                }
            ]
        }
    ]
}
