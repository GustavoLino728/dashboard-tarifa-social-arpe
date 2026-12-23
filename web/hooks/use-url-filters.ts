'use client';
import { useRouter, useSearchParams, usePathname } from 'next/navigation';
import { useCallback, useMemo } from 'react';

export interface UrlFilters {
  competencias: string[];
  municipios: string[];
  concessionaria_id: number | null;
  min_residencias: number;
  layer: string;
}

export function useUrlFilters() {
  const router = useRouter();
  const pathname = usePathname();
  const sp = useSearchParams();

  const filters: UrlFilters = useMemo(() => ({
    competencias: sp.getAll('competencias'),
    municipios: sp.getAll('municipios'),
    concessionaria_id: sp.get('concessionaria_id') ? Number(sp.get('concessionaria_id')) : null,
    min_residencias: sp.get('min_residencias') ? Number(sp.get('min_residencias')) : 0,
    layer: sp.get('layer') ?? 'taxa',
  }), [sp]);

  const setFilters = useCallback((patch: Partial<UrlFilters>) => {
    const next = new URLSearchParams();

    // preserva o que não está no patch
    for (const c of (patch.competencias ?? filters.competencias)) next.append('competencias', c);
    for (const m of (patch.municipios ?? filters.municipios)) next.append('municipios', m);

    const conc = patch.concessionaria_id !== undefined ? patch.concessionaria_id : filters.concessionaria_id;
    if (conc != null) next.set('concessionaria_id', String(conc));

    const minRes = patch.min_residencias !== undefined ? patch.min_residencias : filters.min_residencias;
    if (minRes) next.set('min_residencias', String(minRes));

    const layer = patch.layer !== undefined ? patch.layer : filters.layer;
    if (layer && layer !== 'taxa') next.set('layer', layer);

    router.replace(`${pathname}?${next.toString()}`, { scroll: false });
  }, [router, pathname, filters]);

  const clearFilters = useCallback(() => {
    router.replace(pathname, { scroll: false });
  }, [router, pathname]);

  return { filters, setFilters, clearFilters };
}