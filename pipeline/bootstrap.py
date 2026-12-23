"""Bootstrap: cria tabelas, aplica colunas novas, views e seeds."""
from pathlib import Path

from sqlalchemy import text

from .db import engine
from .models import Base
from .seed import seed_all


# Mini-migrations idempotentes. Toda nova coluna adicionada em models.py entra aqui
# para que bancos já existentes convirjam sem precisar de Alembic (por enquanto).
_ENSURE_COLUMNS: list[tuple[str, str, str, str | None]] = [
    ("municipio", "concessionaria_agua_id", "SMALLINT", "concessionaria(id)"),
    ("log_ingestao", "descricao", "VARCHAR(255)", None),
]


def create_tables() -> None:
    Base.metadata.create_all(engine)


def ensure_columns() -> None:
    with engine.begin() as conn:
        for tabela, coluna, tipo, ref in _ENSURE_COLUMNS:
            ref_sql = f" REFERENCES {ref}" if ref else ""
            conn.execute(text(
                f"ALTER TABLE {tabela} "
                f"ADD COLUMN IF NOT EXISTS {coluna} {tipo}{ref_sql}"
            ))


def apply_views(views_sql_path: Path | None = None) -> None:
    views_sql_path = views_sql_path or (
        Path(__file__).parent.parent / "api" / "sql" / "views.sql"
    )
    sql = views_sql_path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        for stmt in sql.split(";"):
            stmt = stmt.strip()
            if stmt:
                conn.execute(text(stmt))


def ensure_municipios_csv(seed_dir: Path) -> Path:
    csv_path = seed_dir / "municipios_pe.csv"
    if csv_path.exists() and csv_path.stat().st_size > 100:
        return csv_path

    print(f"⚠️  {csv_path} não encontrado. Gerando via API do IBGE...")
    from .fetch_municipios import fetch_and_write
    fetch_and_write(csv_path)
    print("⚠️  CSV gerado SEM latitude/longitude.")
    print(f"     Edite {csv_path} e adicione as coordenadas para o mapa funcionar.")
    print("     Depois re-execute 'docker compose run --rm bootstrap'.")
    return csv_path


def run() -> None:
    print("→ Criando tabelas...")
    create_tables()
    print("✓ Tabelas criadas")

    print("→ Garantindo colunas novas...")
    ensure_columns()
    print("✓ Colunas ok")

    print("→ Aplicando views...")
    apply_views()
    print("✓ Views aplicadas")

    print("→ Populando seeds...")
    seed_dir = Path(__file__).parent.parent / "seeds"
    ensure_municipios_csv(seed_dir)
    seed_all(seed_dir)
    print("✓ Seeds carregados")

    print("\n✅ Bootstrap concluído.")


if __name__ == "__main__":
    run()