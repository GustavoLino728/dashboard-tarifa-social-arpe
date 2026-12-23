# api/routers/meta.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..deps import get_session
from ..schemas import ConcessionariaMeta, CompetenciaMeta, MunicipioMeta
from ..services import MetaService

router = APIRouter(prefix="/meta", tags=["meta"])


@router.get("/competencias", response_model=list[CompetenciaMeta])
def competencias(s: Session = Depends(get_session)):
    return MetaService(s).competencias()


@router.get("/municipios", response_model=list[MunicipioMeta])
def municipios(s: Session = Depends(get_session)):
    return MetaService(s).municipios()


@router.get("/concessionarias", response_model=list[ConcessionariaMeta])
def concessionarias(s: Session = Depends(get_session)):
    return MetaService(s).concessionarias()