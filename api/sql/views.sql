-- =============================================================================
-- View principal: grão competência + município (+ serviço, concessionária)
-- Usa CROSS JOIN com municipio → município sem dado aparece com NULL, não some.
-- =============================================================================
CREATE OR REPLACE VIEW v_tarifa_social_mensal AS
WITH fat_agg AS (
    SELECT
        f.competencia_id,
        f.municipio_codigo_ibge,
        f.servico,
        SUM(f.valor_faturado)          AS valor_faturado,
        MIN(f.status_qualidade)        AS status_faturamento,
        MIN(f.concessionaria_id)       AS concessionaria_id
    FROM fato_faturamento f
    GROUP BY f.competencia_id, f.municipio_codigo_ibge, f.servico
)
SELECT
    c.ano,
    c.mes,
    c.data_ref,
    mun.codigo_ibge,
    mun.nome                                     AS municipio,
    mun.uf,
    mun.latitude,
    mun.longitude,
    COALESCE(cad.servico, fat.servico, 'agua')   AS servico,
    COALESCE(cad.concessionaria_id,
             fat.concessionaria_id,
             mun.concessionaria_agua_id)         AS concessionaria_id,
    conc.nome                                    AS concessionaria,
    cad.economias_residenciais_ativas,
    cad.economias_beneficiadas_tspe,
    fat.valor_faturado,
    CASE
        WHEN cad.economias_residenciais_ativas > 0
        THEN ROUND(
            (cad.economias_beneficiadas_tspe::numeric
             / cad.economias_residenciais_ativas) * 100, 2)
    END                                          AS taxa_cobertura_pct,
    CASE
        WHEN cad.economias_residenciais_ativas IS NOT NULL
        THEN cad.economias_residenciais_ativas - cad.economias_beneficiadas_tspe
    END                                          AS lacuna_absoluta,
    CASE
        WHEN cad.economias_beneficiadas_tspe > 0 AND fat.valor_faturado IS NOT NULL
        THEN ROUND(fat.valor_faturado / cad.economias_beneficiadas_tspe, 2)
    END                                          AS faturamento_medio_por_beneficiada,
    cad.status_qualidade                         AS status_cadastramento,
    fat.status_faturamento
FROM competencia c
CROSS JOIN municipio mun
LEFT JOIN fato_cadastramento cad
       ON cad.competencia_id = c.id
      AND cad.municipio_codigo_ibge = mun.codigo_ibge
LEFT JOIN fat_agg fat
       ON fat.competencia_id = c.id
      AND fat.municipio_codigo_ibge = mun.codigo_ibge
      AND fat.servico = COALESCE(cad.servico, 'agua')
LEFT JOIN concessionaria conc
       ON conc.id = COALESCE(cad.concessionaria_id,
                             fat.concessionaria_id,
                             mun.concessionaria_agua_id)
WHERE mun.uf = 'PE' AND mun.ativo;

-- =============================================================================
-- View com variação mensal (window function)
-- =============================================================================
CREATE OR REPLACE VIEW v_tarifa_social_mensal_var AS
SELECT
    v.*,
    v.taxa_cobertura_pct
      - LAG(v.taxa_cobertura_pct) OVER w          AS variacao_taxa_pp,
    v.economias_beneficiadas_tspe
      - LAG(v.economias_beneficiadas_tspe) OVER w AS variacao_beneficiadas,
    v.valor_faturado
      - LAG(v.valor_faturado) OVER w              AS variacao_faturamento
FROM v_tarifa_social_mensal v
WINDOW w AS (PARTITION BY v.codigo_ibge, v.servico ORDER BY v.ano, v.mes);