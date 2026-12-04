"""Executa um arquivo .sql no banco do Radar.
Uso: python -m src.transformacao.executar_sql src/transformacao/sql/02_cria_bronze.sql"""
import sys
from pathlib import Path

from src.db import conectar


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python -m src.transformacao.executar_sql caminho/do/arquivo.sql")
    sql = Path(sys.argv[1]).read_text(encoding="utf-8")
    with conectar() as con:
        con.execute(sql)
        con.commit()
    print(f"OK: {sys.argv[1]} executado.")


if __name__ == "__main__":
    main()
