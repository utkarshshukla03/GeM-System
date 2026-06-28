"""HVAC tender detection engine.

Combines exact keyword matching, fuzzy matching (rapidfuzz) and weighted
scoring to decide whether a tender is HVAC/refrigeration related and how
confident we are.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List

from rapidfuzz import fuzz

from app.filters.keywords import (
    KEYWORD_TABLE,
    SUPPORTING_TERMS,
)

_WORD_RE = re.compile(r"[a-z0-9]+")


@dataclass
class MatchResult:
    """Outcome of evaluating a tender against the HVAC keyword set."""

    is_hvac: bool
    score: float
    confidence: float
    matched_keywords: List[str] = field(default_factory=list)
    category_scores: Dict[str, float] = field(default_factory=dict)
    classification: str = ""


class TenderFilter:
    """Detect HVAC-related tenders and score the match."""

    def __init__(self, min_score: float = 0.35, fuzzy_threshold: int = 88) -> None:
        self.min_score = min_score
        self.fuzzy_threshold = fuzzy_threshold

    @staticmethod
    def _normalize(text: str) -> str:
        text = (text or "").lower()
        # Normalise common separators so "walk-in cooler" == "walk in cooler".
        return re.sub(r"[-/_]", " ", text)

    def extract_matching_keywords(self, text: str) -> List[str]:
        """Return keywords that match exactly or fuzzily within ``text``."""
        norm = self._normalize(text)
        tokens = _WORD_RE.findall(norm)
        token_set = set(tokens)
        matched: List[str] = []

        for keyword in KEYWORD_TABLE:
            if " " in keyword:
                # Multi-word: require the phrase to appear (exact) or a high
                # fuzzy ratio against a sliding window of the same length.
                if keyword in norm:
                    matched.append(keyword)
                elif self._fuzzy_phrase(keyword, tokens):
                    matched.append(keyword)
            else:
                if keyword in token_set:
                    matched.append(keyword)
                elif any(
                    fuzz.ratio(keyword, tok) >= self.fuzzy_threshold
                    for tok in token_set
                    if abs(len(tok) - len(keyword)) <= 2 and len(keyword) > 3
                ):
                    matched.append(keyword)
        return matched

    def _fuzzy_phrase(self, keyword: str, tokens: List[str]) -> bool:
        n = len(keyword.split())
        if len(tokens) < n:
            return False
        for i in range(len(tokens) - n + 1):
            window = " ".join(tokens[i : i + n])
            if fuzz.ratio(keyword, window) >= self.fuzzy_threshold:
                return True
        return False

    def calculate_match_score(self, text: str, matched: List[str]) -> "tuple[float, Dict[str, float]]":
        """Return (overall_score, per-category scores) in the 0..1 range."""
        if not matched:
            return 0.0, {}

        norm = self._normalize(text)
        category_scores: Dict[str, float] = {}
        best_weight = 0.0
        weight_sum = 0.0

        for keyword in matched:
            weight, category = KEYWORD_TABLE[keyword]
            best_weight = max(best_weight, weight)
            weight_sum += weight
            category_scores[category] = max(category_scores.get(category, 0.0), weight)

        # Supporting terms lift confidence for otherwise-ambiguous matches.
        support = sum(1 for term in SUPPORTING_TERMS if term in norm)
        support_boost = min(0.15, support * 0.03)

        # Score is anchored to the strongest keyword, with a small bonus for
        # multiple corroborating matches, plus the supporting-term boost.
        multi_bonus = min(0.2, (len(matched) - 1) * 0.05)
        score = min(1.0, best_weight + multi_bonus + support_boost)
        return score, category_scores

    def evaluate(self, title: str = "", description: str = "", category: str = "") -> MatchResult:
        """Full evaluation across a tender's text fields."""
        text = " ".join(p for p in (title, category, description) if p)
        matched = self.extract_matching_keywords(text)
        score, category_scores = self.calculate_match_score(text, matched)
        classification = (
            max(category_scores, key=category_scores.get) if category_scores else ""
        )
        is_hvac = score >= self.min_score
        # Confidence reflects both score and corroboration breadth.
        confidence = round(min(1.0, score * (0.7 + 0.1 * min(len(matched), 3))), 3)
        return MatchResult(
            is_hvac=is_hvac,
            score=round(score, 3),
            confidence=confidence,
            matched_keywords=matched,
            category_scores={k: round(v, 3) for k, v in category_scores.items()},
            classification=classification,
        )

    def is_hvac_related(self, title: str = "", description: str = "", category: str = "") -> bool:
        return self.evaluate(title, description, category).is_hvac
