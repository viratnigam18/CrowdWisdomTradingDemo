"""Agent 1: Market Search Agent — searches Polymarket and Kalshi for 5-min predictions."""

from models.schemas import AgentContext, MarketPrediction
from integrations.polymarket_client import PolymarketClient
from integrations.kalshi_client import KalshiClient
from core.logger import logger


class MarketSearchAgent:
    """Fetches 5-minute crypto predictions from Polymarket and Kalshi."""

    name = "market_search_agent"

    def __init__(self) -> None:
        self._poly = PolymarketClient()
        self._kalshi = KalshiClient()
        self._log = logger.bind(agent=self.name)

    def run(self, ctx: AgentContext) -> AgentContext:
        """Execute market search for the given asset context."""
        self._log.info(
            "agent.start", asset=ctx.asset, iteration=ctx.iteration
        )
        predictions: list[MarketPrediction] = []

        for source_name, fetch_fn in [
            ("polymarket", self._poly.get_5min_prediction),
            ("kalshi", self._kalshi.get_5min_prediction),
        ]:
            try:
                pred = fetch_fn(ctx.asset)
                if pred:
                    predictions.append(pred)
                    self._log.info(
                        "prediction.fetched",
                        source=source_name,
                        direction=pred.direction,
                        prob=pred.probability,
                    )
            except Exception as e:
                msg = f"{source_name} fetch failed: {e}"
                self._log.error(
                    "prediction.error", source=source_name, error=str(e)
                )
                ctx.errors.append(msg)

        ctx.market_predictions = predictions
        self._log.info("agent.done", n_predictions=len(predictions))
        return ctx
