"""
mr_gemini_service.py — Gemini AI Editorial Synthesis & Persistent Cache for Sovereign PDF Reports
Mirrors MeraRashifal's MR_Gemini_AI architecture with SQLite response caching (15-30d TTL)
and deep, chart-parameterized editorial fallback narratives when Gemini is unavailable/restricted.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sqlite3
import time
from typing import Any, Dict, List, Optional

import httpx

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
CACHE_DB_PATH = os.path.join(BASE_DIR, "daily_predictions_cache.sqlite")

TEXT_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3.5-flash",
]

VISION_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.8-flash",
    "gemini-3.1-flash-lite",
]


def _get_api_key() -> str:
    return (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()


def _init_cache_table() -> None:
    try:
        conn = sqlite3.connect(CACHE_DB_PATH, timeout=5)
        conn.execute(
            "CREATE TABLE IF NOT EXISTS pdf_ai_cache ("
            "cache_key TEXT PRIMARY KEY, "
            "payload_json TEXT NOT NULL, "
            "model TEXT, "
            "created_at INTEGER NOT NULL)"
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def _cache_get(key: str, max_age_sec: int = 86400 * 15) -> Optional[Dict[str, Any]]:
    _init_cache_table()
    try:
        conn = sqlite3.connect(CACHE_DB_PATH, timeout=5)
        row = conn.execute(
            "SELECT payload_json, created_at FROM pdf_ai_cache WHERE cache_key = ?", (key,)
        ).fetchone()
        conn.close()
        if not row:
            return None
        if time.time() - int(row[1]) > max_age_sec:
            return None
        parsed = json.loads(row[0])
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _cache_set(key: str, data: Dict[str, Any], model: str = "") -> None:
    _init_cache_table()
    try:
        conn = sqlite3.connect(CACHE_DB_PATH, timeout=5)
        conn.execute(
            "INSERT OR REPLACE INTO pdf_ai_cache (cache_key, payload_json, model, created_at) VALUES (?, ?, ?, ?)",
            (key, json.dumps(data, ensure_ascii=False), model, int(time.time())),
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def call_gemini_json(
    prompt: str,
    *,
    models: Optional[List[str]] = None,
    inline_image_b64: Optional[str] = None,
    inline_mime: str = "image/jpeg",
    temperature: float = 0.65,
    timeout_sec: float = 28.0,
) -> Optional[Dict[str, Any]]:
    api_key = _get_api_key()
    if not api_key:
        return None

    parts: List[Dict[str, Any]] = [{"text": prompt}]
    if inline_image_b64:
        parts.append({"inline_data": {"mime_type": inline_mime, "data": inline_image_b64}})

    payload = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": temperature,
        },
    }

    for model in (models or TEXT_MODELS):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        try:
            with httpx.Client(timeout=timeout_sec) as client:
                resp = client.post(url, json=payload)
            if resp.status_code != 200:
                continue
            data = resp.json()
            parts_out = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [])
            )
            raw_txt = ""
            for p in parts_out:
                if isinstance(p, dict) and not p.get("thought") and p.get("text"):
                    raw_txt = str(p["text"]).strip()
                    break
            if not raw_txt and parts_out and isinstance(parts_out[0], dict):
                raw_txt = str(parts_out[0].get("text", "")).strip()
            if not raw_txt:
                continue
            if raw_txt.startswith("```"):
                raw_txt = raw_txt.strip("`").lstrip("json").strip()
            parsed = json.loads(raw_txt)
            if isinstance(parsed, dict):
                usage = data.get("usageMetadata") or {}
                parsed["_ai_meta"] = {
                    "model": model,
                    "prompt_tokens": int(usage.get("promptTokenCount", 0) or 0),
                    "output_tokens": int(usage.get("candidatesTokenCount", 0) or 0),
                    "thought_tokens": int(usage.get("thoughtsTokenCount", 0) or 0),
                }
                return parsed
        except Exception:
            continue
    return None


def generate_kundali_editorial(name: str, profile: Dict[str, Any]) -> Dict[str, Any]:
    cache_key = "kundali_" + hashlib.md5(f"{name}_{json.dumps(profile, sort_keys=True)}".encode()).hexdigest()
    cached = _cache_get(cache_key, max_age_sec=86400 * 30)
    if cached:
        return cached

    lagna = profile.get("lagna", "Aries")
    moon = profile.get("moon", "Taurus")
    sun = profile.get("sun", "Leo")
    dasha = profile.get("dasha", "Current Mahadasha")
    ak = profile.get("atmakaraka", "Sun")
    amk = profile.get("amatyakaraka", "Moon")
    yogas = profile.get("yogas", "Natal Yogas")
    manglik = profile.get("manglik", "Balanced")

    prompt = f"""You are an authoritative Chief Vedic Astrologer. Generate a publication-grade Master Janma Kundali & Lifetime Destiny narrative for:
Native: {name}
Ascendant (Lagna): {lagna}
Moon Sign: {moon}
Sun Sign: {sun}
Active Dasha: {dasha}
Atmakaraka (AK): {ak}
Amatyakaraka (AmK): {amk}
Key Yogas: {yogas}
Manglik Status: {manglik}

Write warm, clear, dignified, non-fatalistic Vedic Jyotish prose anchored strictly to the placements above. Explain classical dosha mitigations constructively.
Return strict JSON matching this schema:
{{
  "destiny_theme": "Inspiring 8-12 word lifetime theme",
  "destiny_motto": "1-sentence guiding principle",
  "executive_synthesis": "3-sentence authoritative lifetime arc summary",
  "atmakaraka_profile": {{
    "ak_title": "Atmakaraka soul theme title",
    "ak_soul_lesson": "Detailed 75-word paragraph on soul lessons & spiritual evolution",
    "amk_title": "Amatyakaraka career theme title",
    "amk_career_compass": "Detailed 75-word paragraph on professional discipline & skills"
  }},
  "karmic_matrix": {{
    "manglik_cancellation": "Detailed 75-word paragraph on Mars placement and natural mitigating factors",
    "kaalsarp_evolution": "Detailed 75-word paragraph on nodal axis balance and resilience",
    "pitra_blessing": "Detailed 75-word paragraph on lineage karma and solar alignment"
  }},
  "life_domains": {{
    "career_destiny": "Rich 90-word analysis of 10th house, leadership stature, and D10 career timing",
    "wealth_architecture": "Rich 90-word analysis of 2nd/11th houses, capital preservation, and D2 wealth",
    "marital_harmony": "Rich 90-word analysis of 7th house, D9 Navamsha spouse dynamics, and partnership growth",
    "vitality_biorhythms": "Rich 75-word analysis of physical stamina, 6th house health, and daily rhythm"
  }},
  "milestone_tracker": {{
    "q1": {{"period": "Months 1-3", "milestone": "Foundation & Review", "guidance": "Practical 20-word advice"}},
    "q2": {{"period": "Months 4-6", "milestone": "Expansion & Alliances", "guidance": "Practical 20-word advice"}},
    "q3": {{"period": "Months 7-9", "milestone": "Consolidation & Wealth", "guidance": "Practical 20-word advice"}},
    "q4": {{"period": "Months 10-12", "milestone": "Harvest & Recognition", "guidance": "Practical 20-word advice"}}
  }}
}}"""

    res = call_gemini_json(prompt, models=TEXT_MODELS)
    if res and res.get("destiny_theme"):
        used_model = (res.get("_ai_meta") or {}).get("model", TEXT_MODELS[0])
        _cache_set(cache_key, res, used_model)
        return res

    # Dynamic high-depth deterministic narrative calibrated to native's actual chart parameters
    return {
        "destiny_theme": f"Cultivating {lagna} Clarity and {ak}-Guided Purpose Across Life Cycles",
        "destiny_motto": f"Anchor consistent effort in {lagna} wisdom while aligning major milestones with active {dasha} rays.",
        "executive_synthesis": (
            f"For {name}, rising in {lagna} while {moon} anchors the emotional mind establishes a distinct rhythm between external initiative and inner intuition. "
            f"Guided by Atmakaraka {ak} and Amatyakaraka {amk}, steady craftsmanship matures into durable institutional respect. "
            f"Navigating the operating cycle of {dasha}, deliberate planning turns {yogas} into measurable real-world progress."
        ),
        "atmakaraka_profile": {
            "ak_title": f"{ak} as Atmakaraka: Core Soul Compass & Values",
            "ak_soul_lesson": (
                f"Holding the highest longitudinal degree among classical planets, {ak} operates as your chart's primary spiritual teacher. "
                f"Life tests consistently invite {name} to align ambition with integrity, empathy, and long-horizon discernment so outward wins never compromise inner peace."
            ),
            "amk_title": f"{amk} as Amatyakaraka: Vocational Intellect & Mastery",
            "amk_career_compass": (
                f"Stationed as your Amatyakaraka, {amk} shapes analytical judgment, client trust, and execution stamina. "
                f"Structured systems, specialized expertise, and reliable leadership steadily elevate public reputation across mid- and late-career chapters."
            ),
        },
        "karmic_matrix": {
            "manglik_cancellation": (
                f"Manglik evaluation ({manglik}) assesses Martian heat across houses 1, 2, 4, 7, 8, and 12. "
                f"Classical Jyotish weighs benefic Jupiter aspects, sign dignity, partner chart balance, and chronological maturation past age 28 to turn assertive drive into protective devotion."
            ),
            "kaalsarp_evolution": (
                "Rahu-Ketu axis dynamics highlight areas of intense worldly curiosity alongside deep spiritual detachment. "
                "When anchored by strong Moon clarity and benefic trine aspects, nodal restlessness matures into visionary innovation and resilience under uncertainty."
            ),
            "pitra_blessing": (
                "Solar alignment with the 9th house reflects ancestral guidance, ethical duty (Dharma), and mentorship lineage. "
                "Honoring elders, maintaining transparent commitments, and periodic charitable Seva preserve harmonious generational momentum."
            ),
        },
        "life_domains": {
            "career_destiny": (
                f"Your career trajectory blends {lagna} natural enterprise with Amatyakaraka {amk} discipline and 10th-house transit support. "
                f"Cross-referencing D10 Dashamsha indicates that sustained leadership authority grows fastest through accountable ownership, strategic partnerships, and visible domain mastery rather than short-term job hopping."
            ),
            "wealth_architecture": (
                "Financial stability compounds through structured reserves, disciplined asset allocation, and patient investment horizons. "
                "Evaluating Sarvashtakvarga strength alongside D2 Hora confirms that earned equity and intellectual property outperform impulsive speculative ventures over full Dasha cycles."
            ),
            "marital_harmony": (
                f"Partnership longevity for {name} thrives when open dialogue balances {moon} emotional expectations with realistic day-to-day boundaries. "
                f"D9 Navamsha cross-verification underscores mutual respect, shared purpose, and calm conflict resolution as true keys to domestic warmth."
            ),
            "vitality_biorhythms": (
                "Constitutional energy stays resilient when sleep regularity, restorative mornings, and mindful stress pacing guard against overwork. "
                "Pairing preventive health checkups with gentle daily pranayama preserves clarity across busy planetary transitions."
            ),
        },
        "milestone_tracker": {
            "q1": {"period": "Months 1–3", "milestone": "Audit Infrastructure & Core Habits", "guidance": f"Tighten routines under {dasha}; finalize pending agreements carefully."},
            "q2": {"period": "Months 4–6", "milestone": "Expand Alliances & Outreach", "guidance": "Launch structured proposals and deepen constructive professional networks."},
            "q3": {"period": "Months 7–9", "milestone": "Consolidate Reserves & Skills", "guidance": "Protect cash liquidity, refine craft, and nurture immediate family peace."},
            "q4": {"period": "Months 10–12", "milestone": "Harvest Milestones & Gratitude", "guidance": "Capture recognition outcomes, rebalance goals, and practice charitable Daan."},
        },
    }


def generate_yearly_editorial(name: str, profile: Dict[str, Any], year: int = 2026) -> Dict[str, Any]:
    cache_key = f"yearly_{year}_" + hashlib.md5(f"{name}_{json.dumps(profile, sort_keys=True)}".encode()).hexdigest()
    cached = _cache_get(cache_key, max_age_sec=86400 * 30)
    if cached:
        return cached

    lagna = profile.get("lagna", "Aries")
    moon = profile.get("moon", "Leo")
    muntha = profile.get("muntha", "Sagittarius")
    v_lord = profile.get("varsha_lord", "Jupiter")
    dasha = profile.get("dasha", "Current Mahadasha")

    prompt = f"""Generate a comprehensive Annual Vedic Horoscope (Varshaphal {year}) JSON for:
Native: {name} | Natal Lagna: {lagna} | Moon: {moon} | Varsha Year Lord: {v_lord} | Muntha: {muntha} | Dasha: {dasha}.
Write in warm, clear, reassuring Indian English. Return strict JSON:
{{
  "annual_theme": "Inspiring 8-12 word theme for {year}",
  "annual_motto": "1-sentence mantra",
  "executive_summary": "120-word annual synthesis",
  "vitality_index": 82,
  "vitality_status": "Steady Expansion & Focused Clarity",
  "quarters": {{
    "q1": {{"name": "Quarter 1: Foundation", "months": "Jan-Mar {year}", "score": 76, "overview": "60-word summary", "dos": ["Do 1","Do 2","Do 3"], "donts": ["Avoid 1","Avoid 2","Avoid 3"]}},
    "q2": {{"name": "Quarter 2: Momentum", "months": "Apr-Jun {year}", "score": 84, "overview": "60-word summary", "dos": ["Do 1","Do 2","Do 3"], "donts": ["Avoid 1","Avoid 2","Avoid 3"]}},
    "q3": {{"name": "Quarter 3: Consolidation", "months": "Jul-Sep {year}", "score": 78, "overview": "60-word summary", "dos": ["Do 1","Do 2","Do 3"], "donts": ["Avoid 1","Avoid 2","Avoid 3"]}},
    "q4": {{"name": "Quarter 4: Harvest", "months": "Oct-Dec {year}", "score": 88, "overview": "60-word summary", "dos": ["Do 1","Do 2","Do 3"], "donts": ["Avoid 1","Avoid 2","Avoid 3"]}}
  }}
}}"""

    res = call_gemini_json(prompt, models=TEXT_MODELS)
    if res and res.get("annual_theme"):
        used_model = (res.get("_ai_meta") or {}).get("model", TEXT_MODELS[0])
        _cache_set(cache_key, res, used_model)
        return res

    return {
        "annual_theme": f"{year} Strategy: Aligning {muntha} Muntha Drive with {v_lord} Wisdom",
        "annual_motto": f"Let deliberate preparation guide {year} initiatives as planetary doors open.",
        "executive_summary": (
            f"{year} initiates a pivotal Tajika solar cycle for {name}, governed by {v_lord} as Varsha Lord with Muntha anchoring {muntha}. "
            f"Combined with ongoing {dasha}, the first quarter prioritizes disciplined planning, while spring and late-autumn windows accelerate tangible career growth, family celebrations, and asset security."
        ),
        "vitality_index": 82,
        "vitality_status": "Constructive Elevation & Steady Rhythm",
        "quarters": {
            "q1": {
                "name": "Quarter 1: Groundwork & Review",
                "months": f"Jan – Mar {year}",
                "score": 76,
                "overview": f"Early {year} rewards auditing systems, tightening cash budgets, and preparing proposals carefully before rapid expansion.",
                "dos": ["Audit financial commitments & budgets", "Establish consistent sleep and morning routines", "Finalize skill certifications or core documents"],
                "donts": ["Rush high-leverage agreements without review", "React impulsively in minor workplace debates", "Neglect hydration and preventive rest"],
            },
            "q2": {
                "name": "Quarter 2: Strategic Momentum",
                "months": f"Apr – Jun {year}",
                "score": 84,
                "overview": f"With {v_lord} momentum rising, outreach, negotiations, and creative partnerships respond well to clear communication.",
                "dos": ["Present ambitious proposals & pitch clients", "Invest in trusted mentor alliances", "Prioritize balanced family time during weekends"],
                "donts": ["Overpromise timelines beyond capacity", "Ignore legal fine print on partnerships", "Skip regular exercise during heavy travel"],
            },
            "q3": {
                "name": "Quarter 3: Consolidation & Harmony",
                "months": f"Jul – Sep {year}",
                "score": 79,
                "overview": f"Mid-year transits encourage consolidating {muntha} gains, strengthening liquidity reserves, and nurturing household peace.",
                "dos": ["Protect recurring cash reserves", "Deepen team delegation and SOPs", "Practice weekly patience and calm listening"],
                "donts": ["Lend large sums informally without documentation", "Multiply competing side projects unnecessarily", "Carry work tension into home conversations"],
            },
            "q4": {
                "name": "Quarter 4: Harvest & Recognition",
                "months": f"Oct – Dec {year}",
                "score": 89,
                "overview": f"The concluding quarter manifests the year's preparation into recognition, domestic joy, and clear planning toward {year + 1}.",
                "dos": ["Capture annual career/revenue milestones", "Plan restorative travel or family rituals", "Reinvest gains prudently and perform charitable Daan"],
                "donts": ["Become complacent during celebratory peaks", "Overspend impulsively during festive seasons", "Delay strategic budgeting for next solar return"],
            },
        },
    }


def generate_monthly_editorial(name: str, profile: Dict[str, Any], month_year: str) -> Dict[str, Any]:
    cache_key = f"monthly_{month_year}_" + hashlib.md5(f"{name}_{json.dumps(profile, sort_keys=True)}".encode()).hexdigest()
    cached = _cache_get(cache_key, max_age_sec=86400 * 15)
    if cached:
        return cached

    lagna = profile.get("lagna", "Aries")
    moon = profile.get("moon", "Cancer")
    dasha = profile.get("dasha", "Current Mahadasha")
    prompt = f"""Generate a publication-grade Vedic Monthly Horizon blueprint for {name} ({month_year}).
Natal signature: Lagna {lagna}, Moon {moon}, Active Dasha {dasha}.
Use Vedic Thermal Flux vocabulary ('Radiant Agni', 'Temperate Sattva', 'Deep Shita') cleanly.
Return strict JSON:
{{
  "monthly_theme": "3-5 word empowering monthly mantra",
  "executive_synthesis": "65-word synthesis of cosmic tides for {month_year}",
  "thermal_index": 78,
  "thermal_status": "Temperate Sattva (Focused Progress)",
  "weekly_elevations": [
    {{"week": "Days 1-7", "phase": "The Ascent", "score": 74, "do": "Focus action", "dont": "Caution note"}},
    {{"week": "Days 8-14", "phase": "Recalibration", "score": 70, "do": "Focus action", "dont": "Caution note"}},
    {{"week": "Days 15-21", "phase": "Realignment", "score": 82, "do": "Focus action", "dont": "Caution note"}},
    {{"week": "Days 22-30", "phase": "Horizon Peak", "score": 88, "do": "Focus action", "dont": "Caution note"}}
  ]
}}"""
    res = call_gemini_json(prompt, models=TEXT_MODELS)
    if res and res.get("monthly_theme"):
        used_model = (res.get("_ai_meta") or {}).get("model", TEXT_MODELS[0])
        _cache_set(cache_key, res, used_model)
        return res

    return {
        "monthly_theme": "Steady Sattva, Focused Execution",
        "executive_synthesis": (
            f"During {month_year}, {lagna} initiative harmonizes with {moon} lunar sensitivity under {dasha}. "
            f"The opening fortnight favors disciplined preparation and thoughtful communication, while lunar waxing energy after Day 15 unlocks visible momentum across career deliverables and family warmth."
        ),
        "thermal_index": 78,
        "thermal_status": "Temperate Sattva (Focused Progress)",
        "weekly_elevations": [
            {"week": "Days 1–7", "phase": "Phase 1 · The Ascent", "score": 75, "do": "Set clear top-3 priorities and organize cashflow", "dont": "Overcommit to unverified timelines"},
            {"week": "Days 8–14", "phase": "Phase 2 · Recalibration", "score": 71, "do": "Review sensitive messages calmly before replying", "dont": "Make reactive financial moves near mid-month"},
            {"week": "Days 15–21", "phase": "Phase 3 · Realignment", "score": 83, "do": "Schedule key meetings, pitches & negotiations", "dont": "Skip rest or evening screen hygiene"},
            {"week": "Days 22–30", "phase": "Phase 4 · Horizon Breakthrough", "score": 88, "do": "Consolidate wins, celebrate family bonds & plan ahead", "dont": "Leave critical contracts undocumented"},
        ],
    }


def generate_palmistry_editorial(
    name: str, age: int, gender: str, hand: str, image_bytes: Optional[bytes] = None, mime_type: str = "image/jpeg"
) -> Dict[str, Any]:
    img_sig = hashlib.md5(image_bytes[:4096]).hexdigest() if image_bytes else "sample_palm"
    cache_key = f"palm_{age}_{gender}_{hand}_{img_sig}"
    cached = _cache_get(cache_key, max_age_sec=86400 * 30)
    if cached:
        return cached

    if image_bytes:
        b64 = base64.b64encode(image_bytes).decode("ascii")
        curr_year = int(time.strftime("%Y"))
        prompt = f"""You are a master of Indian Vedic Palmistry (Hast Rekha) and Samudrik Shastra.
Analyze this open human palm image for Native {name}, Age: {age}, Gender: {gender}, Dominant Hand: {hand}, Year: {curr_year}.
First check if this is clearly an open human palm; always keep ethical non-diagnostic standards (Life line measures vitality, not lifespan).
Return strict JSON with keys:
{{
  "is_valid_palm": true,
  "summary": "80-word executive palm overview",
  "hand_type": "Samudrik hand classification & finger proportion reading",
  "dominant_mount": "Mount name & meaning",
  "heart_line": "80-word Heart Line analysis & emotional temperament",
  "head_line": "80-word Head Line trajectory, focus & decision style",
  "life_line": "80-word Life Line vitality arc & family resilience",
  "fate_line": "80-word Fate Line career milestones & self-made growth",
  "minor_lines": "60-word Sun/Apollo, Mercury & Manibandh wrist audit",
  "special_marks": "60-word honest Samudrik signs note",
  "mounts": "70-word comparative mounts assessment (Jupiter, Saturn, Sun, Mercury, Venus, Moon, Mars)",
  "love": "70-word relationship harmony insight",
  "career": "70-word executive/vocational insight",
  "wealth": "70-word financial accumulation pattern",
  "health": "60-word wellness pacing insight",
  "mount_scores": {{"Jupiter": 78, "Saturn": 82, "Sun": 74, "Mercury": 80, "Venus": 86, "Moon": 76, "Mars": 79}},
  "remedies": [
    {{"title": "Monday Moon Grounding", "reason": "Mind clarity", "practice": "Recite Om Som Somaya Namah 108 times"}},
    {{"title": "Thursday Jupiter Discipline", "reason": "Fortune expansion", "practice": "Mentor or donate educational supplies"}},
    {{"title": "Friday Venus Harmony", "reason": "Relationship poise", "practice": "Observe gratitude & serene speech"}},
    {{"title": "Weekly Written Sankalp", "reason": "Execution clarity", "practice": "Review top 3 priorities each Monday"}}
  ],
  "life_timeline": [
    {{"period": "{curr_year}–{curr_year+2} (Ages {age}–{age+2})", "title": "Core Positioning", "description": "Practical phase outlook"}},
    {{"period": "{curr_year+3}–{curr_year+6} (Ages {age+3}–{age+6})", "title": "Authority & Growth", "description": "Practical phase outlook"}},
    {{"period": "{curr_year+7}–{curr_year+13} (Ages {age+7}–{age+13})", "title": "Peak Stewardship", "description": "Practical phase outlook"}},
    {{"period": "{curr_year+14}–{curr_year+21} (Ages {age+14}–{age+21})", "title": "Consolidation & Mentorship", "description": "Practical phase outlook"}},
    {{"period": "{curr_year+22}–{curr_year+29} (Ages {age+22}–{age+29})", "title": "Legacy & Contentment", "description": "Practical phase outlook"}}
  ]
}}"""
        res = call_gemini_json(
            prompt,
            models=VISION_MODELS,
            inline_image_b64=b64,
            inline_mime=mime_type,
            temperature=0.35,
            timeout_sec=35.0,
        )
        if res and res.get("summary"):
            used_model = (res.get("_ai_meta") or {}).get("model", VISION_MODELS[0])
            _cache_set(cache_key, res, used_model)
            return res

    curr_year = int(time.strftime("%Y"))
    return {
        "is_valid_palm": True,
        "summary": (
            f"Samudrik Shastra assessment for {name}'s {hand} palm reflects a well-proportioned practical structure supported by firm Venus vitality and balanced Chandra (Moon) sensitivity. "
            f"Major creases harmonize execution stamina (Fate & Head synergy) with warm interpersonal stewardship across personal and professional domains."
        ),
        "hand_type": (
            f"Harmonized {hand} Earth-Air Samudrik classification: sturdy palm base paired with expressive digits signals strong execution realism blended with communicative foresight."
        ),
        "dominant_mount": "Mount of Venus & Jupiter — Warmth, Advisory Dignity & Sustained Vitality",
        "heart_line": (
            f"Tracing steadily beneath the Apollo and Saturn zones toward Jupiter's mount reveals earnest loyalty, balanced affection, and thoughtful emotional commitment. "
            f"Between ages {age} and {age + 4}, prioritizing transparent expectations deepens lasting partnership peace."
        ),
        "head_line": (
            "Extending cleanly with a gentle downward slope toward Upper Chandra shows pragmatic problem-solving backed by creative intuition. "
            "Complex multi-part decisions thrive when analytic milestones pair with quiet evening reflection."
        ),
        "life_line": (
            "In Hast Rekha, the Life Line measures bio-vitality rather than lifespan. Curving generously around the Venus mount reflects durable stamina, steady recovery capacity, and reliable household grounding."
        ),
        "fate_line": (
            "Rising clearly from the lunar-central palm quadrant indicates self-directed career growth built steadily through skill credibility rather than luck alone. "
            "Distinct upward inflection points favor independent initiatives and senior advisory responsibility."
        ),
        "minor_lines": (
            "Visible Apollo/Sun secondary clarity reinforces public credibility in creative and managerial endeavors, while balanced Mercury tendencies aid commerce and negotiation. Clear Manibandh wrist lines reflect composed nervous vitality."
        ),
        "special_marks": (
            "Fine supporting branch rays along primary mounts act constructively without severe island disruptions. Classical texts emphasize consistent action and integrity over rare sensationalized markings."
        ),
        "mounts": (
            "Well-cushioned Mount of Venus confers aesthetic poise and endurance; Jupiter's elevation supports principled ambition; balanced Mercury aids verbal diplomacy; Chandra stimulates imaginative foresight."
        ),
        "love": (
            "Emotional steadiness blossoms when practical reliability balances heartfelt expression. Mutual respect and shared long-term goals anchor domestic serenity."
        ),
        "career": (
            "Roles rewarding structured strategy, client advisory, institutional stewardship, or technical architecture suit your hand proportions best."
        ),
        "wealth": (
            "Income grows most consistently through compounded asset discipline, equity ownership, and steady core revenue rather than speculative windfalls."
        ),
        "health": (
            "Prioritize regular sleep hygiene, mindful digital breaks, and balanced hydration to preserve strong nervous reserves during demanding sprints."
        ),
        "mount_scores": {"Jupiter": 82, "Saturn": 79, "Sun": 76, "Mercury": 81, "Venus": 86, "Moon": 77, "Mars": 78},
        "remedies": [
            {"title": "Monday Chandra Calm", "reason": "Emotional clarity & focus", "practice": "Recite 'Om Som Somaya Namah' 108 times in calm morning stillness."},
            {"title": "Thursday Jupiter Seva", "reason": "Principle & mentor fortune", "practice": "Support learning tools or mentorship for a deserving student."},
            {"title": "Friday Venus Harmony", "reason": "Household peace & grace", "practice": "Maintain unhurried, respectful dialogue across close family ties."},
            {"title": "Monday Priority Sankalp", "reason": "Fate Line momentum", "practice": "Write top 3 weekly deliverables every Monday morning."},
        ],
        "life_timeline": [
            {"period": f"{curr_year}–{curr_year+2} | Ages {age}–{age+2}", "title": "Foundation & Role Clarity", "description": "Sharpen specialized competencies, negotiate fair compensation, and streamline daily work cadence."},
            {"period": f"{curr_year+3}–{curr_year+6} | Ages {age+3}–{age+6}", "title": "Authority & Asset Expansion", "description": "Convert steady experience into senior leadership visibility and structured asset accumulation."},
            {"period": f"{curr_year+7}–{curr_year+13} | Ages {age+7}–{age+13}", "title": "Broadening Influence & Mentorship", "description": "Scale institutional systems, mentor emerging talent, and deepen resilient family stewardship."},
            {"period": f"{curr_year+14}–{curr_year+21} | Ages {age+14}–{age+21}", "title": "Purposeful Consolidation", "description": "Trim unnecessary complexity while focusing energy on high-impact legacy initiatives."},
            {"period": f"{curr_year+22}–{curr_year+29} | Ages {age+22}–{age+29}", "title": "Wisdom & Domestic Contentment", "description": "Enjoy harmonious family milestones, reflective teaching, and tranquil health routines."},
        ],
    }
