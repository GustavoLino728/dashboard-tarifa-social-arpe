# api/routers/tarifa_social.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..deps import get_session, parse_competencia
from ..schemas import HistoricoMunicipioResponse, VisaoGeralResponse
from ..services import TarifaSocialService

router = APIRouter(prefix="/tarifa-social", tags=["tarifa-social"])


@router.get("/visao-geral", response_model=VisaoGeralResponse)
def visao_geral(
    comp: tuple[int, int] = Depends(parse_competencia),
    concessionaria_id: int | None = Query(None),
    municipio: str | None = Query(None, description="Código IBGE (7 dígitos)"),
    min_residencias: int = Query(0, ge=0),
    servico: str = Query("agua"),
    s: Session = Depends(get_session),
):
    ano, mes = comp
    return TarifaSocialService(s).visao_geral(
        ano=ano, mes=mes, servico=servico,
        conc_id=concessionaria_id, mun_ibge=municipio, min_res=min_residencias,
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