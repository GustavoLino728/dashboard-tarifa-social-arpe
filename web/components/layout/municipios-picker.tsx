'use client';
import { useMemo, useState } from 'react';
import { MapPin, ChevronDown, Check, Search, X } from 'lucide-react';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import { Input } from '@/components/ui/input';
import type { MunicipioMeta } from '@/features/tarifa-social/types';

export function MunicipiosPicker({
  options, value, onChange, disabled,
}: {
  options: MunicipioMeta[];
  value: string[];               // ['2611606', ...], vazio = todos
  onChange: (next: string[]) => void;
  disabled?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState('');

  const filtrados = useMemo(() => {
    const term = q.trim().toLowerCase();
    if (!term) return options;
    return options.filter(
      (m) =>
        m.nome.toLowerCase().includes(term) ||
        m.codigo_ibge.includes(term) ||
        (m.concessionaria ?? '').toLowerCase().includes(term),
    );
  }, [options, q]);

  const has = (ibge: string) => value.includes(ibge);
  const toggle = (ibge: string) => {
    const next = has(ibge) ? value.filter((v) => v !== ibge) : [...value, ibge];
    onChange(next);
  };

  const selecionarTodosVisiveis = () => {
    const ids = filtrados.map((m) => m.codigo_ibge);
    const todosMarcados = ids.length > 0 && ids.every((id) => has(id));
    if (todosMarcados) {
      onChange(value.filter((v) => !ids.includes(v)));
    } else {
      onChange([...value, ...ids.filter((id) => !has(id))]);
    }
  };

  const triggerLabel = () => {
    if (value.length === 0) return 'Todos';
    if (value.length === 1) {
      const m = options.find((x) => x.codigo_ibge === value[0]);
      return m?.nome ?? value[0];
    }
    return `${value.length} selecionados`;
  };

  const todosMarcados = filtrados.length > 0 && filtrados.every((m) => has(m.codigo_ibge));

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger
        render={
          <Button
            variant="outline"
            disabled={disabled}
            className="w-full justify-between text-sm font-normal bg-slate-50"
          />
        }
      >
        <span className="flex items-center gap-1.5 truncate">
          <MapPin className="w-3.5 h-3.5 text-slate-500 shrink-0" />
          {triggerLabel()}
        </span>
        <ChevronDown className="w-3.5 h-3.5 text-slate-400 shrink-0" />
      </PopoverTrigger>

      <PopoverContent className="w-80 p-0" align="start">
        <div className="p-2 border-b border-slate-100 space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-700">Municípios</span>
            {value.length > 0 && (
              <button
                className="text-[11px] text-blue-600 hover:underline"
                onClick={() => onChange([])}
              >
                Limpar
              </button>
            )}
          </div>
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2 top-1/2 -translate-y-1/2" />
            <Input
              placeholder="Buscar nome, IBGE ou concessionária..."
              value={q}
              onChange={(e) => setQ(e.target.value)}
              className="h-8 text-xs pl-7 pr-7"
            />
            {q && (
              <button
                onClick={() => setQ('')}
                className="absolute right-2 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        </div>

        {filtrados.length > 0 && (
          <label className="flex items-center gap-2 px-3 py-2 border-b border-slate-100 cursor-pointer hover:bg-slate-50">
            <Checkbox
              checked={todosMarcados}
              onCheckedChange={selecionarTodosVisiveis}
            />
            <span className="text-xs font-medium text-slate-700">
              Selecionar todos os {filtrados.length} visíveis
            </span>
          </label>
        )}

        <div className="max-h-72 overflow-y-auto p-1">
          {filtrados.length === 0 && (
            <p className="p-4 text-center text-xs text-slate-400">Nenhum município encontrado.</p>
          )}
          {filtrados.map((m) => (
            <label
              key={m.codigo_ibge}
              className="flex items-center gap-2 px-2 py-1.5 cursor-pointer hover:bg-slate-50 rounded"
            >
              <Checkbox
                checked={has(m.codigo_ibge)}
                onCheckedChange={() => toggle(m.codigo_ibge)}
              />
              <div className="flex-1 min-w-0">
                <div className="text-sm text-slate-800 truncate">{m.nome}</div>
                <div className="text-[10px] text-slate-500 truncate">
                  {m.codigo_ibge} &bull; {m.concessionaria ?? '—'}
                </div>
              </div>
            </label>
          ))}
        </div>

        {value.length > 0 && (
          <div className="border-t border-slate-100 px-3 py-2 text-[11px] text-slate-500">
            <Check className="w-3 h-3 inline mr-1 text-blue-600" />
            {value.length} {value.length === 1 ? 'município' : 'municípios'} selecionado{value.length === 1 ? '' : 's'}
          </div>
        )}
      </PopoverContent>
    </Popover>
  );
}