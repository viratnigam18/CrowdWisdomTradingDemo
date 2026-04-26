import httpx
from models.schemas import MarketPrediction
from core.logger import logger
from core.retry import with_retry
from config.settings import settings
from datetime import datetime, timezone

# Slug patterns for Polymarket crypto prediction markets
ASSET_SLUG_MAP: dict[str, str] = {
    "BTC": "will-bitcoin-price-be-higher-in-5-minutes",
    "ETH": "will-ethereum-price-be-higher-in-5-minutes",
}


class PolymarketClient:
    """Client for fetching 5-minute crypto predictions from Polymarket."""

    def __init__(self) -> None:
        self._base = settings.polymarket_api_base
        self._log = logger.bind(integration="polymarket")

    @with_retry(max_attempts=3)
    def get_5min_prediction(self, asset: str) -> MarketPrediction | None:
        """Fetch the 5-minute up/down prediction for an asset from Polymarket."""
        slug = ASSET_SLUG_MAP.get(asset.upper())
        if not slug:
            self._log.warning("no_slug_for_asset", asset=asset)
            return None

        self._log.info("polymarket.fetch", asset=asset, slug=slug)
        try:
            with httpx.Client(timeout=10) as client:
                resp = client.get(
                    f"{self._base}/markets", params={"slug": slug}
                )
                resp.raise_for_status()
                data = resp.json()

            # Defensive extraction — market structure may vary
            market = data[0] if isinstance(data, list) and data else data
            outcomes = market.get("outcomes", [])

            # Try to extract YES price as implied probability
            yes_price = 0.5  # default
            if isinstance(outcomes, list):
                for o in outcomes:
                    if isinstance(o, dict) and o.get("name", "").lower() == "yes":
                        yes_price = float(o.get("price", 0.5))
                        break
            elif isinstance(market.get("outcomePrices"), str):
                import json as _json
                try:
                    prices = _json.loads(market["outcomePrices"])
                    if prices:
                        yes_price = float(prices[0])
                except (ValueError, IndexError):
                    pass

            direction = "UP" if yes_price >= 0.5 else "DOWN"
            self._log.info(
                "polymarket.result",
                asset=asset,
                direction=direction,
                prob=yes_price,
            )
            return MarketPrediction(
                asset=asset,
                source="polymarket",
                direction=direction,
                probability=yes_price,
                timeframe_minutes=5,
                fetched_at=datetime.now(timezone.utc),
            )
        except Exception as e:
            self._log.error("polymarket.error", asset=asset, error=str(e))
            return None
