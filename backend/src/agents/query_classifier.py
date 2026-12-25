"""Zero-LLM deterministic intent classifier and lightweight profile extractor.

Handling obvious intents (rank lookup, simulation, mistake check, eligibility)
with fast rules avoids wasting free-tier LLM quota on routing calls.
"""

from __future__ import annotations

import re
from typing import Any

_RANK_RE = re.compile(r"\brank\s*(?:is|of|:|=|around|about)?\s*(\d{1,6})\b", re.IGNORECASE)
_YEAR_RE = re.compile(r"\b(202[0-6])\b")

_CATEGORY_MAP = {
    "obc-ncl": "OBC-NCL",
    "obc": "OBC-NCL",
    "gen-ews": "EWS",
    "ews": "EWS",
    "sc": "SC",
    "st": "ST",
    "open": "OPEN",
    "general": "OPEN",
}

_INSTITUTE_ALIASES = {
    "iit bombay": "Indian Institute of Technology Bombay",
    "iitb": "Indian Institute of Technology Bombay",
    "iit delhi": "Indian Institute of Technology Delhi",
    "iitd": "Indian Institute of Technology Delhi",
    "iit madras": "Indian Institute of Technology Madras",
    "iitm": "Indian Institute of Technology Madras",
    "iit kanpur": "Indian Institute of Technology Kanpur",
    "iitk": "Indian Institute of Technology Kanpur",
    "iit kharagpur": "Indian Institute of Technology Kharagpur",
    "iitkgp": "Indian Institute of Technology Kharagpur",
    "iit roorkee": "Indian Institute of Technology Roorkee",
    "iitr": "Indian Institute of Technology Roorkee",
    "nit trichy": "National Institute of Technology, Tiruchirappalli",
    "nit surathkal": "National Institute of Technology Karnataka, Surathkal",
    "nit warangal": "National Institute of Technology, Warangal",
}


def extract_profile_updates(query: str, existing: dict[str, Any] | None = None) -> dict[str, Any]:
    profile = dict(existing or {})
    q_low = query.lower()

    rank_match = _RANK_RE.search(query)
    if rank_match:
        profile["rank"] = int(rank_match.group(1))

    year_match = _YEAR_RE.search(query)
    if year_match:
        profile["year_focus"] = int(year_match.group(1))

    # Category detection
    for key, canonical in _CATEGORY_MAP.items():
        if re.search(rf"\b{re.escape(key)}\b", q_low):
            if "pwd" in q_low and "(PwD)" not in canonical:
                profile["seat_type"] = f"{canonical} (PwD)"
            else:
                profile["seat_type"] = canonical
            break

    if "female" in q_low or "girl" in q_low:
        profile["gender"] = "Female-Only"
    elif "male" in q_low or "gender-neutral" in q_low or "gender neutral" in q_low:
        profile["gender"] = "Gender-Neutral"

    for alias, full_name in _INSTITUTE_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", q_low):
            profile["institute_focus"] = full_name
            break

    if "hs" in q_low.split() or "home state" in q_low:
        profile["quota_focus"] = "HS"
    elif "os" in q_low.split() or "other state" in q_low:
        profile["quota_focus"] = "OS"
    elif "all india" in q_low or "ai" in q_low.split():
        profile["quota_focus"] = "AI"

    return profile


def classify_intent(query: str) -> str:
    q = query.lower()
    if any(w in q for w in ["what if", "what-if", "reorder", "preference order", "swap choice"]):
        return "what_if"
    if any(w in q for w in ["mistake", "check my list", "choice filling", "choice-filling"]):
        return "mistake_check"
    if any(w in q for w in ["simulate", "simulation", "round-wise", "round wise"]):
        return "simulation"

    has_rank = bool(
        _RANK_RE.search(query)
        or any(w in q for w in ["options", "opening rank", "closing rank", "cutoff", "cut-off", "previous three years", "last 3 years"])
    )
    has_rule = any(
        w in q
        for w in [
            "eligib",
            "rule",
            "restrict",
            "freeze",
            "float",
            "slide",
            "percentile",
            "75%",
            "preparatory",
            "certificate",
            "colour",
            "color blind",
            "quota",
            "prevent",
            "allow",
        ]
    )

    if has_rank and has_rule:
        return "mixed"
    if has_rank:
        return "rank_lookup"
    if has_rule:
        return "eligibility" if ("prevent" in q or "eligib" in q or "restrict" in q or "quota" in q) else "rule_qa"
    return "rule_qa"
