"""Unit tests for Phase 4 pure Python domain engines using real JoSAA artifacts."""

from __future__ import annotations

from src.domain.eligibility import EligibilityChecker
from src.domain.mistake_detector import ChoiceMistakeDetector
from src.domain.rank_analyzer import RankAnalyzer
from src.domain.simulator import AdmissionSimulator


def test_rank_analyzer_finds_options():
    analyzer = RankAnalyzer()
    res = analyzer.find_available_options(
        rank=5000,
        seat_type="OPEN",
        gender="Gender-Neutral",
        quotas=["AI"],
        lookback_years=3,
        limit=15,
    )
    assert res["total_matches"] > 0
    assert len(res["years_analyzed"]) == 3
    assert all(opt["chance"] in {"Safe", "Target", "Ambitious"} for opt in res["options"])


def test_rank_analyzer_trend_iit_bombay_cse():
    analyzer = RankAnalyzer()
    trend = analyzer.analyze_trend(
        institute="Indian Institute of Technology Bombay",
        academic_program="Computer Science and Engineering (4 Years, Bachelor of Technology)",
        seat_type="OPEN",
        gender="Gender-Neutral",
        quota="AI",
    )
    assert trend["found"] is True
    assert len(trend["years_covered"]) >= 5
    assert trend["latest_closing_rank"] > 0


def test_simulator_and_what_if_reorder():
    sim = AdmissionSimulator()
    dream = {
        "institute": "Indian Institute of Technology Bombay",
        "academic_program": "Computer Science and Engineering (4 Years, Bachelor of Technology)",
        "quota": "AI",
    }
    safer = {
        "institute": "Indian Institute of Technology Delhi",
        "academic_program": "Civil Engineering (4 Years, Bachelor of Technology)",
        "quota": "AI",
    }
    # At rank 50, dream is reachable if listed first; safer blocks it if listed first!
    what_if = sim.what_if_reorder(
        rank=50,
        original_preferences=[safer, dream],
        new_preferences=[dream, safer],
        year=2025,
    )
    assert what_if["outcome_changed"] is True
    assert what_if["before"]["allocation"]["institute"] == safer["institute"]
    assert what_if["after"]["allocation"]["institute"] == dream["institute"]


def test_mistake_detector_catches_safe_above_dream_and_duplicate():
    detector = ChoiceMistakeDetector()
    safer = {
        "institute": "Indian Institute of Technology Delhi",
        "academic_program": "Civil Engineering (4 Years, Bachelor of Technology)",
        "quota": "AI",
    }
    dream = {
        "institute": "Indian Institute of Technology Bombay",
        "academic_program": "Computer Science and Engineering (4 Years, Bachelor of Technology)",
        "quota": "AI",
    }
    res = detector.inspect(rank=50, preferences=[safer, dream, safer], year=2025)
    codes = {m["code"] for m in res["mistakes"]}
    assert "SAFE_ABOVE_DREAM" in codes
    assert "DUPLICATE_CHOICE" in codes


def test_eligibility_checker_blocks_hs_for_iit():
    checker = EligibilityChecker()
    res = checker.check_program_eligibility(
        institute="Indian Institute of Technology Bombay",
        quota="HS",
        seat_type="OPEN",
        gender="Gender-Neutral",
    )
    assert res["found"] is True
    assert res["eligible"] is False
    assert any("AI" in r for r in res["reasons"])
