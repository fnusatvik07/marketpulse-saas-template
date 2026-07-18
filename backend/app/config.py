"""All configuration, read once from the environment (.env locally, GitHub
Secrets -> Cloud Run in production). Nothing here is hardcoded."""
import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Supabase
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    postgres_uri: str = ""

    # LLM / scraping
    openai_api_key: str = ""

    # LangSmith tracing
    langsmith_tracing: str = "false"
    langsmith_endpoint: str = "https://api.smith.langchain.com"
    langsmith_api_key: str = ""
    langsmith_project: str = "marketpulse"

    # Admin (comma-separated emails)
    admin_emails: str = ""

    # Server
    port: int = 8080

    @property
    def admin_email_set(self) -> set[str]:
        return {e.strip().lower() for e in self.admin_emails.split(",") if e.strip()}


settings = Settings()

# Make LangSmith config visible to langchain (which reads os.environ directly),
# whether the values came from .env (local) or Cloud Run env vars (prod).
if settings.langsmith_api_key:
    os.environ["LANGSMITH_TRACING"] = settings.langsmith_tracing
    os.environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint
    os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
    # Legacy aliases for broad langchain-version compatibility.
    os.environ["LANGCHAIN_TRACING_V2"] = settings.langsmith_tracing
    os.environ["LANGCHAIN_ENDPOINT"] = settings.langsmith_endpoint
    os.environ["LANGCHAIN_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project
