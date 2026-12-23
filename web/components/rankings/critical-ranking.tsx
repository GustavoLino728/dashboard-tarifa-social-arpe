'use client';
import { AlertCircle } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { fmtInt, fmtPct } from '@/features/tarifa-social/format';
import type { MunicipioResumo } from '@/features/tarifa-social/types';

export function CriticalRanking({
  items, onSelect,
}: {
  items: MunicipioResumo[];
  onSelect: (ibge: string) => void;
}) {
  const top = [...items]
    .filter((m) => m.taxa_cobertura_pct != null)
    .sort((a, b) => (a.taxa_cobertura_pct ?? 0) - (b.taxa_cobertura_pct ?? 0))
    .slice(0, 6);

  return (
    <Card className="p-4 sm:p-5">
      <div className="flex items-center justify-between mb-3">
        <div>
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
            <AlertCircle className="w-4 h-4 text-red-600" />
            Municípios críticos
          </h2>
          <p className="text-[11px] text-slate-500">Menor taxa de cobertura no mês selecionado</p>
        </div>
        <span className="text-[11px] font-semibold bg-red-50 text-red-700 px-2 py-0.5 rounded-full">Top 6</span>
      </div>
      {top.length === 0 && <p className="text-xs text-slate-400 py-4 text-center">Sem dados no filtro.</p>}
      <div className="space-y-2">
        {top.map((d, i) => {
          const taxa = d.taxa_cobertura_pct ?? 0;
          const barColor = taxa < 55 ? 'bg-red-500' : taxa < 70 ? 'bg-orange-500' : 'bg-blue-500';
          return (
            <button
              key={d.codigo_ibge}
              onClick={() => onSelect(d.codigo_ibge)}
              className="w-full text-left p-2.5 rounded-lg border border-slate-100 hover:border-blue-200 hover:bg-blue-50/40 transition-colors group"
            >
              <div className="flex items-center justify-between text-xs mb-1">
                <span className="font-semibold text-slate-800 group-hover:text-blue-700 truncate pr-2">
                  <span className="text-slate-400 mr-1">{i + 1}.</span>
                  {d.municipio}
                </span>
                <span className={`font-bold shrink-0 ${taxa < 55 ? 'text-red-600' : 'text-orange-600'}`}>
                  {fmtPct(taxa)}
                </span>
              </div>
              <div className="w-full bg-slate-100 h-1.5 rounded-full overflow-hidden mb-1">
                <div className={`h-full rounded-full ${barColor}`} style={{ width: `${Math.min(100, taxa)}%` }} />
              </div>
              <div className="flex items-center justify-between text-[10px] text-slate-500">
                <span>{d.concessionaria ?? '—'}</span>
                <span>Lacuna: <strong className="text-slate-700">{fmtInt(d.lacuna_absoluta)}</strong></span>
              </div>
            </button>
          );
        })}
      </div>
    </Card>
  );
}