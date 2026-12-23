import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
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
):
    if not cadastramento and not faturamento:
        raise HTTPException(400, "Envie ao menos um arquivo: 'cadastramento' e/ou 'faturamento'.")

    paths: dict[str, Path] = {}
    try:
        if cadastramento:
            paths["cadastramento"] = await _save_and_validate(cadastramento, "cadastramento")
        if faturamento:
            paths["faturamento"] = await _save_and_validate(faturamento, "faturamento")

        try:
            resultados_brutos = ingerir(
                cadastramento=paths.get("cadastramento"),
                faturamento=paths.get("faturamento"),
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
def listar_logs(
    limit: int = Query(20, ge=1, le=100),
    s: Session = Depends(get_session),
):
    rows = s.execute(text("""
        SELECT id, tipo_fato, fonte_arquivo, linhas_lidas, linhas_carregadas,
               linhas_rejeitadas, status, mensagem_erro, finalizado_em
        FROM log_ingestao
        ORDER BY id DESC
        LIMIT :limit
    """), {"limit": limit}).mappings().all()
    return [IngestaoLogResumo(**r) for r in rows]


@router.get("/logs/{log_id}", response_model=IngestaoLogDetalhe)
def detalhe_log(log_id: int, s: Session = Depends(get_session)):
    row = s.execute(text("""
        SELECT l.id, l.tipo_fato, l.fonte_arquivo, l.fonte_aba, l.fonte_hash,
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