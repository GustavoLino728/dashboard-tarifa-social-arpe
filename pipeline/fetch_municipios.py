"""Busca municípios de PE na API do IBGE e escreve CSV base."""
import csv
import sys
from pathlib import Path

import httpx

from .domain import CONCESSIONARIA_SEM, MUNICIPIOS_AUTONOMOS
from .normalize import normalize_municipio_name

# TODO: preencher os 24 municípios da VITA Sertão.
VITA_SERTAO: set[str] = set()

URL = "https://servicodados.ibge.gov.br/api/v1/localidades/estados/PE/municipios"


def fetch_and_write(csv_path: Path) -> None:
    data = httpx.get(URL, timeout=30).json()
    data.sort(key=lambda m: m["nome"])
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "codigo_ibge", "nome", "nome_normalizado",
            "latitude", "longitude", "concessionaria_agua",
        ])
        for m in data:
            nome = m["nome"]
            norm = normalize_municipio_name(nome)
            if norm in MUNICIPIOS_AUTONOMOS:
                conc = CONCESSIONARIA_SEM
            elif norm in VITA_SERTAO:
                conc = "VITA Sertão"
            else:
                conc = "AQUA Pernambuco"
            w.writerow([m["id"], nome, norm, "", "", conc])
    print(f"✓ {len(data)} municípios → {csv_path}")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("seeds/municipios_pe.csv")
    fetch_and_write(target)