"""Tests for the Kelly Criterion risk agent."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.risk_agent import RiskAgent


def test_kelly_even_money_positive_edge():
    """Kelly with 60% win prob at even odds should be 0.2."""
    result = RiskAgent.kelly_fraction(win_prob=0.6, odds=1.0)
    assert abs(result - 0.2) < 0.001  # Kelly = (1*0.6 - 0.4)/1 = 0.2


def test_kelly_no_edge():
    """Kelly with 50% win prob (no edge) should be 0.0."""
    result = RiskAgent.kelly_fraction(win_prob=0.5, odds=1.0)
    assert result == 0.0


def test_kelly_never_negative():
    """Kelly with losing probability should be capped at 0.0."""
    result = RiskAgent.kelly_fraction(win_prob=0.3, odds=1.0)
    assert result == 0.0


def test_kelly_high_odds():
    """Kelly with high odds but low probability."""
    result = RiskAgent.kelly_fraction(win_prob=0.2, odds=5.0)
    # f* = (5*0.2 - 0.8) / 5 = (1.0 - 0.8) / 5 = 0.04
    assert abs(result - 0.04) < 0.001


def test_kelly_zero_odds():
    """Kelly with zero odds should return 0.0."""
    result = RiskAgent.kelly_fraction(win_prob=0.6, odds=0.0)
    assert result == 0.0


def test_kelly_perfect_edge():
    """Kelly with 100% win probability."""
    result = RiskAgent.kelly_fraction(win_prob=1.0, odds=1.0)
    assert abs(result - 1.0) < 0.001
