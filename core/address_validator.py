"""
address_validator.py — Global Country, State/Province/UT Catalog & Postal/PIN/ZIP Validation
powered by Google's libaddressinput (google-i18n-address) and ISO 3166-2 (pycountry).
"""
from __future__ import annotations

import glob
import os
import re
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

import i18naddress
import pycountry

# Priority countries shown at the top of dropdowns; remaining countries sorted alphabetically
_PRIORITY_COUNTRIES = [
    "IN", "US", "GB", "AE", "SG", "AU", "CA", "DE", "FR", "SA", "QA", "OM", "KW", "BH", "MY", "NP", "BD", "LK",
]

_NAME_OVERRIDES = {
    "US": "United States",
    "GB": "United Kingdom",
    "AE": "United Arab Emirates",
    "KR": "South Korea",
    "KP": "North Korea",
    "RU": "Russia",
    "TW": "Taiwan",
    "VN": "Vietnam",
    "IR": "Iran",
    "TZ": "Tanzania",
    "VE": "Venezuela",
    "BO": "Bolivia",
    "MD": "Moldova",
}

_AREA_LABELS = {
    "state": "State",
    "province": "Province",
    "emirate": "Emirate",
    "prefecture": "Prefecture",
    "county": "County",
    "parish": "Parish",
    "department": "Department",
    "district": "District",
    "island": "Island",
    "area": "Region / State",
    "do_si": "Province / City",
    "oblast": "Oblast / Region",
}

_POSTAL_LABELS = {
    "pin": "PIN Code",
    "zip": "ZIP Code",
    "postal": "Postal Code",
    "eircode": "Eircode",
}


def _is_latin(text: str) -> bool:
    """True when text contains Latin letters (allowing accents) rather than non-Latin scripts."""
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return True
    latin_count = sum(1 for ch in letters if ord(ch) <= 0x024F)
    return latin_count >= (len(letters) / 2)


def _country_name(iso: str) -> str:
    if iso in _NAME_OVERRIDES:
        return _NAME_OVERRIDES[iso]
    c = pycountry.countries.get(alpha_2=iso)
    if c:
        return getattr(c, "common_name", None) or c.name
    try:
        r = i18naddress.get_validation_rules({"country_code": iso})
        if r.country_name:
            return r.country_name.title()
    except Exception:
        pass
    return iso


@lru_cache(maxsize=1)
def _all_supported_isos() -> List[str]:
    data_dir = os.path.join(os.path.dirname(i18naddress.__file__), "data")
    i18n_codes = {
        os.path.basename(p)[:-5].upper()
        for p in glob.glob(os.path.join(data_dir, "*.json"))
        if len(os.path.basename(p)) == 7 and os.path.basename(p) != "zz.json"
    }
    iso_codes = {c.alpha_2 for c in pycountry.countries}
    # Use intersection + known i18n territories that have pycountry entries
    valid = sorted(i18n_codes & iso_codes)
    priority_rank = {code: idx for idx, code in enumerate(_PRIORITY_COUNTRIES)}
    valid.sort(key=lambda c: (0 if c in priority_rank else 1, priority_rank.get(c, 9999), _country_name(c)))
    return valid


@lru_cache(maxsize=1)
def list_address_countries() -> List[Dict[str, str]]:
    """Return sorted list of countries with ISO code and human-readable English name."""
    return [{"iso": cc, "name": _country_name(cc)} for cc in _all_supported_isos()]


@lru_cache(maxsize=256)
def get_country_address_rules(country_iso: str) -> Dict[str, Any]:
    """Return maintained state/region choices and postal/PIN/ZIP validation rules for a country."""
    cc = (country_iso or "IN").strip().upper()
    if cc not in _all_supported_isos():
        raise ValueError(f"Unsupported country code '{country_iso}'.")

    rules = i18naddress.get_validation_rules({"country_code": cc})
    c_name = _country_name(cc)

    states: List[Dict[str, str]] = []
    state_source = "none"

    if rules.country_area_choices:
        state_source = "i18n"
        # Google i18n_address returns bilingual duplicates for several regions;
        # deduplicate to clean Latin-script display labels mapped to valid i18n keys.
        by_key: Dict[str, str] = {}
        seen_names: set[str] = set()
        for key, label in rules.country_area_choices:
            k_clean = (key or "").strip()
            l_clean = (label or k_clean).strip()
            if not k_clean:
                continue
            if k_clean not in by_key:
                by_key[k_clean] = l_clean
            else:
                if _is_latin(l_clean) and not _is_latin(by_key[k_clean]):
                    by_key[k_clean] = l_clean

        for k_clean, l_clean in by_key.items():
            # Skip redundant alternate entries whose label is non-Latin (e.g., extra IN Devanagari alias keys)
            if not _is_latin(l_clean) and len(by_key) > 1:
                continue
            # Clean redundant prefix on US Armed Forces / similar while keeping display clear
            norm_name = l_clean.lower()
            if norm_name in seen_names:
                continue
            seen_names.add(norm_name)
            states.append({"code": k_clean, "name": l_clean})

        states.sort(key=lambda s: s["name"])
    else:
        subs = [s for s in (pycountry.subdivisions.get(country_code=cc) or []) if not s.parent_code]
        if subs:
            state_source = "iso3166_2"
            seen_names = set()
            for s in subs:
                # Strip optional "[Local Alias]" suffix for clean dropdown display
                disp = re.sub(r"\s*\[[^\]]+\]", "", s.name or "").strip() or s.code
                if disp.lower() in seen_names:
                    continue
                seen_names.add(disp.lower())
                states.append({"code": s.code, "name": disp})
            states.sort(key=lambda s: s["name"])

    if cc == "IN":
        state_label = "State / Union Territory"
    else:
        state_label = _AREA_LABELS.get(rules.country_area_type, "State / Province / Region")

    postal_label = _POSTAL_LABELS.get(rules.postal_code_type, "Postal Code")
    postal_required = "postal_code" in rules.required_fields
    postal_applicable = postal_required or bool(rules.postal_code_matchers)
    examples = list(rules.postal_code_examples[:2]) if rules.postal_code_examples else []

    if not postal_applicable:
        postal_hint = f"Not applicable / Optional for {c_name}."
    elif postal_required:
        ex_txt = f" (e.g., {', '.join(examples)})" if examples else ""
        postal_hint = f"Required {postal_label} for {c_name}{ex_txt}."
    else:
        ex_txt = f" (e.g., {', '.join(examples)})" if examples else ""
        postal_hint = f"Optional {postal_label} for {c_name}{ex_txt}."

    return {
        "country_iso": cc,
        "country_name": c_name,
        "state_label": state_label,
        "state_required": len(states) > 0,
        "state_source": state_source,
        "states": states,
        "postal_label": postal_label,
        "postal_required": postal_required,
        "postal_applicable": postal_applicable,
        "postal_examples": examples,
        "postal_hint": postal_hint,
        "city_required": "city" in rules.required_fields,
    }


def _match_state(states: List[Dict[str, str]], raw_state: str) -> Optional[Dict[str, str]]:
    val = (raw_state or "").strip()
    if not val:
        return None
    low = val.lower()
    for st in states:
        if st["code"].lower() == low or st["name"].lower() == low:
            return st
    # Also tolerate ampersand vs "and" in Indian UT names like Andaman & Nicobar
    alt = low.replace("&", "and")
    for st in states:
        if st["code"].lower().replace("&", "and") == alt or st["name"].lower().replace("&", "and") == alt:
            return st
    return None


def validate_billing_address_fields(
    *,
    country_iso: str,
    state: str = "",
    postal_code: str = "",
    city: str = "",
    street_address: str = "",
    require_street: bool = False,
) -> Dict[str, Any]:
    """
    Validate billing country, associated state/province/UT, and PIN/ZIP/postal code
    against maintained per-country rules and state-level PIN/ZIP prefix rules.
    Raises ValueError with clear user-facing guidance on mismatch or invalid format.
    """
    info = get_country_address_rules(country_iso)
    cc = info["country_iso"]
    c_name = info["country_name"]
    states = info["states"]

    matched_state = _match_state(states, state)
    if info["state_required"] and not (state or "").strip():
        raise ValueError(f"Please select a valid {info['state_label']} for {c_name}.")
    if states and (state or "").strip() and not matched_state:
        raise ValueError(f"'{state.strip()}' is not a valid {info['state_label']} for {c_name}.")

    state_code = matched_state["code"] if matched_state else (state or "").strip()
    state_name = matched_state["name"] if matched_state else (state or "").strip()

    raw_postal = (postal_code or "").strip()
    # Collapse excess spaces and uppercase alphanumeric postcodes (e.g. UK, Canada)
    postal_norm = re.sub(r"\s+", " ", raw_postal).upper()
    if postal_norm and re.fullmatch(r"[\d\s\-]+", postal_norm) and cc in {"IN", "SG", "DE", "FR", "AU", "MY", "NP", "BD", "LK", "SA"}:
        # Remove casual spaces inside pure-digit PINs (e.g. "110 001" -> "110001")
        postal_norm = re.sub(r"\s+", "", postal_norm)

    postal_label = info["postal_label"]
    if info["postal_required"] and not postal_norm:
        ex = f" (e.g., {info['postal_examples'][0]})" if info["postal_examples"] else ""
        raise ValueError(f"{postal_label} is required for {c_name}{ex}.")

    if postal_norm:
        query_addr: Dict[str, str] = {"country_code": cc}
        if info["state_source"] == "i18n" and state_code:
            query_addr["country_area"] = state_code
        rules = i18naddress.get_validation_rules(query_addr)

        if not info["postal_applicable"] and not rules.postal_code_matchers:
            # Country does not enforce postal codes (e.g. UAE); keep cleaned value only if alphanumeric <= 16
            if len(postal_norm) > 16 or not re.fullmatch(r"[A-Z0-9 \-]+", postal_norm):
                raise ValueError(f"Invalid {postal_label} format.")
        elif rules.postal_code_matchers:
            base_pat = rules.postal_code_matchers[0].pattern
            anchored = re.compile(rf"^(?:{base_pat.lstrip('^').rstrip('$')})$")
            ex = f" (e.g., {', '.join(info['postal_examples'][:2])})" if info["postal_examples"] else ""
            if not anchored.match(postal_norm):
                raise ValueError(f"Invalid {postal_label} '{postal_norm}' for {c_name}{ex}.")

            # Additional state-level prefix validation (e.g. India PIN prefixes / US ZIP ranges)
            for state_matcher in rules.postal_code_matchers[1:]:
                if not state_matcher.match(postal_norm):
                    # Try state-level examples if Google defines them
                    state_ex = ""
                    if rules.postal_code_examples:
                        state_ex = f" (e.g., {rules.postal_code_examples[0]})"
                    raise ValueError(
                        f"{postal_label} '{postal_norm}' does not match {state_name} ({c_name}){state_ex}."
                    )

    street_clean = (street_address or "").strip()
    if require_street and not street_clean:
        raise ValueError("Please enter your street / billing address.")

    city_clean = (city or "").strip()
    parts = [p for p in [street_clean, city_clean] if p]
    region_parts = [p for p in [state_name, postal_norm] if p]
    if region_parts:
        parts.append(" - ".join(region_parts) if len(region_parts) == 2 else region_parts[0])
    parts.append(c_name)
    formatted_full = ", ".join(parts)

    return {
        "country_iso": cc,
        "country_name": c_name,
        "state_code": state_code,
        "state_name": state_name,
        "postal_code": postal_norm,
        "postal_label": postal_label,
        "city": city_clean,
        "street_address": street_clean,
        "formatted_address": formatted_full,
    }
