"""Testes de qualidade do Radar: confere bronze, silver e gold e FALHA (código de saída 1) se algo estiver errado.
Uso: python -m src.transformacao.conferir_qualidade
Rode depois da gold. No n8n, se este passo falhar, o fluxo para e avisa por e-mail,
em vez de dizer "sucesso" com uma gold vazia ou quebrada."""
import sys

from src.db import conectar

FALHAS: list[str] = []
AVISOS: list[str] = []


def checar(ok: bool, mensagem: str) -> None:
    print(("  ok     " if ok else "  FALHOU ") + mensagem)
    if not ok:
        FALHAS.append(mensagem)


def um(con, sql: str):
    return con.execute(sql).fetchone()[0]


def main() -> int:
    with conectar() as con:
        print("Bronze (dado como veio)")
        checar(um(con, "select count(*) from bronze.respostas_api where fonte = 'IBGE'") > 0, "há respostas do IBGE")
        checar(um(con, "select count(*) from bronze.respostas_api where fonte = 'BCB'") > 0, "há respostas do Banco Central")
        checar(um(con, "select count(*) from bronze.respostas_api where status_http <> 200") == 0, "todas as respostas guardadas têm HTTP 200")

        print("Silver (dado tratado)")
        n_mun = um(con, "select count(*) from silver.dim_municipio")
        checar(n_mun >= 5500, f"dim_municipio tem os municípios do Brasil ({n_mun}, esperado cerca de 5.570)")
        checar(um(con, "select count(*) from silver.dim_estado") == 27, "dim_estado tem 27 estados")
        checar(um(con, "select count(*) from silver.dim_regiao") == 5, "dim_regiao tem 5 regiões")
        checar(um(con, "select count(*) from silver.fato_populacao") > 0, "fato_populacao não está vazia")
        checar(um(con, "select count(*) from silver.fato_pib_municipio") > 0, "fato_pib_municipio não está vazia")
        checar(um(con, "select count(*) from silver.fato_macro_diario") > 0, "fato_macro_diario (Selic e dólar) não está vazia")

        print("Gold (pronta para o painel)")
        n_ind = um(con, "select count(*) from gold.indicadores_municipio")
        checar(n_ind == n_mun, f"indicadores_municipio tem um município da silver cada ({n_ind} de {n_mun})")
        n_rank = um(con, "select count(*) from gold.ranking_expansao")
        n_eleg = um(con, "select count(*) from gold.indicadores_municipio where elegivel")
        checar(n_rank > 0, "o ranking não está vazio")
        checar(n_rank == n_eleg, f"o ranking tem todos os municípios elegíveis ({n_rank} de {n_eleg})")
        checar(um(con, "select count(*) - count(distinct id_municipio) from gold.ranking_expansao") == 0, "não há município repetido no ranking")
        fora = um(con, """select count(*) from gold.ranking_expansao
                          where least(nota_populacao, nota_pib_per_capita, nota_crescimento, nota_pib_total, nota_idosos, nota_final) < 0
                             or greatest(nota_populacao, nota_pib_per_capita, nota_crescimento, nota_pib_total, nota_idosos, nota_final) > 100
                             or nota_final is null""")
        checar(fora == 0, "todas as notas estão entre 0 e 100")
        checar(um(con, "select min(posicao) from gold.ranking_expansao") == 1, "a posição 1 existe")
        checar(um(con, "select count(*) from gold.ranking_expansao where id_municipio = '2304400'") == 0, "Fortaleza fica fora do ranking")
        checar(um(con, "select coalesce(sum(peso), 0) from gold.pesos_ranking") > 0, "os pesos do ranking somam mais que zero")
        checar(um(con, "select count(*) from gold.contexto_macro") > 0, "contexto_macro (Selic, dólar, IPCA) não está vazio")

        atraso = um(con, "select current_date - max(ano_mes)::date from gold.contexto_macro")
        if atraso is not None and atraso > 120:
            AVISOS.append(f"o contexto macro está {atraso} dias desatualizado")

    for aviso in AVISOS:
        print("  AVISO  " + aviso)
    if FALHAS:
        print(f"\n{len(FALHAS)} teste(s) falharam. Não use o painel antes de corrigir.")
        return 1
    print("\nTodos os testes de qualidade passaram.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
