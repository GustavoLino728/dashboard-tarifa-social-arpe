from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/tarifa_social"
    cors_origins: list[str] = ["http://localhost:3000"]
    servico_padrao: str = "agua"


settings = Settings()