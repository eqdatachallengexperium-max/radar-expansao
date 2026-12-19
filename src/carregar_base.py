"""Carrega a base de dados trabalhada (pasta base_dados/csv) no Supabase, sem precisar chamar as APIs.

Uso: python -m src.carregar_base

Atenção: os CSVs de base_dados/csv são um recorte do Ceará (184 municípios), do início do projeto. Para ter o Brasil
inteiro, rode o pipeline completo (ingestão, silver e gold) em vez deste script.

O que faz, em ordem:
  1. cria as tabelas da silver (src/transformacao/sql/03_cria_silver.sql);
  2. grava os CSVs da pasta base_dados/csv na silver ("inserir ou atualizar": pode rodar de novo);
  3. recalcula a gold (src/transformacao/sql/04_cria_gold.sql), que é o que o painel lê.

Antes, rode uma vez o 01_cria_schemas.sql no SQL Editor do Supabase (cria o usuário radar_app e os schemas).
Os CSVs não trazem o IPCA por grupo de despesa (não é usado pelo painel). Para atualizar tudo direto das
APIs, rode o pipeline completo (python -m src.ingestao.rodar_tudo e python -m src.transformacao.bronze_para_silver).
"""
import csv
from pathlib import Path

from src.db import conectar

RAIZ = Path(__file__).resolve().parents[1]
PASTA_CSV = RAIZ / "base_dados" / "csv"
SQL = RAIZ / "src" / "transformacao" / "sql"

# (tabela da silver, arquivo CSV, colunas da chave primária) na ordem certa por causa das chaves estrangeiras
CARGAS = [
    ("dim_municipio", "silver_dim_municipio.csv", ["id_municipio"]),
    ("dim_calendario", "silver_dim_calendario.csv", ["data"]),
    ("fato_populacao", "silver_fato_populacao.csv", ["id_municipio", "ano"]),
    ("fato_pib_municipio", "silver_fato_pib_municipio.csv", ["id_municipio", "ano"]),
    ("fato_macro_diario", "silver_fato_macro_diario.csv", ["data", "indicador"]),
    ("fato_ipca_mensal", "silver_fato_ipca_mensal.csv", ["ano_mes"]),
    ("fato_inpc_mensal", "silver_fato_inpc_mensal.csv", ["ano_mes"]),
    ("fato_escola_municipio", "silver_fato_escola_municipio.csv", ["id_municipio", "ano"]),
    ("fato_idosos_censo", "silver_fato_idosos_censo.csv", ["id_municipio"]),
]


def carregar_csv(cur, tabela: str, arquivo: str, chave: list[str]) -> int:
    with open(PASTA_CSV / arquivo, encoding="utf-8", newline="") as f:
        leitor = csv.reader(f)
        colunas = next(leitor)
        linhas = [[v if v != "" else None for v in linha] for linha in leitor]
    lista = ", ".join(colunas)
    marcas = ", ".join(["%s"] * len(colunas))
    outras = [c for c in colunas if c not in chave]
    atualiza = ", ".join(f"{c} = excluded.{c}" for c in outras) if outras else None
    acao = f"do update set {atualiza}" if atualiza else "do nothing"
    cur.executemany(
        f"insert into silver.{tabela} ({lista}) values ({marcas}) on conflict ({', '.join(chave)}) {acao}",
        linhas,
    )
    return len(linhas)


def main():
    with conectar() as con:
        print("1/3 Criando as tabelas da silver...")
        con.execute((SQL / "03_cria_silver.sql").read_text(encoding="utf-8"))
        print("2/3 Gravando os CSVs na silver...")
        with con.cursor() as cur:
            cur.execute("insert into silver.dim_regiao values (2, 'Nordeste', 'NE') on conflict do nothing")
            cur.execute("insert into silver.dim_estado values (23, 'Ceará', 'CE', 2) on conflict do nothing")
            for tabela, arquivo, chave in CARGAS:
                n = carregar_csv(cur, tabela, arquivo, chave)
                print(f"    silver.{tabela:22} {n:>6} linhas")
        print("3/3 Recalculando a gold...")
        con.execute((SQL / "04_cria_gold.sql").read_text(encoding="utf-8"))
        con.commit()
        for t in ("indicadores_municipio", "ranking_expansao", "contexto_macro", "serie_municipio"):
            n = con.execute(f"select count(*) from gold.{t}").fetchone()[0]
            print(f"    gold.{t:22} {n:>6} linhas")
    print("\nPronto. Rode o painel: streamlit run src/app/app.py")


if __name__ == "__main__":
    main()
