'use client';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogClose,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Info } from 'lucide-react';

export function InfoModal() {
  return (
    <Dialog>
      <DialogTrigger
        render={<Button variant="outline" size="sm" className="rounded-full" />}
      >
        <Info className="w-3.5 h-3.5 mr-1" />
        Info
      </DialogTrigger>

      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Sobre o Painel &amp; Metodologia</DialogTitle>
        </DialogHeader>

        <div className="space-y-3 text-sm text-slate-600 leading-relaxed">
          <p>
            Painel regulatório para acompanhamento da{' '}
            <strong>Tarifa Social Pernambucana (TSPE)</strong> no estado de Pernambuco.
          </p>
          <ul className="text-xs space-y-1.5 list-disc pl-4">
            <li><strong>Residências ativas:</strong> total de economias residenciais ativas no município.</li>
            <li><strong>Beneficiadas TSPE:</strong> economias com o benefício ativo.</li>
            <li><strong>Taxa de cobertura:</strong> <code>beneficiadas / residências ativas × 100</code>.</li>
            <li><strong>Lacuna:</strong> <code>residências ativas − beneficiadas</code>.</li>
            <li><strong>Status:</strong> validado, parcial ou divergente.</li>
          </ul>
        </div>

        <div className="flex justify-end">
          <DialogClose render={<Button className="bg-blue-600 hover:bg-blue-700" />}>
            Entendi
          </DialogClose>
        </div>
      </DialogContent>
    </Dialog>
  );
}