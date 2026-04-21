from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    target_llm_endpoint: str = "http://localhost:11434"
    local_api_key: str = "dev-api-key-change-me"
    azure_auth_enabled: bool = False
    azure_resource_scope: str = ""
    mock_upstream_api_key: str = ""
    target_api_version: str = ""
    log_level: str = "INFO"
    request_timeout_connect: float = 5.0
    request_timeout_read: float = 120.0

    model_config = {
        "env_file": ("local_credentials.env", ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache
def get_settings() -> Settings:
    return Settings()
