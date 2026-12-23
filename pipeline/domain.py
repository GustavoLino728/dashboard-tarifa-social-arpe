"""Regras de domínio específicas de PE (água)."""

# Municípios autônomos (não vinculados à Compesa/concessionárias)
MUNICIPIOS_AUTONOMOS = {
    "AGUA PRETA", "AMARAJI", "CATENDE", "CORTES", "GAMELEIRA",
    "IATI", "INAJA", "PALMARES", "XEXEU",
}

# Concessionárias de distribuição. 'Sem concessionária' é sentinela para autônomos.
CONCESSIONARIA_SEM = "Sem concessionária"

# Perfil de imóvel presente no Anexo I. Se novos perfis surgirem, mapear aqui.
PERFIL_TARIFA_SOCIAL_PE = "TARIFA SOCIAL PE"


def resolver_concessionaria(nome_municipio_norm: str, mapa_seed: dict[str, str]) -> str:
    """
    Resolve a concessionária para um município.
    Prioridade: seed explícito > autônomo > default AQUA.
    """
    if nome_municipio_norm in mapa_seed:
        return mapa_seed[nome_municipio_norm]
    if nome_municipio_norm in MUNICIPIOS_AUTONOMOS:
        return CONCESSIONARIA_SEM
    # AQUA cobre a maior parte (RMR, Agreste, Mata, Pajeú + Noronha)
    return "AQUA Pernambuco"