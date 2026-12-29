from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "pds-incident-api"
    app_version: str = "1.0.0"
    environment: str = "dev"
    log_level: str = "INFO"

    class Config:
        env_prefix = "APP_"


settings = Settings()
