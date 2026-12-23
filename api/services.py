from decimal import Decimal
from sqlalchemy import text
from sqlalchemy.orm import Session

from .schemas import (
    ComparacaoEstado, ConcessionariaMeta, CompetenciaMeta, HistoricoMunicipioResponse,
    Kpis, MunicipioMeta, MunicipioResumo, PontoEvolucao, PontoHistorico,
    RankingConcessionaria, Variacoes, VisaoGeralResponse,
)

MESES_PT = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
}

TOP_CRITICOS_N = 6
TOP_LACUNA_N = 10


def _label(ano: int, mes: int) -> str:
    return f"{MESES_PT[mes]}/{ano}"


def _prev_ym(ano: int, mes: int) -> tuple[int, int]:
    return (ano - 1, 12) if mes == 1 else (ano, mes - 1)


def _where(ano: int, mes: int, servico: str,
           conc_id: int | None, mun_ibge: str | None, min_res: int,
           use_mes: bool = True) -> tuple[str, dict]:
    clauses = ["servico = :servico"]
    params: dict = {"servico": servico}
    if use_mes:
        clauses += ["ano = :ano", "mes = :mes"]
        params |= {"ano": ano, "mes": mes}
    if conc_id is not None:
        clauses.append("concessionaria_id = :conc_id")
        params["conc_id"] = conc_id
    if mun_ibge is not None:
        clauses.append("codigo_ibge = :ibge")
        params["ibge"] = mun_ibge
    if min_res > 0:
        clauses.append("COALESCE(economias_residenciais_ativas, 0) >= :min_res")
        params["min_res"] = min_res
    return " AND ".join(clauses), params


class TarifaSocialService:
    def __init__(self, session: Session):
        self.s = session

    # ---------------- KPIs ----------------
    def _kpis_mes(self, ano: int, mes: int, servico: str,
                  conc_id: int | None, mun_ibge: str | None,
                  min_res: int) -> dict:
        w, params = _where(ano, mes, servico, conc_id, mun_ibge, min_res)
        sql = f"""
            SELECT
                COALESCE(SUM(economias_residenciais_ativas), 0)::bigint AS res_ativas,
                COALESCE(SUM(economias_beneficiadas_tspe), 0)::bigint    AS benef,
                COALESCE(SUM(valor_faturado), 0)                         AS fat_total,
                COUNT(*) FILTER (
                    WHERE COALESCE(status_cadastramento, 'validado') <> 'validado'
                       OR COALESCE(status_faturamento, 'validado') <> 'validado'
                )::bigint                                                 AS nao_validadas
            FROM v_tarifa_social_mensal
            WHERE {w}
        """
        row = self.s.execute(text(sql), params).mappings().one()
        return dict(row)

    # ---------------- municipios ----------------
    def _municipios_mes(self, ano: int, mes: int, servico: str,
                        conc_id: int | None, mun_ibge: str | None,
                        min_res: int) -> list[dict]:
        w, params = _where(ano, mes, servico, conc_id, mun_ibge, min_res)
        sql = f"""
            SELECT codigo_ibge, municipio, uf, latitude, longitude,
                   concessionaria_id, concessionaria,
                   economias_residenciais_ativas AS residencias_ativas,
                   economias_beneficiadas_tspe   AS beneficiadas,
                   taxa_cobertura_pct, lacuna_absoluta,
                   valor_faturado, faturamento_medio_por_beneficiada,
                   variacao_taxa_pp,
                   status_cadastramento, status_faturamento
            FROM v_tarifa_social_mensal_var
            WHERE {w}
            ORDER BY municipio
        """
        return [dict(r) for r in self.s.execute(text(sql), params).mappings()]

    # ---------------- ranking concessionarias ----------------
    def _ranking_concessionarias(self, ano: int, mes: int, servico: str,
                                 conc_id: int | None, mun_ibge: str | None,
                                 min_res: int) -> list[dict]:
        w, params = _where(ano, mes, servico, conc_id, mun_ibge, min_res)
        sql = f"""
            SELECT
                concessionaria_id,
                concessionaria,
                SUM(economias_residenciais_ativas)::bigint AS residencias_ativas,
                SUM(economias_beneficiadas_tspe)::bigint    AS beneficiadas,
                SUM(valor_faturado)                         AS faturamento_total,
                COUNT(DISTINCT codigo_ibge)::int            AS qtd_municipios
            FROM v_tarifa_social_mensal
            WHERE {w}
              AND concessionaria IS NOT NULL
            GROUP BY concessionaria_id, concessionaria
        """
        rows = [dict(r) for r in self.s.execute(text(sql), params).mappings()]
        for r in rows:
            tot = r["residencias_ativas"] or 0
            ben = r["beneficiadas"] or 0
            r["taxa_cobertura_pct"] = round(ben / tot * 100, 2) if tot > 0 else None
            r["lacuna_total"] = tot - ben if tot > 0 else None
        rows.sort(key=lambda x: (x["taxa_cobertura_pct"] or 0), reverse=True)
        return rows

    # ---------------- evolução ----------------
    def _evolucao(self, servico: str, conc_id: int | None,
                  mun_ibge: str | None, min_res: int) -> list[dict]:
        w, params = _where(0, 0, servico, conc_id, mun_ibge, min_res, use_mes=False)
        sql = f"""
            SELECT ano, mes,
                   SUM(economias_residenciais_ativas)::bigint AS res_ativas,
                   SUM(economias_beneficiadas_tspe)::bigint    AS benef,
                   SUM(valor_faturado)                         AS fat_total
            FROM v_tarifa_social_mensal
            WHERE {w}
            GROUP BY ano, mes
            ORDER BY ano, mes
        """
        rows = [dict(r) for r in self.s.execute(text(sql), params).mappings()]
        for r in rows:
            tot = r["res_ativas"] or 0
            ben = r["benef"] or 0
            r["taxa_cobertura_pct"] = round(ben / tot * 100, 2) if tot > 0 else None
        return rows

    # ---------------- endpoint principal ----------------
    def visao_geral(self, ano: int, mes: int, servico: str,
                    conc_id: int | None, mun_ibge: str | None,
                    min_res: int) -> VisaoGeralResponse:
        cur = self._kpis_mes(ano, mes, servico, conc_id, mun_ibge, min_res)
        p_ano, p_mes = _prev_ym(ano, mes)
        prev = self._kpis_mes(p_ano, p_mes, servico, conc_id, mun_ibge, min_res)

        tot, ben = cur["res_ativas"], cur["benef"]
        taxa = round(ben / tot * 100, 2) if tot > 0 else None
        lacuna = tot - ben if tot > 0 else None
        fat_medio = (Decimal(cur["fat_total"]) / ben) if ben > 0 and cur["fat_total"] is not None else None

        p_tot, p_ben = prev["res_ativas"], prev["benef"]
        p_taxa = round(p_ben / p_tot * 100, 2) if p_tot > 0 else None

        variacoes = Variacoes(
            residencias_ativas_pct=((tot - p_tot) / p_tot * 100) if p_tot else None,
            beneficiadas_pct=((ben - p_ben) / p_ben * 100) if p_ben else None,
            taxa_cobertura_pp=(taxa - p_taxa) if (taxa is not None and p_taxa is not None) else None,
        )

        kpis = Kpis(
            residencias_ativas=int(tot),
            beneficiadas=int(ben),
            taxa_cobertura_pct=taxa,
            lacuna_total=lacuna,
            faturamento_total=Decimal(cur["fat_total"] or 0),
            faturamento_medio_por_beneficiada=fat_medio,
            qtd_nao_validadas=int(cur["nao_validadas"]),
            variacoes=variacoes,
        )

        muns_raw = self._municipios_mes(ano, mes, servico, conc_id, mun_ibge, min_res)
        municipios = [MunicipioResumo(**r) for r in muns_raw]

        criticos = sorted(
            [m for m in municipios if m.taxa_cobertura_pct is not None],
            key=lambda x: x.taxa_cobertura_pct,  # type: ignore
        )[:TOP_CRITICOS_N]

        top_lacuna = sorted(
            [m for m in municipios if m.lacuna_absoluta is not None],
            key=lambda x: x.lacuna_absoluta or 0,  # type: ignore
            reverse=True,
        )[:TOP_LACUNA_N]

        rank_conc = [RankingConcessionaria(**r) for r in
                     self._ranking_concessionarias(ano, mes, servico, conc_id, mun_ibge, min_res)]

        evol = [
            PontoEvolucao(
                competencia=f"{r['ano']:04d}-{r['mes']:02d}",
                label=_label(r["ano"], r["mes"]),
                residencias_ativas=int(r["res_ativas"] or 0),
                beneficiadas=int(r["benef"] or 0),
                taxa_cobertura_pct=r["taxa_cobertura_pct"],
                valor_faturado=Decimal(r["fat_total"]) if r["fat_total"] is not None else None,
            )
            for r in self._evolucao(servico, conc_id, mun_ibge, min_res)
        ]

        return VisaoGeralResponse(
            competencia=f"{ano:04d}-{mes:02d}",
            filtros={
                "concessionaria_id": conc_id,
                "municipio": mun_ibge,
                "min_residencias": min_res,
                "servico": servico,
            },
            kpis=kpis,
            municipios=municipios,
            ranking_criticos=criticos,
            ranking_concessionarias=rank_conc,
            evolucao=evol,
            top_lacuna=top_lacuna,
        )

    # ---------------- histórico do município ----------------
    def historico_municipio(self, codigo_ibge: str, servico: str) -> HistoricoMunicipioResponse | None:
        mun = self.s.execute(text("""
            SELECT m.codigo_ibge, m.nome AS municipio, m.uf,
                   c.nome AS concessionaria
            FROM municipio m
            LEFT JOIN concessionaria c ON c.id = m.concessionaria_agua_id
            WHERE m.codigo_ibge = :ibge
        """), {"ibge": codigo_ibge}).mappings().first()
        if not mun:
            return None

        serie_rows = self.s.execute(text("""
            SELECT ano, mes,
                   economias_residenciais_ativas AS residencias_ativas,
                   economias_beneficiadas_tspe   AS beneficiadas,
                   taxa_cobertura_pct, valor_faturado, variacao_taxa_pp
            FROM v_tarifa_social_mensal_var
            WHERE codigo_ibge = :ibge AND servico = :servico
            ORDER BY ano, mes
        """), {"ibge": codigo_ibge, "servico": servico}).mappings().all()

        serie = [
            PontoHistorico(
                competencia=f"{r['ano']:04d}-{r['mes']:02d}",
                label=_label(r["ano"], r["mes"]),
                residencias_ativas=int(r["residencias_ativas"]) if r["residencias_ativas"] is not None else None,
                beneficiadas=int(r["beneficiadas"]) if r["beneficiadas"] is not None else None,
                taxa_cobertura_pct=r["taxa_cobertura_pct"],
                valor_faturado=Decimal(r["valor_faturado"]) if r["valor_faturado"] is not None else None,
                variacao_taxa_pp=r["variacao_taxa_pp"],
            )
            for r in serie_rows
        ]

        # Último mês disponível do município
        ult = serie_rows[-1] if serie_rows else None
        estado_taxa = None
        if ult is not None:
            est = self.s.execute(text("""
                SELECT SUM(economias_beneficiadas_tspe)::numeric
                         / NULLIF(SUM(economias_residenciais_ativas), 0) * 100 AS taxa
                FROM v_tarifa_social_mensal
                WHERE ano = :ano AND mes = :mes AND servico = :servico
            """), {"ano": ult["ano"], "mes": ult["mes"], "servico": servico}).scalar()
            estado_taxa = round(float(est), 2) if est is not None else None

        taxa_mun = round(ult["taxa_cobertura_pct"], 2) if ult and ult["taxa_cobertura_pct"] is not None else None
        diff = round(taxa_mun - estado_taxa, 2) if (taxa_mun is not None and estado_taxa is not None) else None

        return HistoricoMunicipioResponse(
            codigo_ibge=mun["codigo_ibge"],
            municipio=mun["municipio"],
            uf=mun["uf"],
            concessionaria=mun["concessionaria"],
            serie=serie,
            comparacao_estado=ComparacaoEstado(
                taxa_estado_pct=estado_taxa,
                taxa_municipio_pct=taxa_mun,
                diff_pp=diff,
            ),
        )


# ---------------- METADADOS ----------------

class MetaService:
    def __init__(self, session: Session):
        self.s = session

    def competencias(self) -> list[CompetenciaMeta]:
        rows = self.s.execute(text("""
            SELECT ano, mes, data_ref FROM competencia ORDER BY ano DESC, mes DESC
        """)).mappings().all()
        return [
            CompetenciaMeta(
                competencia=f"{r['ano']:04d}-{r['mes']:02d}",
                label=_label(r["ano"], r["mes"]),
                data_ref=r["data_ref"].isoformat(),
            )
            for r in rows
        ]

    def municipios(self) -> list[MunicipioMeta]:
        rows = self.s.execute(text("""
            SELECT m.codigo_ibge, m.nome, m.latitude, m.longitude,
                   m.concessionaria_agua_id AS concessionaria_id,
                   c.nome AS concessionaria
            FROM municipio m
            LEFT JOIN concessionaria c ON c.id = m.concessionaria_agua_id
            WHERE m.uf = 'PE' AND m.ativo
            ORDER BY m.nome
        """)).mappings().all()
        return [MunicipioMeta(**r) for r in rows]

    def concessionarias(self) -> list[ConcessionariaMeta]:
        rows = self.s.execute(text("""
            SELECT id, nome, servico, tipo
            FROM concessionaria
            WHERE uf = 'PE' AND servico = 'agua'
            ORDER BY nome
        """)).mappings().all()
        return [ConcessionariaMeta(**r) for r in rows]