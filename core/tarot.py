"""
Tarot Divination Engine
Implements the 12 VedicAstroAPI Tarot endpoints + deck catalog & classic spreads:
1. /tarot/shuffle
2. /tarot/yes-no
3. /tarot/career-select
4. /tarot/love-triangle
5. /tarot/daily
6. /tarot/in-depth-love
7. /tarot/erotic-love
8. /tarot/made-for-each-other-or-not
9. /tarot/flirt-reading
10. /tarot/romantic-breakup
11. /tarot/business-breakup
12. /tarot/fortune-cookie
+ /tarot/cards (deck catalog)
+ /tarot/three-card (past, present, future)
+ /tarot/celtic-cross (10-card spread)
"""

import random
import hashlib
from datetime import datetime
from typing import Dict, Any, List, Optional, Union
from core.tarot_data import TAROT_DECK, CARD_BY_ID

def _draw_card(card_id: Optional[int] = None, allow_reversed: bool = True, seed: Optional[str] = None) -> Dict[str, Any]:
    """Draws a card from the deck with orientation and contextual properties."""
    rng = random.Random(seed) if seed else random.Random()
    
    if card_id is not None and card_id in CARD_BY_ID:
        raw_card = CARD_BY_ID[card_id]
    else:
        raw_card = rng.choice(TAROT_DECK)

    is_reversed = rng.choice([False, True]) if allow_reversed else False
    orientation = "Reversed" if is_reversed else "Upright"
    meaning_block = raw_card["reversed"] if is_reversed else raw_card["upright"]

    return {
        "card_id": raw_card["id"],
        "name": raw_card["name"],
        "suit": raw_card["suit"],
        "number": raw_card["number"],
        "element": raw_card["element"],
        "astrology": raw_card["astrology"],
        "orientation": orientation,
        "is_reversed": is_reversed,
        "keywords": meaning_block["keywords"],
        "general_meaning": meaning_block["general"],
        "love_meaning": meaning_block["love"],
        "career_meaning": meaning_block["career"],
        "yes_no": meaning_block["yes_no"],
        "image_url": raw_card["image_url"]
    }

def _draw_unique_cards(count: int, allow_reversed: bool = True, seed: Optional[str] = None) -> List[Dict[str, Any]]:
    """Draws N unique cards from the deck."""
    rng = random.Random(seed) if seed else random.Random()
    sampled_indices = rng.sample(range(len(TAROT_DECK)), min(count, len(TAROT_DECK)))
    drawn = []
    for idx in sampled_indices:
        card = TAROT_DECK[idx]
        is_reversed = rng.choice([False, True]) if allow_reversed else False
        orientation = "Reversed" if is_reversed else "Upright"
        meaning_block = card["reversed"] if is_reversed else card["upright"]
        drawn.append({
            "card_id": card["id"],
            "name": card["name"],
            "suit": card["suit"],
            "number": card["number"],
            "element": card["element"],
            "astrology": card["astrology"],
            "orientation": orientation,
            "is_reversed": is_reversed,
            "keywords": meaning_block["keywords"],
            "general_meaning": meaning_block["general"],
            "love_meaning": meaning_block["love"],
            "career_meaning": meaning_block["career"],
            "yes_no": meaning_block["yes_no"],
            "image_url": card["image_url"]
        })
    return drawn

# 1. Shuffle Deck
def tarot_shuffle() -> Dict[str, Any]:
    """Shuffles the 78-card deck and returns randomized order with session token."""
    shuffled = [c["id"] for c in TAROT_DECK]
    random.shuffle(shuffled)
    session_token = hashlib.md5(str(datetime.utcnow().timestamp()).encode()).hexdigest()[:16]
    return {
        "session_token": session_token,
        "total_cards": len(shuffled),
        "shuffled_order": shuffled,
        "bot_response": "The tarot deck has been purified and thoroughly shuffled. The energies are reset for a fresh reading."
    }

# 2. Yes / No
def tarot_yes_no(question: Optional[str] = None) -> Dict[str, Any]:
    """Single-card draw delivering definitive Yes/No/Maybe with confidence score."""
    card = _draw_card()
    ans = card["yes_no"]
    score_map = {"Yes": 85, "No": 15, "Maybe": 50}
    score = score_map.get(ans, 50)
    
    q_str = f" to your question '{question}'" if question else ""
    return {
        "question": question or "General Inquiry",
        "card": card,
        "answer": ans,
        "confidence_score": score,
        "bot_response": f"The cards reveal a clear '{ans}'{q_str} via {card['name']} ({card['orientation']}). {card['general_meaning']}"
    }

# 3. Career Select
def tarot_career_select() -> Dict[str, Any]:
    """3-card career choice layout: Option A, Option B, and Deciding Factor."""
    cards = _draw_unique_cards(3)
    c1, c2, c3 = cards[0], cards[1], cards[2]
    return {
        "spread_name": "Career Selection Spread",
        "option_a": {
            "position": "Option A / Current Trajectory",
            "card": c1,
            "interpretation": c1["career_meaning"]
        },
        "option_b": {
            "position": "Option B / Alternative Path",
            "card": c2,
            "interpretation": c2["career_meaning"]
        },
        "deciding_factor": {
            "position": "Key Deciding Factor & Strategic Advice",
            "card": c3,
            "interpretation": c3["general_meaning"]
        },
        "bot_response": f"Option A is defined by {c1['name']}, pointing to steady building, while Option B resonates with {c2['name']}. Your ultimate deciding factor lies in {c3['name']}: focus on where your highest personal integrity lies."
    }

# 4. Love Triangle
def tarot_love_triangle() -> Dict[str, Any]:
    """3-card spread exploring complex romantic dilemmas involving multiple connections."""
    cards = _draw_unique_cards(3)
    c1, c2, c3 = cards[0], cards[1], cards[2]
    return {
        "spread_name": "Love Triangle Reading",
        "your_energy": {
            "position": "Your Heart & Current Energy",
            "card": c1,
            "interpretation": c1["love_meaning"]
        },
        "second_party": {
            "position": "Person 2's Energy & Motivation",
            "card": c2,
            "interpretation": c2["love_meaning"]
        },
        "dynamic_outcome": {
            "position": "The Central Dilemma & Eventual Resolution",
            "card": c3,
            "interpretation": c3["love_meaning"]
        },
        "bot_response": f"Your emotional state reflects {c1['name']}, whereas the other party mirrors {c2['name']}. The connecting outcome is guided by {c3['name']}, urging honest emotional self-reflection."
    }

# 5. Daily Tarot
def tarot_daily(date: Optional[str] = None) -> Dict[str, Any]:
    """Daily card draw providing focus, challenge to avoid, and affirmation for the day."""
    target_date = date or datetime.utcnow().strftime("%d/%m/%Y")
    seed = f"daily_tarot_{target_date}"
    cards = _draw_unique_cards(3, seed=seed)
    main_card = cards[0]
    challenge_card = cards[1]
    blessing_card = cards[2]

    return {
        "date": target_date,
        "card_of_the_day": main_card,
        "daily_theme": main_card["general_meaning"],
        "challenge_to_avoid": {
            "card": challenge_card,
            "advice": f"Be mindful of {challenge_card['name']} ({challenge_card['orientation']}): {challenge_card['keywords'][0]}."
        },
        "daily_blessing": {
            "card": blessing_card,
            "message": f"Channel the strength of {blessing_card['name']}: {blessing_card['keywords'][0]}."
        },
        "bot_response": f"Your card of the day is {main_card['name']} ({main_card['orientation']}). Focus today on {main_card['keywords'][0]}, while guarding against {challenge_card['keywords'][0]}."
    }

# 6. In-Depth Love
def tarot_in_depth_love() -> Dict[str, Any]:
    """5-card in-depth romance analysis covering connection, desires, obstacles, and outcome."""
    cards = _draw_unique_cards(5)
    return {
        "spread_name": "In-Depth Love Reading",
        "your_feelings": {"position": "Your Core Emotions", "card": cards[0], "meaning": cards[0]["love_meaning"]},
        "partner_feelings": {"position": "Partner's Emotions & Viewpoint", "card": cards[1], "meaning": cards[1]["love_meaning"]},
        "relationship_foundation": {"position": "The Current Bond", "card": cards[2], "meaning": cards[2]["love_meaning"]},
        "hidden_challenge": {"position": "Hidden Obstacle or Fear", "card": cards[3], "meaning": cards[3]["love_meaning"]},
        "potential_future": {"position": "Long-Term Potential", "card": cards[4], "meaning": cards[4]["love_meaning"]},
        "bot_response": f"Your bond is anchored in {cards[2]['name']}. While {cards[3]['name']} presents a vulnerable obstacle to navigate, the overarching potential culminates in {cards[4]['name']}."
    }

# 7. Erotic Love
def tarot_erotic_love() -> Dict[str, Any]:
    """3-card passionate chemistry reading delving into intimacy, chemistry, and desires."""
    cards = _draw_unique_cards(3)
    c1, c2, c3 = cards[0], cards[1], cards[2]
    return {
        "spread_name": "Erotic Love & Intimacy Reading",
        "physical_chemistry": {
            "position": "Passionate Chemistry & Mutual Attraction",
            "card": c1,
            "interpretation": f"{c1['name']} highlights an intensity driven by {c1['keywords'][0]} and {c1['element']} energy."
        },
        "deepest_desires": {
            "position": "Inner Desires & Sensual Yearnings",
            "card": c2,
            "interpretation": f"{c2['name']} reveals desires centered around {c2['keywords'][0]} and emotional vulnerability."
        },
        "intimate_harmony": {
            "position": "Sensual Harmony & Connection Potential",
            "card": c3,
            "interpretation": f"{c3['name']} foretells deep harmony achieved through mutual trust and creative expression."
        },
        "bot_response": f"The spark between you is charged by {c1['name']}, craving the expressive depth of {c2['name']} and harmonizing into {c3['name']}."
    }

# 8. Made For Each Other Or Not
def tarot_made_for_each_other() -> Dict[str, Any]:
    """4-card soulmate compatibility evaluation with percentage score."""
    cards = _draw_unique_cards(4)
    c1, c2, c3, c4 = cards[0], cards[1], cards[2], cards[3]

    # Calculate compatibility score from card alignments
    score_base = 70
    if not c1["is_reversed"]: score_base += 8
    if not c2["is_reversed"]: score_base += 8
    if c3["is_reversed"]: score_base -= 6
    if not c4["is_reversed"]: score_base += 10
    final_score = max(35, min(98, score_base))

    verdict = "Highly Favorable Soul Connection" if final_score >= 75 else ("Growing Bond with Growth Areas" if final_score >= 60 else "Challenging Compatibility")

    return {
        "spread_name": "Made For Each Other Compatibility",
        "spiritual_resonance": {"position": "Spiritual Connection", "card": c1, "analysis": c1["love_meaning"]},
        "emotional_harmony": {"position": "Emotional Synergy", "card": c2, "analysis": c2["love_meaning"]},
        "potential_frictions": {"position": "Key Friction Point", "card": c3, "analysis": c3["love_meaning"]},
        "long_term_verdict": {"position": "Ultimate Outcome", "card": c4, "analysis": c4["love_meaning"]},
        "compatibility_score": final_score,
        "verdict": verdict,
        "bot_response": f"Your compatibility score is {final_score}% ({verdict}). Anchored by {c1['name']} and culminating in {c4['name']}."
    }

# 9. Flirt Reading
def tarot_flirt_reading() -> Dict[str, Any]:
    """3-card playful romance spread exploring the spark, their impression, and your best move."""
    cards = _draw_unique_cards(3)
    c1, c2, c3 = cards[0], cards[1], cards[2]
    return {
        "spread_name": "Flirt & Playful Romance Reading",
        "the_spark": {
            "position": "The Mutual Attraction & Spark",
            "card": c1,
            "interpretation": f"A playful spark sparked by {c1['keywords'][0]}."
        },
        "their_impression": {
            "position": "What They Find Alluring About You",
            "card": c2,
            "interpretation": f"They perceive you through the lens of {c2['name']}: {c2['keywords'][0]}."
        },
        "your_best_move": {
            "position": "Winning Next Move to Make a Move",
            "card": c3,
            "interpretation": f"Step forward with the energy of {c3['name']}: {c3['keywords'][0]}."
        },
        "bot_response": f"The attraction is ignited by {c1['name']}. They admire your {c2['keywords'][0]}, so your winning move is to be bold as {c3['name']} suggests!"
    }

# 10. Romantic Breakup
def tarot_romantic_breakup() -> Dict[str, Any]:
    """4-card healing spread after relationship endings."""
    cards = _draw_unique_cards(4)
    c1, c2, c3, c4 = cards[0], cards[1], cards[2], cards[3]
    return {
        "spread_name": "Romantic Breakup & Healing Reading",
        "why_it_ended": {"position": "The Underlying Reason for Separation", "card": c1, "insight": c1["general_meaning"]},
        "the_soul_lesson": {"position": "The Spiritual Lesson Learned", "card": c2, "insight": c2["general_meaning"]},
        "healing_action": {"position": "Your Most Restorative Healing Step", "card": c3, "insight": c3["general_meaning"]},
        "future_love_outlook": {"position": "Future Love Horizon", "card": c4, "insight": c4["love_meaning"]},
        "bot_response": f"The parting was precipitated by {c1['name']}, imparting the profound lesson of {c2['name']}. Prioritize healing with {c3['name']}; your love horizon is bright with {c4['name']}."
    }

# 11. Business Breakup
def tarot_business_breakup() -> Dict[str, Any]:
    """4-card partnership resolution spread for professional separation."""
    cards = _draw_unique_cards(4)
    c1, c2, c3, c4 = cards[0], cards[1], cards[2], cards[3]
    return {
        "spread_name": "Business Breakup & Partnership Resolution",
        "root_conflict": {"position": "Core Source of Partnership Friction", "card": c1, "insight": c1["career_meaning"]},
        "settlement_advice": {"position": "Financial & Asset Settlement Guidance", "card": c2, "insight": c2["career_meaning"]},
        "legal_reputation": {"position": "Protecting Reputation & Ethics", "card": c3, "insight": c3["general_meaning"]},
        "next_career_venture": {"position": "Your Next Autonomous Professional Phase", "card": c4, "insight": c4["career_meaning"]},
        "bot_response": f"The professional divergence centered around {c1['name']}. Approach asset resolution pragmatically as indicated by {c2['name']}, and step confidently into your next venture with {c4['name']}."
    }

# 12. Fortune Cookie
def tarot_fortune_cookie() -> Dict[str, Any]:
    """Fortune cookie oracle message paired with lucky card and numbers."""
    card = _draw_card()
    quotes = [
        "A smooth sea never made a skilled sailor; your current challenges are shaping your greatest triumph.",
        "An unexpected encounter this week will open doors that hard effort alone could not unseal.",
        "Listen to what is unspoken; the heart understands what the mind is still trying to justify.",
        "Your financial discipline today is quietly building tomorrow's generational freedom.",
        "Do not fear shedding an old habit; the universe only empties your hands to fill them with better treasures.",
        "A radiant breakthrough in your creative work will manifest sooner than you anticipate.",
        "Trust the timing of your life; delays are divine protections against misaligned paths."
    ]
    lucky_nums = sorted(random.sample(range(1, 100), 5))
    lucky_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    return {
        "message": random.choice(quotes),
        "lucky_card": card,
        "lucky_numbers": lucky_nums,
        "auspicious_day": random.choice(lucky_days),
        "fortune_cookie_wisdom": f"Your lucky card {card['name']} radiates {card['keywords'][0]}. Keep your gaze fixed on your highest ideals.",
        "bot_response": f"🥠 Fortune Cookie: '{random.choice(quotes)}' — Guided by {card['name']} ({card['orientation']})."
    }

# 13. Full Deck Catalog
def tarot_deck_catalog(suit: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns all 78 tarot cards or filtered by suit."""
    if suit:
        s_lower = suit.lower().strip()
        return [c for c in TAROT_DECK if s_lower in c["suit"].lower()]
    return TAROT_DECK

# 14. Classic Three-Card (Past, Present, Future)
def tarot_three_card() -> Dict[str, Any]:
    """Classic 3-card Past, Present, Future spread."""
    cards = _draw_unique_cards(3)
    return {
        "spread_name": "Three-Card Spread (Past, Present, Future)",
        "past": {"position": "Past Influences", "card": cards[0], "meaning": cards[0]["general_meaning"]},
        "present": {"position": "Current Situation", "card": cards[1], "meaning": cards[1]["general_meaning"]},
        "future": {"position": "Likely Future Outcome", "card": cards[2], "meaning": cards[2]["general_meaning"]},
        "bot_response": f"Your past is shaped by {cards[0]['name']}, leading into the present energy of {cards[1]['name']}, and evolving toward {cards[2]['name']}."
    }

# 15. Celtic Cross (10 Cards)
def tarot_celtic_cross() -> Dict[str, Any]:
    """Classic 10-card Celtic Cross spread."""
    cards = _draw_unique_cards(10)
    positions = [
        "1. Present Situation",
        "2. Immediate Challenge / Crossing Card",
        "3. Distant Past / Root Cause",
        "4. Recent Past",
        "5. Best Outcome / Crown",
        "6. Immediate Future",
        "7. Your Attitude & Self-Perception",
        "8. External Environment & Influences",
        "9. Hopes and Fears",
        "10. Ultimate Outcome"
    ]
    spread_data = {}
    for i, p in enumerate(positions):
        spread_data[f"card_{i+1}"] = {
            "position": p,
            "card": cards[i],
            "meaning": cards[i]["general_meaning"]
        }
    return {
        "spread_name": "Celtic Cross 10-Card Spread",
        "positions": spread_data,
        "bot_response": f"Your central situation is anchored in {cards[0]['name']}, crossed by {cards[1]['name']}. The ultimate resolution culminates in {cards[9]['name']} ({cards[9]['orientation']})."
    }
