from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/edgeiq"

    # JWT
    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 10080  # 7 days

    # Kalshi (RSA key auth)
    kalshi_api_base: str = "https://api.elections.kalshi.com/trade-api/v2"
    kalshi_key_id: str = ""
    kalshi_private_key_pem: str = ""

    # Mistral
    mistral_api_key: str = ""

    # Tavily
    tavily_api_key: str = ""

    # ESPN
    espn_api_base: str = "https://site.api.espn.com/apis/site/v2/sports"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()