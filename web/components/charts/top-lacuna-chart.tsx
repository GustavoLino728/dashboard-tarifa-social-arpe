'use client';
import { BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer } from 'recharts';
import { Card } from '@/components/ui/card';
import { fmtInt } from '@/features/tarifa-social/format';
import type { MunicipioResumo } from '@/features/tarifa-social/types';

export function TopLacunaChart({ data }: { data: MunicipioResumo[] }) {
  const chartData = data.map((d) => ({
    municipio: d.municipio,
    lacuna: d.lacuna_absoluta ?? 0,
  }));

  return (
    <Card className="p-4 sm:p-5">
      <div className="mb-4">
        <h2 className="text-base font-bold text-slate-900">Top 10 municípios por lacuna</h2>
        <p className="text-xs text-slate-500">Maior volume absoluto de residências sem benefício ativo</p>
      </div>
      <div className="h-[300px] w-full">
        <ResponsiveContainer>
          <BarChart data={chartData} layout="vertical">
            <CartesianGrid stroke="#F1F5F9" horizontal={false} />
            <XAxis
              type="number" tick={{ fontSize: 10 }}
              tickFormatter={(v) => v >= 1000 ? `${(v / 1000).toFixed(0)}k` : String(v)}
            />
            <YAxis type="category" dataKey="municipio" tick={{ fontSize: 11 }} width={120} />
            <Tooltip formatter={(v: number) => [fmtInt(v), 'Lacuna']} />
            <Bar dataKey="lacuna" fill="#F97316" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}