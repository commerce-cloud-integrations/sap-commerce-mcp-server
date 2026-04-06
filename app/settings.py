"""Application settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from typing import Any, cast

from dotenv import load_dotenv
from pydantic import AnyHttpUrl, Field, computed_field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()

DEFAULT_SAP_BASE_URL = cast(AnyHttpUrl, "https://localhost:9002")


class Settings(BaseSettings):
    """Centralised configuration for the OCC MCP server."""

    # Base URL and path configuration
    sap_base_url: AnyHttpUrl = Field(
        DEFAULT_SAP_BASE_URL,
        alias="SAP_BASE_URL",
        validation_alias="SAP_BASE_URL",
    )
    occ_api_path: str = Field("/occ/v2", alias="OCC_API_PATH")
    oauth_path: str = Field("/authorizationserver/oauth/token", alias="OAUTH_PATH")
    asm_path: str = Field("/assistedservicewebservices", alias="ASM_PATH")
    
    # OCC settings
    occ_default_fields: str = Field("DEFAULT", alias="OCC_DEFAULT_FIELDS")
    occ_accept: str = Field("application/json", alias="OCC_ACCEPT")
    occ_timeout_seconds: int = Field(30, alias="OCC_TIMEOUT_SECONDS", ge=1)
    occ_retry_attempts: int = Field(3, alias="OCC_RETRY_ATTEMPTS", ge=1)
    occ_retry_backoff_max_seconds: float = Field(
        10.0, alias="OCC_RETRY_BACKOFF_MAX_SECONDS", gt=0.0
    )
    occ_ssl_verify: bool = Field(True, alias="OCC_SSL_VERIFY")

    # Test/Demo configuration
    default_base_site: str = Field("apparel-uk", alias="DEFAULT_BASE_SITE")
    default_test_customer: str = Field("women@hybris.com", alias="DEFAULT_TEST_CUSTOMER")

    # OAuth credentials
    oauth_client_id: str | None = Field(None, alias="OAUTH_CLIENT_ID")
    oauth_client_secret: str | None = Field(None, alias="OAUTH_CLIENT_SECRET")
    oauth_scope: str | None = Field(None, alias="OAUTH_SCOPE")
    oauth_username: str | None = Field(None, alias="OAUTH_USERNAME")
    oauth_password: str | None = Field(None, alias="OAUTH_PASSWORD")

    occ_basic_auth_user: str | None = Field(None, alias="OCC_BASIC_AUTH_USER")
    occ_basic_auth_password: str | None = Field(None, alias="OCC_BASIC_AUTH_PASSWORD")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator(
        "oauth_client_id",
        "oauth_client_secret",
        "oauth_scope",
        "oauth_username",
        "oauth_password",
        "occ_basic_auth_user",
        "occ_basic_auth_password",
        mode="before",
    )
    @classmethod
    def _empty_string_to_none(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @computed_field  # type: ignore[prop-decorator]
    @property
    def occ_base_url(self) -> str:
        """Return the full OCC API base URL."""
        return f"{str(self.sap_base_url).rstrip('/')}{self.occ_api_path}"
    
    @computed_field  # type: ignore[prop-decorator]
    @property
    def oauth_token_url(self) -> str:
        """Return the full OAuth token URL."""
        return f"{str(self.sap_base_url).rstrip('/')}{self.oauth_path}"
    
    @computed_field  # type: ignore[prop-decorator]
    @property
    def asm_base_url(self) -> str:
        """Return the full ASM API base URL."""
        return f"{str(self.sap_base_url).rstrip('/')}{self.asm_path}"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def use_oauth(self) -> bool:
        """Return whether OAuth credentials are configured."""
        return bool(self.oauth_client_id and self.oauth_client_secret)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def use_basic_auth(self) -> bool:
        """Return whether Basic Auth credentials are configured."""
        return bool(self.occ_basic_auth_user and self.occ_basic_auth_password)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def accepts_json(self) -> bool:
        """Determine if the requested Accept header expects JSON responses."""
        return "json" in self.occ_accept.lower()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Retrieve a cached `Settings` instance."""
    return Settings.model_validate({})


settings = get_settings()
