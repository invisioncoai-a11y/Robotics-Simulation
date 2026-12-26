import json
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    database_url: str = Field(
        default="mysql+pymysql://root:root@localhost:3306/robotics_lab",
        alias="DATABASE_URL"
    )
    test_database_url: str = Field(
        default="mysql+pymysql://root:root@localhost:3306/robotics_lab_test",
        alias="TEST_DATABASE_URL"
    )
    host: str = Field(default="127.0.0.1", alias="HOST")
    port: int = Field(default=8000, alias="PORT")
    environment: str = Field(default="development", alias="ENVIRONMENT")
    cors_origins: str = Field(
        default='["http://localhost:5173","http://localhost:3000","http://127.0.0.1:5173"]',
        alias="CORS_ORIGINS"
    )
    worker_concurrency: int = Field(default=2, alias="WORKER_CONCURRENCY")
    worker_poll_interval: float = Field(default=1.0, alias="WORKER_POLL_INTERVAL")
    use_external_worker: bool = Field(default=False, alias="USE_EXTERNAL_WORKER")
    enable_docs: Optional[bool] = Field(default=None, alias="ENABLE_DOCS")
    api_access_token: str = Field(default="", alias="API_ACCESS_TOKEN")
    rate_limit_requests_per_minute: int = Field(default=30, alias="RATE_LIMIT_RPM")
    max_active_experiments: int = Field(default=10, alias="MAX_ACTIVE_EXPERIMENTS")
    max_request_bytes: int = Field(default=1_048_576, alias="MAX_REQUEST_BYTES")

    @property
    def docs_enabled(self) -> bool:
        if self.enable_docs is not None:
            return bool(self.enable_docs)
        return self.environment.strip().lower() != "production"

    @property
    def parsed_cors_origins(self) -> List[str]:
        try:
            return json.loads(self.cors_origins)
        except Exception:
            return ["http://localhost:5173", "http://127.0.0.1:5173"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

