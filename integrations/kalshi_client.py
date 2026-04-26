import httpx
from models.schemas import MarketPrediction
from core.logger import logger
from core.retry import with_retry
from config.settings import settings
from datetime import datetime, timezone

# Kalshi ticker map for crypto 5-min markets
ASSET_TICKER_MAP: dict[str, str] = {
    "BTC": "KXBTC-5MIN",
    "ETH": "KXETH-5MIN",
}


class KalshiClient:
    """Client for fetching 5-minute crypto predictions from Kalshi."""

    def __init__(self) -> None:
        self._base = settings.kalshi_api_base
        self._log = logger.bind(integration="kalshi")
        self._token: str | None = None

    def _login(self) -> str:
        """Obtain a session token from Kalshi."""
        self._log.info("kalshi.login")
        with httpx.Client(timeout=10) as client:
            resp = client.post(
                f"{self._base}/log_in",
                json={
                    "email": settings.kalshi_email,
                    "password": settings.kalshi_password,
                },
            )
            resp.raise_for_status()
            self._token = resp.json()["token"]
        self._log.info("kalshi.login.done")
        return self._token

    @with_retry(max_attempts=3)
    def get_5min_prediction(self, asset: str) -> MarketPrediction | None:
        """Fetch the 5-minute up/down prediction for an asset from Kalshi."""
        ticker = ASSET_TICKER_MAP.get(asset.upper())
        if not ticker:
            self._log.warning("no_ticker_for_asset", asset=asset)
            return None

        if not self._token:
            try:
                self._login()
            except Exception as login_err:
                self._log.error(
                    "kalshi.login.error", error=str(login_err)
                )
                return None

        self._log.info("kalshi.fetch", asset=asset, ticker=ticker)
        try:
            headers = {"Authorization": f"Bearer {self._token}"}
            with httpx.Client(timeout=10, headers=headers) as client:
                resp = client.get(
                    f"{self._base}/markets/{ticker}/orderbook"
                )
                resp.raise_for_status()
                book = resp.json()

            # Use best ask on YES side as implied probability
            yes_ask = book.get("yes", {}).get("ask", 50) / 100.0
            direction = "UP" if yes_ask >= 0.5 else "DOWN"
            self._log.info(
                "kalshi.result",
                asset=asset,
                direction=direction,
                prob=yes_ask,
            )
            return MarketPrediction(
                asset=asset,
                source="kalshi",
                direction=direction,
                probability=yes_ask,
                timeframe_minutes=5,
                fetched_at=datetime.now(timezone.utc),
            )
        except Exception as e:
            self._log.error("kalshi.error", asset=asset, error=str(e))
            return None
