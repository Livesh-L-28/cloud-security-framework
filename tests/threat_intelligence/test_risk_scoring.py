"""Unit tests for risk_scoring.py."""

from __future__ import annotations

import pytest

from intelligence.threat_intelligence.risk_scoring import (
    RiskLevel,
    calculate_risk_score,
)


def test_formula_and_classification() -> None:
    """R = 0.4*S + 0.3*E + 0.2*I + 0.1*C should compute exact weighted score."""
    res = calculate_risk_score("F-1", 90.0, 80.0, 70.0, 100.0)
    assert res.risk_score == pytest.approx(84.0)
    assert res.risk_level == RiskLevel.CRITICAL
    assert "0.4 * 90.0 = 36.00" in res.explanation["severity"]


def test_min_and_max_bounds() -> None:
    """Minimum (0) -> LOW, Maximum (100) -> CRITICAL."""
    low = calculate_risk_score("F-LOW", 0.0, 0.0, 0.0, 0.0)
    assert low.risk_score == 0.0
    assert low.risk_level == RiskLevel.LOW

    crit = calculate_risk_score("F-MAX", 100.0, 100.0, 100.0, 100.0)
    assert crit.risk_score == 100.0
    assert crit.risk_level == RiskLevel.CRITICAL


@pytest.mark.parametrize("bad_val", [-1.0, 101.0, None])
def test_invalid_or_missing_factors_raise(bad_val: float | None) -> None:
    """Negative, >100, or None factors must raise ValueError explicitly."""
    with pytest.raises(ValueError):
        calculate_risk_score("F-BAD", 50.0, 50.0, 50.0, bad_val)


def test_reproducibility() -> None:
    """Repeated calls with identical inputs must yield identical results."""
    r1 = calculate_risk_score("F-REP", 60.0, 40.0, 50.0, 80.0)
    r2 = calculate_risk_score("F-REP", 60.0, 40.0, 50.0, 80.0)
    assert r1 == r2
