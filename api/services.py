from decimal import Decimal
from sqlalchemy import text
from sqlalchemy.orm import Session

from .schemas import (
    ComparacaoEstado, ConcessionariaMeta, CompetenciaMeta,
    HistoricoMunicipioResponse, Kpis, MunicipioMeta, MunicipioResumo,
    PontoEvolucao, PontoHistorico, RankingConcessionaria,
    Variacoes, VisaoGeralResponse,
)

MESES_PT = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
}

TOP_CRITICOS_N = 6
TOP_LACUNA_N = 10


def _label(ano: int, mes: int) -> str:
    return f"{MESES_PT[mes]}/{ano}"


def _ym(ano: int, mes: int) -> str:
    return f"{ano:04d}-{mes:02d}"


class TarifaSocialService:
    def __init__(self, session: Session):
        self.s = session

    # ---------------- resolução de filtros ----------------

    def _resolve_competencias(self, tokens: list[str]) -> list[dict]:
        """Aceita ['2026'], ['2026-01'], ['2026-01','2026-02'], [] (todos).
        Devolve competências existentes no DB no formato {id, ano, mes}."""
        parsed: set[tuple[int, int]] = set()
        for t in (tokens or []):
            t = (t or "").strip()
            if not t:
                continue
            if len(t) == 4 and t.isdigit():
                ano = int(t)
                for m in range(1, 13):
                    parsed.add((ano, m))
            elif "-" in t:
                parts = t.split("-")
                if len(parts) != 2:
                    continue
                try:
                    ano, mes = int(parts[0]), int(parts[1])
                    if 1 <= mes <= 12:
                        parsed.add((ano, mes))
                except ValueError:
                    continue

        if not parsed:
            rows = self.s.execute(text(
                "SELECT id, ano, mes FROM competencia ORDER BY ano, mes"
            )).mappings().all()
        else:
            conds = " OR ".join(
                f"(ano = :a{i} AND mes = :m{i})" for i in range(len(parsed))
            )
            params: dict = {}
            for i, (a, m) in enumerate(parsed):
                params[f"a{i}"] = a
                params[f"m{i}"] = m
            rows = self.s.execute(
                text(f"SELECT id, ano, mes FROM competencia WHERE {conds} ORDER BY ano, mes"),
                params,
            ).mappings().all()
        return [dict(r) for r in rows]

    def _resolve_municipios(self, tokens: list[str]) -> list[str]:
        return [t for t in (tokens or []) if t and len(t) == 7 and t.isdigit()]

    def _prev_competencia(self, comp_id: int) -> dict | None:
        cur = self.s.execute(
            text("SELECT ano, mes FROM competencia WHERE id = :id"),
            {"id": comp_id},
        ).mappings().first()          # ← .mappings() aqui
        if not cur:
            return None
        prev = self.s.execute(text("""
            SELECT id, ano, mes FROM competencia
            WHERE (ano < :a) OR (ano = :a AND mes < :m)
            ORDER BY ano DESC, mes DESC
            LIMIT 1
        """), {"a": cur["ano"], "m": cur["mes"]}).mappings().first()
        return dict(prev) if prev else None

    # ---------------- WHERE dinâmico ----------------

    def _where(self, comp_ids: list[int], servico: str,
               conc_id: int | None, mun_ids: list[str],
               min_res: int) -> tuple[str, dict]:
        clauses = ["servico = :servico", "competencia_id = ANY(:comp_ids)"]
        params: dict = {"servico": servico, "comp_ids": comp_ids or []}
        if conc_id is not None:
            clauses.append("concessionaria_id = :conc_id")
            params["conc_id"] = conc_id
        if mun_ids:
            clauses.append("codigo_ibge = ANY(:mun_ids)")
            params["mun_ids"] = mun_ids
        if min_res > 0:
            clauses.append("COALESCE(economias_residenciais_ativas, 0) >= :min_res")
            params["min_res"] = min_res
        return " AND ".join(clauses), params

    # ---------------- agregações ----------------

    def _kpis(self, comp_ids, servico, conc_id, mun_ids, min_res) -> dict:
        w, params = self._where(comp_ids, servico, conc_id, mun_ids, min_res)
        sql = f"""
            SELECT
                COALESCE(
                    ROUND(SUM(economias_residenciais_ativas)::numeric
                        / NULLIF(COUNT(DISTINCT competencia_id), 0)), 0)::bigint AS res_ativas,
                COALESCE(
                    ROUND(SUM(economias_beneficiadas_tspe)::numeric
                        / NULLIF(COUNT(DISTINCT competencia_id), 0)), 0)::bigint AS benef,
                COALESCE(
                    ROUND(SUM(valor_faturado)::numeric
                        / NULLIF(COUNT(DISTINCT competencia_id), 0), 2), 0)     AS fat_total,
                COUNT(DISTINCT codigo_ibge) FILTER (
                    WHERE COALESCE(status_cadastramento, 'validado') <> 'validado'
                    OR COALESCE(status_faturamento, 'validado') <> 'validado'
                )::bigint AS muns_nao_validados
            FROM v_tarifa_social_mensal
            WHERE {w}
        """
        return dict(self.s.execute(text(sql), params).mappings().one())

        def _municipios(self, comp_ids, servico, conc_id, mun_ids, min_res,
                    single_comp: bool) -> list[dict]:
            w, params = self._where(comp_ids, servico, conc_id, mun_ids, min_res)
            var_col = "MAX(variacao_taxa_pp)" if single_comp else "NULL::numeric"
            sql = f"""
                SELECT
                    codigo_ibge, municipio, uf, latitude, longitude,
                    concessionaria_id, concessionaria,
                    COALESCE(
                        ROUND(SUM(economias_residenciais_ativas)::numeric
                            / NULLIF(COUNT(DISTINCT competencia_id), 0)), 0)::bigint AS residencias_ativas,
                    COALESCE(
                        ROUND(SUM(economias_beneficiadas_tspe)::numeric
                            / NULLIF(COUNT(DISTINCT competencia_id), 0)), 0)::bigint AS beneficiadas,
                    CASE WHEN SUM(economias_residenciais_ativas) > 0
                        THEN ROUND((SUM(economias_beneficiadas_tspe)::numeric
                                    / SUM(economias_residenciais_ativas)) * 100, 2)
                    END AS taxa_cobertura_pct,
                    CASE WHEN SUM(economias_residenciais_ativas) > 0
                        THEN ROUND((SUM(economias_residenciais_ativas)
                                    - COALESCE(SUM(economias_beneficiadas_tspe), 0))::numeric
                                    / NULLIF(COUNT(DISTINCT competencia_id), 0))::bigint
                    END AS lacuna_absoluta,
                    ROUND(SUM(valor_faturado)::numeric
                        / NULLIF(COUNT(DISTINCT competencia_id), 0), 2)               AS valor_faturado,
                    CASE WHEN SUM(economias_beneficiadas_tspe) > 0 AND SUM(valor_faturado) IS NOT NULL
                        THEN ROUND(SUM(valor_faturado) / SUM(economias_beneficiadas_tspe), 2)
                    END AS faturamento_medio_por_beneficiada,
                    {var_col} AS variacao_taxa_pp,
                    CASE
                        WHEN COUNT(status_cadastramento) = 0 THEN NULL
                        WHEN bool_or(status_cadastramento = 'divergente') THEN 'divergente'
                        WHEN bool_or(status_cadastramento = 'parcial')    THEN 'parcial'
                        ELSE 'validado'
                    END AS status_cadastramento,
                    CASE
                        WHEN COUNT(status_faturamento) = 0 THEN NULL
                        WHEN bool_or(status_faturamento = 'divergente') THEN 'divergente'
                        WHEN bool_or(status_faturamento = 'parcial')    THEN 'parcial'
                        ELSE 'validado'
                    END AS status_faturamento
                FROM v_tarifa_social_mensal_var
                WHERE {w}
                GROUP BY codigo_ibge, municipio, uf, latitude, longitude,
                        concessionaria_id, concessionaria
                ORDER BY municipio
            """
            return [dict(r) for r in self.s.execute(text(sql), params).mappings()]

    def _ranking_concessionarias(self, comp_ids, servico, conc_id, mun_ids, min_res):
        w, params = self._where(comp_ids, servico, conc_id, mun_ids, min_res)
        sql = f"""
            SELECT
                concessionaria_id, concessionaria,
                COALESCE(ROUND(SUM(economias_residenciais_ativas)::numeric
                            / NULLIF(COUNT(DISTINCT competencia_id), 0)), 0)::bigint AS residencias_ativas,
                COALESCE(ROUND(SUM(economias_beneficiadas_tspe)::numeric
                            / NULLIF(COUNT(DISTINCT competencia_id), 0)), 0)::bigint AS beneficiadas,
                COALESCE(ROUND(SUM(valor_faturado)::numeric
                            / NULLIF(COUNT(DISTINCT competencia_id), 0), 2), 0)     AS faturamento_total,
                COUNT(DISTINCT codigo_ibge)::int                                          AS qtd_municipios
            FROM v_tarifa_social_mensal
            WHERE {w}
            AND concessionaria IS NOT NULL
            GROUP BY concessionaria_id, concessionaria
            HAVING COUNT(economias_residenciais_ativas) > 0
        """
        rows = [dict(r) for r in self.s.execute(text(sql), params).mappings()]
        for r in rows:
            tot, ben = r["residencias_ativas"], r["beneficiadas"]
            r["taxa_cobertura_pct"] = round(ben / tot * 100, 2) if tot > 0 else None
            r["lacuna_total"] = tot - ben if tot > 0 else None
        rows.sort(key=lambda x: (x["taxa_cobertura_pct"] or 0), reverse=True)
        return rows

    def _evolucao(self, comp_ids, servico, conc_id, mun_ids, min_res):
        w, params = self._where(comp_ids, servico, conc_id, mun_ids, min_res)
        sql = f"""
            SELECT ano, mes,
                   COALESCE(SUM(economias_residenciais_ativas), 0)::bigint AS res_ativas,
                   COALESCE(SUM(economias_beneficiadas_tspe), 0)::bigint    AS benef,
                   COALESCE(SUM(valor_faturado), 0)                         AS fat_total
            FROM v_tarifa_social_mensal
            WHERE {w}
            GROUP BY ano, mes
            ORDER BY ano, mes
        """
        rows = [dict(r) for r in self.s.execute(text(sql), params).mappings()]
        for r in rows:
            tot, ben = r["res_ativas"], r["benef"]
            r["taxa"] = round(ben / tot * 100, 2) if tot > 0 else None
        return rows


    def visao_geral(
        self,
        competencias: list[str],
        servico: str,
        conc_id: int | None,
        municipios: list[str],
        min_res: int,
    ) -> VisaoGeralResponse:
        resolved_comps = self._resolve_competencias(competencias)
        comp_ids = [r["id"] for r in resolved_comps]
        mun_ids = self._resolve_municipios(municipios)

        cur = self._kpis(comp_ids, servico, conc_id, mun_ids, min_res)

        variacoes = Variacoes()
        single_comp = len(comp_ids) == 1
        if single_comp:
            prev = self._prev_competencia(comp_ids[0])
            if prev:
                prev_kpi = self._kpis([prev["id"]], servico, conc_id, mun_ids, min_res)
                cur_tot, cur_ben = cur["res_ativas"], cur["benef"]
                p_tot, p_ben = prev_kpi["res_ativas"], prev_kpi["benef"]
                cur_taxa = round(cur_ben / cur_tot * 100, 2) if cur_tot else None
                p_taxa = round(p_ben / p_tot * 100, 2) if p_tot else None
                variacoes = Variacoes(
                    residencias_ativas_pct=((cur_tot - p_tot) / p_tot * 100) if p_tot else None,
                    beneficiadas_pct=((cur_ben - p_ben) / p_ben * 100) if p_ben else None,
                    taxa_cobertura_pp=(cur_taxa - p_taxa) if (cur_taxa is not None and p_taxa is not None) else None,
                )

        tot, ben = cur["res_ativas"], cur["benef"]
        taxa = round(ben / tot * 100, 2) if tot > 0 else None
        lacuna = tot - ben if tot > 0 else None
        fat_medio = (Decimal(cur["fat_total"]) / ben) if ben > 0 and cur["fat_total"] is not None else None

        kpis = Kpis(
            residencias_ativas=int(tot),
            beneficiadas=int(ben),
            taxa_cobertura_pct=taxa,
            lacuna_total=lacuna,
            faturamento_total=Decimal(cur["fat_total"] or 0),
            faturamento_medio_por_beneficiada=fat_medio,
            qtd_nao_validadas=int(cur["muns_nao_validados"]),
            variacoes=variacoes,
        )

        muns_raw = self._municipios(comp_ids, servico, conc_id, mun_ids, min_res, single_comp)
        municipios_out = [MunicipioResumo(**r) for r in muns_raw]

        criticos = sorted(
            [m for m in municipios_out if m.taxa_cobertura_pct is not None],
            key=lambda x: x.taxa_cobertura_pct,  # type: ignore
        )[:TOP_CRITICOS_N]

        top_lacuna = sorted(
            [m for m in municipios_out if m.lacuna_absoluta is not None],
            key=lambda x: x.lacuna_absoluta or 0,
            reverse=True,
        )[:TOP_LACUNA_N]

        rank_conc = [
            RankingConcessionaria(**r)
            for r in self._ranking_concessionarias(comp_ids, servico, conc_id, mun_ids, min_res)
        ]

        evol = [
            PontoEvolucao(
                competencia=_ym(r["ano"], r["mes"]),
                label=_label(r["ano"], r["mes"]),
                residencias_ativas=int(r["res_ativas"] or 0),
                beneficiadas=int(r["benef"] or 0),
                taxa_cobertura_pct=r["taxa"],
                valor_faturado=Decimal(r["fat_total"]) if r["fat_total"] is not None else None,
            )
            for r in self._evolucao(comp_ids, servico, conc_id, mun_ids, min_res)
            if (r["res_ativas"] or 0) > 0 or (r["benef"] or 0) > 0
        ]

        comps_str = [_ym(r["ano"], r["mes"]) for r in resolved_comps]

        return VisaoGeralResponse(
            competencias=comps_str,
            filtros={
                "concessionaria_id": conc_id,
                "municipios": mun_ids,
                "competencias": comps_str,
                "min_residencias": min_res,
                "servico": servico,
            },
            kpis=kpis,
            municipios=municipios_out,
            ranking_criticos=criticos,
            ranking_concessionarias=rank_conc,
            evolucao=evol,
            top_lacuna=top_lacuna,
        )

    # ---------------- histórico (mesma coisa, com fix Decimal/float) ----------------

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
                competencia=_ym(r["ano"], r["mes"]),
                label=_label(r["ano"], r["mes"]),
                residencias_ativas=int(r["residencias_ativas"]) if r["residencias_ativas"] is not None else None,
                beneficiadas=int(r["beneficiadas"]) if r["beneficiadas"] is not None else None,
                taxa_cobertura_pct=float(r["taxa_cobertura_pct"]) if r["taxa_cobertura_pct"] is not None else None,
                valor_faturado=Decimal(r["valor_faturado"]) if r["valor_faturado"] is not None else None,
                variacao_taxa_pp=float(r["variacao_taxa_pp"]) if r["variacao_taxa_pp"] is not None else None,
            )
            for r in serie_rows
        ]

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

        taxa_mun = round(float(ult["taxa_cobertura_pct"]), 2) if ult and ult["taxa_cobertura_pct"] is not None else None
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
            SELECT ano, mes, data_ref FROM competencia
            ORDER BY ano DESC, mes DESC
        """)).mappings().all()
        return [
            CompetenciaMeta(
                competencia=_ym(r["ano"], r["mes"]),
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