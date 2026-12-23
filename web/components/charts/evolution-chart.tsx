'use client';
import {
  ComposedChart, Bar, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer,
} from 'recharts';
import { Card } from '@/components/ui/card';
import { fmtInt, fmtPct } from '@/features/tarifa-social/format';
import type { PontoEvolucao } from '@/features/tarifa-social/types';

export function EvolutionChart({ data }: { data: PontoEvolucao[] }) {
  const chartData = data.map((p) => ({
    label: p.label,
    residencias: p.residencias_ativas,
    beneficiadas: p.beneficiadas,
    taxa: p.taxa_cobertura_pct,
  }));

  return (
    <Card className="p-4 sm:p-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1 mb-4">
        <div>
          <h2 className="text-base font-bold text-slate-900">Evolução mensal</h2>
          <p className="text-xs text-slate-500">
            Residências e beneficiadas (eixo esquerdo) vs. taxa de cobertura % (eixo direito)
          </p>
        </div>
        <span className="text-[11px] font-medium text-slate-500 bg-slate-100 px-2.5 py-1 rounded-full self-start">
          {data.length} {data.length === 1 ? 'competência' : 'competências'}
        </span>
      </div>
      <div className="h-[300px] w-full">
        <ResponsiveContainer>
          <ComposedChart data={chartData}>
            <CartesianGrid stroke="#F1F5F9" vertical={false} />
            <XAxis dataKey="label" tick={{ fontSize: 10 }} />
            <YAxis
              yAxisId="left" tick={{ fontSize: 10 }}
              tickFormatter={(v) => v >= 1000 ? `${(v / 1000).toFixed(0)}k` : String(v)}
            />
            <YAxis
              yAxisId="right" orientation="right" domain={[0, 100]}
              tick={{ fontSize: 10 }} tickFormatter={(v) => `${v}%`}
            />
            <Tooltip
              formatter={(value: number, name: string) => {
                if (name === 'taxa') return [fmtPct(value), 'Taxa de cobertura'];
                return [fmtInt(value), name === 'residencias' ? 'Residências ativas' : 'Beneficiadas'];
              }}
            />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            <Bar yAxisId="left" dataKey="residencias" name="Residências ativas" fill="rgba(148,163,184,0.35)" stroke="rgba(148,163,184,0.7)" />
            <Bar yAxisId="left" dataKey="beneficiadas" name="Beneficiadas" fill="rgba(37,99,235,0.85)" />
            <Line
              yAxisId="right" type="monotone" dataKey="taxa" name="Taxa de cobertura"
              stroke="#F97316" strokeWidth={2.5} dot={{ r: 3 }}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}