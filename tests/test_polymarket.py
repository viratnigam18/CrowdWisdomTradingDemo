"""Tests for the Polymarket client."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from integrations.polymarket_client import PolymarketClient


def test_polymarket_client_init():
    """Test that PolymarketClient initializes without errors."""
    client = PolymarketClient()
    assert client is not None


def test_polymarket_unknown_asset():
    """Test that unknown asset returns None."""
    client = PolymarketClient()
    result = client.get_5min_prediction("UNKNOWN_COIN")
    assert result is None
