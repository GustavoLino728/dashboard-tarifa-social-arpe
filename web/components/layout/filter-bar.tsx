'use client';
import { RotateCcw } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Button } from '@/components/ui/button';
import { useUrlFilters } from '@/hooks/use-url-filters';
import {
  useCompetencias, useConcessionariasMeta, useMunicipiosMeta,
} from '@/features/tarifa-social/queries';
import { MIN_RESIDENCIAS_OPTIONS } from '@/features/tarifa-social/constants';
import { CompetenciaPicker } from './competencia-picker';
import { MunicipiosPicker } from './municipios-picker';

export function FilterBar() {
  const { filters, setFilters, clearFilters } = useUrlFilters();
  const { data: competencias } = useCompetencias();
  const { data: concs } = useConcessionariasMeta();
  const { data: muns } = useMunicipiosMeta();

  return (
    <div className="sticky top-0 z-20 bg-white/95 backdrop-blur border-b border-slate-200 shadow-sm">
      <div className="max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-3 flex flex-wrap items-end gap-3">
        <div className="flex-1 min-w-[200px] max-w-[260px]">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
            Competência
          </label>
          <CompetenciaPicker
            options={competencias ?? []}
            value={filters.competencias}
            onChange={(competencias) => setFilters({ competencias })}
            disabled={!competencias}
          />
        </div>

        <div className="flex-1 min-w-[180px] max-w-[230px]">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
            Concessionária
          </label>
          <Select
            value={filters.concessionaria_id ? String(filters.concessionaria_id) : 'TODAS'}
            onValueChange={(v) => setFilters({ concessionaria_id: v === 'TODAS' ? null : Number(v) })}
          >
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="TODAS">Todas</SelectItem>
              {concs?.map((c) => (
                <SelectItem key={c.id} value={String(c.id)}>{c.nome}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="flex-1 min-w-[220px] max-w-[300px]">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
            Municípios
          </label>
          <MunicipiosPicker
            options={muns ?? []}
            value={filters.municipios}
            onChange={(municipios) => setFilters({ municipios })}
            disabled={!muns}
          />
        </div>

        <div className="flex-1 min-w-[155px] max-w-[200px]">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
            Residências ativas mínimas
          </label>
          <Select
            value={String(filters.min_residencias)}
            onValueChange={(v) => setFilters({ min_residencias: Number(v) })}
          >
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              {MIN_RESIDENCIAS_OPTIONS.map((o) => (
                <SelectItem key={o.value} value={String(o.value)}>{o.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <Button variant="outline" size="sm" onClick={clearFilters} className="ml-auto">
          <RotateCcw className="w-3.5 h-3.5 mr-1.5" />
          Limpar filtros
        </Button>
      </div>
    </div>
  );
}