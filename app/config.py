from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict


load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    nvidia_api_key: str = ""
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_chat_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    nvidia_embed_model: str = "nvidia/nemotron-3.5-embed-1b"
    chroma_persist_dir: str = "data/chroma_db"
    exports_dir: str = "exports"
    visitor_db_path: str = "data/visitors.db"
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    resend_api_key: str = ""
    mail_from: str = "Mainak Sen <onboarding@resend.dev>"
    smtp_host: str = ""
    smtp_port: int = 465
    smtp_user: str = ""
    smtp_pass: str = ""
    owner_notify_email: str = "mainak1331sen@gmail.com"
    linkedin_url: str = "https://www.linkedin.com/in/techmainak001/"
    portfolio_url: str = "https://ms-portfolio-ht7p.onrender.com/"
    admin_key: str = ""
    app_title: str = "Mainak Sen — AI & Systems Storefront"

    def model_post_init(self, __context: object) -> None:
        Path(self.chroma_persist_dir).mkdir(parents=True, exist_ok=True)
        Path(self.exports_dir).mkdir(parents=True, exist_ok=True)


settings = Settings()
