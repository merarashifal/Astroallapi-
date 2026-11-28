from datetime import datetime, timedelta
from core.ephemeris import parse_date_time
from core.panchang import calculate_panchang

def calculate_monthly_panchang(date: str, lat: float, lon: float, tz: float = 5.5, lang: str = "en"):
    """
    Computes a 31-day rolling calendar of detailed Hindu Panchang data starting from input date.
    Matches VedicAstroAPI 1:1.
    """
    year, month, day, _, _, _ = parse_date_time(date, "12:00")
    start_dt = datetime(year, month, day)

    monthly_list = []
    for i in range(31):
        curr_dt = start_dt + timedelta(days=i)
        d_str = curr_dt.strftime("%d/%m/%Y")
        p_resp = calculate_panchang(d_str, "12:00", lat, lon, tz, lang)["response"]

        
        # Format monthly item matching VedicAstroAPI's monthly_panchang entry
        t_raw = p_resp.get("tithi", {})
        k_raw = p_resp.get("karana", {})
        monthly_item = {
            "day": p_resp.get("day", {}),
            "tithi": {
                "name": t_raw.get("name"),
                "number": t_raw.get("number"),
                "start": t_raw.get("start"),
                "end": t_raw.get("end")
            },
            "nakshatra": {
                "name": p_resp.get("nakshatra", {}).get("name"),
                "number": p_resp.get("nakshatra", {}).get("number"),
                "start": p_resp.get("nakshatra", {}).get("start"),
                "end": p_resp.get("nakshatra", {}).get("end")
            },
            "karana": {
                "name": k_raw.get("name"),
                "number": k_raw.get("number"),
                "start": k_raw.get("start"),
                "end": k_raw.get("end")
            },
            "yoga": {
                "name": p_resp.get("yoga", {}).get("name"),
                "number": p_resp.get("yoga", {}).get("number"),
                "start": p_resp.get("yoga", {}).get("start"),
                "end": p_resp.get("yoga", {}).get("end")
            },
            "rasi": p_resp.get("rasi", {}).get("name", "Aries") if isinstance(p_resp.get("rasi"), dict) else p_resp.get("rasi", "Aries"),
            "advanced_details": {
                "sun_rise": p_resp.get("advanced_details", {}).get("sun_rise", ""),
                "sun_set": p_resp.get("advanced_details", {}).get("sun_set", ""),
                "purnimata_date": t_raw.get("number", 1)
            },
            "rahukaal": p_resp.get("rahukaal", ""),
            "gulika": p_resp.get("gulika", ""),
            "yamakanta": p_resp.get("yamakanta", ""),
            "date": p_resp.get("date", "")
        }
        monthly_list.append(monthly_item)

    return {
        "status": 200,
        "response": monthly_list
    }
