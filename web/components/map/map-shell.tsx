'use client';
import { MapContainer, TileLayer, CircleMarker, Tooltip, useMap } from 'react-leaflet';
import { useEffect, useMemo } from 'react';
import 'leaflet/dist/leaflet.css';
import type { MunicipioResumo } from '@/features/tarifa-social/types';
import {
  LAYERS, LayerId,
  TAXA_BUCKETS, LACUNA_BUCKETS, VARIACAO_BUCKETS,
  FATURAMENTO_BUCKETS, RESIDENCIAS_BUCKETS,
} from '@/features/tarifa-social/constants';
import { fmtInt, fmtPct, fmtPP, fmtBRL } from '@/features/tarifa-social/format';

function pickColor(m: MunicipioResumo, layer: LayerId): string {
  const numeric = {
    taxa:        m.taxa_cobertura_pct,
    lacuna:      m.lacuna_absoluta,
    variacao:    m.variacao_taxa_pp,
    faturamento: m.valor_faturado != null ? Number(m.valor_faturado) : null,
    residencias: m.residencias_ativas,
  }[layer];

  if (numeric == null) return '#94A3B8';

  const buckets = {
    taxa: TAXA_BUCKETS, lacuna: LACUNA_BUCKETS, variacao: VARIACAO_BUCKETS,
    faturamento: FATURAMENTO_BUCKETS, residencias: RESIDENCIAS_BUCKETS,
  }[layer];

  for (const b of buckets) if (numeric <= b.max) return b.color;
  return buckets[buckets.length - 1].color;
}

function pickRadius(m: MunicipioResumo): number {
  const r = m.residencias_ativas ?? 0;
  return Math.max(7, Math.min(34, Math.sqrt(r) * 0.095));
}

function FitBounds({ items }: { items: MunicipioResumo[] }) {
  const map = useMap();
  useEffect(() => {
    const pts = items
      .filter((m) => m.latitude != null && m.longitude != null)
      .map((m) => [m.latitude!, m.longitude!] as [number, number]);
    if (pts.length === 1) map.setView(pts[0], 9, { animate: true });
    else if (pts.length > 1) map.fitBounds(pts, { padding: [36, 36], maxZoom: 7 });
  }, [items, map]);
  return null;
}

export default function MapShell({
  items, layer, onSelect,
}: {
  items: MunicipioResumo[];
  layer: LayerId;
  onSelect: (ibge: string) => void;
}) {
  const withCoords = useMemo(
    () => items.filter((m) => m.latitude != null && m.longitude != null),
    [items],
  );

  const semCoord = items.length - withCoords.length;
  const legend = {
    taxa: TAXA_BUCKETS, lacuna: LACUNA_BUCKETS, variacao: VARIACAO_BUCKETS,
    faturamento: FATURAMENTO_BUCKETS, residencias: RESIDENCIAS_BUCKETS,
  }[layer];
  const CARTO_KEY = process.env.NEXT_PUBLIC_CARTO_API_KEY;


  return (
    <>
      <div className="relative isolate z-0 w-full h-[460px] rounded-xl overflow-hidden border border-slate-200">
        {withCoords.length === 0 && (
          <div className="absolute inset-0 z-10 flex items-center justify-center bg-slate-50 text-slate-500 text-sm">
            Sem coordenadas cadastradas para os municípios filtrados.
            <br />
            Preencha lat/lng em <code className="mx-1">seeds/municipios_pe.csv</code> e re-rode o bootstrap.
          </div>
        )}
        <MapContainer
          center={[-8.2, -38.0]}
          zoom={6}
          minZoom={5}
          maxZoom={12}
          className="w-full h-full"
        >
          <TileLayer
            url={`https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png?key=${CARTO_KEY}`}
            subdomains="abcd"
            attribution="&copy; OpenStreetMap &copy; CARTO"
          />
          <FitBounds items={withCoords} />
          {withCoords.map((m) => (
            <CircleMarker
              key={m.codigo_ibge}
              center={[m.latitude!, m.longitude!]}
              radius={pickRadius(m)}
              pathOptions={{
                fillColor: pickColor(m, layer),
                fillOpacity: 0.82,
                color: '#FFFFFF',
                weight: 1.5,
              }}
              eventHandlers={{ click: () => onSelect(m.codigo_ibge) }}
            >
              <Tooltip direction="top" offset={[0, -6]} className="!bg-slate-900 !text-slate-50 !border-0 !rounded-lg !p-3 !text-xs">
                <div className="min-w-[190px]">
                  <div className="font-bold text-sm mb-0.5">{m.municipio}</div>
                  <div className="text-slate-300 text-[11px] mb-1.5">{m.concessionaria ?? '—'}</div>
                  <div className="grid grid-cols-2 gap-x-3 gap-y-0.5 text-[11px]">
                    <span className="text-slate-400">Residências:</span><strong>{fmtInt(m.residencias_ativas)}</strong>
                    <span className="text-slate-400">Beneficiadas:</span><strong>{fmtInt(m.beneficiadas)}</strong>
                    <span className="text-slate-400">Taxa:</span><strong className="text-blue-300">{fmtPct(m.taxa_cobertura_pct)}</strong>
                    <span className="text-slate-400">Lacuna:</span><strong className="text-orange-300">{fmtInt(m.lacuna_absoluta)}</strong>
                    <span className="text-slate-400">Faturado:</span><strong>{fmtBRL(m.valor_faturado)}</strong>
                    <span className="text-slate-400">Variação:</span><strong>{fmtPP(m.variacao_taxa_pp)}</strong>
                  </div>
                </div>
              </Tooltip>
            </CircleMarker>
          ))}
        </MapContainer>
      </div>

      <div className="mt-3 pt-3 border-t border-slate-100 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-slate-600">
        <span className="font-semibold text-slate-700">Escala — {LAYERS.find(l => l.id === layer)?.label}:</span>
        {legend.map((b) => (
          <span key={b.label} className="inline-flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-full border border-white shadow-sm" style={{ background: b.color }} />
            <span>{b.label}</span>
          </span>
        ))}
        {semCoord > 0 && (
          <span className="ml-auto text-[11px] text-amber-600">
            {semCoord} sem coordenadas
          </span>
        )}
      </div>
    </>
  );
}