export const fmtInt = (n: number | null | undefined) =>
  n == null ? '—' : new Intl.NumberFormat('pt-BR').format(Math.round(n));

export const fmtPct = (n: number | null | undefined) =>
  n == null ? '—' : `${n.toFixed(1).replace('.', ',')}%`;

export const fmtPP = (n: number | null | undefined) =>
  n == null ? '—' : `${n >= 0 ? '+' : ''}${n.toFixed(1).replace('.', ',')} p.p.`;

export const fmtBRL = (v: string | number | null | undefined) => {
  if (v == null) return '—';
  const n = typeof v === 'string' ? Number(v) : v;
  if (!Number.isFinite(n)) return '—';
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency', currency: 'BRL',
    maximumFractionDigits: 0,
  }).format(n);
};

export const fmtBRLPreciso = (v: string | number | null | undefined) => {
  if (v == null) return '—';
  const n = typeof v === 'string' ? Number(v) : v;
  if (!Number.isFinite(n)) return '—';
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency', currency: 'BRL',
  }).format(n);
};