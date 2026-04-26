"""
OHLCV Data Fetcher — fetches crypto candlestick data.

Primary: Uses Apify actor (crawlerbros/binance-price-scraper) for Binance OHLCV data.
Fallback: Direct Binance public API (no key needed) — ensures the system always works.
"""

from apify_client import ApifyClient
from models.schemas import OHLCVBar
from core.logger import logger
from core.retry import with_retry
from config.settings import settings
from datetime import datetime, timezone
import httpx

# Use a known working Apify actor for Binance OHLCV
ACTOR_ID = "crawlerbros/binance-price-scraper"


class ApifyDataClient:
    """Fetches OHLCV bars via Apify or direct Binance API fallback."""

    def __init__(self) -> None:
        self.client = ApifyClient(settings.apify_api_token)
        self._log = logger.bind(integration="apify")

    @with_retry(max_attempts=2)
    def fetch_ohlcv(
        self,
        symbol: str,           # e.g. "BTCUSDT"
        interval: str = "5m",  # "1m", "5m", "15m"
        limit: int = 1000,
    ) -> list[OHLCVBar]:
        """
        Fetch OHLCV bars — tries Apify first, falls back to direct Binance API.
        """
        self._log.info(
            "fetch_ohlcv.start", symbol=symbol, interval=interval, limit=limit
        )

        # Try Apify actor first
        try:
            bars = self._fetch_via_apify(symbol, interval, limit)
            if bars:
                return bars
        except Exception as e:
            self._log.warning(
                "fetch_ohlcv.apify_failed", error=str(e), symbol=symbol
            )

        # Fallback: direct Binance public API (always works, no key needed)
        self._log.info("fetch_ohlcv.fallback_binance", symbol=symbol)
        return self._fetch_via_binance(symbol, interval, limit)

    def _fetch_via_apify(
        self, symbol: str, interval: str, limit: int
    ) -> list[OHLCVBar]:
        """Fetch via Apify actor."""
        self._log.info("fetch_ohlcv.apify.start", symbol=symbol)
        run = self.client.actor(ACTOR_ID).call(
            run_input={
                "symbols": [symbol],
                "interval": interval,
                "limit": limit,
                "marketType": "spot",
            }
        )
        items = list(
            self.client.dataset(run["defaultDatasetId"]).iterate_items()
        )
        bars: list[OHLCVBar] = []
        for item in items:
            try:
                bar = OHLCVBar(
                    timestamp=datetime.fromtimestamp(
                        float(item.get("openTime", item.get("timestamp", 0))) / 1000,
                        tz=timezone.utc,
                    ),
                    open=float(item.get("open", item.get("o", 0))),
                    high=float(item.get("high", item.get("h", 0))),
                    low=float(item.get("low", item.get("l", 0))),
                    close=float(item.get("close", item.get("c", 0))),
                    volume=float(item.get("volume", item.get("v", 0))),
                )
                bars.append(bar)
            except (KeyError, ValueError, TypeError) as parse_err:
                self._log.warning(
                    "fetch_ohlcv.parse_skip", error=str(parse_err)
                )
                continue
        self._log.info(
            "fetch_ohlcv.apify.done", symbol=symbol, bars_fetched=len(bars)
        )
        return bars

    def _fetch_via_binance(
        self, symbol: str, interval: str, limit: int
    ) -> list[OHLCVBar]:
        """
        Fetch via Binance public REST API — no API key required.
        https://binance-docs.github.io/apidocs/spot/en/#kline-candlestick-data
        """
        self._log.info(
            "fetch_ohlcv.binance.start", symbol=symbol, interval=interval
        )
        url = "https://api.binance.com/api/v3/klines"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": min(limit, 1000),  # Binance max is 1000
        }
        try:
            with httpx.Client(timeout=15) as client:
                resp = client.get(url, params=params)
                resp.raise_for_status()
                raw_klines = resp.json()

            bars: list[OHLCVBar] = []
            for k in raw_klines:
                # Binance kline format:
                # [openTime, open, high, low, close, volume, closeTime, ...]
                bar = OHLCVBar(
                    timestamp=datetime.fromtimestamp(
                        k[0] / 1000, tz=timezone.utc
                    ),
                    open=float(k[1]),
                    high=float(k[2]),
                    low=float(k[3]),
                    close=float(k[4]),
                    volume=float(k[5]),
                )
                bars.append(bar)

            self._log.info(
                "fetch_ohlcv.binance.done",
                symbol=symbol,
                bars_fetched=len(bars),
            )
            return bars
        except Exception as e:
            self._log.error(
                "fetch_ohlcv.binance.error", symbol=symbol, error=str(e)
            )
            raise
