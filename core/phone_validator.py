"""
phone_validator.py — Global Country Code Catalog & Mobile Number Validation
powered by Google's libphonenumber (phonenumbers).
Supports all ~245 ISO countries/territories with exact length, prefix,
and mobile-type verification, plus E.164 normalization.
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Any, Dict, List, Optional

import phonenumbers
import pytz
from phonenumbers import (
    NumberParseException,
    PhoneMetadata,
    PhoneNumberFormat,
    PhoneNumberType,
    ValidationResult,
)

# Priority order for top dropdown countries; remaining countries follow alphabetically
_PRIORITY_REGIONS = [
    "IN", "US", "GB", "AE", "SG", "AU", "CA", "DE", "FR", "SA", "QA", "OM", "KW", "BH", "MY", "NP", "BD", "LK",
]

# Readable name overrides where pytz uses abbreviated strings
_NAME_OVERRIDES = {
    "GB": "United Kingdom",
    "US": "United States",
    "AE": "United Arab Emirates",
    "KR": "South Korea",
    "RU": "Russia",
    "TW": "Taiwan",
    "VN": "Vietnam",
}

_ALLOWED_MOBILE_TYPES = {
    PhoneNumberType.MOBILE,
    PhoneNumberType.FIXED_LINE_OR_MOBILE,
    PhoneNumberType.PERSONAL_NUMBER,
}


def _country_name(iso: str) -> str:
    if iso in _NAME_OVERRIDES:
        return _NAME_OVERRIDES[iso]
    return pytz.country_names.get(iso) or iso


@lru_cache(maxsize=1)
def list_phone_countries() -> List[Dict[str, Any]]:
    """Return metadata for all supported countries with dial code, example format, and valid digit lengths."""
    items: List[Dict[str, Any]] = []
    for iso in phonenumbers.SUPPORTED_REGIONS:
        cc = phonenumbers.country_code_for_region(iso)
        if not cc:
            continue
        meta = PhoneMetadata.metadata_for_region(iso)
        lengths: List[int] = []
        if meta and meta.mobile and meta.mobile.possible_length:
            lengths = [int(x) for x in meta.mobile.possible_length if int(x) > 0]
        elif meta and meta.general_desc and meta.general_desc.possible_length:
            lengths = [int(x) for x in meta.general_desc.possible_length if int(x) > 0]

        min_len = min(lengths) if lengths else 6
        max_len = max(lengths) if lengths else 15

        ex_num = phonenumbers.example_number_for_type(iso, PhoneNumberType.MOBILE) or phonenumbers.example_number(iso)
        example = phonenumbers.format_number(ex_num, PhoneNumberFormat.NATIONAL) if ex_num else ""

        items.append(
            {
                "iso": iso,
                "name": _country_name(iso),
                "dial_code": f"+{cc}",
                "cc": cc,
                "min_len": min_len,
                "max_len": max_len,
                "lengths": sorted(set(lengths)) if lengths else [],
                "example": example,
            }
        )

    priority_rank = {iso: idx for idx, iso in enumerate(_PRIORITY_REGIONS)}
    items.sort(key=lambda r: (0 if r["iso"] in priority_rank else 1, priority_rank.get(r["iso"], 9999), r["name"]))
    return items


@lru_cache(maxsize=1)
def _countries_by_iso() -> Dict[str, Dict[str, Any]]:
    return {c["iso"]: c for c in list_phone_countries()}


def _resolve_region(country_iso: str, dial_code: str = "") -> str:
    iso = (country_iso or "").strip().upper()
    by_iso = _countries_by_iso()
    if iso in by_iso:
        return iso
    dc = re.sub(r"[^\d]", "", dial_code or "")
    if dc:
        cc_int = int(dc)
        regions = phonenumbers.region_codes_for_country_code(cc_int)
        if regions:
            return regions[0]
    return "IN"


def validate_mobile_number(
    raw_number: str,
    country_iso: str = "IN",
    dial_code: str = "",
) -> Dict[str, Any]:
    """
    Validate a mobile number against the selected country's exact libphonenumber rules
    (digit lengths, mobile prefixes, and number type). Raises ValueError with clear user-facing
    guidance if invalid; returns normalized E.164 and display details if valid.
    """
    raw = (raw_number or "").strip()
    if not raw:
        raise ValueError("Mobile number is required for billing.")

    # Reject letters or unexpected symbols
    if re.search(r"[^0-9+\-\s().]", raw):
        raise ValueError("Mobile number may only contain digits, spaces, hyphens, or leading '+'.")

    digits_only = re.sub(r"\D", "", raw)
    if not digits_only:
        raise ValueError("Please enter a valid mobile number.")

    iso = _resolve_region(country_iso, dial_code)
    meta_info = _countries_by_iso().get(iso, {"name": iso, "dial_code": "+91", "min_len": 10, "max_len": 10, "example": ""})
    c_name = meta_info["name"]
    c_dial = meta_info["dial_code"]
    min_len = meta_info["min_len"]
    max_len = meta_info["max_len"]
    len_hint = f"{min_len} digits" if min_len == max_len else f"{min_len}-{max_len} digits"

    # If the user typed a number starting with '+' manually, parse with international prefix,
    # otherwise parse relative to the chosen country_iso
    try:
        parsed = phonenumbers.parse(raw, None if raw.startswith("+") else iso)
    except NumberParseException as exc:
        raise ValueError(f"Invalid mobile number for {c_name} ({c_dial}): {exc}.")

    # Ensure manual '+' input matches the chosen country code when both are specified
    if raw.startswith("+") and parsed.country_code and f"+{parsed.country_code}" != c_dial:
        # Allow shared-dial regions like US/CA (+1) or AU/CX (+61) as long as country_code matches c_dial
        raise ValueError(
            f"Number country code +{parsed.country_code} does not match selected country {c_name} ({c_dial})."
        )

    reason = phonenumbers.is_possible_number_with_reason(parsed)
    if reason == ValidationResult.TOO_SHORT:
        raise ValueError(
            f"Mobile number for {c_name} ({c_dial}) is too short — expected {len_hint}"
            + (f" (e.g. {meta_info['example']})." if meta_info.get("example") else ".")
        )
    if reason == ValidationResult.TOO_LONG:
        raise ValueError(
            f"Mobile number for {c_name} ({c_dial}) is too long — expected {len_hint}"
            + (f" (e.g. {meta_info['example']})." if meta_info.get("example") else ".")
        )
    if reason != ValidationResult.IS_POSSIBLE:
        raise ValueError(f"Mobile number is not valid for {c_name} ({c_dial}) — expected {len_hint}.")

    if not phonenumbers.is_valid_number(parsed):
        raise ValueError(
            f"Invalid mobile prefix or format for {c_name} ({c_dial}). "
            f"Expected {len_hint}" + (f" (e.g. {meta_info['example']})." if meta_info.get("example") else ".")
        )

    ntype = phonenumbers.number_type(parsed)
    if ntype not in _ALLOWED_MOBILE_TYPES:
        raise ValueError(
            f"Please enter a valid mobile number for {c_name} ({c_dial}), not a landline or toll-free number."
        )

    e164 = phonenumbers.format_number(parsed, PhoneNumberFormat.E164)
    intl = phonenumbers.format_number(parsed, PhoneNumberFormat.INTERNATIONAL)
    return {
        "e164": e164,
        "international": intl,
        "national": phonenumbers.format_number(parsed, PhoneNumberFormat.NATIONAL),
        "country_iso": phonenumbers.region_code_for_number(parsed) or iso,
        "dial_code": f"+{parsed.country_code}",
        "country_name": c_name,
    }


def split_e164(mobile_str: str) -> Dict[str, str]:
    """Extract (country_iso, national_digits) from a stored mobile string for UI prefill."""
    s = (mobile_str or "").strip()
    if not s or s.startswith("user:"):
        return {"country_iso": "IN", "national": ""}
    try:
        parsed = phonenumbers.parse(s, None if s.startswith("+") else "IN")
        if phonenumbers.is_possible_number(parsed):
            iso = phonenumbers.region_code_for_number(parsed) or "IN"
            return {"country_iso": iso, "national": str(parsed.national_number or "")}
    except Exception:
        pass
    return {"country_iso": "IN", "national": re.sub(r"\D", "", s)}
