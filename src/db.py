"""Conexão com o banco. A URL fica só no .env (fora do Git)."""
import os

import psycopg
from dotenv import load_dotenv


def conectar() -> psycopg.Connection:
    load_dotenv()
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL não encontrada. Crie o arquivo .env (veja .env.example).")
    # prepare_threshold=None: o pooler em modo transação do Supabase não aceita prepared statements
    return psycopg.connect(url, prepare_threshold=None, connect_timeout=20)
