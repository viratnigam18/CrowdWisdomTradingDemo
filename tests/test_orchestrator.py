"""Tests for the orchestrator pipeline."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.schemas import AgentContext
from agents.risk_agent import RiskAgent
from agents.market_search_agent import MarketSearchAgent


def test_agent_context_creation():
    """Test that AgentContext can be created with defaults."""
    ctx = AgentContext(asset="BTC")
    assert ctx.asset == "BTC"
    assert ctx.bars == []
    assert ctx.market_predictions == []
    assert ctx.kronos_prediction is None
    assert ctx.kelly_result is None
    assert ctx.iteration == 0
    assert ctx.loop_active is True
    assert ctx.errors == []


def test_risk_agent_on_empty_context():
    """Test that RiskAgent handles empty context gracefully."""
    ctx = AgentContext(asset="BTC")
    agent = RiskAgent()
    result = agent.run(ctx)
    assert result.kelly_result is None  # No probabilities to aggregate


def test_market_search_agent_init():
    """Test that MarketSearchAgent initializes correctly."""
    agent = MarketSearchAgent()
    assert agent.name == "market_search_agent"
