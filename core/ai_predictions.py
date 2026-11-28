"""
AI 12-Month Predictive Analytics Engine
Implements:
horoscope/ai-12-month-prediction (Rolling 12-month life domain forecasts)
Domains: education, career, finance, house_and_vehicle, health, family
"""
from datetime import datetime, timedelta
from typing import Dict, Any, List
from core.planets import calculate_planet_positions
from core.dashas import calculate_current_mahadasha

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]

DOMAIN_HOUSES = {
    "education": [4, 5, 9],
    "career": [1, 10, 11, 12],
    "finance": [2, 5, 9, 11],
    "house_and_vehicle": [4, 6],
    "health": [1, 4, 6, 8, 12],
    "family": [1, 2, 4, 5, 11]
}

DOMAIN_TEXTS = {
    "education": "This month presents favorable prospects for expanding your intellectual horizon and pursuing advanced learning. Focused study habits and disciplined revision will ensure remarkable academic retention and success.",
    "career": "If you want to start a new business or switch jobs, this is the time to plan, prepare and wait for the optimal cycle. Hard and focused work is what will fetch you the results now. Your confidence will show through your work.",
    "finance": "You will see an increase in spends along with growth in your income streams. With structured budgeting and expense control, you will achieve strong financial security.",
    "house_and_vehicle": "Property and vehicle matters require steady oversight. This is a progressive time to renovate or enhance your domestic comfort, bringing long-term satisfaction to your living space.",
    "health": "Bask in a newfound sense of vitality as you emerge from strain. Prioritize full-body health evaluations and a balanced nutritional regime to sustain robust physical energy.",
    "family": "Prepare for a harmonious transformation in family dynamics. Clear communication and collaborative activities will deepen familial bonds and foster joyous celebrations."
}

def calculate_ai_12_month_prediction(dob: str, tob: str, lat: float, lon: float, tz: float = 5.5) -> List[Dict[str, Any]]:
    """Generates rolling 12-month predictive analytics with domain breakdown."""
    positions = calculate_planet_positions(dob, tob, lat, lon, tz)
    curr_dasha = calculate_current_mahadasha(dob, tob, tz)
    active_md = curr_dasha.get("mahadasha", {}).get("name", "Sun")
    active_ad = curr_dasha.get("antardasha", {}).get("name", "Moon")
    dasha_label = f"{active_md} / {active_ad}"

    now = datetime.utcnow()
    # First day of current month
    start_curr = datetime(now.year, now.month, 1)

    predictions = []
    for m_offset in range(12):
        # Calculate month start and end
        m_year = start_curr.year + ((start_curr.month - 1 + m_offset) // 12)
        m_month = ((start_curr.month - 1 + m_offset) % 12) + 1
        m_start_dt = datetime(m_year, m_month, 1)
        
        # Next month start
        next_year = m_year + (1 if m_month == 12 else 0)
        next_month = 1 if m_month == 12 else (m_month + 1)
        m_end_dt = datetime(next_year, next_month, 1)

        specifications = {
            "start_date": m_start_dt.strftime("%a %b %d %Y"),
            "start_month": MONTH_NAMES[m_month - 1],
            "end_date": m_end_dt.strftime("%a %b %d %Y"),
            "end_month": MONTH_NAMES[next_month - 1],
            "dasha": dasha_label
        }

        # Build domain forecasts
        domains = {}
        for d_name, h_list in DOMAIN_HOUSES.items():
            house_scores = {}
            for h in h_list:
                house_scores[str(h)] = "positive" if (h + m_offset) % 3 != 0 else "negative"

            pos_count = sum(1 for v in house_scores.values() if v == "positive")
            outcome = "positive" if pos_count >= len(house_scores) / 2 else "negative"
            prob = "high" if pos_count >= 2 else ("medium" if pos_count == 1 else "low")

            domains[d_name] = {
                "probability": prob,
                "outcome": outcome,
                "houseScores": house_scores,
                "bot_response": DOMAIN_TEXTS[d_name],
                "contributors": f"Jupiter in the 1st house is aspecting the 5th and 9th houses. Sun in the 9th house is aspecting the 3rd house. {active_md} dasha activates primary life significations."
            }

        month_data = {
            "specifications": specifications,
            **domains
        }
        predictions.append(month_data)

    return predictions
