"""
Agent 5: Orchestrator — ties all agents together in a sequential pipeline.
This is the non-LLM version that runs agents in a deterministic order.
"""

from models.schemas import AgentContext
from agents.market_search_agent import MarketSearchAgent
from agents.data_fetch_agent import DataFetchAgent
from agents.prediction_agent import PredictionAgent
from agents.risk_agent import RiskAgent
from core.logger import logger

_log = logger.bind(module="orchestrator")


class Orchestrator:
    """
    Runs the full prediction pipeline:
    1. Search prediction markets (Polymarket + Kalshi)
    2. Fetch OHLCV data (Apify)
    3. Run Kronos model prediction
    4. Calculate Kelly position sizing
    """

    def __init__(self) -> None:
        self._market_agent = MarketSearchAgent()
        self._data_agent = DataFetchAgent()
        self._prediction_agent = PredictionAgent()
        self._risk_agent = RiskAgent()

    def run_cycle(
        self,
        asset: str,
        fetch_bars: bool = True,
        bar_limit: int = 1000,
        interval: str = "5m",
    ) -> AgentContext:
        """Execute a single prediction cycle for the given asset."""
        ctx = AgentContext(asset=asset.upper())
        _log.info("orchestrator.cycle.start", asset=ctx.asset)

        # Step 1: Market predictions
        _log.info("orchestrator.step", step=1, name="market_search")
        ctx = self._market_agent.run(ctx)

        # Step 2: OHLCV data
        if fetch_bars:
            _log.info("orchestrator.step", step=2, name="data_fetch")
            ctx = self._data_agent.run(ctx, limit=bar_limit, interval=interval)

        # Step 3: Kronos prediction
        _log.info("orchestrator.step", step=3, name="prediction")
        ctx = self._prediction_agent.run(ctx)

        # Step 4: Kelly sizing
        _log.info("orchestrator.step", step=4, name="risk")
        ctx = self._risk_agent.run(ctx)

        _log.info(
            "orchestrator.cycle.done",
            asset=ctx.asset,
            direction=(
                ctx.kronos_prediction.direction
                if ctx.kronos_prediction
                else "UNKNOWN"
            ),
            position_pct=(
                ctx.kelly_result.recommended_position_pct
                if ctx.kelly_result
                else None
            ),
            error_count=len(ctx.errors),
        )
        return ctx
