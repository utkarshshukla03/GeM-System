"""Keyword catalogue and category mapping for HVAC tender detection.

Each keyword carries a weight reflecting how strongly it signals an HVAC /
refrigeration tender. Generic/ambiguous terms (e.g. bare "ac") get low weight;
specific domain terms ("vrf system", "air cooled chiller") get high weight.
"""
from __future__ import annotations

from typing import Dict, List

# Domain category buckets used by the classifier.
CATEGORY_HVAC = "HVAC"
CATEGORY_REFRIGERATION = "Refrigeration"
CATEGORY_COOLING = "Cooling Systems"
CATEGORY_VENTILATION = "Ventilation"
CATEGORY_MAINTENANCE = "Maintenance Contracts"

# keyword -> (weight, category)
KEYWORD_TABLE: Dict[str, "tuple[float, str]"] = {
    # --- Air conditioning / HVAC ---
    "air conditioning": (1.0, CATEGORY_HVAC),
    "air conditioner": (1.0, CATEGORY_HVAC),
    "hvac": (1.0, CATEGORY_HVAC),
    "hvac maintenance": (1.0, CATEGORY_MAINTENANCE),
    "hvac installation": (1.0, CATEGORY_HVAC),
    "hvac amc": (1.0, CATEGORY_MAINTENANCE),
    "split ac": (0.9, CATEGORY_HVAC),
    "cassette ac": (0.9, CATEGORY_HVAC),
    "window ac": (0.9, CATEGORY_HVAC),
    "central air conditioning": (1.0, CATEGORY_HVAC),
    "centralized air conditioning": (1.0, CATEGORY_HVAC),
    "precision air conditioning": (1.0, CATEGORY_HVAC),
    "precision ac": (0.9, CATEGORY_HVAC),
    "vrf": (0.95, CATEGORY_HVAC),
    "vrv": (0.95, CATEGORY_HVAC),
    "air handling unit": (0.9, CATEGORY_HVAC),
    "ahu": (0.8, CATEGORY_HVAC),
    "fan coil unit": (0.85, CATEGORY_HVAC),
    "fcu": (0.7, CATEGORY_HVAC),
    "ac": (0.35, CATEGORY_HVAC),  # ambiguous, low weight
    # --- Refrigeration ---
    "refrigeration": (1.0, CATEGORY_REFRIGERATION),
    "refrigeration plant": (1.0, CATEGORY_REFRIGERATION),
    "refrigeration system": (1.0, CATEGORY_REFRIGERATION),
    "cold storage": (1.0, CATEGORY_REFRIGERATION),
    "cold room": (0.95, CATEGORY_REFRIGERATION),
    "walk in cooler": (0.95, CATEGORY_REFRIGERATION),
    "walk in freezer": (0.95, CATEGORY_REFRIGERATION),
    "deep freezer": (0.7, CATEGORY_REFRIGERATION),
    # --- Cooling equipment ---
    "chiller": (0.95, CATEGORY_COOLING),
    "water chiller": (1.0, CATEGORY_COOLING),
    "air cooled chiller": (1.0, CATEGORY_COOLING),
    "cooling tower": (0.9, CATEGORY_COOLING),
    "cooling system": (0.8, CATEGORY_COOLING),
    "heat exchanger": (0.6, CATEGORY_COOLING),
    # --- Ventilation ---
    "ventilation": (0.9, CATEGORY_VENTILATION),
    "ventilation system": (0.95, CATEGORY_VENTILATION),
    "exhaust system": (0.7, CATEGORY_VENTILATION),
    "fresh air system": (0.85, CATEGORY_VENTILATION),
    "ducting": (0.7, CATEGORY_VENTILATION),
    "air distribution": (0.7, CATEGORY_VENTILATION),
    # --- Maintenance ---
    "annual maintenance contract": (0.5, CATEGORY_MAINTENANCE),
    "amc of ac": (0.95, CATEGORY_MAINTENANCE),
    "preventive maintenance": (0.4, CATEGORY_MAINTENANCE),
}

# Flat list, kept for compatibility with the spec's ``HVAC_KEYWORDS``.
HVAC_KEYWORDS: List[str] = sorted(KEYWORD_TABLE.keys())

# Terms whose presence near an ambiguous keyword boosts confidence.
SUPPORTING_TERMS: List[str] = [
    "supply",
    "installation",
    "commissioning",
    "testing",
    "maintenance",
    "tonnage",
    "tr",
    "btu",
    "compressor",
    "condenser",
    "evaporator",
    "refrigerant",
    "ductable",
]
