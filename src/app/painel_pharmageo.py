"""PharmaGeo BI dentro do Radar: monta o painel executivo (HTML) com os dados da gold.

O HTML fica em pharmageo_template.html (mesma pasta). Este módulo só injeta os dados:
municípios e série macro (gold), pesos e filtros da barra lateral, e a malha
municipal (cópia em base_dados/ ou, se faltar, a API de malhas do IBGE).
"""
import json
import math
import time
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

TEMPLATE = Path(__file__).with_name("pharmageo_template.html")
URL_MALHA = "https://servicodados.ibge.gov.br/api/v3/malhas/estados/23"
PARAMS_MALHA = {"intrarregiao": "municipio", "formato": "application/vnd.geo+json", "qualidade": "intermediaria"}


def _arredondar(coords, casas=4):
    """Reduz a precisão das coordenadas (~10 m) para o HTML ficar leve."""
    if isinstance(coords[0], (list, tuple)):
        return [_arredondar(c, casas) for c in coords]
    return [round(coords[0], casas), round(coords[1], casas)]


@st.cache_data(ttl=7 * 24 * 3600, show_spinner="Buscando a malha municipal do IBGE...")
def _baixar_malha() -> dict:
    ultimo_erro = None
    for tentativa in range(3):  # 3 tentativas com espera crescente (regra do spec)
        try:
            r = requests.get(URL_MALHA, params=PARAMS_MALHA, timeout=30)
            r.raise_for_status()
            geo = r.json()
            for f in geo["features"]:
                f["geometry"]["coordinates"] = _arredondar(f["geometry"]["coordinates"])
            return geo
        except (requests.RequestException, ValueError, KeyError) as erro:
            ultimo_erro = erro
            time.sleep(2 ** (tentativa + 1))
    raise RuntimeError(f"malha do IBGE indisponível: {ultimo_erro}")


# Cópia da malha do IBGE guardada no projeto: o mapa abre mesmo sem internet e sem esperar a API.
MALHA_LOCAL = Path(__file__).resolve().parents[2] / "base_dados" / "malha_ceara_municipios.geojson"


def buscar_malha():
    """Devolve o GeoJSON dos municípios do Ceará: primeiro a cópia local (base_dados/), depois a API do IBGE.
    Devolve None se as duas falharem (sem guardar a falha no cache)."""
    if MALHA_LOCAL.exists():
        try:
            return json.loads(MALHA_LOCAL.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    try:
        return _baixar_malha()
    except RuntimeError:
        return None


def _numero(v):
    if v is None:
        return None
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


def _ultimo(macro: pd.DataFrame, coluna: str):
    serie = macro.dropna(subset=[coluna])
    if serie.empty:
        return None, None
    linha = serie.iloc[-1]
    return float(linha[coluna]), pd.Timestamp(linha["ano_mes"]).strftime("%m/%Y")


# O quadro cresce junto com o conteúdo (sem rolagem própria) e não repete o título e os cartões que o app já mostra.
AJUSTE_ALTURA = """<style>
html, body { overflow: hidden !important; }
.card, .kc, .rounded-\\[18px\\] { border-radius: 8px !important; }
[data-panel="territorio"] > .sec-h, #cards { display: none !important; }
/* mesmo padrão de letra dos quadros de cima */
[data-panel="sintese"] .card .lbl, [data-panel="sintese"] > div > .lbl {font-size: 16px !important; font-weight: 800 !important; letter-spacing: 0 !important; text-transform: none !important; color: #0B2A20 !important;}
[data-panel="sintese"] .insight {grid-template-columns: 34px 1fr; align-items: start;}
[data-panel="sintese"] .insight .i {font-size: 12px; font-weight: 800; color: #006C4C; background: #E7F3E4; border-radius: 6px; padding: 4px 0; text-align: center;}
[data-panel="sintese"] .insight p {font-size: 15.4px !important; font-weight: 400; color: #0B2A20 !important; line-height: 1.55;}
[data-panel="sintese"] .card h3 {font-weight: 700 !important; color: #0B2A20;}
</style>
<script>
(function () {
  var quadro = window.frameElement, ultima = 0;
  if (!quadro) return;
  function ajustar() {
    var h = Math.ceil(document.body.getBoundingClientRect().height) + 8;
    if (h > 100 && Math.abs(h - ultima) > 2) {
      ultima = h; quadro.style.height = h + "px"; quadro.height = h;
      if (quadro.parentElement) quadro.parentElement.style.height = "auto";
    }
  }
  new ResizeObserver(ajustar).observe(document.body);
  window.addEventListener("load", ajustar);
  setTimeout(ajustar, 500); setTimeout(ajustar, 2500);
})();
</script>
"""


def montar_html(indicadores: pd.DataFrame, macro: pd.DataFrame, pesos: dict, filtros: dict, geo,
                painel: str | None = None, cenario: dict | None = None, limites: dict | None = None) -> str:
    """Gera o HTML do painel com os dados da gold.

    painel: 'sintese', 'macro', 'territorio', 'ranking' ou 'metodologia' (uma aba do app).
    cenario: Selic, dólar e IPCA simulados na barra lateral; sem ele, usa o último dado da gold.
    limites: limites de classificação do IAT e regra de ajuste macro.
    """
    municipios = [{
        "id": str(l["id_municipio"]).zfill(7),
        "nome": l["nome"],
        "meso": l.get("mesorregiao") or "",
        "micro": l.get("microrregiao") or "",
        "pop26": _numero(l.get("populacao")),
        "pop24": None,  # a gold já traz PIB per capita e crescimento calculados
        "pib23": _numero(l.get("pib_mil_reais")),
        "ppc_fonte": _numero(l.get("pib_per_capita")),
        "cres_fonte": _numero(l.get("crescimento_pop_pct")),
        "idosos": _numero(l.get("idosos_pct")),
    } for _, l in indicadores.iterrows()]

    historico = [{
        "m": pd.Timestamp(l["ano_mes"]).strftime("%Y-%m"),
        "selic": _numero(l.get("selic_meta_media")),
        "dolar": _numero(l.get("dolar_venda_medio")),
        "ipca": _numero(l.get("ipca_variacao_pct")),
    } for _, l in macro.iterrows()]

    selic, mes_s = _ultimo(macro, "selic_meta_media")
    dolar, mes_d = _ultimo(macro, "dolar_venda_medio")
    ipca, mes_i = _ultimo(macro, "ipca_variacao_pct")
    base = {k: v for k, v in {"selic": selic, "dolar": dolar, "ipca": ipca}.items() if v is not None}
    cenario = {**base, **(cenario or {})}
    fmt = lambda v, c: f"{v:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    fonte_macro = ("Valores iniciais = último dado da gold: "
                   + (f"Selic {fmt(selic, 2)}% ({mes_s}); " if selic is not None else "")
                   + (f"dólar R$ {fmt(dolar, 2)} ({mes_d}); " if dolar is not None else "")
                   + (f"IPCA {fmt(ipca, 2)}% ({mes_i})." if ipca is not None else "")
                   + " Simule na barra lateral do app.")

    config = {
        "macro": cenario,
        "pesos": pesos,
        "filtros": filtros,
        "embed": True,  # dentro do Streamlit: usa o cabeçalho do app
        "painel": painel,
        "limites": limites or {},
        "macroFonte": fonte_macro,
        "fonteMun": f"Gold do Radar (Supabase): população, PIB, PIB per capita e crescimento de {len(municipios)} municípios (IBGE).",
    }
    js = lambda obj: json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    dados = (f"window.PG_MUNICIPIOS={js(municipios)};\nwindow.PG_HIST={js(historico)};\n"
             f"window.PG_GEO={js(geo)};\nwindow.PG_CONFIG={js(config)};")
    pagina = TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", dados)
    antes, fim, depois = pagina.rpartition("</body>")
    return antes + AJUSTE_ALTURA + fim + depois
