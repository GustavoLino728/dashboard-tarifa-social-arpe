'use client';
import { useMemo, useState } from 'react';
import { Search } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { fmtInt, fmtPct, fmtPP } from '@/features/tarifa-social/format';
import type { MunicipioResumo, StatusQualidade } from '@/features/tarifa-social/types';

type SortKey = 'municipio' | 'taxa_cobertura_pct' | 'lacuna_absoluta' | 'residencias_ativas' | 'beneficiadas';

function combinedStatus(m: MunicipioResumo): StatusQualidade {
  const order: Record<StatusQualidade, number> = { validado: 0, parcial: 1, divergente: 2 };
  const a = (m.status_cadastramento ?? 'validado') as StatusQualidade;
  const b = (m.status_faturamento ?? 'validado') as StatusQualidade;
  return order[a] >= order[b] ? a : b;
}

const statusBadge: Record<StatusQualidade, string> = {
  validado: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  parcial: 'bg-orange-50 text-orange-700 border-orange-200',
  divergente: 'bg-red-50 text-red-700 border-red-200',
};

export function MunicipalitiesTable({
  items, onSelect,
}: {
  items: MunicipioResumo[];
  onSelect: (ibge: string) => void;
}) {
  const [search, setSearch] = useState('');
  const [sortKey, setSortKey] = useState<SortKey>('lacuna_absoluta');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');

  const rows = useMemo(() => {
    const q = search.trim().toLowerCase();
    const filtered = items.filter((m) =>
      !q || m.municipio.toLowerCase().includes(q) || (m.concessionaria ?? '').toLowerCase().includes(q),
    );
    return [...filtered].sort((a, b) => {
      const va = a[sortKey] as number | string | null;
      const vb = b[sortKey] as number | string | null;
      if (va == null) return 1;
      if (vb == null) return -1;
      if (typeof va === 'string') return sortDir === 'asc' ? va.localeCompare(vb as string) : (vb as string).localeCompare(va);
      return sortDir === 'asc' ? (va as number) - (vb as number) : (vb as number) - (va as number);
    });
  }, [items, search, sortKey, sortDir]);

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    else { setSortKey(key); setSortDir(key === 'municipio' ? 'asc' : 'desc'); }
  };

  const SortArrow = ({ col }: { col: SortKey }) => (
    <span className={sortKey === col ? 'text-blue-600 ml-1' : 'text-slate-300 ml-1'}>
      {sortKey === col ? (sortDir === 'asc' ? '▲' : '▼') : '↕'}
    </span>
  );

  return (
    <Card className="overflow-hidden">
      <div className="p-4 sm:p-5 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-slate-900">Tabela detalhada por município</h2>
          <p className="text-xs text-slate-500">Clique nos cabeçalhos para ordenar &bull; Clique em uma linha para abrir a ficha</p>
        </div>
        <div className="relative w-full sm:w-72">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <Input
            placeholder="Buscar município ou concessionária..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9 bg-slate-50"
          />
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse text-sm">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              <th className="py-3 px-4 cursor-pointer" onClick={() => toggleSort('municipio')}>Município<SortArrow col="municipio" /></th>
              <th className="py-3 px-4">Concessionária</th>
              <th className="py-3 px-4 text-right cursor-pointer" onClick={() => toggleSort('residencias_ativas')}>Residências<SortArrow col="residencias_ativas" /></th>
              <th className="py-3 px-4 text-right cursor-pointer" onClick={() => toggleSort('beneficiadas')}>Beneficiadas<SortArrow col="beneficiadas" /></th>
              <th className="py-3 px-4 text-right cursor-pointer" onClick={() => toggleSort('taxa_cobertura_pct')}>Taxa<SortArrow col="taxa_cobertura_pct" /></th>
              <th className="py-3 px-4 text-right cursor-pointer" onClick={() => toggleSort('lacuna_absoluta')}>Lacuna<SortArrow col="lacuna_absoluta" /></th>
              <th className="py-3 px-4 text-right">Var. (p.p.)</th>
              <th className="py-3 px-4 text-center">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.length === 0 && (
              <tr><td colSpan={8} className="py-8 text-center text-slate-400 text-sm">Nenhum município encontrado.</td></tr>
            )}
            {rows.map((m) => {
              const st = combinedStatus(m);
              const taxa = m.taxa_cobertura_pct ?? 0;
              const taxaCls = taxa < 55 ? 'text-red-600 font-bold' : taxa < 70 ? 'text-orange-600 font-semibold' : 'text-blue-700 font-semibold';
              const varCls = (m.variacao_taxa_pp ?? 0) >= 0 ? 'text-emerald-600' : 'text-red-600';
              return (
                <tr
                  key={m.codigo_ibge}
                  onClick={() => onSelect(m.codigo_ibge)}
                  className="hover:bg-blue-50/50 cursor-pointer transition-colors"
                >
                  <td className="py-3 px-4 font-semibold text-slate-900">{m.municipio}</td>
                  <td className="py-3 px-4 text-slate-600">{m.concessionaria ?? '—'}</td>
                  <td className="py-3 px-4 text-right">{fmtInt(m.residencias_ativas)}</td>
                  <td className="py-3 px-4 text-right text-blue-700">{fmtInt(m.beneficiadas)}</td>
                  <td className={`py-3 px-4 text-right ${taxaCls}`}>{fmtPct(m.taxa_cobertura_pct)}</td>
                  <td className="py-3 px-4 text-right font-semibold text-orange-600">{fmtInt(m.lacuna_absoluta)}</td>
                  <td className={`py-3 px-4 text-right ${varCls}`}>{fmtPP(m.variacao_taxa_pp)}</td>
                  <td className="py-3 px-4 text-center">
                    <Badge className={`text-[11px] font-semibold border ${statusBadge[st]}`}>
                      {st[0].toUpperCase() + st.slice(1)}
                    </Badge>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="px-4 py-3 bg-slate-50 border-t border-slate-200 text-xs text-slate-500 flex justify-between">
        <span>{rows.length} município{rows.length !== 1 ? 's' : ''}</span>
        <span>Fonte: Declaração Regulatória</span>
      </div>
    </Card>
  );
}