from fastapi import Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .db import SessionLocal


def get_session():
    s = SessionLocal()
    try:
        yield s
    finally:
        s.close()


def parse_competencia(
    competencia: str = Query(
        ..., description="Formato YYYY-MM", pattern=r"^\d{4}-\d{2}$"
    )
) -> tuple[int, int]:
    ano, mes = competencia.split("-")
    a, m = int(ano), int(mes)
    if not (1 <= m <= 12):
        raise HTTPException(400, "Mês inválido")
    return a, m