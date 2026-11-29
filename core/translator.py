"""
Universal Multi-Language Translation Engine with Persistent SQLite Cache
======================================================================
Standing Rule:
- Converts all human-readable text values in API responses to the requested `lang`.
- Keeps ALL JSON keys, numbers (int/float/numeric strings), dates, timestamps,
  hex color codes, URLs, and structural flags 100% intact.
"""

import re
import json
import sqlite3
import threading
import urllib.request
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

from core.i18n import get_locale_data

CACHE_DB_PATH = Path(__file__).resolve().parent.parent / "translations_cache.sqlite"
_DB_LOCK = threading.Lock()
_MEM_CACHE: Dict[Tuple[str, str], str] = {}

# Keys whose values must NEVER be translated (dates, timestamps, codes, URLs, IDs)
SKIP_KEYS: Set[str] = {
    "status", "lucky_color_code", "zodiac_id", "rasi_no", "house", "pada",
    "number", "score", "total_score", "full_score", "start", "end", "date",
    "dob", "tob", "boy_dob", "boy_tob", "girl_dob", "girl_tob",
    "url", "pdf_url", "report_url", "format", "svg", "week_number",
    "ayanamsa", "id", "planetId", "planet_id", "nakshatra_no",
    "amanta_start", "amanta_end", "purnimanta_start", "purnimanta_end",
    "next_full_moon", "next_new_moon", "sun_rise", "sun_set",
    "moon_rise", "moon_set", "rahukaal", "gulika", "yamakanta",
    "rahu_ketu_axis", "moon_phase", "start_time", "end_time",
    "muhurat_start", "muhurat_end", "start_date", "end_date",
    "birth_dasa_time", "current_dasa_time", "date_of_birth", "time_of_birth",
    "lat", "lon", "tz", "degree", "global_degree", "local_degree",
    "speed_radians_per_day", "full_degree", "norm_degree",
    "retro", "is_dosha_present", "is_anshik", "is_dosha_present_mars_from_lagna",
    "is_dosha_present_mars_from_moon", "manglik_by_mars", "manglik_by_saturn",
    "manglik_by_rahuketu", "is_sade_sati", "is_pitra_dosha_present",
    "is_kaalsarp_dosha_present", "lucky_number", "lucky_number_1", "lucky_number_2",
    "mukhi_for_disease_cure", "mukhi_for_money", "midheaven", "ascendant",
    "x-astro-engine", "x-engine-source"
}

# Patterns that identify pure numbers, dates, timestamps, hex codes, or URLs
_RE_PURE_NUM = re.compile(r"^[\d\s.,:%+\-/()°'\"\[\]]+$")
_RE_HEX = re.compile(r"^#[0-9a-fA-F]{3,8}$")
_RE_URL = re.compile(r"^(https?://|/|www\.)", re.IGNORECASE)
_RE_DATE_SLASH_DASH = re.compile(r"^\d{1,4}[-/]\d{1,2}[-/]\d{1,4}(\s+\d{1,2}:\d{2}(:\d{2})?(\s*[APMapm]{2})?)?$")
_RE_TIME_ONLY = re.compile(r"^\d{1,2}:\d{2}(:\d{2})?(\s*[APMapm]{2})?(\s+to\s+\d{1,2}:\d{2}(:\d{2})?(\s*[APMapm]{2})?)?$", re.IGNORECASE)
_RE_ENG_DATE = re.compile(
    r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2}\s+\d{4}(\s+\d{1,2}:\d{2}:\d{2}\s*[APMapm]{2})?$",
    re.IGNORECASE
)
_RE_SHORT_PLANET_CODE = re.compile(r"^(As|Su|Mo|Ma|Me|Ju|Ve|Sa|Ra|Ke|Ur|Ne|Pl)$")

# Unicode script ranges to avoid re-translating text already in the target script
_SCRIPT_RANGES: Dict[str, Tuple[int, int]] = {
    "hi": (0x0900, 0x097F),
    "mr": (0x0900, 0x097F),
    "bn": (0x0980, 0x09FF),
    "pa": (0x0A00, 0x0A7F),
    "gu": (0x0A80, 0x0AFF),
    "or": (0x0B00, 0x0B7F),
    "ta": (0x0B80, 0x0BFF),
    "te": (0x0C00, 0x0C7F),
    "kn": (0x0C80, 0x0CFF),
    "ml": (0x0D00, 0x0D7F),
    "ru": (0x0400, 0x04FF),
    "ja": (0x3040, 0x30FF),
}


def _init_db() -> None:
    with _DB_LOCK:
        conn = sqlite3.connect(str(CACHE_DB_PATH))
        try:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS translations ("
                "lang TEXT NOT NULL, "
                "src TEXT NOT NULL, "
                "dst TEXT NOT NULL, "
                "PRIMARY KEY (lang, src))"
            )
            conn.commit()
        finally:
            conn.close()


_init_db()


def _already_in_target_script(text: str, lang: str) -> bool:
    bounds = _SCRIPT_RANGES.get(lang)
    if not bounds:
        return False
    lo, hi = bounds
    for ch in text:
        if lo <= ord(ch) <= hi:
            return True
    return False


def _is_protected_string(text: str, lang: str) -> bool:
    s = text.strip()
    if not s or len(s) <= 1:
        return True
    if _RE_PURE_NUM.match(s):
        return True
    if _RE_HEX.match(s):
        return True
    if _RE_URL.match(s):
        return True
    if _RE_DATE_SLASH_DASH.match(s):
        return True
    if _RE_TIME_ONLY.match(s):
        return True
    if _RE_ENG_DATE.match(s):
        return True
    if _RE_SHORT_PLANET_CODE.match(s):
        return True
    if _already_in_target_script(s, lang):
        return True
    return False


def _lookup_locale_term(text: str, lang: str) -> str | None:
    """Fast 0ms lookup for core Vedic terms in locales/{lang}.json."""
    loc = get_locale_data(lang)
    if not loc:
        return None
    clean = text.strip()
    if clean in loc.get("planets", {}):
        return loc["planets"][clean]
    if clean in loc.get("signs", {}):
        return loc["signs"][clean]
    # Check lowercased sign match
    cap = clean.capitalize()
    if cap in loc.get("signs", {}):
        return loc["signs"][cap]
    if cap in loc.get("planets", {}):
        return loc["planets"][cap]
    return None


def _get_cached(lang: str, texts: List[str]) -> Dict[str, str]:
    found: Dict[str, str] = {}
    missing: List[str] = []
    for t in texts:
        k = (lang, t)
        if k in _MEM_CACHE:
            found[t] = _MEM_CACHE[k]
        else:
            missing.append(t)

    if not missing:
        return found

    with _DB_LOCK:
        conn = sqlite3.connect(str(CACHE_DB_PATH))
        try:
            placeholders = ",".join("?" for _ in missing)
            cur = conn.execute(
                f"SELECT src, dst FROM translations WHERE lang = ? AND src IN ({placeholders})",
                [lang] + missing,
            )
            for src, dst in cur.fetchall():
                found[src] = dst
                _MEM_CACHE[(lang, src)] = dst
        finally:
            conn.close()
    return found


def _save_cached(lang: str, pairs: Dict[str, str]) -> None:
    if not pairs:
        return
    for src, dst in pairs.items():
        _MEM_CACHE[(lang, src)] = dst
    with _DB_LOCK:
        conn = sqlite3.connect(str(CACHE_DB_PATH))
        try:
            conn.executemany(
                "INSERT OR REPLACE INTO translations (lang, src, dst) VALUES (?, ?, ?)",
                [(lang, src, dst) for src, dst in pairs.items()],
            )
            conn.commit()
        finally:
            conn.close()


def _translate_single_remote(text: str, lang: str) -> Tuple[str, str]:
    """Translates a single string via Google Translate endpoint while preserving numbers/dates."""
    try:
        url = (
            "https://translate.googleapis.com/translate_a/single"
            f"?client=gtx&sl=en&tl={urllib.parse.quote(lang)}&dt=t&q={urllib.parse.quote(text)}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        translated = "".join(seg[0] for seg in data[0] if seg and seg[0])
        return text, translated.strip() or text
    except Exception:
        return text, text


def translate_batch(texts: List[str], lang: str) -> Dict[str, str]:
    """Translates a list of unique strings using locale JSON -> SQLite cache -> concurrent remote."""
    if not texts:
        return {}

    result: Dict[str, str] = {}
    remaining: List[str] = []

    for t in texts:
        loc_hit = _lookup_locale_term(t, lang)
        if loc_hit and loc_hit != t:
            result[t] = loc_hit
        else:
            remaining.append(t)

    if not remaining:
        return result

    cached = _get_cached(lang, remaining)
    result.update(cached)
    to_fetch = [t for t in remaining if t not in cached]

    if to_fetch:
        fetched: Dict[str, str] = {}
        with ThreadPoolExecutor(max_workers=10) as pool:
            futures = [pool.submit(_translate_single_remote, t, lang) for t in to_fetch]
            for fut in as_completed(futures):
                src, dst = fut.result()
                fetched[src] = dst
        _save_cached(lang, fetched)
        result.update(fetched)

    return result


def _collect_strings(obj: Any, lang: str, out: Set[str], current_key: str = "") -> None:
    if current_key in SKIP_KEYS:
        return
    if isinstance(obj, str):
        if not _is_protected_string(obj, lang):
            out.add(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _collect_strings(v, lang, out, str(k))
    elif isinstance(obj, list):
        for item in obj:
            _collect_strings(item, lang, out, current_key)


def _apply_translations(obj: Any, trans_map: Dict[str, str], current_key: str = "") -> Any:
    if current_key in SKIP_KEYS:
        return obj
    if isinstance(obj, str):
        return trans_map.get(obj, obj)
    elif isinstance(obj, dict):
        return {k: _apply_translations(v, trans_map, str(k)) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_apply_translations(item, trans_map, current_key) for item in obj]
    return obj


def translate_payload(payload: Any, target_lang: str) -> Any:
    """
    Translates all natural-language text inside `payload` to `target_lang`,
    keeping all keys, numbers, dates, timestamps, URLs, and hex codes intact.
    """
    lang = (target_lang or "en").lower().strip()
    if lang in ("", "en", "english"):
        return payload

    unique_strings: Set[str] = set()
    _collect_strings(payload, lang, unique_strings)
    if not unique_strings:
        return payload

    trans_map = translate_batch(list(unique_strings), lang)
    return _apply_translations(payload, trans_map)
