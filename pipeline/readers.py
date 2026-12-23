import hashlib
import re
from pathlib import Path
from typing import Literal

import pandas as pd

from .normalize import normalize_municipio_name, normalize_column_name, parse_competencia

TipoArquivo = Literal["faturamento", "cadastramento"]


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_excel_engine(path: Path) -> str:
    """Detecta .xls (OLE2) vs .xlsx (ZIP) por magic bytes."""
    with open(path, "rb") as f:
        sig = f.read(8)
    if sig.startswith(b"\xD0\xCF\x11\xE0"):
        return "xlrd"
    if sig.startswith(b"PK\x03\x04"):
        return "openpyxl"
    raise ValueError(f"Formato de arquivo não reconhecido: {sig!r}")


def _read_raw(path: Path) -> pd.DataFrame:
    return pd.read_excel(path, header=None, engine=detect_excel_engine(path))


def _find_header_row(df: pd.DataFrame, must_contain: str, max_scan: int = 10) -> int:
    """Encontra a linha do cabeçalho real (arquivos têm linha de título acima)."""
    alvo = normalize_municipio_name(must_contain)
    for i in range(min(max_scan, len(df))):
        row = " ".join(str(v) for v in df.iloc[i] if pd.notna(v))
        if alvo in normalize_municipio_name(row):
            return i
    raise ValueError(f"Cabeçalho com '{must_contain}' não encontrado nas primeiras {max_scan} linhas.")


def detect_tipo_arquivo(path: Path) -> TipoArquivo:
    """Detecta tipo pelo nome do arquivo, com fallback pelo conteúdo."""
    nome = path.name.upper()
    if "FATURAMENTO" in nome:
        return "faturamento"
    if "CADASTRAMENTO" in nome:
        return "cadastramento"

    # Fallback: lê primeiras 3 linhas e busca pistas
    df = _read_raw(path).head(3)
    txt = " ".join(str(v) for v in df.values.ravel() if pd.notna(v)).upper()
    if "FATURAMENTO" in txt:
        return "faturamento"
    if "CADASTRAMENTO" in txt or "ECONOMIAS" in txt:
        return "cadastramento"
    raise ValueError(f"Não foi possível detectar o tipo do arquivo: {path}")


# ---------- FATURAMENTO ----------

# Mapeia padrão do header normalizado → campo canônico
_FAT_COLS = {
    "mes": "competencia",
    "municipio": "municipio",
    "perfil_imovel": "perfil_imovel",
    "faturamento_da_tarifa_social_pernambucana": "valor_faturado",
    # fallback por prefixo:
    "faturamento": "valor_faturado",
}


def read_faturamento(path: Path) -> list[dict]:
    df = _read_raw(path)
    hdr = _find_header_row(df, "MUNICÍPIO")
    df.columns = [normalize_column_name(c) for c in df.iloc[hdr]]
    df = df.iloc[hdr + 1:].reset_index(drop=True)

    # Resolve colunas por padrão (não por nome exato — header muda de mês)
    col_map: dict[str, str] = {}
    for col in df.columns:
        for pat, canon in _FAT_COLS.items():
            if pat in col and canon not in col_map.values():
                col_map[col] = canon
                break

    if "competencia" not in col_map.values() or "municipio" not in col_map.values() \
       or "valor_faturado" not in col_map.values():
        raise ValueError(f"Colunas obrigatórias ausentes. Header normalizado: {list(df.columns)}")

    out: list[dict] = []
    for _, row in df.iterrows():
        mun = row[next(c for c, k in col_map.items() if k == "municipio")]
        if pd.isna(mun) or not str(mun).strip():
            continue  # rodapé / linha vazia

        comp_raw = row[next(c for c, k in col_map.items() if k == "competencia")]
        comp = parse_competencia(comp_raw)
        if not comp:
            raise ValueError(f"Competência inválida: {comp_raw!r}")

        try:
            valor = float(row[next(c for c, k in col_map.items() if k == "valor_faturado")])
        except (TypeError, ValueError):
            raise ValueError(f"Valor de faturamento inválido: {row.to_dict()}")

        perfil = None
        for c, k in col_map.items():
            if k == "perfil_imovel":
                perfil = str(row[c]).strip()
                break

        out.append({
            "competencia": comp,           # (ano, mes)
            "municipio_norm": normalize_municipio_name(mun),
            "perfil_imovel": perfil,
            "valor_faturado": valor,
        })
    return out


# ---------- CADASTRAMENTO ----------

def _resolve_cad_col(col: str) -> str | None:
    """Resolve a coluna canônica a partir do header normalizado.
    Aceita variações como 'RESIDENCIAS'/'RESIDENCIAIS', 'ATIVA'/'ATIVAS'."""
    if "municipio" in col:
        return "municipio"
    if "beneficiad" in col:
        return "economias_beneficiadas_tspe"
    if "residencia" in col and "ativ" in col:
        return "economias_residenciais_ativas"
    return None


def read_cadastramento(path: Path) -> tuple[tuple[int, int], list[dict]]:
    """Devolve (competencia_detectada, linhas)."""
    df = _read_raw(path)
    hdr = _find_header_row(df, "MUNICÍPIO")
    original_cols = list(df.iloc[hdr])
    df.columns = [normalize_column_name(c) for c in df.iloc[hdr]]
    df = df.iloc[hdr + 1:].reset_index(drop=True)

    col_map: dict[str, str] = {}
    for col in df.columns:
        canon = _resolve_cad_col(col)
        if canon and canon not in col_map.values():
            col_map[col] = canon

    if len(set(col_map.values())) < 3:
        raise ValueError(f"Colunas obrigatórias ausentes. Header: {list(df.columns)}")

    # Competência: prioriza nome da coluna do mês (ex.: '... EM JAN/26'), depois nome do arquivo
    competencia = None
    for c in original_cols:
        comp = parse_competencia(str(c))
        if comp:
            competencia = comp
            break
    if not competencia:
        competencia = parse_competencia(path.name)
    if not competencia:
        raise ValueError("Não foi possível inferir competência (nome da coluna ou do arquivo).")

    out: list[dict] = []
    for _, row in df.iterrows():
        mun = row[next(c for c, k in col_map.items() if k == "municipio")]
        if pd.isna(mun) or not str(mun).strip():
            continue

        try:
            ativas = int(row[next(c for c, k in col_map.items() if k == "economias_residenciais_ativas")])
            benef = int(row[next(c for c, k in col_map.items() if k == "economias_beneficiadas_tspe")])
        except (TypeError, ValueError):
            raise ValueError(f"Valores inválidos: {row.to_dict()}")

        out.append({
            "municipio_norm": normalize_municipio_name(mun),
            "economias_residenciais_ativas": ativas,
            "economias_beneficiadas_tspe": benef,
        })
    return competencia, out