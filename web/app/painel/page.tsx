'use client';
import { useState } from 'react';
import { Skeleton } from '@/components/ui/skeleton';
import { useUrlFilters } from '@/hooks/use-url-filters';
import { useVisaoGeral } from '@/features/tarifa-social/queries';
import { KpiGrid } from '@/components/kpi/kpi-grid';
import { MapPanel } from '@/components/map/map-panel';
import { CriticalRanking } from '@/components/rankings/critical-ranking';
import { ConcessionariaRanking } from '@/components/rankings/concessionaria-ranking';
import { EvolutionChart } from '@/components/charts/evolution-chart';
import { TopLacunaChart } from '@/components/charts/top-lacuna-chart';
import { MunicipalitiesTable } from '@/components/table/municipalities-table';
import { MunicipalityDrawer } from '@/components/drawer/municipality-drawer';
import type { LayerId } from '@/features/tarifa-social/constants';

export default function PainelPage() {
  const { filters, setFilters } = useUrlFilters();
  const [selectedIbge, setSelectedIbge] = useState<string | null>(null);

  const layer = (filters.layer as LayerId) ?? 'taxa';

  const { data, isLoading, isError, error } = useVisaoGeral(
    {
      competencias: filters.competencias,
      municipios: filters.municipios,
      concessionaria_id: filters.concessionaria_id,
      min_residencias: filters.min_residencias,
    },
    true,
  );

  if (isError) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-xl p-6 text-sm text-red-800">
        Erro ao carregar: {String(error)}
      </div>
    );
  }
  if (isLoading || !data) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
          {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-28" />)}
        </div>
        <Skeleton className="h-[500px]" />
      </div>
    );
  }

  return (
    <>
      <KpiGrid kpis={data.kpis} />

      <section className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        <div className="xl:col-span-8">
          <MapPanel
            items={data.municipios}
            layer={layer}
            onLayerChange={(l) => setFilters({ layer: l })}
            onSelect={setSelectedIbge}
          />
        </div>
        <div className="xl:col-span-4 space-y-6">
          <CriticalRanking items={data.ranking_criticos} onSelect={setSelectedIbge} />
          <ConcessionariaRanking items={data.ranking_concessionarias} />
        </div>
      </section>

      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7">
          <EvolutionChart data={data.evolucao} />
        </div>
        <div className="lg:col-span-5">
          <TopLacunaChart data={data.top_lacuna} />
        </div>
      </section>

      <MunicipalitiesTable items={data.municipios} onSelect={setSelectedIbge} />

      <MunicipalityDrawer ibge={selectedIbge} onClose={() => setSelectedIbge(null)} />
    </>
  );
}