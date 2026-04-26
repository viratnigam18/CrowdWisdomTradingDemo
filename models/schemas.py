from pydantic import BaseModel, Field
from typing import Literal, Optional
from datetime import datetime


class OHLCVBar(BaseModel):
    """Single OHLCV candlestick bar."""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class MarketPrediction(BaseModel):
    """Prediction sourced from a prediction market (Polymarket/Kalshi)."""
    asset: str                        # "BTC" | "ETH"
    source: str                       # "polymarket" | "kalshi"
    direction: Literal["UP", "DOWN"]
    probability: float                # 0.0 - 1.0
    timeframe_minutes: int            # 5
    fetched_at: datetime


class KronosPrediction(BaseModel):
    """Prediction output from the Kronos time-series model."""
    asset: str
    direction: Literal["UP", "DOWN"]
    confidence: float                 # 0.0 - 1.0
    predicted_at: datetime
    bars_used: int


class KellyResult(BaseModel):
    """Kelly Criterion position sizing result."""
    asset: str
    kelly_fraction: float
    recommended_position_pct: float   # capped version
    edge: float
    odds: float


class AgentContext(BaseModel):
    """Shared context object passed through the Hermes agent loop."""
    asset: str
    bars: list[OHLCVBar] = Field(default_factory=list)
    market_predictions: list[MarketPrediction] = Field(default_factory=list)
    kronos_prediction: Optional[KronosPrediction] = None
    kelly_result: Optional[KellyResult] = None
    iteration: int = 0
    loop_active: bool = True
    errors: list[str] = Field(default_factory=list)
