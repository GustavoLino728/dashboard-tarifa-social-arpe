from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import readers, validators, loaders
from .config import settings
from .db import session_scope
from .domain import resolver_concessionaria
from .models import Concessionaria, Municipio, PerfilImovel, FatoCadastramento, Competencia


def carregar_contexto(s: Session) -> dict:
    municipios = s.scalars(select(Municipio)).all()
    perfis = s.scalars(select(PerfilImovel)).all()
    concs = s.scalars(select(Concessionaria)).all()

    municipios_por_norm = {m.nome_normalizado: m for m in municipios}
    concs_por_nome = {c.nome: c for c in concs}
    perfis_por_codigo = {p.codigo: p for p in perfis}

    mapa_conc_explicito = {
        m.nome_normalizado: c.nome
        for m in municipios
        for c in [concs_por_nome.get("AQUA Pernambuco")]  # placeholder; ajustar se municipio tem FK
        if c is not None
    }
    # Se a tabela municipio tiver FK para concessionaria, o mapa é direto:
    # mapa_conc_explicito = {m.nome_normalizado: m.concessionaria.nome for m in municipios if m.concessionaria}

    return {
        "municipios_por_norm": municipios_por_norm,
        "concs_por_nome": concs_por_nome,
        "perfis_por_codigo": perfis_por_codigo,
        "mapa_conc_explicito": mapa_conc_explicito,
    }


def _resolver_municipio_e_conc(row: dict, ctx: dict) -> tuple[Municipio, Concessionaria]:
    mun = ctx["municipios_por_norm"][row["municipio_norm"]]
    nome_conc = resolver_concessionaria(row["municipio_norm"], ctx["mapa_conc_explicito"])
    conc = ctx["concs_por_nome"].get(nome_conc)
    if not conc:
        raise ValueError(f"Concessionária '{nome_conc}' não cadastrada no seed.")
    return mun, conc


def processar_cadastramento(path: Path, s: Session) -> dict:
    ctx = carregar_contexto(s)
    fhash = readers.file_hash(path)
    competencia, linhas = readers.read_cadastramento(path)
    ano, mes = competencia
    comp_row = loaders.get_or_create_competencia(s, ano, mes)

    lidas = len(linhas)
    carregadas = rejeitadas = 0
    erros: list[str] = []
    prepared: list[dict] = []

    for row in linhas:
        ok, err = validators.validar_linha_cadastro(row, ctx)
        if not ok:
            rejeitadas += 1
            erros.append(f"{row['municipio_norm']}: {err}")
            continue
        mun, conc = _resolver_municipio_e_conc(row, ctx)
        prepared.append({
            "competencia_id": comp_row.id,
            "municipio_codigo_ibge": mun.codigo_ibge,
            "concessionaria_id": conc.id,
            "servico": settings.servico_padrao,
            "economias_residenciais_ativas": row["economias_residenciais_ativas"],
            "economias_beneficiadas_tspe": row["economias_beneficiadas_tspe"],
            "status_qualidade": "validado",
            "fonte_arquivo": path.name,
            "fonte_aba": "Sheet1",
            "fonte_hash": fhash,
        })

    carregadas, _ = loaders.upsert_cadastramento(s, prepared)
    status = "sucesso" if rejeitadas == 0 else ("parcial" if carregadas > 0 else "falha")

    log = loaders.registrar_log(
        s, tipo_fato="cadastramento", fonte_arquivo=path.name, fonte_aba="Sheet1",
        fonte_hash=fhash, competencia_id=comp_row.id,
        lidas=lidas, carregadas=carregadas, rejeitadas=rejeitadas,
        status=status,
        mensagem="; ".join(erros[:10]) if erros else None,
    )
    return {
        "tipo": "cadastramento",
        "status": status,
        "lidas": lidas,
        "carregadas": carregadas,
        "rejeitadas": rejeitadas,
        "competencia_id": comp_row.id,
        "log_id": log.id,
        "mensagem_erro": log.mensagem_erro,
    }


def processar_faturamento(path: Path, s: Session) -> dict:
    ctx = carregar_contexto(s)
    fhash = readers.file_hash(path)
    linhas = readers.read_faturamento(path)
    if not linhas:
        return {"tipo": "faturamento", "status": "falha", "lidas": 0,
                "carregadas": 0, "rejeitadas": 0, "competencia_id": None,
                "log_id": None, "mensagem_erro": "arquivo sem linhas válidas"}

    competencia = linhas[0]["competencia"]
    comp_row = loaders.get_or_create_competencia(s, *competencia)

    lidas = len(linhas)
    carregadas = rejeitadas = 0
    erros: list[str] = []
    prepared: list[dict] = []

    for row in linhas:
        ok, err = validators.validar_linha_faturamento(row, ctx)
        if not ok:
            rejeitadas += 1
            erros.append(f"{row['municipio_norm']}: {err}")
            continue
        mun, conc = _resolver_municipio_e_conc(row, ctx)
        perfil_cod = row["perfil_imovel"] or "TARIFA SOCIAL PE"
        perfil = loaders.get_or_create_perfil(s, perfil_cod)
        prepared.append({
            "competencia_id": comp_row.id,
            "municipio_codigo_ibge": mun.codigo_ibge,
            "perfil_imovel_id": perfil.id,
            "concessionaria_id": conc.id,
            "servico": settings.servico_padrao,
            "valor_faturado": row["valor_faturado"],
            "status_qualidade": "validado",
            "fonte_arquivo": path.name,
            "fonte_aba": "Sheet1",
            "fonte_hash": fhash,
        })

    carregadas, _ = loaders.upsert_faturamento(s, prepared)
    status = "sucesso" if rejeitadas == 0 else ("parcial" if carregadas > 0 else "falha")

    log = loaders.registrar_log(
        s, tipo_fato="faturamento", fonte_arquivo=path.name, fonte_aba="Sheet1",
        fonte_hash=fhash, competencia_id=comp_row.id,
        lidas=lidas, carregadas=carregadas, rejeitadas=rejeitadas,
        status=status,
        mensagem="; ".join(erros[:10]) if erros else None,
    )
    return {
        "tipo": "faturamento",
        "status": status,
        "lidas": lidas,
        "carregadas": carregadas,
        "rejeitadas": rejeitadas,
        "competencia_id": comp_row.id,
        "log_id": log.id,
        "mensagem_erro": log.mensagem_erro,
    }

def reconciliar_por_competencia(s: Session, competencia_id: int) -> dict:
    """
    Marca como 'parcial' as linhas de cadastramento que não têm faturamento
    (e vice-versa) na mesma competência. Chamado ao final de uma ingestão que
    recebeu ambos os arquivos.
    """
    # Municípios presentes em cada fato
    cads = s.scalars(select(FatoCadastramento).where(
        FatoCadastramento.competencia_id == competencia_id)).all()
    fats = s.scalars(select(FatoFaturamento).where(
        FatoFaturamento.competencia_id == competencia_id)).all()

    set_cad = {r.municipio_codigo_ibge for r in cads}
    set_fat = {r.municipio_codigo_ibge for r in fats}

    so_cad = set_cad - set_fat
    so_fat = set_fat - set_cad

    for r in cads:
        if r.municipio_codigo_ibge in so_cad and r.status_qualidade == "validado":
            r.status_qualidade = "parcial"
    for r in fats:
        if r.municipio_codigo_ibge in so_fat and r.status_qualidade == "validado":
            r.status_qualidade = "parcial"
    s.flush()
    return {"so_cadastramento": len(so_cad), "so_faturamento": len(so_fat)}


def ingerir(cadastramento: Path | None, faturamento: Path | None) -> list[dict]:
    resultados: list[dict] = []
    with session_scope() as s:
        comp_ids: set[int] = set()
        if cadastramento:
            r = processar_cadastramento(cadastramento, s)
            resultados.append(r)
            if r.get("competencia_id"):
                comp_ids.add(r["competencia_id"])
        if faturamento:
            r = processar_faturamento(faturamento, s)
            resultados.append(r)
            if r.get("competencia_id"):
                comp_ids.add(r["competencia_id"])
        if cadastramento and faturamento and comp_ids:
            for cid in comp_ids:
                rec = reconciliar_por_competencia(s, cid)
                resultados.append({
                    "tipo": "reconciliacao",
                    "status": "sucesso",
                    "competencia_id": cid,
                    **rec,
                })
    return resultados