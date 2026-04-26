"""Tests for the Kronos model wrapper."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.kronos_wrapper import KronosWrapper
from models.schemas import OHLCVBar
from datetime import datetime, timezone, timedelta
import random


def _generate_fake_bars(n: int = 100, base_price: float = 50000.0) -> list[OHLCVBar]:
    """Generate synthetic OHLCV bars for testing."""
    bars = []
    price = base_price
    for i in range(n):
        change = random.uniform(-100, 100)
        o = price
        h = price + abs(change) + random.uniform(0, 50)
        l = price - abs(change) - random.uniform(0, 50)
        c = price + change
        v = random.uniform(100, 10000)
        bars.append(OHLCVBar(
            timestamp=datetime.now(timezone.utc) - timedelta(minutes=5 * (n - i)),
            open=o,
            high=h,
            low=l,
            close=c,
            volume=v,
        ))
        price = c
    return bars


def test_kronos_wrapper_init():
    """Test that KronosWrapper initializes without errors."""
    kw = KronosWrapper()
    assert kw is not None


def test_kronos_statistical_prediction():
    """Test statistical fallback prediction with synthetic data."""
    kw = KronosWrapper()
    bars = _generate_fake_bars(100)
    prediction = kw.predict("BTC", bars)
    assert prediction.asset == "BTC"
    assert prediction.direction in ("UP", "DOWN")
    assert 0.0 <= prediction.confidence <= 1.0
    assert prediction.bars_used == 100
