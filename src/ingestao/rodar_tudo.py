"""Etapa 3: busca os dados do IBGE e do Banco Central e grava na bronze, exatamente como vieram.
Uso: python -m src.ingestao.rodar_tudo
Pode rodar de novo: o que já está na bronze (mesmo endpoint e mesmos parâmetros) é pulado."""
import json
import time
from datetime import date, datetime, timedelta

import requests
from psycopg.types.json import Jsonb

from src.db import conectar

IBGE = "https://servicodados.ibge.gov.br"
BCB = "https://api.bcb.gov.br/dados/serie"

# ---- o que buscar (ver spec.md, seções 2 e 3) ----
# O IBGE não publicou estimativa em 2022 e 2023 (anos do Censo); por isso o salto na lista
ANOS_POPULACAO = list(range(2012, 2022)) + [2024, 2025, 2026]
ANOS_PIB = list(range(2010, 2024))
ANO_INICIAL_IPCA = 2015
BCB_SERIES = {"selic_meta": 432, "dolar_venda": 10813}
BCB_INICIO = 2015
# IPCA por grupo (tabela 7060, classificação 315): só existe a partir de 2020
GRUPOS_IPCA = [7170, 7445, 7486, 7558, 7625, 7660, 7712, 7766, 7786]
CLASSIF_GRUPOS = "315[" + ",".join(str(g) for g in GRUPOS_IPCA) + "]"
# Censo 2022 (tabela 9514): total e faixas de 65 anos ou mais, para calcular % de idosos
CLASSIF_IDADE = "2[6794]|287[100362,93096,93097,93098,49108,49109,60040,60041,6653]|286[113635]"


def pegar(url: str, params: dict | None = None):
    """GET com 3 tentativas (espera 2, 4 e 8 segundos). Devolve (status, json) ou (status, None)."""
    status = 0
    for tentativa in range(3):
        try:
            r = requests.get(url, params=params, timeout=60, headers={"Cache-Control": "no-cache", "Accept": "application/json"})
            status = r.status_code
            if r.status_code == 200:
                return status, r.json()
            if r.status_code < 500 and r.status_code != 304:
                break  # erro do nosso lado (4xx): repetir não resolve (304 = resposta em cache, vale repetir)
        except (requests.RequestException, ValueError) as e:
            print(f"    falhou ({type(e).__name__}); tentativa {tentativa + 1}/3")
        time.sleep(2 ** (tentativa + 1))
    return status, None


def ja_existe(con, endpoint: str, parametros: dict) -> bool:
    linha = con.execute(
        "select 1 from bronze.respostas_api where endpoint = %s and parametros = %s and status_http = 200 limit 1",
        (endpoint, Jsonb(parametros)),
    ).fetchone()
    return linha is not None


def ingerir(con, fonte: str, endpoint: str, parametros: dict, url: str, query: dict | None = None) -> str:
    """Busca uma chamada e grava na bronze. Devolve 'novo', 'pulado' ou 'erro'."""
    if ja_existe(con, endpoint, parametros):
        return "pulado"
    status, corpo = pegar(url, query)
    time.sleep(1)  # pausa para não sobrecarregar a API
    if corpo is None:
        print(f"    ERRO (HTTP {status}): {endpoint} {parametros}")
        return "erro"
    con.execute(
        "insert into bronze.respostas_api (fonte, endpoint, parametros, status_http, resposta) values (%s, %s, %s, %s, %s)",
        (fonte, endpoint, Jsonb(parametros), status, Jsonb(corpo)),
    )
    con.commit()
    return "novo"


def periodos_disponiveis(agregado: int, reserva: list) -> list:
    """Pergunta ao IBGE quais períodos existem hoje, para pegar dado novo sem mexer no código.
    Se a consulta falhar, usa a lista de reserva."""
    _, corpo = pegar(f"{IBGE}/api/v3/agregados/{agregado}/periodos")
    try:
        return sorted(int(p["id"]) for p in corpo) or reserva
    except (TypeError, KeyError, ValueError):
        print(f"    AVISO: não consegui ver os períodos do agregado {agregado}; usando a lista fixa")
        return reserva


def lista_ibge():
    """Todas as chamadas do IBGE: (endpoint, parametros, url, query)."""
    ep = f"{IBGE}/api/v1/localidades/estados/23/municipios"
    yield ep, {"uf": 23}, ep, None
    _, lista_mun = pegar(ep)  # códigos dos municípios, usados na consulta do Censo Escolar
    codigos = [str(m["id"]) for m in (lista_mun or [])]

    for ano in [a for a in periodos_disponiveis(6579, ANOS_POPULACAO) if a >= ANOS_POPULACAO[0]]:
        ep = f"{IBGE}/api/v3/agregados/6579/variaveis/9324"
        par = {"periodo": str(ano), "variavel": 9324, "localidades": "N6[N3[23]]"}
        yield ep, par, f"{IBGE}/api/v3/agregados/6579/periodos/{ano}/variaveis/9324", {"localidades": "N6[N3[23]]"}

    for ano in [a for a in periodos_disponiveis(5938, ANOS_PIB) if a >= ANOS_PIB[0]]:
        ep = f"{IBGE}/api/v3/agregados/5938/variaveis/37"
        par = {"periodo": str(ano), "variavel": 37, "localidades": "N6[N3[23]]"}
        yield ep, par, f"{IBGE}/api/v3/agregados/5938/periodos/{ano}/variaveis/37", {"localidades": "N6[N3[23]]"}

    ep = f"{IBGE}/api/v3/agregados/9514/variaveis/93"
    par = {"periodo": "2022", "variavel": 93, "localidades": "N6[N3[23]]", "classificacao": CLASSIF_IDADE}
    yield ep, par, f"{IBGE}/api/v3/agregados/9514/periodos/2022/variaveis/93", {"localidades": "N6[N3[23]]", "classificacao": CLASSIF_IDADE}

    hoje = date.today()
    mes_anterior = hoje.year * 100 + max(hoje.month - 1, 1)  # reserva: o IPCA do mês corrente ainda não saiu
    ultimo_ipca = periodos_disponiveis(7060, [mes_anterior])[-1]  # último mês publicado (AAAAMM)
    for ano in range(ANO_INICIAL_IPCA, ultimo_ipca // 100 + 1):
        fim = 12 if ano < ultimo_ipca // 100 else ultimo_ipca % 100
        periodo = f"{ano}01-{ano}{fim:02d}"
        if ano < 2020:
            # A tabela 7060 só existe a partir de 2020; antes disso vale a série histórica 1737
            ep = f"{IBGE}/api/v3/agregados/1737/variaveis/63"
            par = {"periodo": periodo, "variavel": 63, "localidades": "N1[all]"}
            yield ep, par, f"{IBGE}/api/v3/agregados/1737/periodos/{periodo}/variaveis/63", {"localidades": "N1[all]"}
            continue
        ep = f"{IBGE}/api/v3/agregados/7060/variaveis/63"
        par = {"periodo": periodo, "variavel": 63, "localidades": "N1[all]", "classificacao": "315[7169]"}
        yield ep, par, f"{IBGE}/api/v3/agregados/7060/periodos/{periodo}/variaveis/63", {"localidades": "N1[all]", "classificacao": "315[7169]"}
        # o mesmo período, agora separado por grupo (alimentação, habitação, saúde...)
        par_g = {"periodo": periodo, "variavel": 63, "localidades": "N1[all]", "classificacao": CLASSIF_GRUPOS}
        yield ep, par_g, f"{IBGE}/api/v3/agregados/7060/periodos/{periodo}/variaveis/63", {"localidades": "N1[all]", "classificacao": CLASSIF_GRUPOS}
        # INPC (inflação das famílias de renda mais baixa), mesma estrutura do IPCA
        ep_n = f"{IBGE}/api/v3/agregados/7063/variaveis/44"
        par_n = {"periodo": periodo, "variavel": 44, "localidades": "N1[all]", "classificacao": "315[7169]"}
        yield ep_n, par_n, f"{IBGE}/api/v3/agregados/7063/periodos/{periodo}/variaveis/44", {"localidades": "N1[all]", "classificacao": "315[7169]"}

    # Censo Escolar (MEC/INEP) republicado pelo IBGE: matrículas e escolas de ensino fundamental e médio, 2008 a 2025
    if codigos:
        inds = "5908|5913|5950|5955"
        ep = f"{IBGE}/api/v1/pesquisas/13/indicadores/{inds}/resultados"
        par = {"indicadores": inds, "localidades": "municípios do CE", "qtd": len(codigos)}
        yield ep, par, f"{ep}/{'|'.join(codigos)}", None


def ultima_data_bcb(con, indicador: str):
    """Última data final do Banco Central já guardada na bronze (None se ainda não há nada)."""
    linha = con.execute(
        "select max(to_date(parametros->>'dataFinal', 'DD/MM/YYYY')) from bronze.respostas_api "
        "where fonte = 'BCB' and status_http = 200 and parametros->>'indicador' = %s",
        (indicador,),
    ).fetchone()
    return linha[0]


def lista_bcb(con):
    """Séries do Banco Central. Na primeira carga, lotes de 5 anos (o limite da API é 10 por chamada);
    depois, só o período novo."""
    hoje = date.today()
    for indicador, codigo in BCB_SERIES.items():
        ultima = ultima_data_bcb(con, indicador)
        # volta 7 dias para a janela nunca ficar vazia (fim de semana e feriado não têm cotação)
        inicio = ultima - timedelta(days=7) if ultima else date(BCB_INICIO, 1, 1)
        if ultima and ultima >= hoje:
            continue
        ini = inicio
        while ini <= hoje:
            fim = min(date(ini.year + 4, 12, 31), hoje)
            ep = f"{BCB}/bcdata.sgs.{codigo}/dados"
            par = {"indicador": indicador, "dataInicial": ini.strftime("%d/%m/%Y"), "dataFinal": fim.strftime("%d/%m/%Y")}
            yield ep, par, ep, {"formato": "json", "dataInicial": par["dataInicial"], "dataFinal": par["dataFinal"]}
            ini = date(fim.year + 1, 1, 1)


def por_ano(par: dict):
    """Quebra uma janela do BCB em anos inteiros. Usado quando a janela grande falha."""
    ini = datetime.strptime(par["dataInicial"], "%d/%m/%Y").date()
    fim = date(int(par["dataFinal"][6:]), int(par["dataFinal"][3:5]), int(par["dataFinal"][:2]))
    for ano in range(ini.year, fim.year + 1):
        d1 = max(date(ano, 1, 1), ini)
        d2 = min(date(ano, 12, 31), fim)
        yield {"indicador": par["indicador"], "dataInicial": d1.strftime("%d/%m/%Y"), "dataFinal": d2.strftime("%d/%m/%Y")}


def main():
    houve_erro = False
    with conectar() as con:
        for fonte, lista in (("IBGE", lista_ibge()), ("BCB", lista_bcb(con))):
            print(f"\n== {fonte}")
            contagem = {"novo": 0, "pulado": 0, "erro": 0}
            for ep, par, url, query in lista:
                resultado = ingerir(con, fonte, ep, par, url, query)
                if resultado == "erro" and fonte == "BCB":
                    print("    tentando de novo, um ano por vez...")
                    sub = [ingerir(con, fonte, ep, p2, ep, {"formato": "json", "dataInicial": p2["dataInicial"], "dataFinal": p2["dataFinal"]}) for p2 in por_ano(par)]
                    for r2 in sub:
                        contagem[r2] += 1
                    resultado = "erro" if "erro" in sub else "novo"
                    if resultado == "novo":
                        print("    ok: janela gravada ano a ano")
                    continue
                contagem[resultado] += 1
                print(f"  {resultado:7} {json.dumps(par, ensure_ascii=False)[:100]}")
            status = "ok" if contagem["erro"] == 0 else "erro"
            houve_erro = houve_erro or status == "erro"
            con.execute(
                "insert into bronze.log_execucao (fonte, linhas_inseridas, status, mensagem) values (%s, %s, %s, %s)",
                (fonte, contagem["novo"], status, json.dumps(contagem)),
            )
            con.commit()
            print(f"  resumo {fonte}: {contagem}")
    if houve_erro:
        raise SystemExit("Ingestão terminou com erro em alguma chamada (veja bronze.log_execucao).")


if __name__ == "__main__":
    main()
