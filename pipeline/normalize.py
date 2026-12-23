import re
import unicodedata
from datetime import date


def strip_accents(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )


def normalize_municipio_name(s: str) -> str:
    """'Abreu e Lima' → 'ABREU E LIMA'."""
    s = strip_accents(str(s)).upper().strip()
    return re.sub(r"\s+", " ", s)


def normalize_column_name(s: str) -> str:
    """'QUANTIDADE DE ECONOMIAS RESIDENCIAS ATIVAS EM JAN/26' → 'economias_residenciais_ativas'."""
    s = strip_accents(str(s)).lower().strip()
    s = re.sub(r"\s+em\s+[a-z]{3,}/\d{2,4}", "", s)        # remove 'em JAN/26'
    s = re.sub(r"^(quantidade\s+de\s+)", "", s)              # remove prefixo
    s = re.sub(r"pela\s+tspe", "", s)                        # remove sufixo
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s


MESES_PT = {
    "jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6,
    "jul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12,
}


def parse_competencia(s: str) -> tuple[int, int] | None:
    """Extrai (ano, mês) de 'JAN/26', 'JANEIRO/2026', '2026-01-01', '2026-01'."""
    s = strip_accents(str(s)).lower().strip()

    m = re.search(r"(\d{4})-(\d{2})", s)
    if m:
        return int(m.group(1)), int(m.group(2))

    m = re.search(r"([a-z]{3,})\s*/\s*(\d{2,4})", s)
    if m:
        mes = MESES_PT.get(m.group(1)[:3])
        if mes:
            ano = int(m.group(2))
            if ano < 100:
                ano += 2000
            return ano, mes

    return None


def competencia_date(ano: int, mes: int) -> date:
    return date(ano, mes, 1)