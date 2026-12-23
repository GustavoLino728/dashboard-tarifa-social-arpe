'use client';
import dynamic from 'next/dynamic';
import { Button } from '@/components/ui/button';
import { LAYERS, type LayerId } from '@/features/tarifa-social/constants';
import type { MunicipioResumo } from '@/features/tarifa-social/types';

const MapShell = dynamic(() => import('./map-shell'), {
  ssr: false,
  loading: () => (
    <div className="w-full h-[460px] rounded-xl border border-slate-200 bg-slate-50 flex items-center justify-center text-sm text-slate-400">
      Carregando mapa...
    </div>
  ),
});

export function MapPanel({
  items, layer, onLayerChange, onSelect,
}: {
  items: MunicipioResumo[];
  layer: LayerId;
  onLayerChange: (l: LayerId) => void;
  onSelect: (ibge: string) => void;
}) {
  return (
    <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-4 sm:p-5 flex flex-col">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 mb-4">
        <div>
          <h2 className="text-base font-bold text-slate-900">Distribuição Geográfica — Pernambuco (PE)</h2>
          <p className="text-xs text-slate-500">
            Tamanho da bolha = residências ativas &bull; Clique em um município para abrir a ficha
          </p>
        </div>
        <div className="inline-flex flex-wrap bg-slate-100 p-1 rounded-lg border border-slate-200">
          {LAYERS.map((l) => (
            <Button
              key={l.id}
              variant={layer === l.id ? 'default' : 'ghost'}
              size="sm"
              onClick={() => onLayerChange(l.id)}
              className={`text-xs font-semibold px-3 py-1.5 h-auto rounded-md ${layer === l.id ? 'bg-white text-blue-600 shadow-sm hover:bg-white' : ''}`}
            >
              {l.label}
            </Button>
          ))}
        </div>
      </div>
      <MapShell items={items} layer={layer} onSelect={onSelect} />
    </div>
  );
}