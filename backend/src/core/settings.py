import enum
import functools
import pathlib
from typing import Literal

import pydantic
import pydantic_settings

_MIN_JWT_SECRET_LENGTH = 32
_MIN_ADMIN_PASSWORD_LENGTH = 8


class AppEnv(enum.Enum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"
    TEST = "test"


class Settings(pydantic_settings.BaseSettings):
    model_config = pydantic_settings.SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        validate_default=True,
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

    DATABASE_URL: str = "postgresql+asyncpg://bees:bees-local-dev@localhost:5432/bees"

    JWT_SECRET: pydantic.SecretStr = pydantic.SecretStr(
        "local-dev-only-jwt-secret-change-me-before-production"
    )
    JWT_ALGORITHM: Literal["HS256", "HS384", "HS512"] = "HS256"
    ACCESS_TOKEN_TTL_MINUTES: int = pydantic.Field(default=30, gt=0, le=1440)
    REFRESH_TOKEN_TTL_DAYS: int = pydantic.Field(default=30, gt=0, le=365)

    ADMIN_EMAIL: pydantic.EmailStr = "admin@example.com"
    ADMIN_PASSWORD: pydantic.SecretStr = pydantic.SecretStr("change-me-admin")
    ADMIN_NAME: str = "Administrator"

    @pydantic.model_validator(mode="after")
    def _load_token_from_file(self) -> "Settings":
        if self.RANCHER_API_TOKEN_FILE:
            path = pathlib.Path(self.RANCHER_API_TOKEN_FILE)
            if path.is_file():
                self.RANCHER_API_TOKEN = path.read_text().strip()
        return self

    @pydantic.field_validator("JWT_SECRET")
    @classmethod
    def _validate_jwt_secret(cls, value: pydantic.SecretStr) -> pydantic.SecretStr:
        if len(value.get_secret_value()) < _MIN_JWT_SECRET_LENGTH:
            raise ValueError("JWT_SECRET должен содержать не менее 32 символов")
        return value

    @pydantic.field_validator("ADMIN_PASSWORD")
    @classmethod
    def _validate_admin_password(cls, value: pydantic.SecretStr) -> pydantic.SecretStr:
        if len(value.get_secret_value()) < _MIN_ADMIN_PASSWORD_LENGTH:
            raise ValueError("ADMIN_PASSWORD должен содержать не менее 8 символов")
        return value

    @pydantic.field_validator("ADMIN_NAME")
    @classmethod
    def _validate_admin_name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("ADMIN_NAME не может быть пустым")
        return name


@functools.lru_cache
def get_settings() -> Settings:
    return Settings()
