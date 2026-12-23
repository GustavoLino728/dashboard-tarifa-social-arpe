import type {
  CompetenciaMeta, ConcessionariaMeta, FiltrosVisaoGeral,
  HistoricoMunicipioResponse, MunicipioMeta, VisaoGeralResponse,
} from './types';

const BASE = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { cache: 'no-store' });
  if (!res.ok) {
    const body = await res.text().catch(() => '');
    throw new Error(`[${res.status}] ${path}: ${body || res.statusText}`);
  }
  return res.json();
}

function buildVisaoGeralQuery(f: FiltrosVisaoGeral): string {
  const sp = new URLSearchParams();
  for (const c of f.competencias) sp.append('competencias', c);
  for (const m of f.municipios) sp.append('municipios', m);
  if (f.concessionaria_id != null) sp.set('concessionaria_id', String(f.concessionaria_id));
  if (f.min_residencias) sp.set('min_residencias', String(f.min_residencias));
  return sp.toString();
}

export const api = {
  competencias: () => get<CompetenciaMeta[]>('/api/v1/meta/competencias'),
  municipios:   () => get<MunicipioMeta[]>('/api/v1/meta/municipios'),
  concessionarias: () => get<ConcessionariaMeta[]>('/api/v1/meta/concessionarias'),

  visaoGeral: (f: FiltrosVisaoGeral) =>
    get<VisaoGeralResponse>(`/api/v1/tarifa-social/visao-geral?${buildVisaoGeralQuery(f)}`),

  historicoMunicipio: (ibge: string) =>
    get<HistoricoMunicipioResponse>(`/api/v1/tarifa-social/municipios/${ibge}/historico`),
};