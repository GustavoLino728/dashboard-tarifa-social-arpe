import csv
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import session_scope
from .models import Concessionaria, Municipio, PerfilImovel, Uf

DEFAULT_CONCESSIONARIAS = [
    ("AQUA Pernambuco", "PE", "agua", "distribuicao"),
    ("VITA Sertão", "PE", "agua", "distribuicao"),
    ("Sem concessionária", "PE", "agua", "autonomo"),
]

DEFAULT_PERFIS = [
    ("TARIFA SOCIAL PE", "Tarifa Social Pernambucana", "agua"),
]


def _load_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def seed_ufs(s: Session) -> None:
    if not s.scalar(select(Uf).where(Uf.sigla == "PE")):
        s.add(Uf(sigla="PE", nome="Pernambuco"))
    s.flush()   # garante que UF existe antes das concessionárias


def seed_perfis(s: Session) -> None:
    for codigo, descricao, servico in DEFAULT_PERFIS:
        if not s.scalar(select(PerfilImovel).where(PerfilImovel.codigo == codigo)):
            s.add(PerfilImovel(codigo=codigo, descricao=descricao, servico=servico))
    s.flush()


def seed_concessionarias(s: Session) -> dict[str, int]:
    nome_para_id: dict[str, int] = {}
    for nome, uf, servico, tipo in DEFAULT_CONCESSIONARIAS:
        c = s.scalar(select(Concessionaria).where(
            Concessionaria.nome == nome,
            Concessionaria.uf == uf,
            Concessionaria.servico == servico,
        ))
        if not c:
            c = Concessionaria(nome=nome, uf=uf, servico=servico, tipo=tipo)
            s.add(c)
            s.flush()
        nome_para_id[nome] = c.id
    return nome_para_id


def seed_municipios(s: Session, seed_dir: Path, conc_por_nome: dict[str, int]) -> None:
    for r in _load_csv(seed_dir / "municipios_pe.csv"):
        m = s.scalar(select(Municipio).where(Municipio.codigo_ibge == r["codigo_ibge"]))
        lat = float(r["latitude"]) if r["latitude"] else None
        lng = float(r["longitude"]) if r["longitude"] else None
        conc_id = conc_por_nome.get(r["concessionaria_agua"])

        if not m:
            s.add(Municipio(
                codigo_ibge=r["codigo_ibge"],
                nome=r["nome"],
                nome_normalizado=r["nome_normalizado"],
                uf="PE",
                latitude=lat,
                longitude=lng,
                concessionaria_agua_id=conc_id,
            ))
        else:
            m.nome = r["nome"]
            m.nome_normalizado = r["nome_normalizado"]
            if lat is not None:
                m.latitude = lat
                m.longitude = lng
            m.concessionaria_agua_id = conc_id
    s.flush()


def seed_all(seed_dir: Path | None = None) -> None:
    seed_dir = seed_dir or Path(__file__).parent.parent / "seeds"
    with session_scope() as s:
        seed_ufs(s)
        seed_perfis(s)
        conc_por_nome = seed_concessionarias(s)
        seed_municipios(s, seed_dir, conc_por_nome)