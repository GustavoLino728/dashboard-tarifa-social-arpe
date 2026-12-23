import { Suspense } from 'react';
import { Header } from '@/components/layout/header';
import { FilterBar } from '@/components/layout/filter-bar';
import { Skeleton } from '@/components/ui/skeleton';

export default function PainelLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col">
      <Header />
      
      {/* O FilterBar usa useSearchParams, então precisa de um Suspense */}
      <Suspense fallback={<Skeleton className="h-16 w-full" />}>
        <FilterBar />
      </Suspense>

      <main className="max-w-[1600px] w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6 flex-1">
        {/* O conteúdo da página (PainelPage) também usa o hook, então precisa de Suspense */}
        <Suspense fallback={<Skeleton className="h-96 w-full rounded-xl" />}>
          {children}
        </Suspense>
      </main>

      <footer className="border-t border-slate-200 bg-white mt-8">
        <div className="max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-4 flex items-center justify-between text-xs text-slate-500">
          <span>Painel Tarifa Social PE &bull; Órgão Regulador de Saneamento</span>
          <span>Dados: Declaração Regulatória</span>
        </div>
      </footer>
    </div>
  );
}