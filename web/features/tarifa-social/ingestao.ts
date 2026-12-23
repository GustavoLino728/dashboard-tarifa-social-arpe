export type TipoArquivo = 'cadastramento' | 'faturamento';

export interface IngestaoResultadoItem {
  tipo: 'cadastramento' | 'faturamento' | 'reconciliacao';
  status: 'sucesso' | 'parcial' | 'falha';
  lidas: number | null;
  carregadas: number | null;
  rejeitadas: number | null;
  competencia_id: number | null;
  log_id: number | null;
  mensagem_erro: string | null;
  so_cadastramento: number | null;
  so_faturamento: number | null;
}

export interface IngestaoResponse {
  status: 'sucesso' | 'parcial' | 'falha';
  log_ids: number[];
  resultados: IngestaoResultadoItem[];
}

const BASE = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

export async function ingerirPlanilhas(params: {
  cadastramento?: { file: File; descricao?: string; competencia?: string };
  faturamento?: { file: File; descricao?: string; competencia?: string };
}): Promise<IngestaoResponse> {
  const form = new FormData();
  if (params.cadastramento) {
    form.append('cadastramento', params.cadastramento.file);
    if (params.cadastramento.descricao) {
      form.append('descricao_cadastramento', params.cadastramento.descricao);
    }
    if (params.cadastramento.competencia) {
      form.append('competencia_cadastramento', params.cadastramento.competencia);
    }
  }
  if (params.faturamento) {
    form.append('faturamento', params.faturamento.file);
    if (params.faturamento.descricao) {
      form.append('descricao_faturamento', params.faturamento.descricao);
    }
    if (params.faturamento.competencia) {
      form.append('competencia_faturamento', params.faturamento.competencia);
    }
  }
  const res = await fetch(`${BASE}/api/v1/ingestao`, { method: 'POST', body: form });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? JSON.stringify(body);
    } catch { /* ignore */ }
    throw new Error(`[${res.status}] ${detail}`);
  }
  return res.json();
}

export interface IngestaoLogResumo {
  id: number;
  tipo_fato: 'cadastramento' | 'faturamento';
  fonte_arquivo: string;
  descricao: string | null;
  linhas_lidas: number;
  linhas_carregadas: number;
  linhas_rejeitadas: number;
  status: 'sucesso' | 'parcial' | 'falha';
  mensagem_erro: string | null;
  finalizado_em: string | null;
  ano: number | null;
  mes: number | null;
}

export async function listarLogs(limit = 50): Promise<IngestaoLogResumo[]> {
  const res = await fetch(`${BASE}/api/v1/ingestao/logs?limit=${limit}`);
  if (!res.ok) throw new Error(`[${res.status}] ${res.statusText}`);
  return res.json();
}

export async function removerLog(logId: number, deleteData = false): Promise<void> {
  const res = await fetch(
    `${BASE}/api/v1/ingestao/logs/${logId}?delete_data=${deleteData}`,
    { method: 'DELETE' },
  );
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const b = await res.json();
      detail = b.detail ?? detail;
    } catch { /* ignore */ }
    throw new Error(`[${res.status}] ${detail}`);
  }
}

export async function removerCompetencia(competencia: string): Promise<void> {
  const res = await fetch(`${BASE}/api/v1/ingestao/competencias/${competencia}`, {
    method: 'DELETE',
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const b = await res.json();
      detail = b.detail ?? detail;
    } catch { /* ignore */ }
    throw new Error(`[${res.status}] ${detail}`);
  }
}