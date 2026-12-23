'use client';
import { useMemo, useState } from 'react';
import { Calendar, ChevronDown, Check } from 'lucide-react';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import type { CompetenciaMeta } from '@/features/tarifa-social/types';

const MES_LABEL: Record<string, string> = {
  '01': 'Jan', '02': 'Fev', '03': 'Mar', '04': 'Abr',
  '05': 'Mai', '06': 'Jun', '07': 'Jul', '08': 'Ago',
  '09': 'Set', '10': 'Out', '11': 'Nov', '12': 'Dez',
};

function labelOf(yyyymm: string): string {
  const [ano, mes] = yyyymm.split('-');
  return `${MES_LABEL[mes] ?? mes}/${ano}`;
}

export function CompetenciaPicker({
  options, value, onChange, disabled,
}: {
  options: CompetenciaMeta[];
  value: string[];       // tokens: 'YYYY' ou 'YYYY-MM', vazio = todos
  onChange: (next: string[]) => void;
  disabled?: boolean;
}) {
  const [open, setOpen] = useState(false);

  // Agrupa as competências disponíveis por ano
  const porAno = useMemo(() => {
    const map = new Map<string, CompetenciaMeta[]>();
    for (const c of options) {
      const ano = c.competencia.slice(0, 4);
      if (!map.has(ano)) map.set(ano, []);
      map.get(ano)!.push(c);
    }
    // ordena anos desc, meses asc
    return Array.from(map.entries())
      .sort((a, b) => b[0].localeCompare(a[0]))
      .map(([ano, comps]) => [ano, comps.sort((a, b) => a.competencia.localeCompare(b.competencia))] as const);
  }, [options]);

  const has = (token: string) => value.includes(token);

  const toggleToken = (token: string) => {
    const next = has(token) ? value.filter((v) => v !== token) : [...value, token];
    onChange(next);
  };

  const toggleAno = (ano: string, comps: CompetenciaMeta[]) => {
    // Se já tem o token 'YYYY', remove. Senão, remove todos os 'YYYY-MM' do ano e adiciona 'YYYY'
    const temAno = has(ano);
    const meses = comps.map((c) => c.competencia);
    const semAno = value.filter((v) => v !== ano && !meses.includes(v));
    onChange(temAno ? semAno : [...semAno, ano]);
  };

  const toggleMes = (yyyymm: string, ano: string, comps: CompetenciaMeta[]) => {
    // Se o ano inteiro está selecionado, ao marcar um mês específico, "desmembra" o ano
    // em todos os meses disponíveis, removendo o mês clicado da seleção
    if (has(ano)) {
      const todosMeses = comps.map((c) => c.competencia);
      const semAno = value.filter((v) => v !== ano);
      const restantes = todosMeses.filter((m) => m !== yyyymm);
      onChange([...semAno, ...restantes]);
      return;
    }
    const next = has(yyyymm) ? value.filter((v) => v !== yyyymm) : [...value, yyyymm];
    onChange(next);
  };

  const triggerLabel = () => {
    if (value.length === 0) return 'Todos';
    if (value.length === 1) {
      const v = value[0];
      return v.length === 4 ? `Ano ${v}` : labelOf(v);
    }
    // se todos os meses de um ano estão presentes em value, mostra "Ano X"
    const anos = value.filter((v) => v.length === 4);
    const meses = value.filter((v) => v.length === 7);
    if (anos.length === 1 && meses.length === 0) return `Ano ${anos[0]}`;
    return `${value.length} selecionados`;
  };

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
          <Calendar className="w-3.5 h-3.5 text-slate-500 shrink-0" />
          {triggerLabel()}
        </span>
        <ChevronDown className="w-3.5 h-3.5 text-slate-400 shrink-0" />
      </PopoverTrigger>

      <PopoverContent className="w-72 p-0" align="start">
        <div className="p-2 border-b border-slate-100 flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-700">Competências</span>
          {value.length > 0 && (
            <button
              className="text-[11px] text-blue-600 hover:underline"
              onClick={() => onChange([])}
            >
              Limpar
            </button>
          )}
        </div>

        <div className="max-h-80 overflow-y-auto p-2 space-y-3">
          {porAno.map(([ano, comps]) => {
            const anoChecked = has(ano);
            const todosMesesPresentes =
              !anoChecked && comps.every((c) => value.includes(c.competencia));
            return (
              <div key={ano}>
                <label className="flex items-center gap-2 py-1 cursor-pointer hover:bg-slate-50 rounded px-1">
                  <Checkbox
                    checked={anoChecked || todosMesesPresentes}
                    onCheckedChange={() => toggleAno(ano, comps)}
                  />
                  <span className="text-sm font-semibold text-slate-800">Ano {ano} (inteiro)</span>
                </label>
                <div className="pl-6 space-y-0.5 mt-1">
                  {comps.map((c) => (
                    <label
                      key={c.competencia}
                      className="flex items-center gap-2 py-1 cursor-pointer hover:bg-slate-50 rounded px-1"
                    >
                      <Checkbox
                        checked={anoChecked || has(c.competencia)}
                        onCheckedChange={() => toggleMes(c.competencia, ano, comps)}
                      />
                      <span className="text-sm text-slate-700">{labelOf(c.competencia)}</span>
                    </label>
                  ))}
                </div>
              </div>
            );
          })}
        </div>

        {value.length > 0 && (
          <div className="border-t border-slate-100 px-3 py-2 text-[11px] text-slate-500">
            <Check className="w-3 h-3 inline mr-1 text-blue-600" />
            {value.length} {value.length === 1 ? 'token selecionado' : 'tokens selecionados'}
          </div>
        )}
      </PopoverContent>
    </Popover>
  );
}