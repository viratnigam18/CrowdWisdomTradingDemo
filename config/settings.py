from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openrouter_api_key: str = "your_openrouter_key_here"
    openrouter_model: str = "google/gemma-4-31b-it:free"

    apify_api_token: str = "your_apify_token_here"

    polymarket_api_base: str = "https://gamma-api.polymarket.com"

    kalshi_api_base: str = "https://trading-api.kalshi.com/trade-api/v2"
    kalshi_email: str = ""
    kalshi_password: str = ""

    kronos_model_path: str = "vendor/kronos/checkpoints/kronos_base.pt"

    log_level: str = "INFO"
    environment: str = "development"


settings = Settings()
