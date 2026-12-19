"""Análise em texto de um município, escrita por um LLM (Claude, da Anthropic).

O LLM NÃO calcula nada: a nota e os indicadores vêm do banco (camada gold).
Ele só recebe esses números e os transforma em um texto curto para quem decide.
A chave fica fora do código: variável ANTHROPIC_API_KEY (.env ou st.secrets).
"""
import json
import os

import streamlit as st

MODELO = os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5")

INSTRUCOES = (
    "Você é um analista de expansão de uma rede de farmácias. Escreva em português do Brasil, "
    "em tom claro e direto, para quem vai decidir onde abrir uma loja. "
    "Use SOMENTE os números recebidos. Não invente dados (concorrência, renda, endereços, notícias). "
    "Se algo não estiver nos números, diga que precisa ser conferido em visita. "
    "Responda em até 150 palavras, em 3 partes curtas: "
    "1) por que a cidade aparece nessa posição; 2) pontos de atenção; 3) o que conferir antes de decidir. "
    "Lembre que as notas de 0 a 100 são a posição da cidade entre os municípios do Brasil "
    "(80 = melhor que 80% deles). O ranking apoia a decisão, não a substitui."
)


def chave_api() -> str:
    chave = os.getenv("ANTHROPIC_API_KEY", "")
    if not chave:
        try:
            chave = st.secrets.get("ANTHROPIC_API_KEY", "")
        except Exception:
            chave = ""
    return chave


@st.cache_data(show_spinner=False, ttl=3600)
def _chamar(dados_json: str, modelo: str, chave: str) -> str:
    import anthropic

    cliente = anthropic.Anthropic(api_key=chave)
    resposta = cliente.messages.create(
        model=modelo,
        max_tokens=500,
        system=INSTRUCOES,
        messages=[{"role": "user", "content": "Dados do município (do banco, camada gold):\n" + dados_json}],
    )
    return "".join(b.text for b in resposta.content if getattr(b, "type", "") == "text").strip()


def gerar_analise(dados: dict) -> str:
    """Devolve o texto do LLM, ou uma mensagem de erro curta (nunca mostra a chave)."""
    chave = chave_api()
    if not chave:
        return "__SEM_CHAVE__"
    try:
        return _chamar(json.dumps(dados, ensure_ascii=False, sort_keys=True), MODELO, chave)
    except ImportError:
        return "A biblioteca 'anthropic' não está instalada. Rode: pip install anthropic"
    except Exception as erro:  # rede, limite, chave inválida
        return f"Não consegui gerar a análise agora ({type(erro).__name__}). Tente de novo em instantes."
