'use client';
import {
  Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription,
} from '@/components/ui/sheet';
import { Skeleton } from '@/components/ui/skeleton';
import { LineChart, Line, XAxis, YAxis, ResponsiveContainer, Tooltip } from 'recharts';
import { useHistoricoMunicipio } from '@/features/tarifa-social/queries';
import { fmtInt, fmtPct, fmtPP, fmtBRL } from '@/features/tarifa-social/format';

export function MunicipalityDrawer({
  ibge, onClose,
}: {
  ibge: string | null;
  onClose: () => void;
}) {
  const open = ibge != null;
  const { data, isLoading } = useHistoricoMunicipio(open ? ibge : null);

  return (
    <Sheet open={open} onOpenChange={(v) => !v && onClose()}>
      <SheetContent className="w-full sm:max-w-md p-0 overflow-y-auto">
        {isLoading && (
          <div className="p-5 space-y-3">
            <Skeleton className="h-6 w-48" />
            <Skeleton className="h-4 w-32" />
            <Skeleton className="h-32 w-full" />
            <Skeleton className="h-32 w-full" />
          </div>
        )}
        {data && (
          <>
            <SheetHeader className="p-5 border-b bg-slate-50">
              <SheetTitle className="text-lg">{data.municipio}</SheetTitle>
              <SheetDescription>
                IBGE {data.codigo_ibge} &bull; {data.concessionaria ?? 'Sem concessionária'}
              </SheetDescription>
            </SheetHeader>

            <div className="p-5 space-y-5">
              {(() => {
                const last = data.serie[data.serie.length - 1];
                if (!last) return null;
                const diff = data.comparacao_estado.diff_pp ?? 0;
                return (
                  <>
                    <div className="grid grid-cols-2 gap-3">
                      <MetricBox label="Residências ativas" value={fmtInt(last.residencias_ativas)} />
                      <MetricBox label="Beneficiadas" value={fmtInt(last.beneficiadas)} accent="blue" />
                      <MetricBox label="Taxa de cobertura" value={fmtPct(last.taxa_cobertura_pct)} sub={fmtPP(last.variacao_taxa_pp)} />
                      <MetricBox label="Faturamento" value={fmtBRL(last.valor_faturado)} accent="orange" />
                    </div>

                    <div className="bg-slate-50 rounded-xl p-4 border border-slate-200/70">
                      <div className="flex justify-between text-xs font-semibold text-slate-700 mb-2">
                        <span>Comparação com a média estadual</span>
                        <span className={diff >= 0 ? 'text-emerald-600' : 'text-red-600'}>
                          {diff >= 0 ? '+' : ''}{diff.toFixed(1).replace('.', ',')} p.p.
                        </span>
                      </div>
                      <Bar label={data.municipio} value={data.comparacao_estado.taxa_municipio_pct ?? 0} color="bg-blue-600" />
                      <Bar label="Média PE" value={data.comparacao_estado.taxa_estado_pct ?? 0} color="bg-slate-500" />
                    </div>

                    <div className="bg-white rounded-xl p-4 border border-slate-200">
                      <h4 className="text-xs font-bold uppercase tracking-wider text-slate-600 mb-3">
                        Série histórica
                      </h4>
                      <div className="h-56">
                        <ResponsiveContainer>
                          <LineChart data={data.serie}>
                            <XAxis dataKey="label" tick={{ fontSize: 9 }} />
                            <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} tickFormatter={(v) => `${v}%`} />
                            <Tooltip formatter={(v: number) => [fmtPct(v), 'Taxa de cobertura']} />
                            <Line type="monotone" dataKey="taxa_cobertura_pct" stroke="#2563EB" strokeWidth={2.5} dot={{ r: 3 }} />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  </>
                );
              })()}
            </div>
          </>
        )}
      </SheetContent>
    </Sheet>
  );
}

function MetricBox({
  label, value, sub, accent,
}: {
  label: string;
  value: string;
  sub?: string;
  accent?: 'blue' | 'orange';
}) {
  const cls =
    accent === 'blue' ? 'bg-blue-50/70 border-blue-100 text-blue-700'
    : accent === 'orange' ? 'bg-orange-50/70 border-orange-100 text-orange-600'
    : 'bg-slate-50 border-slate-200/70 text-slate-900';
  return (
    <div className={`rounded-xl p-3 border ${cls}`}>
      <div className="text-[11px] font-semibold uppercase text-current opacity-70">{label}</div>
      <div className="text-lg font-bold mt-0.5">{value}</div>
      {sub && <div className="text-[11px] mt-0.5">{sub}</div>}
    </div>
  );
}

function Bar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="mb-2 last:mb-0">
      <div className="flex justify-between text-xs mb-1">
        <span className="text-slate-600">{label}</span>
        <span className="font-semibold text-slate-800">{fmtPct(value)}</span>
      </div>
      <div className="w-full bg-slate-200 h-2 rounded-full overflow-hidden">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${Math.min(100, value)}%` }} />
      </div>
    </div>
  );
}