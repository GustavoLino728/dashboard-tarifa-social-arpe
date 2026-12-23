'use client';
import { useEffect, useState } from 'react';
import { Droplets, Clock, Upload, History } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { InfoModal } from '@/components/info-modal';
import { UploadModal } from '@/components/ingestao/upload-modal';
import Link from 'next/link';


export function Header() {
  const [dateStr, setDateStr] = useState('—');
  const [uploadOpen, setUploadOpen] = useState(false);

  useEffect(() => {
    setDateStr(new Date().toLocaleDateString('pt-BR'));
  }, []);

  return (
    <>
      <header className="bg-white border-b border-slate-200 z-30">
        <div className="max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-center gap-3">

            <div>
              <h1 className="text-lg sm:text-xl font-bold text-slate-900 tracking-tight leading-tight">
                Tarifa Social — Água | Painel de Acompanhamento
              </h1>
              <p className="text-xs sm:text-sm text-slate-500">
                ARPE &bull; Pernambuco (PE)
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3 self-start sm:self-center">
            <Button
              size="sm"
              className="rounded-full bg-blue-600 hover:bg-blue-700"
              onClick={() => setUploadOpen(true)}
            >
              <Upload className="w-3.5 h-3.5 mr-1.5" />
              Enviar planilhas
            </Button>
            <InfoModal />
            <Link
              href="/painel/ingestao"
              className="inline-flex items-center justify-center gap-1.5 text-xs font-semibold bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 px-3 py-1.5 rounded-full transition-colors"
            >
              <History className="w-3.5 h-3.5" />
              Histórico
            </Link>
          </div>
        </div>
      </header>
      <UploadModal open={uploadOpen} onOpenChange={setUploadOpen} />
    </>
  );
}