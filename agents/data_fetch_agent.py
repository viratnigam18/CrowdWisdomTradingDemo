"""Agent 2: Data Fetch Agent — uses Apify to fetch OHLCV bars from Binance."""

from models.schemas import AgentContext
from integrations.apify_client import ApifyDataClient
from core.logger import logger

SYMBOL_MAP: dict[str, str] = {
    "BTC": "BTCUSDT",
    "ETH": "ETHUSDT",
    "SOL": "SOLUSDT",
    "BNB": "BNBUSDT",
}


class DataFetchAgent:
    """Fetches historical OHLCV data via Apify's Binance actor."""

    name = "data_fetch_agent"

    def __init__(self) -> None:
        self._apify = ApifyDataClient()
        self._log = logger.bind(agent=self.name)

    def run(
        self, ctx: AgentContext, limit: int = 1000, interval: str = "5m"
    ) -> AgentContext:
        """Fetch OHLCV bars for the given asset."""
        self._log.info("agent.start", asset=ctx.asset, limit=limit)
        symbol = SYMBOL_MAP.get(ctx.asset.upper(), ctx.asset + "USDT")
        try:
            bars = self._apify.fetch_ohlcv(
                symbol=symbol, interval=interval, limit=limit
            )
            ctx.bars = bars
            self._log.info("agent.done", bars_fetched=len(bars))
        except Exception as e:
            msg = f"Apify fetch failed: {e}"
            self._log.error("agent.error", error=str(e))
            ctx.errors.append(msg)
        return ctx
