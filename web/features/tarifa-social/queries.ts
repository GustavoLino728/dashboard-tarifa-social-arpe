'use client';
import { useQuery } from '@tanstack/react-query';
import { api } from './api';
import type { FiltrosVisaoGeral } from './types';
import { listarLogs } from './ingestao';

export const keys = {
  competencias: ['meta', 'competencias'] as const,
  municipios:   ['meta', 'municipios'] as const,
  concessionarias: ['meta', 'concessionarias'] as const,
  visaoGeral: (f: FiltrosVisaoGeral) => ['tarifa-social', 'visao-geral', f] as const,
  historico: (ibge: string) => ['tarifa-social', 'historico', ibge] as const,
};

export function useCompetencias() {
  return useQuery({ queryKey: keys.competencias, queryFn: api.competencias, staleTime: 5 * 60_000 });
}
export function useMunicipiosMeta() {
  return useQuery({ queryKey: keys.municipios, queryFn: api.municipios, staleTime: 5 * 60_000 });
}
export function useConcessionariasMeta() {
  return useQuery({ queryKey: keys.concessionarias, queryFn: api.concessionarias, staleTime: 5 * 60_000 });
}

export function useVisaoGeral(f: FiltrosVisaoGeral, enabled = true) {
  return useQuery({
    queryKey: keys.visaoGeral(f),
    queryFn: () => api.visaoGeral(f),
    enabled,
    staleTime: 30_000,
  });
}

export function useHistoricoMunicipio(ibge: string | null) {
  return useQuery({
    queryKey: keys.historico(ibge ?? ''),
    queryFn: () => api.historicoMunicipio(ibge!),
    enabled: !!ibge,
    staleTime: 60_000,
  });
}

export function useIngestaoLogs(limit = 50) {
  return useQuery({
    queryKey: ['ingestao', 'logs', limit],
    queryFn: () => listarLogs(limit),
    staleTime: 10_000,
  });
}