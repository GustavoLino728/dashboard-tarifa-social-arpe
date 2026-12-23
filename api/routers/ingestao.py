import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..deps import get_session
from ..schemas import (
    IngestaoLogDetalhe,
    IngestaoLogResumo,
    IngestaoResponse,
    IngestaoResultadoItem,
)
from pipeline.ingest import ingerir
from pipeline.readers import detect_excel_engine

router = APIRouter(prefix="/ingestao", tags=["ingestao"])

MAX_FILE_MB = 20
MAX_FILE_BYTES = MAX_FILE_MB * 1024 * 1024

def _parse_comp(v: str | None) -> tuple[int, int] | None:
    if not v:
        return None
    try:
        ano, mes = v.split("-")
        a, m = int(ano), int(mes)
        if not (1 <= m <= 12):
            raise ValueError
        return a, m
    except (ValueError, AttributeError):
        raise HTTPException(400, f"competência inválida: {v!r}. Use YYYY-MM.")


async def _save_and_validate(upload: UploadFile, field: str) -> Path:
    content = await upload.read()
    if len(content) == 0:
        raise HTTPException(400, f"Arquivo '{upload.filename}' ({field}) está vazio.")
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, f"Arquivo '{upload.filename}' excede {MAX_FILE_MB} MB.")

    suffix = Path(upload.filename or "file.xls").suffix or ".xls"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(content)
    tmp.close()
    path = Path(tmp.name)

    try:
        detect_excel_engine(path)
    except ValueError as e:
        path.unlink(missing_ok=True)
        raise HTTPException(400, f"Arquivo '{upload.filename}' não é um Excel válido: {e}")

    return path


@router.post("", response_model=IngestaoResponse)
async def ingerir_planilhas(
    cadastramento: UploadFile | None = File(
        None, description="Anexo II — cadastramento (.xls/.xlsx). Opcional se faturamento for enviado."
    ),
    faturamento: UploadFile | None = File(
        None, description="Anexo I — faturamento (.xls/.xlsx). Opcional se cadastramento for enviado."
    ),
    descricao_cadastramento: str | None = Form(None),
    descricao_faturamento: str | None = Form(None),
    competencia_cadastramento: str | None = Form(None, description="YYYY-MM"),
    competencia_faturamento: str | None = Form(None, description="YYYY-MM"),
):
    if not cadastramento and not faturamento:
        raise HTTPException(400, "Envie ao menos um arquivo: 'cadastramento' e/ou 'faturamento'.")

    paths: dict[str, Path] = {}
    try:
        if cadastramento:
            paths["cadastramento"] = await _save_and_validate(cadastramento, "cadastramento")
        if faturamento:
            paths["faturamento"] = await _save_and_validate(faturamento, "faturamento")

        comp_cad = _parse_comp(competencia_cadastramento)
        comp_fat = _parse_comp(competencia_faturamento)

        try:
            resultados_brutos = ingerir(
            cadastramento=paths.get("cadastramento"),
            faturamento=paths.get("faturamento"),
            descricao_cadastramento=descricao_cadastramento,
            descricao_faturamento=descricao_faturamento,
            competencia_cadastramento=comp_cad,
            competencia_faturamento=comp_fat,
        )
        except ValueError as e:
            raise HTTPException(400, f"Erro ao processar planilha: {e}")
        except Exception as e:
            raise HTTPException(500, f"Erro inesperado na ingestão: {e}")

        itens = [IngestaoResultadoItem(**r) for r in resultados_brutos]
        log_ids = [i.log_id for i in itens if i.log_id is not None]

        file_items = [i for i in itens if i.tipo in ("cadastramento", "faturamento")]
        if not file_items:
            status_geral = "falha"
        elif all(i.status == "sucesso" for i in file_items):
            status_geral = "sucesso"
        elif any(i.status == "sucesso" for i in file_items):
            status_geral = "parcial"
        else:
            status_geral = "falha"

        return IngestaoResponse(status=status_geral, log_ids=log_ids, resultados=itens)
    finally:
        for p in paths.values():
            p.unlink(missing_ok=True)


@router.get("/logs", response_model=list[IngestaoLogResumo])
def listar_logs(limit: int = Query(20, ge=1, le=100), s: Session = Depends(get_session)):
    rows = s.execute(text("""
        SELECT l.id, l.tipo_fato, l.fonte_arquivo, l.descricao,
               l.linhas_lidas, l.linhas_carregadas, l.linhas_rejeitadas,
               l.status, l.mensagem_erro, l.finalizado_em,
               c.ano, c.mes
        FROM log_ingestao l
        LEFT JOIN competencia c ON c.id = l.competencia_id
        ORDER BY l.id DESC
        LIMIT :limit
    """), {"limit": limit}).mappings().all()
    return [IngestaoLogResumo(**r) for r in rows]

@router.get("/logs/{log_id}", response_model=IngestaoLogDetalhe)
def detalhe_log(log_id: int, s: Session = Depends(get_session)):
    row = s.execute(text("""
        SELECT l.id, l.tipo_fato, l.fonte_arquivo, l.descricao, l.fonte_aba, l.fonte_hash,
               l.competencia_id, l.linhas_lidas, l.linhas_carregadas,
               l.linhas_rejeitadas, l.status, l.mensagem_erro,
               l.iniciado_em, l.finalizado_em,
               c.ano, c.mes
        FROM log_ingestao l
        LEFT JOIN competencia c ON c.id = l.competencia_id
        WHERE l.id = :id
    """), {"id": log_id}).mappings().first()
    if not row:
        raise HTTPException(404, f"Log {log_id} não encontrado")
    return IngestaoLogDetalhe(**row)

@router.delete("/logs/{log_id}", status_code=204)
def remover_log(
    log_id: int,
    delete_data: bool = Query(False, description="Também remove os dados carregados por este upload"),
    s: Session = Depends(get_session),
):
    log = s.execute(text("""
        SELECT id, tipo_fato, fonte_hash, competencia_id
        FROM log_ingestao
        WHERE id = :id
    """), {"id": log_id}).mappings().first()
    if not log:
        raise HTTPException(404, f"Log {log_id} não encontrado")

    if delete_data and log["competencia_id"] is not None:
        table = "fato_cadastramento" if log["tipo_fato"] == "cadastramento" else "fato_faturamento"
        s.execute(text(f"""
            DELETE FROM {table}
            WHERE fonte_hash = :hash AND competencia_id = :comp
        """), {"hash": log["fonte_hash"], "comp": log["competencia_id"]})

    s.execute(text("DELETE FROM log_ingestao WHERE id = :id"), {"id": log_id})
    s.commit()
    return Response(status_code=204)


@router.delete("/competencias/{competencia}", status_code=204)
def remover_competencia(
    competencia: str,
    s: Session = Depends(get_session),
):
    try:
        ano, mes = competencia.split("-")
        ano, mes = int(ano), int(mes)
    except (ValueError, AttributeError):
        raise HTTPException(400, "Formato inválido. Use YYYY-MM")

    comp = s.execute(text("""
        SELECT id FROM competencia WHERE ano = :ano AND mes = :mes
    """), {"ano": ano, "mes": mes}).first()
    if not comp:
        raise HTTPException(404, "Competência não encontrada")

    comp_id = comp[0]
    s.execute(text("DELETE FROM fato_cadastramento WHERE competencia_id = :id"), {"id": comp_id})
    s.execute(text("DELETE FROM fato_faturamento   WHERE competencia_id = :id"), {"id": comp_id})
    s.execute(text("DELETE FROM log_ingestao        WHERE competencia_id = :id"), {"id": comp_id})
    s.execute(text("DELETE FROM competencia         WHERE id = :id"), {"id": comp_id})
    s.commit()
    return Response(status_code=204)