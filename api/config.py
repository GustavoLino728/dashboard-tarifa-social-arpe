import json
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    database_url: str

    cors_origins: list[str] = []

    servico_padrao: str = "agua"
    uf_alvo: str = "PE"

    log_level: str = "INFO"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors(cls, v):
        """Aceita JSON array, CSV ou lista já parseada."""
        if v is None or v == "":
            return []
        if isinstance(v, list):
            return v
        if isinstance(v, str):
            s = v.strip()
            if s.startswith("["):
                try:
                    parsed = json.loads(s)
                    if isinstance(parsed, list):
                        return [str(x).strip() for x in parsed if str(x).strip()]
                except json.JSONDecodeError as e:
                    raise ValueError(f"CORS_ORIGINS inválido como JSON: {e}") from e
            return [o.strip() for o in s.split(",") if o.strip()]
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    s = Settings()
    print(f"[config] database_url={s.database_url.split('@')[-1]}")
    print(f"[config] cors_origins={s.cors_origins}")
    print(f"[config] servico_padrao={s.servico_padrao} uf_alvo={s.uf_alvo}")
    return s


settings = get_settings()