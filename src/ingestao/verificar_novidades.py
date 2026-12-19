"""Verifica se há dado novo nas APIs, comparando com o que já está na bronze. Não grava nada.
Uso: python -m src.ingestao.verificar_novidades
Imprime uma linha para o n8n decidir: NOVIDADE=sim ou NOVIDADE=nao.
- IBGE: pergunta quais períodos existem hoje e vê se cada chamada (endpoint + parâmetros) já está na bronze.
- Banco Central: vê se a última data guardada ficou para trás."""
import json

from src.db import conectar
from src.ingestao.rodar_tudo import ja_existe, lista_bcb, lista_ibge


def main() -> None:
    with conectar() as con:
        ibge_novos = [par for ep, par, _url, _query in lista_ibge() if not ja_existe(con, ep, par)]
        bcb_janelas = list(lista_bcb(con))
    total = len(ibge_novos) + len(bcb_janelas)
    print(f"IBGE: {len(ibge_novos)} chamada(s) nova(s) | Banco Central: {len(bcb_janelas)} janela(s) nova(s)")
    for par in ibge_novos[:5]:
        print("  novo no IBGE:", json.dumps(par, ensure_ascii=False)[:120])
    print("NOVIDADE=" + ("sim" if total else "nao"))


if __name__ == "__main__":
    main()
