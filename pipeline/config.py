from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/tarifa_social"
    seed_dir: Path = Path(__file__).parent.parent / "seeds"

    # Domínio: PE e água por enquanto
    uf_alvo: str = "PE"
    servico_padrao: str = "agua"

    # Ingestão
    rejeitar_competencia_futura: bool = True
    variacao_atipica_pct: float = 40.0   # acima disso, marca como divergente


settings = Settings()