from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "NoCapSkills API"
    app_version: str = "1.0.0"
    database_url: str = f"sqlite:///{(BASE_DIR / 'nocapskills.db').as_posix()}"
    data_dir: Path = BASE_DIR / "data"
    embedding_model: str = "all-MiniLM-L6-v2"
    enable_semantic_model: bool = True
    semantic_threshold: float = 0.72
    semantic_strong_threshold: float = 0.85
    llm_api_key: str | None = None


settings = Settings()
