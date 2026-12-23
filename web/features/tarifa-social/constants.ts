export type LayerId = 'taxa' | 'lacuna' | 'variacao' | 'faturamento' | 'residencias';

export const LAYERS: { id: LayerId; label: string }[] = [
  { id: 'taxa',        label: 'Taxa de cobertura' },
  { id: 'lacuna',      label: 'Lacuna' },
  { id: 'variacao',    label: 'Variação mensal' },
  { id: 'faturamento', label: 'Faturamento' },
  { id: 'residencias', label: 'Residências ativas' },
];

// Faixas e cores — espelham o protótipo, adaptadas ao novo domínio
export const TAXA_BUCKETS = [
  { max: 55, color: '#DC2626', label: '< 55% (crítico)' },
  { max: 70, color: '#F97316', label: '55% – 70% (atenção)' },
  { max: 82, color: '#60A5FA', label: '70% – 82%' },
  { max: Infinity, color: '#2563EB', label: '≥ 82% (alta)' },
];

export const LACUNA_BUCKETS = [
  { max: 1800,     color: '#FDE68A', label: '< 1.800' },
  { max: 4000,     color: '#FB923C', label: '1.800 – 4.000' },
  { max: 10000,    color: '#F97316', label: '4.000 – 10.000' },
  { max: Infinity, color: '#DC2626', label: '≥ 10.000' },
];

export const VARIACAO_BUCKETS = [
  { max: -0.3,     color: '#DC2626', label: '< -0,3 p.p.' },
  { max: 0.3,      color: '#94A3B8', label: '-0,3 a +0,3 p.p.' },
  { max: 1.0,      color: '#60A5FA', label: '+0,3 a +1,0 p.p.' },
  { max: Infinity, color: '#2563EB', label: '> +1,0 p.p.' },
];

export const FATURAMENTO_BUCKETS = [
  { max: 50_000,    color: '#FDE68A', label: '< R$ 50 mil' },
  { max: 200_000,   color: '#FB923C', label: 'R$ 50 mil – 200 mil' },
  { max: 500_000,   color: '#F97316', label: 'R$ 200 mil – 500 mil' },
  { max: Infinity,  color: '#DC2626', label: '≥ R$ 500 mil' },
];

export const RESIDENCIAS_BUCKETS = [
  { max: 5000,     color: '#93C5FD', label: '< 5.000' },
  { max: 10000,    color: '#60A5FA', label: '5.000 – 10.000' },
  { max: 20000,    color: '#2563EB', label: '10.000 – 20.000' },
  { max: Infinity, color: '#1E3A8A', label: '≥ 20.000' },
];

export const MIN_RESIDENCIAS_OPTIONS = [
  { value: 0,     label: 'Sem mínimo' },
  { value: 2000,  label: '≥ 2.000' },
  { value: 5000,  label: '≥ 5.000' },
  { value: 10000, label: '≥ 10.000' },
  { value: 20000, label: '≥ 20.000' },
];