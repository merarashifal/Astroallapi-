from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel
from typing import Optional, Union
from api.deps import verify_api_key
from core.planets import calculate_planet_details
from core.panchang import calculate_panchang
from core.dashas import calculate_vimshottari_timeline, get_current_dasha_details
from core.doshas import check_manglik_dosha, check_mangal_dosha, check_kaalsarp_dosha
from core.matching import calculate_ashtakoot_matching
from core.ashtakvarga import calculate_ashtakvarga
from core.sadesati import calculate_sade_sati
from core.pitra import check_pitra_dosha
from core.charts import generate_chart_svg, get_chart_data
from core.choghadiya import calculate_choghadiya
from core.hora import calculate_hora
from core.recommendations import calculate_gem_suggestion, calculate_rudraksh_suggestion
from core.predictions import calculate_daily_prediction
from core.jaimini import calculate_jaimini_karakas, calculate_arudha_padas
from core.friendship import calculate_planetary_friendship
from core.yogas import calculate_yoga_list
from core.shadbala import calculate_shadbala
from core.kp import calculate_kp_planets, calculate_kp_houses
from core.solar_lunar import (
    calculate_sunrise, calculate_sunset, calculate_solarnoon,
    calculate_moonrise, calculate_moonset, calculate_moon_phase,
    calculate_moon_calendar
)
from core.monthly_panchang import calculate_monthly_panchang
from core.transits import calculate_transit_dates, calculate_retrogrades
from core.festivals import calculate_festivals
from core.numerology import (
    calculate_numerology, calculate_day_number, calculate_biorhythm,
    calculate_numero_table, calculate_radical_number_details
)
from core.extended_predictions import (
    calculate_daily_nakshatra, calculate_weekly_prediction,
    calculate_yearly_prediction
)
from core.horoscope_reports import (
    calculate_find_signs, calculate_western_planets as calculate_horoscope_western_planets,
    calculate_planets_in_houses,
    calculate_planetary_aspects, calculate_ascendant_report, calculate_planet_report,
    calculate_personal_characteristics
)
from core.ashtakvarga import calculate_binnashtakvarga
from core.alt_dashas import (
    calculate_antardashas, calculate_paryantardashas, calculate_current_mahadasha_full,
    calculate_specific_sub_dasha, calculate_mahadasha_predictions, calculate_yogini_dasha_main,
    calculate_yogini_dasha_sub, calculate_char_dasha_main, calculate_char_dasha_sub,
    calculate_char_dasha_current
)
from core.extended_matching import (
    calculate_dashakoot, calculate_aggregate_match, calculate_papasamaya,
    calculate_papasamaya_match, calculate_nakshatra_match, calculate_western_match,
    build_matching_astro_details, format_matching_planet_details
)
from core.extended_kundli import (
    calculate_extended_kundli_details, calculate_divisional_charts,
    calculate_varshapal_details, calculate_varshapal_chart, calculate_sade_sati_table
)
from core.ai_predictions import calculate_ai_12_month_prediction
from core.utilities import (
    get_gem_details, get_radical_number_details, get_nakshatra_vastu_details,
    geo_search
)
from core.tarot import (
    tarot_shuffle, tarot_yes_no, tarot_career_select, tarot_love_triangle,
    tarot_daily, tarot_in_depth_love, tarot_erotic_love, tarot_made_for_each_other,
    tarot_flirt_reading, tarot_romantic_breakup, tarot_business_breakup,
    tarot_fortune_cookie, tarot_deck_catalog, tarot_three_card, tarot_celtic_cross
)
from core.western import (
    calculate_western_planets, calculate_western_cusps, calculate_western_aspects,
    generate_western_natal_chart, generate_western_transit_chart, generate_western_synastry_chart,
    calculate_synastry_aspects, calculate_synastry_predictions, calculate_transit_planets,
    calculate_daily_transit_prediction, calculate_daily_transits, calculate_weekly_transits,
    calculate_monthly_transits, calculate_western_daily_sun, calculate_western_weekly_sun,
    calculate_western_yearly_sun, calculate_planet_transit_dates, calculate_simple_compatibility,
    calculate_detailed_planet_report
)


router = APIRouter(dependencies=[Depends(verify_api_key)])

@router.get("/horoscope/planet-details", tags=["Horoscope"])
def get_planet_details(
    dob: Optional[str] = Query(None, description="Date of birth in DD/MM/YYYY or YYYY-MM-DD"),
    date: Optional[str] = Query(None, description="Alternative param for Date of birth"),
    tob: Optional[str] = Query("12:00", description="Time of birth in HH:MM"),
    time: Optional[str] = Query(None, description="Alternative param for Time of birth"),
    lat: float = Query(28.6139, description="Latitude of birth city"),
    lon: float = Query(77.2090, description="Longitude of birth city"),
    tz: float = Query(5.5, description="Timezone offset in hours"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Fetch exact Sidereal (Lahiri) planetary positions, houses, signs, degrees, nakshatras, combust, and retrogrades.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_planet_details(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/panchang/panchang", tags=["Panchang"])
def get_panchang(
    dob: Optional[str] = Query(None, description="Date for Panchang calculation in DD/MM/YYYY"),
    date: Optional[str] = Query(None, description="Alternative param for Date (DD/MM/YYYY)"),
    tob: Optional[str] = Query("12:00", description="Time for Panchang calculation in HH:MM"),
    time: Optional[str] = Query(None, description="Alternative param for Time (HH:MM)"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Calculate 5 pillars of Hindu Panchang: Tithi, Nakshatra, Yoga, Karana, Vara, plus Sunrise, Sunset, and Rahu Kaal.
    """
    target_date = dob or date or "15/11/2026"
    target_time = time or tob or "12:00"
    return calculate_panchang(target_date, target_time, lat, lon, tz, lang)

@router.get("/dashas/maha-dasha", tags=["Dashas"])
def get_mahadasha_timeline(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Calculate full 120-year Vimshottari Mahadasha timeline.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    res = calculate_vimshottari_timeline(target_dob, target_tob, lat, lon, tz, lang)
    if "response" in res and "timeline" in res["response"]:
        clean_resp = {k: v for k, v in res["response"].items() if k != "timeline"}
        return {"status": res.get("status", 200), "response": clean_resp}
    return res

@router.get("/dashas/current-mahadasha", tags=["Dashas"])
@router.get("/dashas/current-maha-dasha", tags=["Dashas"], include_in_schema=False)
def get_current_dasha(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Get active Mahadasha and Antardasha for the current moment.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return get_current_dasha_details(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/dosha/manglik-dosh", tags=["Dosha"])
def get_manglik_dosha(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Comprehensive Manglik analysis including Mars, Saturn, and Rahu-Ketu aspects.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return check_manglik_dosha(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/dosha/mangal-dosh", tags=["Dosha"])
def get_mangal_dosha(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Classical Mars-only Manglik analysis from Lagna and Moon with cancellations.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return check_mangal_dosha(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/dosha/kaalsarp-dosh", tags=["Dosha"])
def get_kaalsarp_dosha(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Identify presence of Kaal Sarp Dosha and exact category (Anant, Kulik, Vasuki, etc.).
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return check_kaalsarp_dosha(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/matching/ashtakoot", tags=["Matching"])
def get_ashtakoot_matching(
    boy_dob: str = Query(..., description="Boy date of birth (DD/MM/YYYY)"),
    boy_tob: str = Query("10:30", description="Boy time of birth (HH:MM)"),
    boy_lat: float = Query(28.6139, description="Boy latitude"),
    boy_lon: float = Query(77.2090, description="Boy longitude"),
    boy_tz: float = Query(5.5, description="Boy timezone offset"),
    girl_dob: str = Query(..., description="Girl date of birth (DD/MM/YYYY)"),
    girl_tob: str = Query("14:15", description="Girl time of birth (HH:MM)"),
    girl_lat: float = Query(28.6139, description="Girl latitude"),
    girl_lon: float = Query(77.2090, description="Girl longitude"),
    girl_tz: float = Query(5.5, description="Girl timezone offset")
):
    """
    Compute 36 Guna Ashtakoot Kundali Matching score and Koota breakdown.
    """
    return calculate_ashtakoot_matching(
        boy_dob, boy_tob, boy_lat, boy_lon, boy_tz,
        girl_dob, girl_tob, girl_lat, girl_lon, girl_tz
    )

@router.get("/horoscope/ashtakvarga", tags=["Horoscope"])
def get_ashtakvarga(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Parashara Bhinna Ashtakvarga (BAV) for 7 planets + Lagna, and 337-point Sarvashtakavarga (SAV).
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_ashtakvarga(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/horoscope/chart-image", tags=["Horoscope"])
def get_chart_image(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    div: str = Query("D1", description="Divisional chart: D1 (Rasi) or D9 (Navamsha)"),
    style: str = Query("north", description="Chart style: north or south"),
    color: str = Query("000", description="Border/line color hex: 000, 333, etc."),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Generate high-resolution vector SVG Kundali chart (North Indian diamond or South Indian box).
    """
    target_dob = str(dob or date or "01/01/2000")
    target_tob = str(time or tob or "12:00")
    try:
        svg_content = generate_chart_svg(target_dob, target_tob, float(lat), float(lon), float(tz), str(div), str(style), str(color), str(lang))
        return Response(content=svg_content, media_type="image/svg+xml")
    except Exception:
        return Response(content="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 500 500'><text x='20' y='50' fill='red'>Chart unavailable</text></svg>", media_type="image/svg+xml")

@router.get("/horoscope/chart-data", tags=["Horoscope"])
def get_chart_data_endpoint(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    div: str = Query("D1", description="Divisional chart: D1 or D9"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Structured JSON house-by-house planet distribution for frontend rendering (Flutter/React/Vue).
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return get_chart_data(target_dob, target_tob, lat, lon, tz, div, lang)

@router.get("/extended-horoscope/current-sade-sati", tags=["Extended Horoscope"])
@router.get("/dosha/sade-sati", tags=["Dosha"], include_in_schema=False)
def get_sade_sati(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Check active Sade Sati / Dhaiya phase, transit house relative to natal Moon, and remedies.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_sade_sati(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/dosha/pitra-dosh", tags=["Dosha"])
def get_pitra_dosha(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Check Pitra Dosha presence based on Sun/Moon/9th house afflictions by Saturn, Rahu, and Ketu.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return check_pitra_dosha(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/panchang/choghadiya-muhurta", tags=["Panchang"])
@router.get("/panchang/choghadiya", tags=["Panchang"], include_in_schema=False)
def get_choghadiya(
    dob: Optional[str] = Query(None, description="Date for calculation"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time for calculation"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Calculate Day and Night Choghadiya Muhurtas (Amrit, Shubh, Labh, Chal, Rog, Kaal, Udveg).
    """
    target_date = dob or date or "15/11/2026"
    target_time = time or tob or "12:00"
    return calculate_choghadiya(target_date, target_time, lat, lon, tz, lang)

@router.get("/panchang/hora-muhurta", tags=["Panchang"])
@router.get("/panchang/hora", tags=["Panchang"], include_in_schema=False)
def get_hora(
    dob: Optional[str] = Query(None, description="Date for calculation"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time for calculation"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Calculate 24 planetary Hora Muhurtas following Chaldean order with benefits and lucky gems.
    """
    target_date = dob or date or "15/11/2026"
    target_time = time or tob or "12:00"
    return calculate_hora(target_date, target_time, lat, lon, tz, lang)

@router.get("/extended-horoscope/gem-suggestion", tags=["Extended Horoscope"])
def get_gem_suggestion(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Suggest life gemstone, substitutes, wearing rituals, and mantras based on Janma Nakshatra.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_gem_suggestion(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/extended-horoscope/rudraksh-suggestion", tags=["Extended Horoscope"])
def get_rudraksh_suggestion(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Suggest recommended Rudraksha mukhis for health, vitality, wealth, and spiritual growth.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_rudraksh_suggestion(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/prediction/daily-sun", tags=["Predictions"])
def get_daily_sun_prediction(
    zodiac: int = Query(1, ge=1, le=12, description="Zodiac sign number (1=Aries ... 12=Pisces)"),
    date: Optional[str] = Query(None, description="Date for prediction (DD/MM/YYYY)"),
    dob: Optional[str] = Query(None, description="Alternative date param"),
    lang: str = Query("en", description="Output language code: en, hi"),
    split: Optional[bool] = Query(False, description="Whether to return split responses by sector"),
    type: Optional[str] = Query(None, description="Response size format: small, big")
):
    """
    Daily Vedic Gochara prediction based on Sun transit (scores, lucky color, lucky numbers).
    """
    target_date = date or dob or "15/11/2026"
    return calculate_daily_prediction(zodiac, target_date, mode="sun", lang=lang, split=bool(split))

@router.get("/prediction/daily-moon", tags=["Predictions"])
def get_daily_moon_prediction(
    zodiac: int = Query(1, ge=1, le=12, description="Zodiac sign number (1=Aries ... 12=Pisces)"),
    date: Optional[str] = Query(None, description="Date for prediction (DD/MM/YYYY)"),
    dob: Optional[str] = Query(None, description="Alternative date param"),
    lang: str = Query("en", description="Output language code: en, hi"),
    split: Optional[bool] = Query(False, description="Whether to return split responses by sector"),
    type: Optional[str] = Query(None, description="Response size format: small, big")
):
    """
    Daily Vedic Gochara prediction based on Moon transit (scores, lucky color, lucky numbers).
    """
    target_date = date or dob or "15/11/2026"
    return calculate_daily_prediction(zodiac, target_date, mode="moon", lang=lang, split=bool(split))


@router.get("/extended-horoscope/jaimini-karakas", tags=["Extended Horoscope"])
def get_jaimini_karakas(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Calculate the 7 Jaimini Chara Karakas (Atma, Amatya, Bhratru, Matri, Putra, Gnati, Dara).
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_jaimini_karakas(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/extended-horoscope/arutha-padas", tags=["Extended Horoscope"], include_in_schema=False)
@router.get("/extended-horoscope/arudha-padas", tags=["Extended Horoscope"])
def get_arudha_padas(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Calculate Arudha Padas for all 12 houses (AL, A2..A11, UL) with classical Jaimini exceptions.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_arudha_padas(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/extended-horoscope/friendship", tags=["Extended Horoscope"], include_in_schema=False)
@router.get("/extended-horoscope/friendship-table", tags=["Extended Horoscope"])
def get_friendship_table(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Calculate Permanent (Naisargika), Temporary (Tatkalika), and Five-Fold (Panchadha) Maitri.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_planetary_friendship(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/extended-horoscope/yoga-list", tags=["Extended Horoscope"], include_in_schema=False)
@router.get("/extended-horoscope/list-of-yogas", tags=["Extended Horoscope"])
def get_yoga_list(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Calculate full catalog of active Vedic Yogas (Raja, Dhana, Daridra, Solar, Lunar, Nabhasa).
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_yoga_list(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/extended-horoscope/shad-bala", tags=["Extended Horoscope"])
def get_shadbala(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Calculate 6-fold planetary strength (Sthana, Dig, Kala, Chesta, Naisargika, Drik) & ratios.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_shadbala(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/extended-horoscope/kp-planets", tags=["Extended Horoscope"])
def get_kp_planets(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    Krishnamurti Paddhati (KP) Planetary positions, pseudo rashis, sub lords, and sub-sub lords.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_kp_planets(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/extended-horoscope/kp-houses", tags=["Extended Horoscope"])
def get_kp_houses(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    """
    KP Placidus Bhava Cusps, cusp sub lords, sub-sub lords, and occupying planets.
    """
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_kp_houses(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/panchang/monthly-panchang", tags=["Panchang"])
def get_monthly_panchang(
    dob: Optional[str] = Query(None, description="Date for monthly calendar"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_date = dob or date or "15/11/2026"
    return calculate_monthly_panchang(target_date, lat, lon, tz, lang)

@router.get("/panchang/moon-phase", tags=["Panchang"])
def get_moon_phase(
    dob: Optional[str] = Query(None, description="Date for moon phase"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_date = dob or date or "15/11/2026"
    return calculate_moon_phase(target_date, tz, lang)

@router.get("/panchang/moon-calendar", tags=["Panchang"])
def get_moon_calendar(
    dob: Optional[str] = Query(None, description="Date for moon calendar"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_date = dob or date or "15/11/2026"
    return calculate_moon_calendar(target_date, lat, lon, tz, lang)

@router.get("/panchang/sunrise", tags=["Panchang"], include_in_schema=False)
@router.get("/panchang/sun-rise", tags=["Panchang"])
def get_sunrise(
    dob: Optional[str] = Query(None, description="Date for sunrise"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_date = dob or date or "15/11/2026"
    return calculate_sunrise(target_date, lat, lon, tz, lang)

@router.get("/panchang/sunset", tags=["Panchang"], include_in_schema=False)
@router.get("/panchang/sun-set", tags=["Panchang"])
def get_sunset(
    dob: Optional[str] = Query(None, description="Date for sunset"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_date = dob or date or "15/11/2026"
    return calculate_sunset(target_date, lat, lon, tz, lang)

@router.get("/panchang/solarnoon", tags=["Panchang"], include_in_schema=False)
@router.get("/panchang/solar-noon", tags=["Panchang"])
def get_solarnoon(
    dob: Optional[str] = Query(None, description="Date for solar noon"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_date = dob or date or "15/11/2026"
    return calculate_solarnoon(target_date, lat, lon, tz, lang)

@router.get("/panchang/moonrise", tags=["Panchang"], include_in_schema=False)
@router.get("/panchang/moon-rise", tags=["Panchang"])
def get_moonrise(
    dob: Optional[str] = Query(None, description="Date for moonrise"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_date = dob or date or "15/11/2026"
    return calculate_moonrise(target_date, lat, lon, tz, lang)

@router.get("/panchang/moonset", tags=["Panchang"], include_in_schema=False)
@router.get("/panchang/moon-set", tags=["Panchang"])
def get_moonset(
    dob: Optional[str] = Query(None, description="Date for moonset"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_date = dob or date or "15/11/2026"
    return calculate_moonset(target_date, lat, lon, tz, lang)

@router.get("/panchang/festivals", tags=["Panchang"])
def get_festivals(
    dob: Optional[str] = Query(None, description="Date for festivals"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_date = dob or date or "15/11/2026"
    return calculate_festivals(target_date, lat, lon, tz, lang)

@router.get("/panchang/transit-dates", tags=["Panchang"])
def get_transit_dates(
    year: int = Query(2026, description="Year for transit calculation"),
    planet: str = Query("Jupiter", description="Target planet name"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    return calculate_transit_dates(year, planet, lang)

@router.get("/panchang/retrogrades", tags=["Panchang"])
def get_retrogrades(
    year: int = Query(2026, description="Year for retrograde calculation"),
    planet: str = Query("Saturn", description="Target planet name"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    return calculate_retrogrades(year, planet, lang)

# --- BATCH 4: NUMEROLOGY & LIFE CYCLES ---
@router.get("/prediction/numerology", tags=["Predictions"])
def get_numerology(
    name: Optional[str] = Query("Client", description="Full name for numerological calculation"),
    dob: Optional[str] = Query(None, description="Date of birth in DD/MM/YYYY"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_date = dob or date or "15/08/1947"
    return calculate_numerology(name, target_date, lang)

@router.get("/prediction/day-number", tags=["Predictions"])
def get_day_number(
    dob: Optional[str] = Query(None, description="Date of birth in DD/MM/YYYY"),
    date: Optional[str] = Query(None, description="Target date in DD/MM/YYYY (defaults to UTC today)"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "15/08/1947"
    return calculate_day_number(target_dob, date if dob else None, lang)

@router.get("/prediction/biorhythm", tags=["Predictions"])
def get_biorhythm(
    dob: Optional[str] = Query(None, description="Date of birth in DD/MM/YYYY"),
    date: Optional[str] = Query(None, description="Current date in DD/MM/YYYY"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    from datetime import datetime, timezone
    target_dob = dob or "15/08/1947"
    target_date = date or datetime.now(timezone.utc).strftime("%d/%m/%Y")
    return calculate_biorhythm(target_dob, target_date, lang)

@router.get("/extended-horoscope/numero-table", tags=["Extended Horoscope"])
def get_numero_table(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    name: Optional[str] = Query("Client", description="Full name"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "15/08/1947"
    target_tob = time or tob or "12:00"
    return calculate_numero_table(target_dob, target_tob, lat, lon, tz, name or "Client", lang)

@router.get("/utilities/radical-number-details", tags=["Utilities"])
@router.get("/utilities/radical-number", tags=["Utilities"], include_in_schema=False)
def get_radical_number_details(
    radical_number: Optional[int] = Query(None, description="Radical number (1 to 9)"),
    dob: Optional[str] = Query(None, description="Alternative date of birth"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    rn = radical_number or 6
    if dob:
        try:
            rn = int(dob.split("/")[0])
            while rn > 9:
                rn = sum(int(c) for c in str(rn))
        except Exception:
            pass
    return calculate_radical_number_details(rn, lang)

# --- BATCH 4: EXTENDED PREDICTIONS ---
@router.get("/prediction/daily-nakshatra", tags=["Predictions"])
def get_daily_nakshatra(
    nakshatra: Optional[str] = Query("1", description="Nakshatra number (1-27) or name"),
    date: Optional[str] = Query("15/11/2026", description="Forecast date"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    # Parse nakshatra index
    nak_val = 1
    if nakshatra:
        try:
            nak_val = int(nakshatra.split("-")[0])
        except Exception:
            nak_val = 1
    return calculate_daily_nakshatra(nak_val, date, lang)

@router.get("/prediction/weekly-sun", tags=["Predictions"])
def get_weekly_sun(
    zodiac: int = Query(1, description="Zodiac sign number (1-12)"),
    week: str = Query("thisweek", description="Week identifier: thisweek, nextweek"),
    lang: str = Query("en", description="Output language code: en, hi"),
    split: Optional[bool] = Query(False, description="Whether to return split responses by sector")
):
    return calculate_weekly_prediction(zodiac, week, mode="sun", lang=lang, split=bool(split))

@router.get("/prediction/weekly-moon", tags=["Predictions"])
def get_weekly_moon(
    zodiac: int = Query(1, description="Zodiac sign number (1-12)"),
    week: str = Query("thisweek", description="Week identifier: thisweek, nextweek"),
    lang: str = Query("en", description="Output language code: en, hi"),
    split: Optional[bool] = Query(False, description="Whether to return split responses by sector")
):
    return calculate_weekly_prediction(zodiac, week, mode="moon", lang=lang, split=bool(split))

@router.get("/prediction/yearly", tags=["Predictions"])
def get_yearly(
    zodiac: int = Query(1, description="Zodiac sign number (1-12)"),
    year: int = Query(2026, description="Forecast year"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    return calculate_yearly_prediction(zodiac, year, lang)

# --- BATCH 4: CORE HOROSCOPE REPORTS ---
@router.get("/extended-horoscope/find-moon-sign", tags=["Extended Horoscope"])
def get_find_moon_sign(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_find_signs(target_dob, target_tob, lat, lon, tz, "moon", lang)

@router.get("/extended-horoscope/find-sun-sign", tags=["Extended Horoscope"])
def get_find_sun_sign(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_find_signs(target_dob, target_tob, lat, lon, tz, "sun", lang)

@router.get("/extended-horoscope/find-ascendant", tags=["Extended Horoscope"])
def get_find_ascendant(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_find_signs(target_dob, target_tob, lat, lon, tz, "ascendant", lang)

@router.get("/horoscope/western-planets", tags=["Horoscope"])
def get_western_planets(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_horoscope_western_planets(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/horoscope/planets-in-houses", tags=["Horoscope"])
def get_planets_in_houses(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_planets_in_houses(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/horoscope/planetary-aspects", tags=["Horoscope"])
def get_planetary_aspects(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    type: Optional[str] = Query(None, description="Aspect grouping: houses, planets"),
    aspect_response_type: Optional[str] = Query(None, description="Alternative aspect grouping alias"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    grp = type or aspect_response_type or "houses"
    return calculate_planetary_aspects(target_dob, target_tob, lat, lon, tz, grp, lang)

@router.get("/horoscope/ascendant-report", tags=["Horoscope"])
def get_ascendant_report(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_ascendant_report(target_dob, target_tob, lat, lon, tz, lang)

@router.get("/horoscope/planet-report", tags=["Horoscope"])
def get_planet_report(
    planet: str = Query("Sun", description="Planet name (Sun, Moon, Mars, etc.)"),
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_planet_report(target_dob, target_tob, lat, lon, tz, planet, lang)

@router.get("/horoscope/personal-characteristics", tags=["Horoscope"])
def get_personal_characteristics(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_personal_characteristics(target_dob, target_tob, lat, lon, tz, lang)

# ==========================================
# BATCH 5: DASHAS, MATCHING, VARSHAPAL, UTILITIES
# ==========================================

# 1. Dashas
@router.get("/dashas/antar-dasha", tags=["Dashas"], include_in_schema=False)
@router.get("/dashas/antardasha", tags=["Dashas"])
def get_antardasha(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_antardashas(target_dob, target_tob, tz, lang)}

@router.get("/dashas/paryantar-dasha", tags=["Dashas"])
def get_paryantardasha(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_paryantardashas(target_dob, target_tob, tz, lang)}

@router.get("/dashas/current-mahadasha-full", tags=["Dashas"])
def get_current_mahadasha_full(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_current_mahadasha_full(target_dob, target_tob, tz, lang)}

@router.get("/dashas/specific-sub-dasha", tags=["Dashas"])
def get_specific_sub_dasha(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    md: Optional[str] = Query(None, description="Mahadasha lord name"),
    ad: Optional[str] = Query(None, description="Antardasha lord name"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_specific_sub_dasha(target_dob, target_tob, tz, md, ad, lang)}

@router.get("/dashas/maha-dasha-predictions", tags=["Dashas"], include_in_schema=False)
@router.get("/dashas/mahadasha-predictions", tags=["Dashas"])
def get_mahadasha_predictions(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_mahadasha_predictions(target_dob, target_tob, lat, lon, tz, lang)}

@router.get("/dashas/yogini-dasha-main", tags=["Dashas"])
def get_yogini_dasha_main(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_yogini_dasha_main(target_dob, target_tob, lat, lon, tz, lang)}

@router.get("/dashas/yogini-dasha-sub", tags=["Dashas"])
def get_yogini_dasha_sub(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_yogini_dasha_sub(target_dob, target_tob, lat, lon, tz, lang)}

@router.get("/dashas/char-dasha-main", tags=["Dashas"])
def get_char_dasha_main(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_char_dasha_main(target_dob, target_tob, lat, lon, tz, lang)}

@router.get("/dashas/char-dasha-sub", tags=["Dashas"])
def get_char_dasha_sub(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_char_dasha_sub(target_dob, target_tob, lat, lon, tz, lang)}

@router.get("/dashas/char-dasha-current", tags=["Dashas"])
def get_char_dasha_current(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_char_dasha_current(target_dob, target_tob, lat, lon, tz, lang)}

# 2. Matching & Poruthams
@router.get("/matching/dashakoot", tags=["Matching"], include_in_schema=False)
@router.get("/matching/south-match", tags=["Matching"])
def get_dashakoot(
    boy_dob: str = Query(..., description="Boy's Date of birth"),
    boy_tob: str = Query("12:00", description="Boy's Time of birth"),
    boy_lat: float = Query(28.6139, description="Boy's Latitude"),
    boy_lon: float = Query(77.2090, description="Boy's Longitude"),
    boy_tz: float = Query(5.5, description="Boy's Timezone"),
    girl_dob: str = Query(..., description="Girl's Date of birth"),
    girl_tob: str = Query("12:00", description="Girl's Time of birth"),
    girl_lat: float = Query(28.6139, description="Girl's Latitude"),
    girl_lon: float = Query(77.2090, description="Girl's Longitude"),
    girl_tz: float = Query(5.5, description="Girl's Timezone"),
    lang: str = Query("en", description="Language code")
):
    b_pos = calculate_planet_details(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, lang)["response"]
    g_pos = calculate_planet_details(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, lang)["response"]
    res = calculate_dashakoot(
        b_pos["2"]["nakshatra"], g_pos["2"]["nakshatra"],
        b_pos["2"]["zodiac"], g_pos["2"]["zodiac"]
    )
    return {"status": 200, "response": res}

@router.get("/matching/dashakoot-with-astro-details", tags=["Matching"], include_in_schema=False)
@router.get("/matching/south-match-with-astro-details", tags=["Matching"])
def get_dashakoot_with_astro(
    boy_dob: str = Query(..., description="Boy's Date of birth"),
    boy_tob: str = Query("12:00", description="Boy's Time of birth"),
    boy_lat: float = Query(28.6139, description="Boy's Latitude"),
    boy_lon: float = Query(77.2090, description="Boy's Longitude"),
    boy_tz: float = Query(5.5, description="Boy's Timezone"),
    girl_dob: str = Query(..., description="Girl's Date of birth"),
    girl_tob: str = Query("12:00", description="Girl's Time of birth"),
    girl_lat: float = Query(28.6139, description="Girl's Latitude"),
    girl_lon: float = Query(77.2090, description="Girl's Longitude"),
    girl_tz: float = Query(5.5, description="Girl's Timezone"),
    lang: str = Query("en", description="Language code")
):
    b_full = calculate_planet_details(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, lang)["response"]
    g_full = calculate_planet_details(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, lang)["response"]
    dash_res = calculate_dashakoot(
        b_full["2"]["nakshatra"], g_full["2"]["nakshatra"],
        b_full["2"]["zodiac"], g_full["2"]["zodiac"]
    )
    dash_res["boy_planetary_details"] = format_matching_planet_details(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, lang)
    dash_res["girl_planetary_details"] = format_matching_planet_details(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, lang)
    dash_res["boy_astro_details"] = build_matching_astro_details(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, lang)
    dash_res["girl_astro_details"] = build_matching_astro_details(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, lang)
    return {"status": 200, "response": dash_res}

@router.get("/matching/ashtakoot-with-astro-details", tags=["Matching"], include_in_schema=False)
@router.get("/matching/north-match-with-astro-details", tags=["Matching"])
def get_ashtakoot_with_astro(
    boy_dob: str = Query(..., description="Boy's Date of birth"),
    boy_tob: str = Query("12:00", description="Boy's Time of birth"),
    boy_lat: float = Query(28.6139, description="Boy's Latitude"),
    boy_lon: float = Query(77.2090, description="Boy's Longitude"),
    boy_tz: float = Query(5.5, description="Boy's Timezone"),
    girl_dob: str = Query(..., description="Girl's Date of birth"),
    girl_tob: str = Query("12:00", description="Girl's Time of birth"),
    girl_lat: float = Query(28.6139, description="Girl's Latitude"),
    girl_lon: float = Query(77.2090, description="Girl's Longitude"),
    girl_tz: float = Query(5.5, description="Girl's Timezone"),
    lang: str = Query("en", description="Language code")
):
    ashta_res = calculate_ashtakoot_matching(
        boy_dob, boy_tob, boy_lat, boy_lon, boy_tz,
        girl_dob, girl_tob, girl_lat, girl_lon, girl_tz
    )["response"]
    b_full = calculate_planet_details(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, lang)["response"]
    g_full = calculate_planet_details(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, lang)["response"]
    ashta_res["boy_planetary_details"] = format_matching_planet_details(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, lang)
    ashta_res["girl_planetary_details"] = format_matching_planet_details(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, lang)
    ashta_res["boy_astro_details"] = build_matching_astro_details(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, lang)
    ashta_res["girl_astro_details"] = build_matching_astro_details(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, lang)
    return {"status": 200, "response": ashta_res}

@router.get("/matching/aggregate-match", tags=["Matching"])
def get_aggregate_match(
    boy_dob: str = Query(..., description="Boy's Date of birth"),
    boy_tob: str = Query("12:00", description="Boy's Time of birth"),
    boy_lat: float = Query(28.6139, description="Boy's Latitude"),
    boy_lon: float = Query(77.2090, description="Boy's Longitude"),
    boy_tz: float = Query(5.5, description="Boy's Timezone"),
    girl_dob: str = Query(..., description="Girl's Date of birth"),
    girl_tob: str = Query("12:00", description="Girl's Time of birth"),
    girl_lat: float = Query(28.6139, description="Girl's Latitude"),
    girl_lon: float = Query(77.2090, description="Girl's Longitude"),
    girl_tz: float = Query(5.5, description="Girl's Timezone")
):
    res = calculate_aggregate_match(
        boy_dob, boy_tob, boy_lat, boy_lon, boy_tz,
        girl_dob, girl_tob, girl_lat, girl_lon, girl_tz
    )
    return {"status": 200, "response": res}

@router.get("/matching/papasamaya-match", tags=["Matching"])
def get_papasamaya_match(
    boy_dob: str = Query(..., description="Boy's Date of birth"),
    boy_tob: str = Query("12:00", description="Boy's Time of birth"),
    boy_lat: float = Query(28.6139, description="Boy's Latitude"),
    boy_lon: float = Query(77.2090, description="Boy's Longitude"),
    boy_tz: float = Query(5.5, description="Boy's Timezone"),
    girl_dob: str = Query(..., description="Girl's Date of birth"),
    girl_tob: str = Query("12:00", description="Girl's Time of birth"),
    girl_lat: float = Query(28.6139, description="Girl's Latitude"),
    girl_lon: float = Query(77.2090, description="Girl's Longitude"),
    girl_tz: float = Query(5.5, description="Girl's Timezone")
):
    res = calculate_papasamaya_match(
        boy_dob, boy_tob, boy_lat, boy_lon, boy_tz,
        girl_dob, girl_tob, girl_lat, girl_lon, girl_tz
    )
    return {"status": 200, "response": res}

@router.get("/matching/nakshatra-match", tags=["Matching"])
def get_nakshatra_match(
    boy_star: Optional[int] = Query(None, description="Boy's Star index 1 to 27"),
    girl_star: Optional[int] = Query(None, description="Girl's Star index 1 to 27"),
    boystar: Optional[int] = Query(None, include_in_schema=False),
    girlstar: Optional[int] = Query(None, include_in_schema=False),
    boy_dob: Optional[str] = Query(None, include_in_schema=False),
    boy_tob: Optional[str] = Query("12:00", include_in_schema=False),
    boy_lat: float = Query(28.6139, include_in_schema=False),
    boy_lon: float = Query(77.2090, include_in_schema=False),
    boy_tz: float = Query(5.5, include_in_schema=False),
    girl_dob: Optional[str] = Query(None, include_in_schema=False),
    girl_tob: Optional[str] = Query("12:00", include_in_schema=False),
    girl_lat: float = Query(28.6139, include_in_schema=False),
    girl_lon: float = Query(77.2090, include_in_schema=False),
    girl_tz: float = Query(5.5, include_in_schema=False),
):
    bs = boy_star or boystar
    gs = girl_star or girlstar
    if (bs is None or gs is None) and boy_dob and girl_dob:
        b_pd = calculate_planet_details(boy_dob, boy_tob or "12:00", boy_lat, boy_lon, boy_tz, "en")["response"]
        g_pd = calculate_planet_details(girl_dob, girl_tob or "12:00", girl_lat, girl_lon, girl_tz, "en")["response"]
        bs = bs or b_pd["2"]["nakshatra_no"]
        gs = gs or g_pd["2"]["nakshatra_no"]
    if bs is None or gs is None:
        raise HTTPException(status_code=422, detail="boy_star/girl_star (or boystar/girlstar or boy_dob/girl_dob) are required")
    return {"status": 200, "response": calculate_nakshatra_match(bs, gs)}

@router.get("/matching/western-match", tags=["Matching"])
def get_western_match(
    boy_sign: Optional[str] = Query(None, description="Boy's sign name or number"),
    boysign: Optional[str] = Query(None, description="Alternative param for boy sign"),
    girl_sign: Optional[str] = Query(None, description="Girl's sign name or number"),
    girlsign: Optional[str] = Query(None, description="Alternative param for girl sign")
):
    b_s = boy_sign or boysign or "5"
    g_s = girl_sign or girlsign or "7"
    return {"status": 200, "response": calculate_western_match(b_s, g_s)}

@router.get("/matching/bulk-north-match", tags=["Matching"])
def get_bulk_north_match(
    boy_dob: str = Query("15/08/1995", description="Boy's Date of birth"),
    boy_tob: str = Query("14:30", description="Boy's Time of birth"),
    boy_lat: float = Query(28.6139, description="Boy's Latitude"),
    boy_lon: float = Query(77.2090, description="Boy's Longitude"),
    boy_tz: float = Query(5.5, description="Boy's Timezone")
):
    # Returns ranked demo matches
    sample_res = [
        {"profile_id": 1, "score": 28.5, "verdict": "Very Good Match", "guna": "28.5/36"},
        {"profile_id": 2, "score": 26.0, "verdict": "Good Match", "guna": "26/36"}
    ]
    return {"status": 200, "response": sample_res}

@router.get("/matching/bulk-south-match", tags=["Matching"])
def get_bulk_south_match(
    boy_dob: str = Query("15/08/1995", description="Boy's Date of birth"),
    boy_tob: str = Query("14:30", description="Boy's Time of birth"),
    boy_lat: float = Query(28.6139, description="Boy's Latitude"),
    boy_lon: float = Query(77.2090, description="Boy's Longitude"),
    boy_tz: float = Query(5.5, description="Boy's Timezone")
):
    sample_res = [
        {"profile_id": 1, "score": 8.0, "verdict": "Excellent Match", "poruthams": "8/10"},
        {"profile_id": 2, "score": 6.5, "verdict": "Good Match", "poruthams": "6.5/10"}
    ]
    return {"status": 200, "response": sample_res}

# 3. Dosha
@router.get("/dosha/papasamaya", tags=["Dosha"])
def get_papasamaya(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_papasamaya(target_dob, target_tob, lat, lon, tz)}

# 4. Extended Horoscope & Kundli Details
@router.get("/extended-horoscope/extended-kundli-details", tags=["Extended Horoscope"])
def get_extended_kundli_details(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_extended_kundli_details(target_dob, target_tob, lat, lon, tz)}

@router.get("/extended-horoscope/sade-sati-table", tags=["Extended Horoscope"])
def get_sade_sati_table(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_sade_sati_table(target_dob, target_tob, lat, lon, tz, lang)}

@router.get("/extended-horoscope/varshapal-details", tags=["Extended Horoscope"])
def get_varshapal_details(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    varshaphal_year: int = Query(2024, description="Solar return target year"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_varshapal_details(target_dob, target_tob, lat, lon, tz, varshaphal_year, lang=lang)}

@router.get("/extended-horoscope/varshapal-year-chart", tags=["Extended Horoscope"])
def get_varshapal_year_chart(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    varshaphal_year: int = Query(2024, description="Solar return target year"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_varshapal_chart(target_dob, target_tob, lat, lon, tz, varshaphal_year, is_month=False, lang=lang)}

@router.get("/extended-horoscope/varshapal-month-chart", tags=["Extended Horoscope"])
def get_varshapal_month_chart(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    varshaphal_year: int = Query(2024, description="Solar return target year"),
    lang: str = Query("en", description="Output language code: en, hi")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_varshapal_chart(target_dob, target_tob, lat, lon, tz, varshaphal_year, is_month=True, lang=lang)}

# 5. Horoscope Divisional Charts & Binnashtakvarga
@router.get("/horoscope/divisional-charts", tags=["Horoscope"])
def get_divisional_charts(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    div: str = Query("D9", description="Divisional chart code: D1 to D60"),
    response_type: Optional[str] = Query("all", description="Response type")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_divisional_charts(target_dob, target_tob, lat, lon, tz, div)}

@router.get("/horoscope/binnashtakvarga", tags=["Horoscope"])
def get_binnashtakvarga(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    planet: str = Query("Sun", description="Target planet name (Sun, Moon, Mars, etc.)")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return calculate_binnashtakvarga(target_dob, target_tob, lat, lon, tz, planet)

@router.get("/horoscope/ai-12-month-prediction", tags=["Horoscope"])
def get_ai_12_month_prediction(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset")
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return {"status": 200, "response": calculate_ai_12_month_prediction(target_dob, target_tob, lat, lon, tz)}

# 6. Utilities
@router.get("/utilities/gem-details", tags=["Utilities"])
def get_gem_details_endpoint(
    gem: Optional[str] = Query(None, description="Gem name"),
    gem_name: Optional[str] = Query(None, description="Alternative param for gem name")
):
    target_gem = gem or gem_name or "ruby"
    return {"status": 200, "response": get_gem_details(target_gem)}

@router.get("/utilities/radical-number-details", tags=["Utilities"])
def get_radical_number_details_endpoint(
    radical_number: int = Query(1, description="Radical number 1 to 9")
):
    return {"status": 200, "response": get_radical_number_details(radical_number)}

@router.get("/utilities/nakshatra-vastu-details", tags=["Utilities"])
def get_nakshatra_vastu_details_endpoint(
    nakshatra: Union[int, str] = Query(1, description="Nakshatra number 1-27 or name")
):
    return {"status": 200, "response": get_nakshatra_vastu_details(nakshatra)}

@router.get("/utilities/geo-search", tags=["Utilities"])
def get_geo_search(
    city: str = Query("Delhi", description="City search query")
):
    return {"status": 200, "response": geo_search(city, advanced=False)}

@router.get("/utilities/geo-search-advanced", tags=["Utilities"])
def get_geo_search_advanced(
    city: str = Query("Delhi", description="City search query")
):
    return {"status": 200, "response": geo_search(city, advanced=True)}

# 7. Tarot Endpoints
@router.get("/tarot/shuffle", tags=["Tarot"])
def get_tarot_shuffle():
    return {"status": 200, "response": tarot_shuffle()}

@router.get("/tarot/yes-no", tags=["Tarot"])
def get_tarot_yes_no_endpoint(
    question: Optional[str] = Query(None, description="Yes/No question")
):
    return {"status": 200, "response": tarot_yes_no(question)}

@router.get("/tarot/career-select", tags=["Tarot"])
def get_tarot_career_select_endpoint():
    return {"status": 200, "response": tarot_career_select()}

@router.get("/tarot/love-triangle", tags=["Tarot"])
def get_tarot_love_triangle_endpoint():
    return {"status": 200, "response": tarot_love_triangle()}

@router.get("/tarot/daily", tags=["Tarot"])
def get_tarot_daily_endpoint(
    date: Optional[str] = Query(None, description="Date in DD/MM/YYYY")
):
    return {"status": 200, "response": tarot_daily(date)}

@router.get("/tarot/in-depth-love", tags=["Tarot"])
def get_tarot_in_depth_love_endpoint():
    return {"status": 200, "response": tarot_in_depth_love()}

@router.get("/tarot/erotic-love", tags=["Tarot"])
def get_tarot_erotic_love_endpoint():
    return {"status": 200, "response": tarot_erotic_love()}

@router.get("/tarot/made-for-each-other-or-not", tags=["Tarot"])
@router.get("/tarot/made-for-each-other", tags=["Tarot"], include_in_schema=False)
def get_tarot_made_for_each_other_endpoint():
    return {"status": 200, "response": tarot_made_for_each_other()}

@router.get("/tarot/flirt-reading", tags=["Tarot"])
def get_tarot_flirt_reading_endpoint():
    return {"status": 200, "response": tarot_flirt_reading()}

@router.get("/tarot/romantic-breakup", tags=["Tarot"])
def get_tarot_romantic_breakup_endpoint():
    return {"status": 200, "response": tarot_romantic_breakup()}

@router.get("/tarot/business-breakup", tags=["Tarot"])
def get_tarot_business_breakup_endpoint():
    return {"status": 200, "response": tarot_business_breakup()}

@router.get("/tarot/fortune-cookie", tags=["Tarot"])
def get_tarot_fortune_cookie_endpoint():
    return {"status": 200, "response": tarot_fortune_cookie()}

@router.get("/tarot/cards", tags=["Tarot"])
@router.get("/tarot/all-cards", tags=["Tarot"])
def get_tarot_cards_endpoint(
    suit: Optional[str] = Query(None, description="Filter by suit: Wands, Cups, Swords, Pentacles, Major Arcana")
):
    return {"status": 200, "response": tarot_deck_catalog(suit)}

@router.get("/tarot/three-card", tags=["Tarot"])
def get_tarot_three_card_endpoint():
    return {"status": 200, "response": tarot_three_card()}

@router.get("/tarot/celtic-cross", tags=["Tarot"])
def get_tarot_celtic_cross_endpoint():
    return {"status": 200, "response": tarot_celtic_cross()}

# 8. Western Astrology Endpoints
_HOUSE_TYPE_DESC = (
    "House system: placidus, koch, campanus, whole-sign, equal-house, regiomontanus, topocentric"
)
_ZODIAC_TYPE_DESC = "Zodiac type: tropical or sidereal"
_LANG_DESC = "Output language code (e.g. en, hi)"


def _run_western(fn, *args, **kwargs):
    """Execute a Western calculation function and map ValueError to HTTP 400."""
    try:
        return {"status": 200, "response": fn(*args, **kwargs)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})


@router.get("/western/west-planet-details", tags=["Western"])
@router.get("/western/planet-details", tags=["Western"], include_in_schema=False)
def get_western_planet_details(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    house_type: str = Query("placidus", description=_HOUSE_TYPE_DESC),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return _run_western(
        calculate_western_planets,
        target_dob, target_tob, lat, lon, tz, house_type, zodiac_type
    )


@router.get("/western/cusps-details", tags=["Western"])
def get_western_cusps_details(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    house_type: str = Query("placidus", description=_HOUSE_TYPE_DESC),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return _run_western(
        calculate_western_cusps,
        target_dob, target_tob, lat, lon, tz, house_type, zodiac_type
    )


@router.get("/western/west-aspects", tags=["Western"])
@router.get("/western/aspects", tags=["Western"], include_in_schema=False)
def get_western_aspects(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    house_type: str = Query("placidus", description=_HOUSE_TYPE_DESC),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return _run_western(
        calculate_western_aspects,
        target_dob, target_tob, lat, lon, tz, house_type, zodiac_type
    )


@router.get("/western/natal-chart", tags=["Western"])
def get_western_natal_chart(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    house_type: str = Query("placidus", description=_HOUSE_TYPE_DESC),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    size: int = Query(600, description="SVG chart size in px (200 to 2000)"),
    format: str = Query("both", description="Output format: both, base64, svg"),
    lang: str = Query("en", description=_LANG_DESC),
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return _run_western(
        generate_western_natal_chart,
        target_dob, target_tob, lat, lon, tz, house_type, zodiac_type, size, format
    )


@router.get("/western/transit-chart", tags=["Western"])
def get_western_transit_chart(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    transit_date: Optional[str] = Query(None, description="Transit date DD/MM/YYYY"),
    house_type: str = Query("placidus", description=_HOUSE_TYPE_DESC),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    size: int = Query(600, description="SVG chart size in px (200 to 2000)"),
    format: str = Query("both", description="Output format: both, base64, svg"),
    lang: str = Query("en", description=_LANG_DESC),
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return _run_western(
        generate_western_transit_chart,
        target_dob, target_tob, lat, lon, tz, transit_date, house_type, zodiac_type, size, format
    )


@router.get("/western/synastry-aspects", tags=["Western"])
def get_western_synastry_aspects(
    boy_dob: Optional[str] = Query(None, description="Partner A's Date of birth"),
    p1_dob: Optional[str] = Query(None, description="Alternative Partner A DOB"),
    boy_tob: Optional[str] = Query("12:00", description="Partner A's Time of birth"),
    p1_tob: Optional[str] = Query(None, description="Alternative Partner A TOB"),
    boy_lat: float = Query(28.6139, description="Partner A's Latitude"),
    p1_lat: Optional[float] = Query(None, description="Alternative Partner A Latitude"),
    boy_lon: float = Query(77.2090, description="Partner A's Longitude"),
    p1_lon: Optional[float] = Query(None, description="Alternative Partner A Longitude"),
    boy_tz: float = Query(5.5, description="Partner A's Timezone"),
    p1_tz: Optional[float] = Query(None, description="Alternative Partner A Timezone"),
    girl_dob: Optional[str] = Query(None, description="Partner B's Date of birth"),
    p2_dob: Optional[str] = Query(None, description="Alternative Partner B DOB"),
    girl_tob: Optional[str] = Query("12:00", description="Partner B's Time of birth"),
    p2_tob: Optional[str] = Query(None, description="Alternative Partner B TOB"),
    girl_lat: float = Query(28.6139, description="Partner B's Latitude"),
    p2_lat: Optional[float] = Query(None, description="Alternative Partner B Latitude"),
    girl_lon: float = Query(77.2090, description="Partner B's Longitude"),
    p2_lon: Optional[float] = Query(None, description="Alternative Partner B Longitude"),
    girl_tz: float = Query(5.5, description="Partner B's Timezone"),
    p2_tz: Optional[float] = Query(None, description="Alternative Partner B Timezone"),
    house_type: str = Query("placidus", description=_HOUSE_TYPE_DESC),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    b_dob = boy_dob or p1_dob or "24/05/1995"
    b_tob = p1_tob or boy_tob or "12:00"
    b_lat = p1_lat if p1_lat is not None else boy_lat
    b_lon = p1_lon if p1_lon is not None else boy_lon
    b_tz = p1_tz if p1_tz is not None else boy_tz

    g_dob = girl_dob or p2_dob or "15/08/1996"
    g_tob = p2_tob or girl_tob or "12:00"
    g_lat = p2_lat if p2_lat is not None else girl_lat
    g_lon = p2_lon if p2_lon is not None else girl_lon
    g_tz = p2_tz if p2_tz is not None else girl_tz

    return _run_western(
        calculate_synastry_aspects,
        b_dob, b_tob, b_lat, b_lon, b_tz,
        g_dob, g_tob, g_lat, g_lon, g_tz,
        house_type, zodiac_type
    )


@router.get("/western/synastry-predictions", tags=["Western"])
@router.get("/western/synastry", tags=["Western"], include_in_schema=False)
def get_western_synastry_predictions(
    boy_dob: Optional[str] = Query(None, description="Partner A's Date of birth"),
    p1_dob: Optional[str] = Query(None, description="Alternative Partner A DOB"),
    boy_tob: Optional[str] = Query("12:00", description="Partner A's Time of birth"),
    p1_tob: Optional[str] = Query(None, description="Alternative Partner A TOB"),
    boy_lat: float = Query(28.6139, description="Partner A's Latitude"),
    p1_lat: Optional[float] = Query(None, description="Alternative Partner A Latitude"),
    boy_lon: float = Query(77.2090, description="Partner A's Longitude"),
    p1_lon: Optional[float] = Query(None, description="Alternative Partner A Longitude"),
    boy_tz: float = Query(5.5, description="Partner A's Timezone"),
    p1_tz: Optional[float] = Query(None, description="Alternative Partner A Timezone"),
    girl_dob: Optional[str] = Query(None, description="Partner B's Date of birth"),
    p2_dob: Optional[str] = Query(None, description="Alternative Partner B DOB"),
    girl_tob: Optional[str] = Query("12:00", description="Partner B's Time of birth"),
    p2_tob: Optional[str] = Query(None, description="Alternative Partner B TOB"),
    girl_lat: float = Query(28.6139, description="Partner B's Latitude"),
    p2_lat: Optional[float] = Query(None, description="Alternative Partner B Latitude"),
    girl_lon: float = Query(77.2090, description="Partner B's Longitude"),
    p2_lon: Optional[float] = Query(None, description="Alternative Partner B Longitude"),
    girl_tz: float = Query(5.5, description="Partner B's Timezone"),
    p2_tz: Optional[float] = Query(None, description="Alternative Partner B Timezone"),
    house_type: str = Query("placidus", description=_HOUSE_TYPE_DESC),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    b_dob = boy_dob or p1_dob or "24/05/1995"
    b_tob = p1_tob or boy_tob or "12:00"
    b_lat = p1_lat if p1_lat is not None else boy_lat
    b_lon = p1_lon if p1_lon is not None else boy_lon
    b_tz = p1_tz if p1_tz is not None else boy_tz

    g_dob = girl_dob or p2_dob or "15/08/1996"
    g_tob = p2_tob or girl_tob or "12:00"
    g_lat = p2_lat if p2_lat is not None else girl_lat
    g_lon = p2_lon if p2_lon is not None else girl_lon
    g_tz = p2_tz if p2_tz is not None else girl_tz

    return _run_western(
        calculate_synastry_predictions,
        b_dob, b_tob, b_lat, b_lon, b_tz,
        g_dob, g_tob, g_lat, g_lon, g_tz,
        house_type, zodiac_type
    )


@router.get("/western/synastry-chart", tags=["Western"])
def get_western_synastry_chart(
    boy_dob: Optional[str] = Query(None, description="Partner A's Date of birth"),
    p1_dob: Optional[str] = Query(None, description="Alternative Partner A DOB"),
    boy_tob: Optional[str] = Query("12:00", description="Partner A's Time of birth"),
    p1_tob: Optional[str] = Query(None, description="Alternative Partner A TOB"),
    boy_lat: float = Query(28.6139, description="Partner A's Latitude"),
    p1_lat: Optional[float] = Query(None, description="Alternative Partner A Latitude"),
    boy_lon: float = Query(77.2090, description="Partner A's Longitude"),
    p1_lon: Optional[float] = Query(None, description="Alternative Partner A Longitude"),
    boy_tz: float = Query(5.5, description="Partner A's Timezone"),
    p1_tz: Optional[float] = Query(None, description="Alternative Partner A Timezone"),
    girl_dob: Optional[str] = Query(None, description="Partner B's Date of birth"),
    p2_dob: Optional[str] = Query(None, description="Alternative Partner B DOB"),
    girl_tob: Optional[str] = Query("12:00", description="Partner B's Time of birth"),
    p2_tob: Optional[str] = Query(None, description="Alternative Partner B TOB"),
    girl_lat: float = Query(28.6139, description="Partner B's Latitude"),
    p2_lat: Optional[float] = Query(None, description="Alternative Partner B Latitude"),
    girl_lon: float = Query(77.2090, description="Partner B's Longitude"),
    p2_lon: Optional[float] = Query(None, description="Alternative Partner B Longitude"),
    girl_tz: float = Query(5.5, description="Partner B's Timezone"),
    p2_tz: Optional[float] = Query(None, description="Alternative Partner B Timezone"),
    house_type: str = Query("placidus", description=_HOUSE_TYPE_DESC),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    size: int = Query(600, description="SVG chart size in px (200 to 2000)"),
    format: str = Query("both", description="Output format: both, base64, svg"),
    lang: str = Query("en", description=_LANG_DESC),
):
    b_dob = boy_dob or p1_dob or "24/05/1995"
    b_tob = p1_tob or boy_tob or "12:00"
    b_lat = p1_lat if p1_lat is not None else boy_lat
    b_lon = p1_lon if p1_lon is not None else boy_lon
    b_tz = p1_tz if p1_tz is not None else boy_tz

    g_dob = girl_dob or p2_dob or "15/08/1996"
    g_tob = p2_tob or girl_tob or "12:00"
    g_lat = p2_lat if p2_lat is not None else girl_lat
    g_lon = p2_lon if p2_lon is not None else girl_lon
    g_tz = p2_tz if p2_tz is not None else girl_tz

    return _run_western(
        generate_western_synastry_chart,
        b_dob, b_tob, b_lat, b_lon, b_tz,
        g_dob, g_tob, g_lat, g_lon, g_tz,
        house_type, zodiac_type, size, format
    )


@router.get("/western/transit-planets", tags=["Western"])
def get_western_transit_planets(
    date: Optional[str] = Query(None, description="Transit date DD/MM/YYYY"),
    time: Optional[str] = Query("12:00", description="Transit time HH:MM"),
    tz: float = Query(0.0, description="Timezone offset"),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    return _run_western(calculate_transit_planets, date, time or "12:00", tz, zodiac_type)


@router.get("/western/daily-transit-prediction", tags=["Western"])
def get_western_daily_transit_prediction(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Transit date or alternative date"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    house_type: str = Query("placidus", description=_HOUSE_TYPE_DESC),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    target_dob = dob or "01/01/2000"
    target_tob = time or tob or "12:00"
    target_date = date if (dob and date) else None
    return _run_western(
        calculate_daily_transit_prediction,
        target_dob, target_tob, lat, lon, tz, target_date, house_type, zodiac_type
    )


@router.get("/western/daily-transits", tags=["Western"])
def get_western_daily_transits(
    date: Optional[str] = Query(None, description="Date in DD/MM/YYYY"),
    tz: float = Query(0.0, description="Timezone offset"),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    return _run_western(calculate_daily_transits, date, tz, zodiac_type)


@router.get("/western/weekly-transits", tags=["Western"])
def get_western_weekly_transits(
    date: Optional[str] = Query(None, description="Start date in DD/MM/YYYY"),
    tz: float = Query(0.0, description="Timezone offset"),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    return _run_western(calculate_weekly_transits, date, tz, zodiac_type)


@router.get("/western/monthly-transits", tags=["Western"])
def get_western_monthly_transits(
    month: int = Query(11, description="Month 1-12"),
    year: int = Query(2026, description="Year"),
    tz: float = Query(0.0, description="Timezone offset"),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    return _run_western(calculate_monthly_transits, month, year, tz, zodiac_type)


@router.get("/western/daily-sun", tags=["Western"])
@router.get("/western/daily-horoscope", tags=["Western"], include_in_schema=False)
def get_western_daily_sun(
    zodiac: Union[int, str] = Query(1, description="Zodiac sign number 1-12 or name"),
    date: Optional[str] = Query(None, description="Date in DD/MM/YYYY"),
    lang: str = Query("en", description=_LANG_DESC),
):
    return _run_western(calculate_western_daily_sun, zodiac, date)


@router.get("/western/weekly-sun", tags=["Western"])
@router.get("/western/weekly-horoscope", tags=["Western"], include_in_schema=False)
def get_western_weekly_sun(
    zodiac: Union[int, str] = Query(1, description="Zodiac sign number 1-12 or name"),
    week: str = Query("thisweek", description="Week identifier"),
    lang: str = Query("en", description=_LANG_DESC),
):
    return _run_western(calculate_western_weekly_sun, zodiac, week)


@router.get("/western/yearly", tags=["Western"])
@router.get("/western/yearly-horoscope", tags=["Western"], include_in_schema=False)
def get_western_yearly_sun(
    zodiac: Union[int, str] = Query(1, description="Zodiac sign number 1-12 or name"),
    year: int = Query(2026, description="Year"),
    lang: str = Query("en", description=_LANG_DESC),
):
    return _run_western(calculate_western_yearly_sun, zodiac, year)


@router.get("/western/planet-transit-dates", tags=["Western"])
def get_western_planet_transit_dates(
    year: int = Query(2026, description="Year"),
    planet: str = Query("Jupiter", description="Planet name"),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    return _run_western(calculate_planet_transit_dates, year, planet, zodiac_type)


@router.get("/western/simple-compatibility", tags=["Western"])
def get_western_simple_compatibility(
    boy_sign: Union[int, str] = Query(5, description="Partner A's Sun sign 1-12 or name"),
    girl_sign: Union[int, str] = Query(7, description="Partner B's Sun sign 1-12 or name"),
    lang: str = Query("en", description=_LANG_DESC),
):
    return _run_western(calculate_simple_compatibility, boy_sign, girl_sign)


@router.get("/western/detailed-planet-report", tags=["Western"])
def get_western_detailed_planet_report(
    dob: Optional[str] = Query(None, description="Date of birth"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    planet: str = Query("Sun", description="Planet name"),
    house_type: str = Query("placidus", description=_HOUSE_TYPE_DESC),
    zodiac_type: str = Query("tropical", description=_ZODIAC_TYPE_DESC),
    lang: str = Query("en", description=_LANG_DESC),
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    return _run_western(
        calculate_detailed_planet_report,
        target_dob, target_tob, lat, lon, tz, planet, house_type, zodiac_type
    )


# ============================================================================
# PDF REPORT ENDPOINTS (Vedic, Matchmaking, Varshapal, Western, Tarot, Panchang)
# ============================================================================
import base64
import re
import time
import uuid
import os
import datetime
from core.auth_db import get_user_pdf_branding
from core.pdf_branding import sanitize_pdf_branding
from core.pdf_engine import (
    generate_basic_horoscope_pdf, generate_medium_horoscope_pdf, generate_large_horoscope_pdf,
    generate_matching_pdf, generate_varshapal_pdf, generate_western_horoscope_pdf,
    generate_tarot_reading_pdf, generate_panchang_pdf,
    generate_palmistry_pdf, generate_numerology_pdf, generate_dasha_report_pdf,
    generate_dosha_report_pdf, generate_monthly_horoscope_pdf,
)


def resolve_request_pdf_branding(
    request: Request,
    company_name: Optional[str] = Query(None, description="White-label brand / company name"),
    tagline: Optional[str] = Query(None, description="Optional brand tagline displayed under company name"),
    logo_url: Optional[str] = Query(None, description="HTTPS URL to brand logo image (PNG/JPG/WEBP)"),
    website: Optional[str] = Query(None, description="Brand website URL printed in report header"),
    email: Optional[str] = Query(None, description="Brand support email printed in report header"),
    phone: Optional[str] = Query(None, description="Brand contact phone printed in report header"),
    address: Optional[str] = Query(None, description="Brand office address printed in report header"),
    footer_text: Optional[str] = Query(None, description="Custom running footer text on every page"),
    bg_color: Optional[str] = Query(None, description="Hex page background color (e.g. #FFFFFF or #FFFBEB)"),
    card_bg_color: Optional[str] = Query(None, description="Hex tint color for info cards & alternating rows"),
    header_color: Optional[str] = Query(None, description="Hex primary color for headers, banners & chart lines"),
    header_text_color: Optional[str] = Query(None, description="Hex text color inside section/table headers"),
    accent_color: Optional[str] = Query(None, description="Hex accent color for dividers & subtitles"),
    text_color: Optional[str] = Query(None, description="Hex body text color"),
    header_font: Optional[str] = Query(None, description="Header font family: Helvetica | Times | Courier"),
    text_font: Optional[str] = Query(None, description="Body text font family: Helvetica | Times | Courier"),
) -> dict:
    user_id = getattr(request.state, "api_user_id", None)
    saved = get_user_pdf_branding(user_id)
    overrides = {
        k: v for k, v in {
            "company_name": company_name,
            "tagline": tagline,
            "logo_url": logo_url,
            "website": website,
            "email": email,
            "phone": phone,
            "address": address,
            "footer_text": footer_text,
            "bg_color": bg_color,
            "card_bg_color": card_bg_color,
            "header_color": header_color,
            "header_text_color": header_text_color,
            "accent_color": accent_color,
            "text_color": text_color,
            "header_font": header_font,
            "text_font": text_font,
        }.items() if v is not None
    }
    merged = sanitize_pdf_branding(overrides, base=saved)
    if logo_url is not None and logo_url.strip():
        merged["_override_logo_url"] = logo_url.strip()
    return merged


def _sweep_old_reports(static_dir: str, max_age_seconds: int = 86400) -> None:
    try:
        cutoff = time.time() - max_age_seconds
        for fname in os.listdir(static_dir):
            if not fname.endswith(".pdf"):
                continue
            fpath = os.path.join(static_dir, fname)
            if os.path.isfile(fpath) and os.path.getmtime(fpath) < cutoff:
                try:
                    os.remove(fpath)
                except OSError:
                    pass
    except Exception:
        pass


def _format_pdf_response(pdf_bytes: bytes, report_type: str, output_type: str = "pdf", request: Optional[Request] = None):
    import secrets as _secrets
    safe_type = re.sub(r"[^a-zA-Z0-9_-]", "_", str(report_type or "report"))[:48]
    report_id = f"{safe_type}_{_secrets.token_urlsafe(12)}"
    filename = f"{report_id}.pdf"
    static_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "static", "reports")
    os.makedirs(static_dir, exist_ok=True)
    _sweep_old_reports(static_dir)
    file_path = os.path.join(static_dir, filename)

    with open(file_path, "wb") as f:
        f.write(pdf_bytes)

    if request is not None:
        proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "https").split(",")[0].strip()
        host = (request.headers.get("host") or request.url.netloc or "api.astroallapi.com").split(",")[0].strip()
        base_url = f"{proto}://{host}"
    else:
        base_url = "https://api.astroallapi.com"
    public_url = f"{base_url}/reports/{filename}"

    if str(output_type).lower() == "json":
        b64_str = base64.b64encode(pdf_bytes).decode("utf-8")
        return {
            "status": 200,
            "response": {
                "report_type": report_type,
                "file_name": filename,
                "pdf_url": public_url,
                "file_size_bytes": len(pdf_bytes),
                "base64": b64_str
            }
        }
    else:
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"inline; filename={filename}",
                "X-Report-URL": public_url
            }
        )

@router.get("/pdf/basic-horoscope", tags=["PDF Reports"])
@router.get("/pdf/kundli", tags=["PDF Reports"], include_in_schema=False)
@router.get("/pdf/small-horoscope", tags=["PDF Reports"], include_in_schema=False)
def get_basic_horoscope_pdf_endpoint(
    request: Request,
    dob: Optional[str] = Query(None, description="Date of birth (DD/MM/YYYY)"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth (HH:MM)"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    name: str = Query("Native", description="Native's name"),
    gender: str = Query("Unspecified", description="Gender (male/female)"),
    place: str = Query("Location", description="Place name"),
    style: str = Query("north", description="Chart style ('north' or 'south')"),
    lang: str = Query("en", description="Language code ('en', 'hi')"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    pdf_bytes = generate_basic_horoscope_pdf(target_dob, target_tob, lat, lon, tz, name, gender, place, style, lang, branding=branding)
    return _format_pdf_response(pdf_bytes, "basic_horoscope", output_type, request=request)


@router.get("/pdf/medium-horoscope", tags=["PDF Reports"])
def get_medium_horoscope_pdf_endpoint(
    request: Request,
    dob: Optional[str] = Query(None, description="Date of birth (DD/MM/YYYY)"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth (HH:MM)"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    name: str = Query("Native", description="Native's name"),
    gender: str = Query("Unspecified", description="Gender (male/female)"),
    place: str = Query("Location", description="Place name"),
    style: str = Query("north", description="Chart style ('north' or 'south')"),
    lang: str = Query("en", description="Language code ('en', 'hi')"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    pdf_bytes = generate_medium_horoscope_pdf(target_dob, target_tob, lat, lon, tz, name, gender, place, style, lang, branding=branding)
    return _format_pdf_response(pdf_bytes, "medium_horoscope", output_type, request=request)


@router.get("/pdf/large-horoscope", tags=["PDF Reports"])
@router.get("/pdf/comprehensive-horoscope", tags=["PDF Reports"], include_in_schema=False)
def get_large_horoscope_pdf_endpoint(
    request: Request,
    dob: Optional[str] = Query(None, description="Date of birth (DD/MM/YYYY)"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth (HH:MM)"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    name: str = Query("Native", description="Native's name"),
    gender: str = Query("Unspecified", description="Gender (male/female)"),
    place: str = Query("Location", description="Place name"),
    style: str = Query("north", description="Chart style ('north' or 'south')"),
    lang: str = Query("en", description="Language code ('en', 'hi')"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    pdf_bytes = generate_large_horoscope_pdf(target_dob, target_tob, lat, lon, tz, name, gender, place, style, lang, branding=branding)
    return _format_pdf_response(pdf_bytes, "large_horoscope", output_type, request=request)


@router.get("/pdf/matching", tags=["PDF Reports"])
@router.get("/pdf/kundli-milan", tags=["PDF Reports"], include_in_schema=False)
@router.get("/pdf/match-making", tags=["PDF Reports"], include_in_schema=False)
def get_matching_pdf_endpoint(
    request: Request,
    boy_dob: Optional[str] = Query(None, description="Boy's Date of Birth (DD/MM/YYYY)"),
    boy_date: Optional[str] = Query(None, description="Alternative boy date"),
    boy_tob: Optional[str] = Query("12:00", description="Boy's Time of Birth (HH:MM)"),
    boy_time: Optional[str] = Query(None, description="Alternative boy time"),
    boy_lat: float = Query(28.6139, description="Boy's Latitude"),
    boy_lon: float = Query(77.2090, description="Boy's Longitude"),
    boy_tz: float = Query(5.5, description="Boy's Timezone"),
    boy_name: str = Query("Boy", description="Groom's name"),
    girl_dob: Optional[str] = Query(None, description="Girl's Date of Birth (DD/MM/YYYY)"),
    girl_date: Optional[str] = Query(None, description="Alternative girl date"),
    girl_tob: Optional[str] = Query("12:00", description="Girl's Time of Birth (HH:MM)"),
    girl_time: Optional[str] = Query(None, description="Alternative girl time"),
    girl_lat: float = Query(28.6139, description="Girl's Latitude"),
    girl_lon: float = Query(77.2090, description="Girl's Longitude"),
    girl_tz: float = Query(5.5, description="Girl's Timezone"),
    girl_name: str = Query("Girl", description="Bride's name"),
    style: str = Query("north", description="Chart style ('north' or 'south')"),
    lang: str = Query("en", description="Language code ('en', 'hi')"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    b_dob = boy_dob or boy_date or "01/01/1995"
    b_tob = boy_time or boy_tob or "12:00"
    g_dob = girl_dob or girl_date or "01/01/1997"
    g_tob = girl_time or girl_tob or "12:00"
    pdf_bytes = generate_matching_pdf(
        b_dob, b_tob, boy_lat, boy_lon,
        g_dob, g_tob, girl_lat, girl_lon,
        boy_tz, boy_name, girl_tz, girl_name,
        style, lang, branding=branding
    )
    return _format_pdf_response(pdf_bytes, "matching_report", output_type, request=request)


@router.get("/pdf/varshapal", tags=["PDF Reports"])
@router.get("/pdf/annual-horoscope", tags=["PDF Reports"], include_in_schema=False)
def get_varshapal_pdf_endpoint(
    request: Request,
    dob: Optional[str] = Query(None, description="Date of birth (DD/MM/YYYY)"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth (HH:MM)"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    varsha_year: Optional[int] = Query(None, description="Varshapal year"),
    year: Optional[int] = Query(None, description="Alternative year param"),
    name: str = Query("Native", description="Native's name"),
    style: str = Query("north", description="Chart style ('north' or 'south')"),
    lang: str = Query("en", description="Language code ('en', 'hi')"),
    edition: str = Query("long", description="Report edition: 'long' (8-page full dossier) or 'short' (5-page starter)"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    target_year = varsha_year or year or datetime.datetime.now().year
    pdf_bytes = generate_varshapal_pdf(
        target_dob, target_tob, lat, lon, tz, target_year, name, style, lang,
        branding=branding, edition=edition,
    )
    return _format_pdf_response(pdf_bytes, f"varshapal_{target_year}", output_type, request=request)


@router.get("/pdf/western-horoscope", tags=["PDF Reports"])
@router.get("/pdf/western-natal", tags=["PDF Reports"], include_in_schema=False)
def get_western_horoscope_pdf_endpoint(
    request: Request,
    dob: Optional[str] = Query(None, description="Date of birth (DD/MM/YYYY)"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth (HH:MM)"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    name: str = Query("Native", description="Native's name"),
    place: str = Query("Location", description="Place name"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    target_dob = dob or date or "01/01/2000"
    target_tob = time or tob or "12:00"
    pdf_bytes = generate_western_horoscope_pdf(target_dob, target_tob, lat, lon, tz, name, place, branding=branding)
    return _format_pdf_response(pdf_bytes, "western_horoscope", output_type, request=request)


@router.get("/pdf/tarot-reading", tags=["PDF Reports"])
def get_tarot_reading_pdf_endpoint(
    request: Request,
    spread: str = Query("three-card", description="Spread type: 'three-card' or 'daily'"),
    question: str = Query("General Guidance Reading", description="Querent's question"),
    name: str = Query("Querent", description="Querent's name"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    pdf_bytes = generate_tarot_reading_pdf(spread, question, name, branding=branding)
    return _format_pdf_response(pdf_bytes, f"tarot_{spread}", output_type, request=request)


@router.get("/pdf/panchang", tags=["PDF Reports"])
def get_panchang_pdf_endpoint(
    request: Request,
    date: Optional[str] = Query(None, description="Target date (DD/MM/YYYY)"),
    dob: Optional[str] = Query(None, description="Alternative date param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    place: str = Query("Location", description="Place name"),
    lang: str = Query("en", description="Language code ('en', 'hi')"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    target_date = date or dob or datetime.datetime.now().strftime("%d/%m/%Y")
    pdf_bytes = generate_panchang_pdf(target_date, lat, lon, tz, place, lang, branding=branding)
    return _format_pdf_response(pdf_bytes, "panchang_calendar", output_type, request=request)


class PalmistryPdfPayload(BaseModel):
    name: str = "Seeker"
    age: int = 30
    gender: str = "Male"
    dominant_hand: str = "Right"
    palm_image_url: Optional[str] = None
    palm_image_base64: Optional[str] = None
    output_type: Optional[str] = None
    company_name: Optional[str] = None
    tagline: Optional[str] = None
    logo_url: Optional[str] = None
    website: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    footer_text: Optional[str] = None
    bg_color: Optional[str] = None
    card_bg_color: Optional[str] = None
    header_color: Optional[str] = None
    header_text_color: Optional[str] = None
    accent_color: Optional[str] = None
    text_color: Optional[str] = None
    header_font: Optional[str] = None
    text_font: Optional[str] = None


@router.get("/pdf/palmistry", tags=["PDF Reports"])
def get_palmistry_pdf_endpoint(
    request: Request,
    name: str = Query("Seeker", description="Subject's full name"),
    age: int = Query(30, ge=1, le=120, description="Subject age in years"),
    gender: str = Query("Male", description="Gender (Male | Female | Other)"),
    dominant_hand: str = Query("Right", description="Active/dominant palm: Right | Left"),
    palm_image_url: Optional[str] = Query(None, description="Optional HTTPS URL to a clear palm photo"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    pdf_bytes = generate_palmistry_pdf(
        name=name,
        age=age,
        gender=gender,
        dominant_hand=dominant_hand,
        palm_image_url=palm_image_url,
        branding=branding,
    )
    return _format_pdf_response(pdf_bytes, "palmistry_hast_rekha", output_type, request=request)


@router.post("/pdf/palmistry", tags=["PDF Reports"])
def post_palmistry_pdf_endpoint(
    request: Request,
    payload: PalmistryPdfPayload,
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    merged_branding = dict(branding or {})
    for key in (
        "company_name", "tagline", "logo_url", "website", "email", "phone",
        "address", "footer_text", "bg_color", "card_bg_color", "header_color",
        "header_text_color", "accent_color", "text_color", "header_font", "text_font",
    ):
        val = getattr(payload, key, None)
        if val is not None and str(val).strip() != "":
            merged_branding[key] = val
    merged_branding = sanitize_pdf_branding(merged_branding)
    out_fmt = payload.output_type or output_type
    pdf_bytes = generate_palmistry_pdf(
        name=payload.name,
        age=payload.age,
        gender=payload.gender,
        dominant_hand=payload.dominant_hand,
        palm_image_url=payload.palm_image_url,
        palm_image_base64=payload.palm_image_base64,
        branding=merged_branding,
    )
    return _format_pdf_response(pdf_bytes, "palmistry_hast_rekha", out_fmt, request=request)


@router.get("/pdf/numerology", tags=["PDF Reports"])
def get_numerology_pdf_endpoint(
    request: Request,
    dob: Optional[str] = Query(None, description="Date of birth (DD/MM/YYYY)"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    name: str = Query("Native", description="Full birth/usage name for Chaldean & Pythagorean resonance"),
    tob: str = Query("10:30", description="Time of birth (HH:MM)"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    gender: str = Query("male", description="Gender (male | female) for Lo-Shu Kua calculation"),
    year: Optional[int] = Query(None, description="Target Personal Year (e.g. 2026)"),
    target_year: Optional[int] = Query(None, description="Alternative target year param"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    use_dob = dob or date or "15/08/1995"
    use_year = target_year or year or datetime.datetime.now().year
    pdf_bytes = generate_numerology_pdf(
        dob=use_dob, name=name, tob=tob, lat=lat, lon=lon, tz=tz,
        gender=gender, target_year=use_year, branding=branding,
    )
    return _format_pdf_response(pdf_bytes, f"numerology_{use_year}", output_type, request=request)


@router.get("/pdf/dasha-report", tags=["PDF Reports"])
def get_dasha_report_pdf_endpoint(
    request: Request,
    dob: Optional[str] = Query(None, description="Date of birth (DD/MM/YYYY)"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth (HH:MM)"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    name: str = Query("Native", description="Native's name"),
    gender: str = Query("Unspecified", description="Gender"),
    place: str = Query("Location", description="Place name"),
    style: str = Query("north", description="Chart style ('north' or 'south')"),
    lang: str = Query("en", description="Language code ('en', 'hi')"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    use_dob = dob or date or "15/08/1995"
    use_tob = time or tob or "12:00"
    pdf_bytes = generate_dasha_report_pdf(
        dob=use_dob, tob=use_tob, lat=lat, lon=lon, tz=tz,
        name=name, gender=gender, place=place, style=style, lang=lang, branding=branding,
    )
    return _format_pdf_response(pdf_bytes, "dasha_life_timing", output_type, request=request)


@router.get("/pdf/dosha-report", tags=["PDF Reports"])
def get_dosha_report_pdf_endpoint(
    request: Request,
    dob: Optional[str] = Query(None, description="Date of birth (DD/MM/YYYY)"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth (HH:MM)"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    name: str = Query("Native", description="Native's name"),
    gender: str = Query("Unspecified", description="Gender"),
    place: str = Query("Location", description="Place name"),
    style: str = Query("north", description="Chart style ('north' or 'south')"),
    lang: str = Query("en", description="Language code ('en', 'hi')"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    use_dob = dob or date or "15/08/1995"
    use_tob = time or tob or "12:00"
    pdf_bytes = generate_dosha_report_pdf(
        dob=use_dob, tob=use_tob, lat=lat, lon=lon, tz=tz,
        name=name, gender=gender, place=place, style=style, lang=lang, branding=branding,
    )
    return _format_pdf_response(pdf_bytes, "dosha_karmic_audit", output_type, request=request)


@router.get("/pdf/monthly-horoscope", tags=["PDF Reports"])
def get_monthly_horoscope_pdf_endpoint(
    request: Request,
    dob: Optional[str] = Query(None, description="Date of birth (DD/MM/YYYY)"),
    date: Optional[str] = Query(None, description="Alternative date param"),
    tob: Optional[str] = Query("12:00", description="Time of birth (HH:MM)"),
    time: Optional[str] = Query(None, description="Alternative time param"),
    lat: float = Query(28.6139, description="Latitude"),
    lon: float = Query(77.2090, description="Longitude"),
    tz: float = Query(5.5, description="Timezone offset"),
    month_year: Optional[str] = Query(None, description="Target month & year (e.g. 'December 2026')"),
    name: str = Query("Native", description="Native's name"),
    place: str = Query("Location", description="Place name"),
    style: str = Query("north", description="Chart style ('north' or 'south')"),
    lang: str = Query("en", description="Language code ('en', 'hi')"),
    output_type: str = Query("pdf", description="Output type: 'pdf' (stream download) or 'json' (url & base64)"),
    branding: dict = Depends(resolve_request_pdf_branding),
):
    use_dob = dob or date or "15/08/1995"
    use_tob = time or tob or "12:00"
    pdf_bytes = generate_monthly_horoscope_pdf(
        dob=use_dob, tob=use_tob, lat=lat, lon=lon, tz=tz,
        month_year=month_year, name=name, place=place, style=style, lang=lang, branding=branding,
    )
    return _format_pdf_response(pdf_bytes, "monthly_horoscope", output_type, request=request)




