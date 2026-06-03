from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"

    search_timeout_sec: int = 120
    max_agent_steps: int = 15
    cache_ttl_sec: int = 1800
    playwright_headless: bool = True
    store_search_concurrency: int = 1

    redis_url: str = "redis://localhost:6379/0"
    use_redis: bool = False

    port: int = 8000


settings = Settings()
