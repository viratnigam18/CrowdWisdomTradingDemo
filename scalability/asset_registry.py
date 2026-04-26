"""Asset Registry — centralized configuration for all supported crypto assets."""

from dataclasses import dataclass


@dataclass
class AssetConfig:
    """Configuration for a single tradable asset."""
    symbol: str           # "BTC"
    apify_symbol: str     # "BTCUSDT"
    polymarket_slug: str
    kalshi_ticker: str


ASSET_REGISTRY: dict[str, AssetConfig] = {
    "BTC": AssetConfig(
        "BTC",
        "BTCUSDT",
        "will-bitcoin-price-be-higher-in-5-minutes",
        "KXBTC-5MIN",
    ),
    "ETH": AssetConfig(
        "ETH",
        "ETHUSDT",
        "will-ethereum-price-be-higher-in-5-minutes",
        "KXETH-5MIN",
    ),
    # Easily extendable:
    # "SOL": AssetConfig("SOL", "SOLUSDT", "will-solana-price-be-higher-in-5-minutes", "KXSOL-5MIN"),
    # "BNB": AssetConfig("BNB", "BNBUSDT", "will-bnb-price-be-higher-in-5-minutes", "KXBNB-5MIN"),
}


def get_all_assets() -> list[str]:
    """Return all registered asset symbols."""
    return list(ASSET_REGISTRY.keys())
