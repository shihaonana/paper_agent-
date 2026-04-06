from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_base_url: str = Field(default="https://api.openai.com/v1", alias="OPENAI_BASE_URL")
    model_name: str = Field(default="gpt-4.1-mini", alias="MODEL_NAME")

    app_env: str = Field(default="dev", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    data_dir: Path = Field(default=Path("./data"), alias="DATA_DIR")

    semantic_scholar_api_key: Optional[str] = Field(default=None, alias="SEMANTIC_SCHOLAR_API_KEY")

    default_excel_name: str = Field(default="paper_analysis.xlsx", alias="DEFAULT_EXCEL_NAME")
    max_papers_per_topic: int = Field(default=10, alias="MAX_PAPERS_PER_TOPIC")
    analyze_top_k: int = Field(default=3, alias="ANALYZE_TOP_K")
    enable_semantic_scholar: bool = Field(default=True, alias="ENABLE_SEMANTIC_SCHOLAR")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    return settings