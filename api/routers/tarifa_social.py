from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..deps import get_session
from ..schemas import HistoricoMunicipioResponse, VisaoGeralResponse
from ..services import TarifaSocialService

router = APIRouter(prefix="/tarifa-social", tags=["tarifa-social"])


@router.get("/visao-geral", response_model=VisaoGeralResponse)
def visao_geral(
    competencias: list[str] = Query(
        default_factory=list,
        description="Repetível. Aceita 'YYYY' (ano inteiro) ou 'YYYY-MM'. Vazio = todos.",
    ),
    concessionaria_id: int | None = Query(None),
    municipios: list[str] = Query(
        default_factory=list,
        description="Repetível. Códigos IBGE (7 dígitos). Vazio = todos.",
    ),
    min_residencias: int = Query(0, ge=0),
    servico: str = Query("agua"),
    s: Session = Depends(get_session),
):
    return TarifaSocialService(s).visao_geral(
        competencias=competencias,
        servico=servico,
        conc_id=concessionaria_id,
        municipios=municipios,
        min_res=min_residencias,
    )


@router.get("/municipios/{codigo_ibge}/historico", response_model=HistoricoMunicipioResponse)
def historico_municipio(
    codigo_ibge: str,
    servico: str = Query("agua"),
    s: Session = Depends(get_session),
):
    out = TarifaSocialService(s).historico_municipio(codigo_ibge, servico)
    if out is None:
        raise HTTPException(404, f"Município {codigo_ibge} não encontrado")
    return out