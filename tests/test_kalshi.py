"""Tests for the Kalshi client."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from integrations.kalshi_client import KalshiClient


def test_kalshi_client_init():
    """Test that KalshiClient initializes without errors."""
    client = KalshiClient()
    assert client is not None


def test_kalshi_unknown_asset():
    """Test that unknown asset returns None."""
    client = KalshiClient()
    result = client.get_5min_prediction("UNKNOWN_COIN")
    assert result is None
