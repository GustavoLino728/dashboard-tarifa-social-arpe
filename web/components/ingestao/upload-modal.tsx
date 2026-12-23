'use client';
import { useCallback, useState } from 'react';
import {
  Upload, X, FileSpreadsheet, AlertCircle, CheckCircle2, Loader2,
} from 'lucide-react';
import {
  Dialog, DialogContent, DialogDescription, DialogFooter,
  DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import { useQueryClient } from '@tanstack/react-query';
import {
  ingerirPlanilhas, type IngestaoResponse, type TipoArquivo,
} from '@/features/tarifa-social/ingestao';

interface FileEntry {
  id: string;
  file: File;
  tipo: TipoArquivo | 'desconhecido';
  compMes: string;   // '01'..'12' ou ''
  compAno: string;   // '2026' ou ''
  descricao: string;
}

const MES_LABEL: Record<string, string> = {
  '01': 'Jan', '02': 'Fev', '03': 'Mar', '04': 'Abr', '05': 'Mai', '06': 'Jun',
  '07': 'Jul', '08': 'Ago', '09': 'Set', '10': 'Out', '11': 'Nov', '12': 'Dez',
};

const MESES_FULL: Record<string, string> = {
  JANEIRO: '01', FEVEREIRO: '02', MARCO: '03', ABRIL: '04',
  MAIO: '05', JUNHO: '06', JULHO: '07', AGOSTO: '08',
  SETEMBRO: '09', OUTUBRO: '10', NOVEMBRO: '11', DEZEMBRO: '12',
};
const MESES_ABR: Record<string, string> = {
  JAN: '01', FEV: '02', MAR: '03', ABR: '04',
  MAI: '05', JUN: '06', JUL: '07', AGO: '08',
  SET: '09', OUT: '10', NOV: '11', DEZ: '12',
};

function detectCompetencia(name: string): { mes: string; ano: string } {
  const u = name.toUpperCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');

  // 1. YYYY-MM ou YYYY_MM
  let m = u.match(/(\d{4})[-_](\d{1,2})/);
  if (m) {
    const mm = m[2].padStart(2, '0');
    if (parseInt(mm, 10) >= 1 && parseInt(mm, 10) <= 12) {
      return { mes: mm, ano: m[1] };
    }
  }

  // 2. Nome do mês completo: FEVEREIRO_2026, MARÇO-26
  for (const [nome, num] of Object.entries(MESES_FULL)) {
    if (u.includes(nome)) {
      const ym = u.match(new RegExp(`${nome}[^\\d]{0,15}(\\d{2,4})`));
      if (ym) {
        let ano = ym[1];
        if (ano.length === 2) ano = '20' + ano;
        return { mes: num, ano };
      }
    }
  }

  // 3. Abreviação isolada: _FEV_26, _FEV/26 (evita casar "MAR" dentro de "MARCO")
  for (const [nome, num] of Object.entries(MESES_ABR)) {
    const re = new RegExp(`(?:^|[^A-Z])${nome}(?:[^A-Z]|$)`);
    if (re.test(u)) {
      const ym = u.match(new RegExp(`${nome}[^\\d]{0,15}(\\d{2,4})`));
      if (ym) {
        let ano = ym[1];
        if (ano.length === 2) ano = '20' + ano;
        return { mes: num, ano };
      }
    }
  }

  return { mes: '', ano: '' };
}

function detectFromFilename(name: string): {
  tipo: TipoArquivo | 'desconhecido';
  compMes: string;
  compAno: string;
} {
  const u = name.toUpperCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  let tipo: TipoArquivo | 'desconhecido' = 'desconhecido';
  if (u.includes('CADASTRAMENTO')) tipo = 'cadastramento';
  else if (u.includes('FATURAMENTO')) tipo = 'faturamento';
  const { mes, ano } = detectCompetencia(name);
  return { tipo, compMes: mes, compAno: ano };
}

function fmtBytes(b: number): string {
  if (b < 1024) return `${b} B`;
  if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`;
  return `${(b / 1024 / 1024).toFixed(2)} MB`;
}

export function UploadModal({
  open, onOpenChange,
}: { open: boolean; onOpenChange: (v: boolean) => void }) {
  const [entries, setEntries] = useState<FileEntry[]>([]);
  const [sending, setSending] = useState(false);
  const [result, setResult] = useState<IngestaoResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const qc = useQueryClient();

  const reset = useCallback(() => {
    setEntries([]); setResult(null); setError(null); setSending(false);
  }, []);

  const addFiles = useCallback((files: FileList | File[]) => {
    const arr = Array.from(files);
    const novos: FileEntry[] = arr.map((file, i) => {
      const det = detectFromFilename(file.name);
      const stem = file.name.replace(/\.[^.]+$/, '');
      return {
        id: `${Date.now()}-${i}-${file.name}`,
        file, tipo: det.tipo, compMes: det.compMes, compAno: det.compAno,
        descricao: stem,
      };
    });
    setEntries((prev) => [...prev, ...novos]);
  }, []);

  const removeEntry = (id: string) =>
    setEntries((prev) => prev.filter((e) => e.id !== id));

  const updateEntry = (id: string, patch: Partial<FileEntry>) =>
    setEntries((prev) => prev.map((e) => e.id === id ? { ...e, ...patch } : e));

  const validation = (() => {
    if (entries.length === 0) return { ok: false, msg: 'Selecione ao menos uma planilha.' };
    const unknowns = entries.filter((e) => e.tipo === 'desconhecido');
    if (unknowns.length > 0) return { ok: false, msg: 'Defina o tipo para todos os arquivos.' };
    const cadCount = entries.filter((e) => e.tipo === 'cadastramento').length;
    const fatCount = entries.filter((e) => e.tipo === 'faturamento').length;
    if (cadCount > 1) return { ok: false, msg: 'Apenas um arquivo de cadastramento por envio.' };
    if (fatCount > 1) return { ok: false, msg: 'Apenas um arquivo de faturamento por envio.' };
    const partial = entries.find((e) => (!!e.compAno) !== (!!e.compMes));
    if (partial) {
      return { ok: false, msg: 'Preencha mês e ano da competência, ou deixe ambos em branco.' };
    }
    return { ok: true, msg: '' };
  })();

  const submit = async () => {
    if (!validation.ok) return;
    setSending(true); setError(null); setResult(null);
    try {
      const cad = entries.find((e) => e.tipo === 'cadastramento');
      const fat = entries.find((e) => e.tipo === 'faturamento');
      const compCad = cad && cad.compAno && cad.compMes ? `${cad.compAno}-${cad.compMes}` : undefined;
      const compFat = fat && fat.compAno && fat.compMes ? `${fat.compAno}-${fat.compMes}` : undefined;

      const res = await ingerirPlanilhas({
        cadastramento: cad ? { file: cad.file, descricao: cad.descricao, competencia: compCad } : undefined,
        faturamento:   fat ? { file: fat.file, descricao: fat.descricao, competencia: compFat } : undefined,
      });
      setResult(res);
      qc.invalidateQueries({ queryKey: ['tarifa-social'] });
      qc.invalidateQueries({ queryKey: ['meta'] });
      qc.invalidateQueries({ queryKey: ['ingestao', 'logs'] });
      if (res.status === 'sucesso') {
        setTimeout(() => { onOpenChange(false); reset(); }, 1500);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSending(false);
    }
  };

  const handleOpenChange = (v: boolean) => {
    if (!v && sending) return;
    if (!v) reset();
    onOpenChange(v);
  };

  const statusLabel =
    result?.status === 'sucesso' ? 'Sucesso'
    : result?.status === 'parcial' ? 'Sucesso com ressalvas'
    : 'Falha';

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="w-full sm:max-w-2xl max-w-[calc(100vw-2rem)]">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Upload className="w-5 h-5 text-blue-600" />
            Enviar planilhas
          </DialogTitle>
          <DialogDescription>
            Envie uma ou duas planilhas (.xls ou .xlsx). Tipo e competência são
            detectados pelo nome do arquivo — você pode corrigir manualmente.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-2">
          <label
            className="flex flex-col items-center justify-center w-full h-24 border-2 border-dashed border-slate-300 rounded-lg cursor-pointer hover:border-blue-400 hover:bg-blue-50/40 transition-colors"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              if (e.dataTransfer.files.length > 0) addFiles(e.dataTransfer.files);
            }}
          >
            <Upload className="w-5 h-5 text-slate-400 mb-1" />
            <span className="text-sm font-medium text-slate-700">
              Clique ou arraste os arquivos aqui
            </span>
            <span className="text-xs text-slate-500 mt-0.5">.xls ou .xlsx &bull; máx. 20 MB</span>
            <input
              type="file"
              accept=".xls,.xlsx,application/vnd.ms-excel,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
              className="hidden"
              multiple
              onChange={(e) => {
                if (e.target.files && e.target.files.length > 0) addFiles(e.target.files);
                e.target.value = '';
              }}
            />
          </label>

          {entries.length > 0 && (
            <div className="space-y-2">
              {entries.map((e) => (
                <div key={e.id} className="p-3 border border-slate-200 rounded-lg bg-white min-w-0">
                  <div className="flex items-start gap-2 mb-2">
                    <FileSpreadsheet className="w-5 h-5 text-slate-500 shrink-0 mt-0.5" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-slate-900 break-all">{e.file.name}</p>
                      <p className="text-[11px] text-slate-500">{fmtBytes(e.file.size)}</p>
                    </div>
                    <Button
                      variant="ghost" size="sm" disabled={sending}
                      onClick={() => removeEntry(e.id)}
                      className="h-7 w-7 p-0 shrink-0"
                    >
                      <X className="w-4 h-4" />
                    </Button>
                  </div>

                  <div className="grid grid-cols-2 gap-2 mb-2 min-w-0">
                    <div className="min-w-0">
                      <label className="block text-[10px] font-semibold uppercase text-slate-500 mb-1">
                        Tipo
                      </label>
                      <Select
                        value={e.tipo}
                        onValueChange={(v) => updateEntry(e.id, { tipo: v as FileEntry['tipo'] })}
                        disabled={sending}
                      >
                        <SelectTrigger className="h-8 text-xs w-full"><SelectValue /></SelectTrigger>
                        <SelectContent>
                          <SelectItem value="cadastramento">Cadastramento (Anexo II)</SelectItem>
                          <SelectItem value="faturamento">Faturamento (Anexo I)</SelectItem>
                          <SelectItem value="desconhecido" disabled>— Selecione —</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    <div className="min-w-0">
                      <label className="block text-[10px] font-semibold uppercase text-slate-500 mb-1">
                        Competência
                      </label>
                      <div className="flex gap-1.5">
                        <Select
                          value={e.compMes || ''}
                          onValueChange={(mes) => updateEntry(e.id, { compMes: mes })}
                          disabled={sending}
                        >
                          <SelectTrigger className="h-8 text-xs flex-1 min-w-0">
                            <SelectValue placeholder="Mês" />
                          </SelectTrigger>
                          <SelectContent>
                            {Object.entries(MES_LABEL).map(([num, label]) => (
                              <SelectItem key={num} value={num}>{label}</SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                        <Input
                          value={e.compAno}
                          onChange={(ev) => {
                            const digits = ev.target.value.replace(/\D/g, '').slice(0, 4);
                            updateEntry(e.id, { compAno: digits });
                          }}
                          placeholder="Ano"
                          inputMode="numeric"
                          className="h-8 text-xs w-16 shrink-0"
                          disabled={sending}
                        />
                      </div>
                    </div>
                  </div>

                  <div className="min-w-0">
                    <label className="block text-[10px] font-semibold uppercase text-slate-500 mb-1">
                      Descrição (opcional)
                    </label>
                    <Input
                      value={e.descricao}
                      onChange={(ev) => updateEntry(e.id, { descricao: ev.target.value })}
                      className="h-8 text-xs w-full min-w-0"
                      placeholder="Nome para exibir no histórico"
                      disabled={sending}
                    />
                  </div>

                  {e.tipo === 'desconhecido' && (
                    <p className="text-[11px] text-amber-600 mt-2 flex items-center gap-1">
                      <AlertCircle className="w-3 h-3 shrink-0" />
                      Tipo não detectado pelo nome. Selecione manualmente.
                    </p>
                  )}
                  {(!e.compMes || !e.compAno) && e.tipo !== 'desconhecido' && (
                    <p className="text-[11px] text-slate-500 mt-2 flex items-center gap-1">
                      <AlertCircle className="w-3 h-3 shrink-0" />
                      Competência não detectada — o servidor vai tentar pelo cabeçalho da planilha.
                      Se quiser, preencha manualmente.
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}

          {!validation.ok && entries.length > 0 && (
            <p className="text-xs text-amber-600 flex items-center gap-1">
              <AlertCircle className="w-3 h-3 shrink-0" />
              {validation.msg}
            </p>
          )}

          {error && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700">
              <p className="font-semibold mb-1">Erro no envio</p>
              <p className="font-mono break-all">{error}</p>
            </div>
          )}

          {result && (
            <div className={`p-3 rounded-lg border text-xs ${
              result.status === 'sucesso' ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : result.status === 'parcial' ? 'bg-amber-50 border-amber-200 text-amber-800'
              : 'bg-red-50 border-red-200 text-red-800'
            }`}>
              <div className="flex items-center gap-1.5 mb-2 font-semibold">
                {result.status === 'falha'
                  ? <AlertCircle className="w-4 h-4" />
                  : <CheckCircle2 className="w-4 h-4" />}
                Status: {statusLabel}
              </div>
              <ul className="space-y-1 pl-1">
                {result.resultados.map((r, i) => (
                  <li key={i} className="flex items-center gap-2">
                    <span className="font-medium capitalize">{r.tipo}:</span>
                    {r.tipo === 'reconciliacao' ? (
                      <span>
                        {r.so_cadastramento} só cadastramento, {r.so_faturamento} só faturamento
                      </span>
                    ) : (
                      <span>
                        {r.carregadas}/{r.lidas} linhas carregadas
                        {r.rejeitadas
                          ? ` (${r.rejeitadas} ${r.rejeitadas === 1 ? 'rejeitada' : 'rejeitadas'})`
                          : ''}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        <DialogFooter className="flex items-center justify-between gap-2">
          <Button variant="outline" onClick={() => handleOpenChange(false)} disabled={sending}>
            {result?.status === 'sucesso' ? 'Fechar' : 'Cancelar'}
          </Button>
          <Button
            onClick={submit}
            disabled={!validation.ok || sending}
            className="bg-blue-600 hover:bg-blue-700"
          >
            {sending && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
            {sending ? 'Enviando...' : 'Enviar planilhas'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}