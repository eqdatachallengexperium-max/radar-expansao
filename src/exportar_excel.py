"""Exporta os dados do banco para um Excel, uma aba por assunto, para você analisar à vontade.
Uso: python -m src.exportar_excel      (gera o arquivo dados_radar.xlsx na pasta do projeto)"""
import pandas as pd

from src.db import conectar

ABAS = {
    "Ranking": """select r.posicao, r.nome, r.nota_final, r.nota_populacao, r.nota_pib_per_capita,
                         r.nota_crescimento, r.nota_pib_total, i.populacao, i.pib_per_capita,
                         i.crescimento_pop_pct, i.pib_mil_reais, i.mesorregiao, i.microrregiao
                  from gold.ranking_expansao r join gold.indicadores_municipio i using (id_municipio)
                  order by r.posicao""",
    "Populacao por ano": """select m.nome as municipio, p.ano, p.populacao
                            from silver.fato_populacao p join silver.dim_municipio m using (id_municipio)
                            order by m.nome, p.ano""",
    "PIB por ano": """select m.nome as municipio, p.ano, p.pib_mil_reais
                      from silver.fato_pib_municipio p join silver.dim_municipio m using (id_municipio)
                      order by m.nome, p.ano""",
    "Selic e dolar (mensal)": "select * from gold.contexto_macro order by ano_mes",
    "Selic e dolar (diario)": "select data, indicador, valor from silver.fato_macro_diario order by data, indicador",
    "IPCA mensal": "select ano_mes, variacao_pct from silver.fato_ipca_mensal order by ano_mes",
    "Escolas e matriculas": """select nome as municipio, ano, matriculas_fundamental, matriculas_medio, escolas_fundamental, escolas_medio
                               from gold.serie_municipio
                               where matriculas_fundamental is not null or escolas_fundamental is not null
                               order by nome, ano""",
    "Municipios": "select id_municipio, nome, mesorregiao, microrregiao from silver.dim_municipio order by nome",
}

with conectar() as con:
    with pd.ExcelWriter("dados_radar.xlsx") as xl:
        for aba, sql in ABAS.items():
            df = pd.DataFrame(con.execute(sql).fetchall(), columns=[c.name for c in con.execute(sql).description])
            df.to_excel(xl, sheet_name=aba, index=False)
            print(f"{aba:26} {len(df):>6} linhas")
        # Tabela "larga": um município por linha, um ano por coluna (boa para gráficos no Excel)
        pop = pd.DataFrame(con.execute("select m.nome, p.ano, p.populacao from silver.fato_populacao p join silver.dim_municipio m using (id_municipio)").fetchall(), columns=["municipio", "ano", "populacao"])
        pop.pivot(index="municipio", columns="ano", values="populacao").to_excel(xl, sheet_name="Populacao (anos em colunas)")
        pib = pd.DataFrame(con.execute("select m.nome, p.ano, p.pib_mil_reais from silver.fato_pib_municipio p join silver.dim_municipio m using (id_municipio)").fetchall(), columns=["municipio", "ano", "pib_mil_reais"])
        pib.pivot(index="municipio", columns="ano", values="pib_mil_reais").to_excel(xl, sheet_name="PIB (anos em colunas)")
print("\nPronto: dados_radar.xlsx")
