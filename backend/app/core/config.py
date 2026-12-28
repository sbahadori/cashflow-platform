
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Cash Flow Management Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    DATABASE_URL: str = (
        "postgresql+psycopg://cashflow:cashflow123@db:5432/cashflow"
    )

    API_PREFIX: str = "/api"

    CORS_ORIGINS: str = "http://localhost:5173"

    DEFAULT_CURRENCY: str = "IRR"
    SESSION_COOKIE_NAME: str = "cashflow_session"
    SESSION_TTL_HOURS: int = 12
    SESSION_COOKIE_SECURE: bool = False
    SESSION_COOKIE_SAMESITE: str = "lax"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

    @property
    def cors_origins_list(self):
        return [
            item.strip()
            for item in self.CORS_ORIGINS.split(",")
            if item.strip()
        ]


settings = Settings()

