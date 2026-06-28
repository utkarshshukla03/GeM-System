"""Tests for the keyword filter and AI classifier."""
from __future__ import annotations

from app.filters.ai_classifier import AIClassifier
from app.filters.tender_filter import TenderFilter


def test_detects_obvious_hvac():
    f = TenderFilter()
    result = f.evaluate(title="Supply and installation of Split AC units")
    assert result.is_hvac
    assert result.score >= 0.35
    assert "split ac" in result.matched_keywords


def test_detects_chiller_and_classifies_cooling():
    f = TenderFilter()
    result = f.evaluate(title="Installation of Air Cooled Water Chillers")
    assert result.is_hvac
    assert result.classification == "Cooling Systems"


def test_rejects_unrelated_tender():
    f = TenderFilter()
    result = f.evaluate(
        title="Supply of office stationery and printer cartridges",
        description="A4 paper and pens",
    )
    assert not result.is_hvac
    assert result.score == 0.0


def test_ambiguous_ac_alone_is_low_score():
    f = TenderFilter()
    result = f.evaluate(title="purchase of ac")
    # bare "ac" has low weight; without support it should be borderline/low.
    assert result.score <= 0.5


def test_fuzzy_matches_misspelled_keyword():
    f = TenderFilter()
    # "refrigaration" (typo) should still fuzzy-match "refrigeration".
    result = f.evaluate(title="Refrigaration plant maintenance")
    assert result.is_hvac


def test_ai_classifier_catches_vrf_without_keyword_table():
    clf = AIClassifier()
    result = clf.classify(title="SITC of VRF System for comfort cooling")
    assert result.is_hvac
    assert result.category == "HVAC"


def test_ai_classifier_rejects_unrelated():
    clf = AIClassifier()
    result = clf.classify(title="Supply of laptops and desktops")
    assert not result.is_hvac
