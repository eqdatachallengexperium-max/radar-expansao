"""Mostra um resumo da gold e o top 10 do ranking. Uso: python -m src.transformacao.conferir_gold"""
from src.db import conectar


def main():
    with conectar() as con:
        for t in ("pesos_ranking", "indicadores_municipio", "ranking_expansao", "contexto_macro"):
            print(f"{t:24} {con.execute(f'select count(*) from gold.{t}').fetchone()[0]:>5} linhas")
        fora = con.execute("select nome, motivo_fora from gold.indicadores_municipio where not elegivel").fetchall()
        print("\nFora do ranking:", fora)
        print("\nTop 10 do ranking (nota final):")
        for pos, nome, nota, p, pc, cr, pib in con.execute(
            """select posicao, nome, nota_final, nota_populacao, nota_pib_per_capita, nota_crescimento, nota_pib_total
               from gold.ranking_expansao order by posicao limit 10"""):
            print(f"  {pos:>2}. {nome:24} {nota:>6}   (pop {p}, per capita {pc}, cresc. {cr}, PIB {pib})")


if __name__ == "__main__":
    main()
