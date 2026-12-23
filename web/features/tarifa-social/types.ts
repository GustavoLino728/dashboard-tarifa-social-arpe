export type StatusQualidade = 'validado' | 'parcial' | 'divergente';

export interface Variacoes {
  residencias_ativas_pct: number | null;
  beneficiadas_pct: number | null;
  taxa_cobertura_pp: number | null;
}

export interface Kpis {
  residencias_ativas: number;
  beneficiadas: number;
  taxa_cobertura_pct: number | null;
  lacuna_total: number | null;
  faturamento_total: string;
  faturamento_medio_por_beneficiada: string | null;
  qtd_nao_validadas: number;
  variacoes: Variacoes;
}

export interface MunicipioResumo {
  codigo_ibge: string;
  municipio: string;
  uf: string;
  latitude: number | null;
  longitude: number | null;
  concessionaria_id: number | null;
  concessionaria: string | null;
  residencias_ativas: number | null;
  beneficiadas: number | null;
  taxa_cobertura_pct: number | null;
  lacuna_absoluta: number | null;
  valor_faturado: string | null;
  faturamento_medio_por_beneficiada: string | null;
  variacao_taxa_pp: number | null;
  status_cadastramento: StatusQualidade | null;
  status_faturamento: StatusQualidade | null;
}

export interface RankingConcessionaria {
  concessionaria_id: number | null;
  concessionaria: string | null;
  residencias_ativas: number;
  beneficiadas: number;
  taxa_cobertura_pct: number | null;
  lacuna_total: number | null;
  faturamento_total: string | null;
  qtd_municipios: number;
}

export interface PontoEvolucao {
  competencia: string;
  label: string;
  residencias_ativas: number;
  beneficiadas: number;
  taxa_cobertura_pct: number | null;
  valor_faturado: string | null;
}

export interface PontoHistorico {
  competencia: string;
  label: string;
  residencias_ativas: number | null;
  beneficiadas: number | null;
  taxa_cobertura_pct: number | null;
  valor_faturado: string | null;
  variacao_taxa_pp: number | null;
}

export interface HistoricoMunicipioResponse {
  codigo_ibge: string;
  municipio: string;
  uf: string;
  concessionaria: string | null;
  serie: PontoHistorico[];
  comparacao_estado: {
    taxa_estado_pct: number | null;
    taxa_municipio_pct: number | null;
    diff_pp: number | null;
  };
}

export interface CompetenciaMeta {
  competencia: string;
  label: string;
  data_ref: string;
}

export interface MunicipioMeta {
  codigo_ibge: string;
  nome: string;
  latitude: number | null;
  longitude: number | null;
  concessionaria_id: number | null;
  concessionaria: string | null;
}

export interface ConcessionariaMeta {
  id: number;
  nome: string;
  servico: string;
  tipo: string;
}

export interface FiltrosVisaoGeral {
  competencias: string[];
  municipios: string[];
  concessionaria_id?: number | null;
  min_residencias?: number;
}

export interface VisaoGeralResponse {
  competencias: string[];
  filtros: {
    concessionaria_id: number | null;
    municipios: string[];
    competencias: string[];
    min_residencias: number;
    servico: string;
  };
  kpis: Kpis;
  municipios: MunicipioResumo[];
  ranking_criticos: MunicipioResumo[];
  ranking_concessionarias: RankingConcessionaria[];
  evolucao: PontoEvolucao[];
  top_lacuna: MunicipioResumo[];
}