# Pipeline — Tarifa Social PE (Água)

## Setup

1. PostgreSQL rodando. Criar DB: `createdb tarifa_social`
2. `pip install -r requirements.txt`
3. Copiar `.env.example` → `.env` e ajustar `DATABASE_URL`
4. `python -m pipeline.db` (criar tabelas via `Base.metadata.create_all`)
5. `python scripts/fetch_municipios_pe.py` (gera `seeds/municipios_pe.csv`)
6. Preencher `concessionaria_agua` na coluna do CSV (os 24 da VITA Sertão;
   autônomos e AQUA já vêm preenchidos)
7. **Adicionar lat/lng** no CSV (único passo manual não automatizado)
8. Ingestão dos seeds (script de `--seed`, ou SQL direto)

## Ingestão mensal

```bash
python -m pipeline.cli ingest \
  --cadastramento caminho/Anexo_II_...xls \
  --faturamento   caminho/Anexo_I_...xls