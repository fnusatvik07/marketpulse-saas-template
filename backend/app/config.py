"""All configuration, read once from the environment (.env locally, GitHub
Secrets -> Cloud Run in production). Nothing here is hardcoded."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Look for a .env file, ignore any extra vars we don't declare.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Supabase
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""       # HS256 secret used to verify user JWTs
    postgres_uri: str = ""

    # LLM / scraping (used from Level 9 onward)
    openai_api_key: str = ""

    # Server
    port: int = 8080


settings = Settings()
