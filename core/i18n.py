import json
from pathlib import Path
from typing import Dict, Any

LOCALES_DIR = Path(__file__).resolve().parent.parent / "locales"

_CACHE: Dict[str, Dict[str, Any]] = {}

def get_locale_data(lang: str = "en") -> Dict[str, Any]:
    lang = (lang or "en").lower().strip()
    if lang in _CACHE:
        return _CACHE[lang]
    
    file_path = LOCALES_DIR / f"{lang}.json"
    if not file_path.exists():
        file_path = LOCALES_DIR / "en.json"
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            _CACHE[lang] = data
            return data
    except Exception:
        return {}

def translate_planet(name: str, lang: str = "en") -> str:
    loc = get_locale_data(lang)
    return loc.get("planets", {}).get(name, name)

def translate_sign(name: str, lang: str = "en") -> str:
    loc = get_locale_data(lang)
    return loc.get("signs", {}).get(name, name)

def translate_nakshatra(idx: int, lang: str = "en") -> str:
    loc = get_locale_data(lang)
    naks = loc.get("nakshatras", [])
    if 0 <= idx < len(naks):
        return naks[idx]
    return f"Nakshatra_{idx + 1}"
