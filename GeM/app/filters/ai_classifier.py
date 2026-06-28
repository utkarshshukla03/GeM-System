"""AI-style classifier that catches HVAC tenders even when the exact keyword
catalogue misses them.

The default implementation is a dependency-free semantic heuristic: it scores a
tender's text against per-category "concept vocabularies" using fuzzy token
similarity. This runs at zero cost and needs no external credentials (a hard
requirement of the project).

The :class:`AIClassifier` interface is deliberately small so a real LLM backend
(Anthropic Claude, etc.) can be dropped in later by subclassing and overriding
:meth:`classify`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List

from rapidfuzz import fuzz

from app.filters.keywords import (
    CATEGORY_COOLING,
    CATEGORY_HVAC,
    CATEGORY_MAINTENANCE,
    CATEGORY_REFRIGERATION,
    CATEGORY_VENTILATION,
)

_WORD_RE = re.compile(r"[a-z0-9]+")

# Concept vocabularies: terms that semantically belong to each category even if
# they are not in the strict keyword catalogue.
CONCEPT_VOCAB: Dict[str, List[str]] = {
    CATEGORY_HVAC: [
        "air", "conditioning", "conditioner", "hvac", "cooling", "heating",
        "ductable", "split", "cassette", "tonnage", "comfort", "climate",
        "vrf", "vrv", "ahu", "fcu", "thermal",
    ],
    CATEGORY_REFRIGERATION: [
        "refrigeration", "refrigerant", "cold", "storage", "freezer", "freezing",
        "chilling", "preservation", "compressor", "condenser", "evaporator",
    ],
    CATEGORY_COOLING: [
        "chiller", "chilled", "cooling", "tower", "heat", "exchanger", "water",
        "condensing", "scroll", "centrifugal",
    ],
    CATEGORY_VENTILATION: [
        "ventilation", "exhaust", "fresh", "air", "ducting", "duct", "blower",
        "fan", "extraction", "supply", "distribution",
    ],
    CATEGORY_MAINTENANCE: [
        "maintenance", "amc", "annual", "contract", "servicing", "repair",
        "preventive", "comprehensive", "upkeep", "operation",
    ],
}


@dataclass
class Classification:
    is_hvac: bool
    category: str
    confidence: float
    scores: Dict[str, float]


class AIClassifier:
    """Heuristic semantic classifier (LLM-swappable)."""

    def __init__(self, threshold: float = 0.4) -> None:
        self.threshold = threshold

    @staticmethod
    def _tokens(text: str) -> List[str]:
        text = re.sub(r"[-/_]", " ", (text or "").lower())
        return _WORD_RE.findall(text)

    def _category_score(self, tokens: List[str], vocab: List[str]) -> float:
        if not tokens:
            return 0.0
        token_set = set(tokens)
        hits = 0.0
        for term in vocab:
            if term in token_set:
                hits += 1.0
            elif any(fuzz.ratio(term, t) >= 90 for t in token_set if len(t) > 3):
                hits += 0.5
        # Normalise by a soft cap so a few strong concept hits already score well.
        return min(1.0, hits / 4.0)

    def classify(self, title: str = "", description: str = "", category: str = "") -> Classification:
        text = " ".join(p for p in (title, category, description) if p)
        tokens = self._tokens(text)
        scores = {
            cat: round(self._category_score(tokens, vocab), 3)
            for cat, vocab in CONCEPT_VOCAB.items()
        }
        best_cat = max(scores, key=scores.get) if scores else ""
        best_score = scores.get(best_cat, 0.0)
        return Classification(
            is_hvac=best_score >= self.threshold,
            category=best_cat,
            confidence=best_score,
            scores=scores,
        )
