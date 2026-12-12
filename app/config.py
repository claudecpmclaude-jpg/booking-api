from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./booking.db"
    jwt_secret: str = "dev-secret-change-me-dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60
    # Appointments are stored as wall-clock times in this zone.
    timezone: str = "America/Sao_Paulo"


settings = Settings()
