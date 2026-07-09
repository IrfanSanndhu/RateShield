from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    project_name: str = "RateShield"
    database_url: str
    redis_url: str
    api_key_pepper: str
    admin_token: str
    rate_limit_count: int = 10
    rate_limit_window_seconds: int = 10
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)


settings = Settings()
