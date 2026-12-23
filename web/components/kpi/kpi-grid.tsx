'use client';
import { Users, CheckCircle2, Percent, AlertTriangle, DollarSign, ShieldAlert } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { fmtInt, fmtPct, fmtBRL } from '@/features/tarifa-social/format';
import type { Kpis } from '@/features/tarifa-social/types';

function VarBadge({ value, suffix }: { value: number | null; suffix: string }) {
  if (value == null) return <span className="text-slate-400 text-xs">Sem mês anterior</span>;
  const isPos = value >= 0;
  return (
    <span className={`text-xs font-semibold ${isPos ? 'text-emerald-600' : 'text-red-600'}`}>
      {isPos ? '▲' : '▼'} {Math.abs(value).toFixed(1).replace('.', ',')}{suffix}
      <span className="text-slate-400 font-normal ml-1">vs. mês ant.</span>
    </span>
  );
}

export function KpiGrid({ kpis }: { kpis: Kpis }) {
  const cards = [
    {
      label: 'Residências ativas',
      value: fmtInt(kpis.residencias_ativas),
      icon: <Users className="w-4 h-4" />,
      iconBg: 'bg-slate-100 text-slate-600',
      accent: 'text-slate-900',
      varEl: <VarBadge value={kpis.variacoes.residencias_ativas_pct} suffix="%" />,
    },
    {
      label: 'Beneficiadas TSPE',
      value: fmtInt(kpis.beneficiadas),
      icon: <CheckCircle2 className="w-4 h-4" />,
      iconBg: 'bg-blue-50 text-blue-600',
      accent: 'text-blue-600',
      varEl: <VarBadge value={kpis.variacoes.beneficiadas_pct} suffix="%" />,
    },
    {
      label: 'Taxa de cobertura',
      value: fmtPct(kpis.taxa_cobertura_pct),
      icon: <Percent className="w-4 h-4" />,
      iconBg: 'bg-blue-50 text-blue-600',
      accent: 'text-slate-900',
      varEl: <VarBadge value={kpis.variacoes.taxa_cobertura_pp} suffix=" p.p." />,
    },
    {
      label: 'Lacuna total',
      value: fmtInt(kpis.lacuna_total),
      icon: <AlertTriangle className="w-4 h-4" />,
      iconBg: 'bg-orange-50 text-orange-600',
      accent: 'text-orange-600',
      varEl: <span className="text-xs text-slate-500">residências sem benefício</span>,
    },
    {
      label: 'Faturamento total',
      value: fmtBRL(kpis.faturamento_total),
      icon: <DollarSign className="w-4 h-4" />,
      iconBg: 'bg-emerald-50 text-emerald-600',
      accent: 'text-slate-900',
      varEl: (
        <span className="text-xs text-slate-500">
          médio: {kpis.faturamento_medio_por_beneficiada ? fmtBRL(kpis.faturamento_medio_por_beneficiada) : '—'} / beneficiada
        </span>
      ),
    },
    {
      label: 'Qualidade de dados',
      value: String(kpis.qtd_nao_validadas),
      icon: <ShieldAlert className="w-4 h-4" />,
      iconBg: 'bg-red-50 text-red-600',
      accent: 'text-red-600',
      varEl: <span className="text-xs text-slate-500">municípios parciais/divergentes</span>,
    },
  ];

  return (
    <section className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
      {cards.map((c) => (
        <Card key={c.label} className="p-4 sm:p-5 flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[10px] sm:text-xs font-semibold uppercase tracking-wider text-slate-500">
              {c.label}
            </span>
            <span className={`p-1.5 rounded-lg ${c.iconBg}`}>{c.icon}</span>
          </div>
          <div className={`text-xl sm:text-2xl font-bold tracking-tight ${c.accent}`}>
            {c.value}
          </div>
          <div className="mt-2">{c.varEl}</div>
        </Card>
      ))}
    </section>
  );
}