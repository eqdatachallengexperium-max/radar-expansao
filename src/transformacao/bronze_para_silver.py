"""Etapa 4: lê a bronze (JSON como veio) e grava a silver (tabelas tratadas).
Uso: python -m src.transformacao.bronze_para_silver
Pode rodar de novo: usa "inserir ou atualizar", então não duplica nada. A bronze nunca é alterada."""
import re
from datetime import date, datetime

from src.db import conectar

AUSENTES = {"-", "...", "X", "", None}


def numero(v):
    """Texto do IBGE/BCB para número. '-', '...', 'X' e vazio viram None (NULL)."""
    if v in AUSENTES:
        return None
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None


def ultimas_respostas(con):
    """Para cada (endpoint, parâmetros), só a resposta mais recente (remove duplicados)."""
    return con.execute(
        """select distinct on (endpoint, parametros::text) endpoint, parametros, resposta
           from bronze.respostas_api
           where status_http = 200
           order by endpoint, parametros::text, ingerido_em desc"""
    ).fetchall()


def series_ibge(resposta, descricao=""):
    """Lista de séries de uma resposta do IBGE. Se o formato for outro, avisa e pula (não derruba o resto)."""
    if resposta == []:
        return []  # a API respondeu "sem dados para esse período" (ex.: IPCA da tabela 7060 antes de 2020)
    try:
        return resposta[0]["resultados"][0]["series"]
    except (IndexError, KeyError, TypeError):
        print(f"  AVISO: resposta fora do formato esperado, pulada: {descricao}")
        print(f"         começo da resposta: {str(resposta)[:200]}")
        return []


def main():
    municipios_json = None
    populacao, pib, ipca, macro = {}, {}, {}, {}
    idosos, ipca_grupo = {}, {}
    inpc, escolas_resp = {}, None

    with conectar() as con:
        for endpoint, par, resp in ultimas_respostas(con):
            if endpoint.endswith("/estados/23/municipios"):
                municipios_json = resp
            elif "/agregados/6579/" in endpoint:
                for s in series_ibge(resp, f"{endpoint} {par}"):
                    cod = str(s["localidade"]["id"]).zfill(7)
                    for ano, v in s["serie"].items():
                        n = numero(v)
                        populacao[(cod, int(ano))] = None if n is None else int(round(n))
            elif "/agregados/5938/" in endpoint:
                for s in series_ibge(resp, f"{endpoint} {par}"):
                    cod = str(s["localidade"]["id"]).zfill(7)
                    for ano, v in s["serie"].items():
                        pib[(cod, int(ano))] = numero(v)
            elif "/agregados/7063/" in endpoint:
                for s in series_ibge(resp, f"{endpoint} {par}"):
                    for aaaamm, v in s["serie"].items():
                        inpc[date(int(aaaamm[:4]), int(aaaamm[4:]), 1)] = numero(v)
            elif "/pesquisas/13/indicadores/" in endpoint:
                escolas_resp = resp
            elif "/agregados/9514/" in endpoint:
                try:
                    for r in resp[0]["resultados"]:
                        cat = next(iter(next(c for c in r["classificacoes"] if str(c["id"]) == "287")["categoria"]))
                        for s in r["series"]:
                            cod = str(s["localidade"]["id"]).zfill(7)
                            n = numero(next(iter(s["serie"].values())))
                            d = idosos.setdefault(cod, {"total": None, "mais65": 0})
                            if cat == "100362":
                                d["total"] = None if n is None else int(round(n))
                            elif n is not None:
                                d["mais65"] += int(round(n))
                except (IndexError, KeyError, TypeError, StopIteration):
                    print(f"  AVISO: Censo (idade) fora do formato esperado: {str(resp)[:200]}")
            elif "/agregados/7060/" in endpoint and "7170" in str(par.get("classificacao", "")):
                try:
                    for r in resp[0]["resultados"]:
                        nome = next(iter(next(c for c in r["classificacoes"] if str(c["id"]) == "315")["categoria"].values()))
                        nome = re.sub(r"^\d+\.\s*", "", nome)
                        for s in r["series"]:
                            for aaaamm, v in s["serie"].items():
                                ipca_grupo[(date(int(aaaamm[:4]), int(aaaamm[4:]), 1), nome)] = numero(v)
                except (IndexError, KeyError, TypeError, StopIteration):
                    print(f"  AVISO: IPCA por grupo fora do formato esperado: {str(resp)[:200]}")
            elif "/agregados/7060/" in endpoint or "/agregados/1737/" in endpoint:
                for s in series_ibge(resp, f"{endpoint} {par}"):
                    for aaaamm, v in s["serie"].items():
                        ipca[date(int(aaaamm[:4]), int(aaaamm[4:]), 1)] = numero(v)
            elif "/bcdata.sgs." in endpoint:
                indicador = par["indicador"]
                for linha in resp:
                    d = datetime.strptime(linha["data"], "%d/%m/%Y").date()
                    macro[(d, indicador)] = numero(linha["valor"])

        if municipios_json is None:
            raise SystemExit("A lista de municípios não está na bronze. Rode antes: python -m src.ingestao.rodar_tudo")

        regioes, estados, municipios = {}, {}, {}
        for m in municipios_json:
            micro = m.get("microrregiao") or {}
            meso = micro.get("mesorregiao") or {}
            uf = meso.get("UF") or {}
            reg = uf.get("regiao") or {}
            if reg:
                regioes[reg["id"]] = (reg["id"], reg["nome"], reg["sigla"])
            if uf:
                estados[uf["id"]] = (uf["id"], uf["nome"], uf["sigla"], reg.get("id"))
            municipios[str(m["id"]).zfill(7)] = (str(m["id"]).zfill(7), m["nome"], uf.get("id", 23), meso.get("nome"), micro.get("nome"))

        datas = {d for (d, _) in macro} | set(ipca)
        calendario = [(d, d.year, d.month, (d.month - 1) // 3 + 1, 1 if d.month <= 6 else 2) for d in sorted(datas)]

        # Censo Escolar: a API devolve o código com 6 dígitos, e a nossa dimensão usa 7
        mapa6 = {c[:6]: c for c in municipios}
        campos = {"5908": 0, "5913": 1, "5950": 2, "5955": 3}
        escola = {}
        for ind in (escolas_resp or []):
            pos = campos.get(str(ind.get("id")))
            if pos is None:
                continue
            for r in ind.get("res", []):
                cod7 = mapa6.get(str(r.get("localidade")).zfill(6))
                if not cod7:
                    continue
                for ano, v in r.get("res", {}).items():
                    n = numero(v)
                    escola.setdefault((cod7, int(ano)), [None, None, None, None])[pos] = None if n is None else int(round(n))
        escola_rows = [(c, a, *vals) for (c, a), vals in escola.items()]

        with con.cursor() as cur:
            cur.executemany(
                "insert into silver.dim_regiao values (%s,%s,%s) on conflict (id_regiao) do update set nome=excluded.nome, sigla=excluded.sigla",
                list(regioes.values()))
            cur.executemany(
                "insert into silver.dim_estado values (%s,%s,%s,%s) on conflict (id_uf) do update set nome=excluded.nome, sigla=excluded.sigla, id_regiao=excluded.id_regiao",
                list(estados.values()))
            cur.executemany(
                "insert into silver.dim_municipio values (%s,%s,%s,%s,%s) on conflict (id_municipio) do update set nome=excluded.nome, id_uf=excluded.id_uf, mesorregiao=excluded.mesorregiao, microrregiao=excluded.microrregiao",
                list(municipios.values()))
            cur.executemany(
                "insert into silver.dim_calendario values (%s,%s,%s,%s,%s) on conflict (data) do nothing", calendario)
            cur.executemany(
                "insert into silver.fato_populacao values (%s,%s,%s) on conflict (id_municipio, ano) do update set populacao=excluded.populacao",
                [(c, a, v) for (c, a), v in populacao.items() if c in municipios])
            cur.executemany(
                "insert into silver.fato_pib_municipio values (%s,%s,%s) on conflict (id_municipio, ano) do update set pib_mil_reais=excluded.pib_mil_reais",
                [(c, a, v) for (c, a), v in pib.items() if c in municipios])
            cur.executemany(
                "insert into silver.fato_macro_diario values (%s,%s,%s) on conflict (data, indicador) do update set valor=excluded.valor",
                [(d, i, v) for (d, i), v in macro.items()])
            cur.executemany(
                "insert into silver.fato_ipca_mensal values (%s,%s) on conflict (ano_mes) do update set variacao_pct=excluded.variacao_pct",
                list(ipca.items()))
            cur.executemany(
                "insert into silver.fato_idosos_censo values (%s,%s,%s,%s) on conflict (id_municipio) do update set populacao_total=excluded.populacao_total, populacao_65_mais=excluded.populacao_65_mais",
                [(c, 2022, d["total"], d["mais65"]) for c, d in idosos.items() if c in municipios])
            cur.executemany(
                "insert into silver.fato_ipca_grupo values (%s,%s,%s) on conflict (ano_mes, grupo) do update set variacao_pct=excluded.variacao_pct",
                [(d, g, v) for (d, g), v in ipca_grupo.items()])
            cur.executemany(
                "insert into silver.fato_inpc_mensal values (%s,%s) on conflict (ano_mes) do update set variacao_pct=excluded.variacao_pct",
                list(inpc.items()))
            cur.executemany(
                "insert into silver.fato_escola_municipio values (%s,%s,%s,%s,%s,%s) on conflict (id_municipio, ano) do update set matriculas_fundamental=excluded.matriculas_fundamental, matriculas_medio=excluded.matriculas_medio, escolas_fundamental=excluded.escolas_fundamental, escolas_medio=excluded.escolas_medio",
                escola_rows)
        con.commit()

        print("Silver carregada:")
        for tabela in ("dim_regiao", "dim_estado", "dim_municipio", "dim_calendario", "fato_populacao", "fato_pib_municipio", "fato_macro_diario", "fato_ipca_mensal", "fato_idosos_censo", "fato_ipca_grupo", "fato_inpc_mensal", "fato_escola_municipio"):
            n = con.execute(f"select count(*) from silver.{tabela}").fetchone()[0]
            print(f"  {tabela:20} {n:>6} linhas")
        sem_valor = con.execute("select count(*) from silver.fato_populacao where populacao is null").fetchone()[0]
        print(f"  populações ausentes (NULL): {sem_valor}")


if __name__ == "__main__":
    main()
