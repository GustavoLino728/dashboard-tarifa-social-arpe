from .config import settings


def validar_linha_cadastro(row: dict, contexto: dict) -> tuple[bool, str | None]:
    """Retorna (ok, mensagem_erro)."""
    if row["economias_residenciais_ativas"] < 0:
        return False, "economias_residenciais_ativas negativo"
    if row["economias_beneficiadas_tspe"] < 0:
        return False, "economias_beneficiadas_tspe negativo"
    if row["economias_beneficiadas_tspe"] > row["economias_residenciais_ativas"]:
        return False, "beneficiadas > ativas (regra de negócio violada)"
    if row["municipio_norm"] not in contexto["municipios_por_norm"]:
        return False, f"município não encontrado no seed: {row['municipio_norm']}"
    return True, None


def validar_linha_faturamento(row: dict, contexto: dict) -> tuple[bool, str | None]:
    if row["valor_faturado"] < 0:
        return False, "valor_faturado negativo"
    if row["municipio_norm"] not in contexto["municipios_por_norm"]:
        return False, f"município não encontrado no seed: {row['municipio_norm']}"
    if row["perfil_imovel"] and row["perfil_imovel"] not in contexto["perfis_por_codigo"]:
        return False, f"perfil_imovel desconhecido: {row['perfil_imovel']}"
    return True, None


def marcar_status_por_anomalia(row: dict, media_anterior: float | None) -> str:
    """Compara com mês anterior (se houver) e retorna status_qualidade."""
    if media_anterior is None:
        return "validado"
    atual = row.get("economias_beneficiadas_tspe")
    if atual is None:
        return "validado"
    var_pct = abs((atual - media_anterior) / media_anterior * 100) if media_anterior else 0
    if var_pct > settings.variacao_atipica_pct:
        return "divergente"
    return "validado"