'use client';
import { useState } from 'react';
import Link from 'next/link';
import {
  CheckCircle2, AlertCircle, XCircle, Upload, RefreshCw,
  ChevronDown, ChevronRight, History, ArrowLeft, Trash2, Loader2
} from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter, DialogClose,
} from '@/components/ui/dialog';
import { useIngestaoLogs } from '@/features/tarifa-social/queries';
import { UploadModal } from '@/components/ingestao/upload-modal';
import { fmtInt } from '@/features/tarifa-social/format';
import { IngestaoLogResumo, removerLog, removerCompetencia } from '@/features/tarifa-social/ingestao';
import { useQueryClient } from '@tanstack/react-query';

const MES_LABEL: Record<number, string> = {
  1: 'Jan', 2: 'Fev', 3: 'Mar', 4: 'Abr', 5: 'Mai', 6: 'Jun',
  7: 'Jul', 8: 'Ago', 9: 'Set', 10: 'Out', 11: 'Nov', 12: 'Dez',
};

const fmtDateTime = (s: string | null) => {
  if (!s) return '—';
  return new Date(s).toLocaleString('pt-BR', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  });
};

const fmtComp = (ano: number | null, mes: number | null) =>
  ano == null || mes == null ? '—' : `${MES_LABEL[mes]}/${ano}`;

function StatusBadge({ status }: { status: IngestaoLogResumo['status'] }) {
  if (status === 'sucesso') {
    return (
      <Badge className="bg-emerald-50 text-emerald-700 border border-emerald-200 hover:bg-emerald-50">
        <CheckCircle2 className="w-3 h-3 mr-1" /> Sucesso
      </Badge>
    );
  }
  if (status === 'parcial') {
    return (
      <Badge className="bg-amber-50 text-amber-700 border border-amber-200 hover:bg-amber-50">
        <AlertCircle className="w-3 h-3 mr-1" /> Parcial
      </Badge>
    );
  }
  return (
    <Badge className="bg-red-50 text-red-700 border border-red-200 hover:bg-red-50">
      <XCircle className="w-3 h-3 mr-1" /> Falha
    </Badge>
  );
}

export default function IngestaoPage() {
  const [uploadOpen, setUploadOpen] = useState(false);
  const [expanded, setExpanded] = useState<Set<number>>(new Set());
  const { data, isLoading, isError, refetch, isFetching } = useIngestaoLogs(50);
  const qc = useQueryClient();
  const [deleteTarget, setDeleteTarget] = useState<IngestaoLogResumo | null>(null);
  const [deleteData, setDeleteData] = useState(true);
  const [deleting, setDeleting] = useState(false);

  const toggle = (id: number) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await removerLog(deleteTarget.id, deleteData);
      await refetch();
      qc.invalidateQueries({ queryKey: ['tarifa-social'] });
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <>
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
            <History className="w-6 h-6 text-blue-600" />
            Histórico de envios
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Registro de todas as planilhas processadas pelo painel.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isFetching}>
            <RefreshCw className={`w-4 h-4 mr-1.5 ${isFetching ? 'animate-spin' : ''}`} />
            Atualizar
          </Button>
          <Button
            size="sm"
            className="bg-blue-600 hover:bg-blue-700"
            onClick={() => setUploadOpen(true)}
          >
            <Upload className="w-4 h-4 mr-1.5" />
            Enviar planilhas
          </Button>
        </div>
      </div>

      <Card className="overflow-hidden">
        {isLoading && (
          <div className="p-6 space-y-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-16 w-full" />
            ))}
          </div>
        )}

        {isError && (
          <div className="p-6 text-sm text-red-700 bg-red-50">
            Erro ao carregar o histórico. Tente atualizar.
          </div>
        )}

        {!isLoading && !isError && (!data || data.length === 0) && (
          <div className="p-12 text-center">
            <History className="w-10 h-10 text-slate-300 mx-auto mb-3" />
            <p className="text-sm font-medium text-slate-700">Nenhum envio registrado</p>
            <p className="text-xs text-slate-500 mt-1 mb-4">
              As planilhas enviadas aparecerão aqui.
            </p>
            <Button
              size="sm"
              className="bg-blue-600 hover:bg-blue-700"
              onClick={() => setUploadOpen(true)}
            >
              <Upload className="w-4 h-4 mr-1.5" />
              Enviar primeira planilha
            </Button>
          </div>
        )}

        {data && data.length > 0 && (
          <div className="divide-y divide-slate-100">
            {data.map((log) => {
              const isOpen = expanded.has(log.id);
              return (
                <div key={log.id} className="p-4 hover:bg-slate-50/60 transition-colors">
                  <div className="flex flex-wrap items-center gap-2 mb-1.5">
                    <span className="text-xs font-mono text-slate-400">#{log.id}</span>
                    <Badge variant="outline" className="text-[10px] font-semibold uppercase">
                      {log.tipo_fato}
                    </Badge>
                    <StatusBadge status={log.status} />
                    <span className="text-xs text-slate-500 ml-auto">
                      {fmtDateTime(log.finalizado_em)}
                    </span>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => { setDeleteData(true); setDeleteTarget(log); }}
                      className="h-7 w-7 p-0 text-slate-400 hover:text-red-600"
                      title="Remover upload"
                    >
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                  <p className="text-sm font-semibold text-slate-900 break-all">
                    {log.descricao || log.fonte_arquivo}
                  </p>
                  {log.descricao && log.descricao !== log.fonte_arquivo && (
                    <p className="text-[11px] text-slate-500 font-mono break-all mt-0.5">
                      {log.fonte_arquivo}
                    </p>
                  )}
                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 mt-2 text-xs text-slate-600">
                    <span><strong className="text-slate-800">{fmtInt(log.linhas_carregadas)}</strong> carregadas</span>
                    <span><strong className="text-slate-800">{fmtInt(log.linhas_lidas)}</strong> lidas</span>
                    {log.linhas_rejeitadas > 0 && (
                      <span className="text-red-600">
                        <strong>{fmtInt(log.linhas_rejeitadas)}</strong> rejeitadas
                      </span>
                    )}
                    <span className="text-slate-500">
                      Comp.: <strong>{fmtComp(log.ano, log.mes)}</strong>
                    </span>
                  </div>
                  {log.mensagem_erro && (
                    <button
                      onClick={() => toggle(log.id)}
                      className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-amber-700 hover:text-amber-900"
                    >
                      {isOpen ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
                      {isOpen ? 'Ocultar detalhes do erro' : 'Ver detalhes do erro'}
                    </button>
                  )}
                  {log.mensagem_erro && isOpen && (
                    <div className="mt-2 p-2.5 rounded-md bg-amber-50 border border-amber-200 text-[11px] text-amber-900 font-mono break-all">
                      {log.mensagem_erro}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </Card>

      <div className="mt-4">
        <Link href="/painel" className="text-sm text-blue-600 hover:text-blue-800 inline-flex items-center gap-1">
          <ArrowLeft className="w-4 h-4" /> Voltar ao painel
        </Link>
      </div>

      <UploadModal open={uploadOpen} onOpenChange={setUploadOpen} />

      <Dialog open={!!deleteTarget} onOpenChange={(v) => !v && !deleting && setDeleteTarget(null)}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Remover upload?</DialogTitle>
            <DialogDescription>
              Registro #{deleteTarget?.id} &bull; {deleteTarget?.tipo_fato}
              <br />
              <span className="text-slate-700 font-medium break-all">
                {deleteTarget?.descricao || deleteTarget?.fonte_arquivo}
              </span>
            </DialogDescription>
          </DialogHeader>

          <div className="py-2 space-y-2">
            <label className="flex items-start gap-2 text-sm cursor-pointer">
              <input
                type="checkbox"
                checked={deleteData}
                onChange={(e) => setDeleteData(e.target.checked)}
                className="mt-0.5"
              />
              <span>
                Também remover os dados carregados ({deleteTarget?.linhas_carregadas} linhas)
              </span>
            </label>
            <p className="text-xs text-slate-500">
              Se desmarcado, apenas o registro do histórico é removido — os dados
              permanecem na base e continuam aparecendo no painel.
            </p>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteTarget(null)} disabled={deleting}>
              Cancelar
            </Button>
            <Button
              onClick={handleDelete}
              disabled={deleting}
              className="bg-red-600 hover:bg-red-700 text-white"
            >
              {deleting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              {deleting ? 'Removendo...' : 'Remover'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}