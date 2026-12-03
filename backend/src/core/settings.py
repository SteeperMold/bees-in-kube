import enum
import functools

import pydantic_settings

import pathlib

import pydantic


class AppEnv(enum.Enum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"
    TEST = "test"


class Settings(pydantic_settings.BaseSettings):
    model_config = pydantic_settings.SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_TITLE: str = "Bees-In-Kube API"
    APP_ENV: AppEnv = AppEnv.DEVELOPMENT

    RANCHER_BASE_URL: str = "https://localhost"

    RANCHER_API_TOKEN: str = "YOUR_API_TOKEN"
    RANCHER_API_TOKEN_FILE: str | None = None

    RANCHER_VERIFY_SSL: bool = False
    RANCHER_TIMEOUT: float = 10.0
    
    RANCHER_PUBLIC_URL: str | None = None
    RANCHER_CLUSTER_ID: str = "local"

    SANDBOX_NAMESPACE_TIMEOUT: float = 120.0
    SANDBOX_POLL_INTERVAL: float = 2.0

    @pydantic.model_validator(mode="after")
    def _load_token_from_file(self) -> "Settings":
        if self.RANCHER_API_TOKEN_FILE:
            path = pathlib.Path(self.RANCHER_API_TOKEN_FILE)
            if path.is_file():
                self.RANCHER_API_TOKEN = path.read_text().strip()
        return self

@functools.lru_cache
def get_settings() -> Settings:
    return Settings()
