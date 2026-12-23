'use client';
import { Building2 } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { fmtInt, fmtPct, fmtBRL } from '@/features/tarifa-social/format';
import type { RankingConcessionaria } from '@/features/tarifa-social/types';

export function ConcessionariaRanking({ items }: { items: RankingConcessionaria[] }) {
  return (
    <Card className="p-4 sm:p-5">
      <div className="flex items-center justify-between mb-3">
        <div>
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
            <Building2 className="w-4 h-4 text-blue-600" />
            Desempenho por concessionária
          </h2>
          <p className="text-[11px] text-slate-500">Taxa ponderada e lacuna total</p>
        </div>
      </div>
      <div className="space-y-3">
        {items.map((c) => (
          <div key={c.concessionaria_id ?? c.concessionaria} className="p-3 rounded-lg bg-slate-50 border border-slate-200/70">
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-xs font-bold text-slate-800">{c.concessionaria ?? '—'}</span>
              <span className="text-xs font-bold text-blue-600">{fmtPct(c.taxa_cobertura_pct)}</span>
            </div>
            <div className="w-full bg-slate-200 h-2 rounded-full overflow-hidden mb-2">
              <div className="h-full rounded-full bg-blue-600" style={{ width: `${Math.min(100, c.taxa_cobertura_pct ?? 0)}%` }} />
            </div>
            <div className="flex items-center justify-between text-[11px] text-slate-500">
              <span>{fmtInt(c.beneficiadas)} / {fmtInt(c.residencias_ativas)} ({c.qtd_municipios} mun.)</span>
              <span className="text-orange-600 font-semibold">Lacuna: {fmtInt(c.lacuna_total)}</span>
            </div>
            <div className="text-[10px] text-slate-400 mt-1">
              Faturamento: {fmtBRL(c.faturamento_total)}
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}