from datetime import datetime
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from .models import (
    Competencia, Concessionaria, FatoCadastramento, FatoFaturamento,
    LogIngestao, Municipio, PerfilImovel,
)
from .normalize import competencia_date


def get_or_create_competencia(s: Session, ano: int, mes: int) -> Competencia:
    comp = s.scalar(select(Competencia).where(Competencia.ano == ano, Competencia.mes == mes))
    if comp:
        return comp
    comp = Competencia(ano=ano, mes=mes, data_ref=competencia_date(ano, mes))
    s.add(comp)
    s.flush()
    return comp


def get_or_create_perfil(s: Session, codigo: str, servico: str = "agua") -> PerfilImovel:
    p = s.scalar(select(PerfilImovel).where(PerfilImovel.codigo == codigo))
    if p:
        return p
    p = PerfilImovel(codigo=codigo, descricao=codigo, servico=servico)
    s.add(p)
    s.flush()
    return p


def upsert_cadastramento(s: Session, rows: list[dict]) -> tuple[int, int]:
    """UPSERT idempotente. Retorna (carregadas, rejeitadas)."""
    carregadas = rejeitadas = 0

    for r in rows:
        stmt = pg_insert(FatoCadastramento).values(
            competencia_id=r["competencia_id"],
            municipio_codigo_ibge=r["municipio_codigo_ibge"],
            concessionaria_id=r["concessionaria_id"],
            servico=r["servico"],
            economias_residenciais_ativas=r["economias_residenciais_ativas"],
            economias_beneficiadas_tspe=r["economias_beneficiadas_tspe"],
            status_qualidade=r["status_qualidade"],
            fonte_arquivo=r["fonte_arquivo"],
            fonte_aba=r.get("fonte_aba"),
            fonte_hash=r["fonte_hash"],
            carregado_em=datetime.utcnow(),
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=[
                "competencia_id", "municipio_codigo_ibge", "servico", "concessionaria_id",
            ],
            set_={
                "economias_residenciais_ativas": stmt.excluded.economias_residenciais_ativas,
                "economias_beneficiadas_tspe": stmt.excluded.economias_beneficiadas_tspe,
                "status_qualidade": stmt.excluded.status_qualidade,
                "fonte_arquivo": stmt.excluded.fonte_arquivo,
                "fonte_aba": stmt.excluded.fonte_aba,
                "fonte_hash": stmt.excluded.fonte_hash,
                "carregado_em": stmt.excluded.carregado_em,
            },
        )
        s.execute(stmt)
        carregadas += 1

    return carregadas, rejeitadas


def upsert_faturamento(s: Session, rows: list[dict]) -> tuple[int, int]:
    carregadas = rejeitadas = 0
    for r in rows:
        stmt = pg_insert(FatoFaturamento).values(
            competencia_id=r["competencia_id"],
            municipio_codigo_ibge=r["municipio_codigo_ibge"],
            perfil_imovel_id=r["perfil_imovel_id"],
            concessionaria_id=r["concessionaria_id"],
            servico=r["servico"],
            valor_faturado=r["valor_faturado"],
            status_qualidade=r["status_qualidade"],
            fonte_arquivo=r["fonte_arquivo"],
            fonte_aba=r.get("fonte_aba"),
            fonte_hash=r["fonte_hash"],
            carregado_em=datetime.utcnow(),
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=[
                "competencia_id", "municipio_codigo_ibge", "perfil_imovel_id",
                "servico", "concessionaria_id",
            ],
            set_={
                "valor_faturado": stmt.excluded.valor_faturado,
                "status_qualidade": stmt.excluded.status_qualidade,
                "fonte_arquivo": stmt.excluded.fonte_arquivo,
                "fonte_aba": stmt.excluded.fonte_aba,
                "fonte_hash": stmt.excluded.fonte_hash,
                "carregado_em": stmt.excluded.carregado_em,
            },
        )
        s.execute(stmt)
        carregadas += 1
    return carregadas, rejeitadas


def registrar_log(s: Session, *, tipo_fato: str, fonte_arquivo: str,
                  fonte_aba: str | None, fonte_hash: str,
                  competencia_id: int | None, lidas: int, carregadas: int,
                  rejeitadas: int, status: str,
                  mensagem: str | None = None,
                  descricao: str | None = None) -> LogIngestao:
    log = LogIngestao(
        tipo_fato=tipo_fato,
        fonte_arquivo=fonte_arquivo,
        descricao=descricao,
        fonte_aba=fonte_aba,
        fonte_hash=fonte_hash,
        competencia_id=competencia_id,
        linhas_lidas=lidas,
        linhas_carregadas=carregadas,
        linhas_rejeitadas=rejeitadas,
        status=status,
        mensagem_erro=mensagem,
        finalizado_em=datetime.utcnow(),
    )
    s.add(log)
    s.flush()
    return log