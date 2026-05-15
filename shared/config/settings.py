from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Sentinal OpsCenter"
    log_level: str = "info"
    database_url: str = "sqlite+aiosqlite:///./data/sentinal.db"

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    omium_api_key: str = ""
    omium_project: str = "sentinal-opscenter"

    github_token: str = ""
    tavily_api_key: str = ""
    discord_webhook_url: str = ""

    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
