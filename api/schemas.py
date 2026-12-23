from decimal import Decimal
from pydantic import BaseModel, ConfigDict
from datetime import datetime


class Variacoes(BaseModel):
    residencias_ativas_pct: float | None = None
    beneficiadas_pct: float | None = None
    taxa_cobertura_pp: float | None = None


class Kpis(BaseModel):
    residencias_ativas: int
    beneficiadas: int
    taxa_cobertura_pct: float | None
    lacuna_total: int | None
    faturamento_total: Decimal
    faturamento_medio_por_beneficiada: Decimal | None
    qtd_nao_validadas: int
    variacoes: Variacoes


class MunicipioResumo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    codigo_ibge: str
    municipio: str
    uf: str
    latitude: float | None
    longitude: float | None
    concessionaria_id: int | None
    concessionaria: str | None
    residencias_ativas: int | None
    beneficiadas: int | None
    taxa_cobertura_pct: float | None
    lacuna_absoluta: int | None
    valor_faturado: Decimal | None
    faturamento_medio_por_beneficiada: Decimal | None
    variacao_taxa_pp: float | None
    status_cadastramento: str | None
    status_faturamento: str | None


class RankingConcessionaria(BaseModel):
    concessionaria_id: int | None
    concessionaria: str | None
    residencias_ativas: int
    beneficiadas: int
    taxa_cobertura_pct: float | None
    lacuna_total: int | None
    faturamento_total: Decimal | None
    qtd_municipios: int


class PontoEvolucao(BaseModel):
    competencia: str          # 'YYYY-MM'
    label: str                # 'Jan/2026'
    residencias_ativas: int
    beneficiadas: int
    taxa_cobertura_pct: float | None
    valor_faturado: Decimal | None


class VisaoGeralResponse(BaseModel):
    competencias: list[str]
    filtros: dict
    kpis: Kpis
    municipios: list[MunicipioResumo]
    ranking_criticos: list[MunicipioResumo]
    ranking_concessionarias: list[RankingConcessionaria]
    evolucao: list[PontoEvolucao]
    top_lacuna: list[MunicipioResumo]

class PontoHistorico(BaseModel):
    competencia: str
    label: str
    residencias_ativas: int | None
    beneficiadas: int | None
    taxa_cobertura_pct: float | None
    valor_faturado: Decimal | None
    variacao_taxa_pp: float | None


class ComparacaoEstado(BaseModel):
    taxa_estado_pct: float | None
    taxa_municipio_pct: float | None
    diff_pp: float | None


class HistoricoMunicipioResponse(BaseModel):
    codigo_ibge: str
    municipio: str
    uf: str
    concessionaria: str | None
    serie: list[PontoHistorico]
    comparacao_estado: ComparacaoEstado


# meta ----------------------------------------------------------
class CompetenciaMeta(BaseModel):
    competencia: str
    label: str
    data_ref: str


class MunicipioMeta(BaseModel):
    codigo_ibge: str
    nome: str
    latitude: float | None
    longitude: float | None
    concessionaria_id: int | None
    concessionaria: str | None


class ConcessionariaMeta(BaseModel):
    id: int
    nome: str
    servico: str
    tipo: str


class IngestaoResultadoItem(BaseModel):
    tipo: str
    status: str
    lidas: int | None = None
    carregadas: int | None = None
    rejeitadas: int | None = None
    competencia_id: int | None = None
    log_id: int | None = None
    mensagem_erro: str | None = None
    so_cadastramento: int | None = None
    so_faturamento: int | None = None


class IngestaoResponse(BaseModel):
    status: str
    log_ids: list[int] = []
    resultados: list[IngestaoResultadoItem]


class IngestaoLogResumo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    tipo_fato: str
    fonte_arquivo: str
    descricao: str | None = None
    linhas_lidas: int
    linhas_carregadas: int
    linhas_rejeitadas: int
    status: str
    mensagem_erro: str | None = None
    finalizado_em: datetime | None = None
    ano: int | None = None
    mes: int | None = None


class IngestaoLogDetalhe(IngestaoLogResumo):
    fonte_aba: str | None = None
    fonte_hash: str
    competencia_id: int | None = None
    ano: int | None = None
    mes: int | None = None
    iniciado_em: datetime