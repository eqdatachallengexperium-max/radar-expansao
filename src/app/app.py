"""Radar de Expansão — PharmaGeo BI. Painel Streamlit que lê SOMENTE o schema gold.
Rode: streamlit run src/app/app.py"""
import copy
import html
import os
from decimal import Decimal
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.io as pio
import psycopg
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

from painel_pharmageo import buscar_malhas, montar_html, preposicao_uf, referencia_nacional
from analise_ia import MODELO as _MODELO_IA, gerar_analise

st.set_page_config(page_title="Radar de Expansão — PharmaGeo BI", page_icon="📍", layout="wide")
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

PALETA = ["#006C4C", "#62B55A", "#E0A526", "#3B6E8F", "#8E7CC3"]  # SENAR + cores de apoio
COR_POSITIVA, COR_NEGATIVA = "#006C4C", "#D64545"

_t = copy.deepcopy(pio.templates["plotly_white"])
_t.layout.colorway = PALETA
_t.layout.font.family = "Plus Jakarta Sans, Verdana, sans-serif"
_t.layout.font.color = "#0B2A20"
_t.layout.separators = ",."  # vírgula decimal, ponto de milhar
_t.layout.paper_bgcolor = "rgba(0,0,0,0)"
_t.layout.plot_bgcolor = "rgba(0,0,0,0)"
_t.layout.margin = dict(l=10, r=10, t=50, b=10)
_t.layout.legend.title.text = ""
_t.layout.legend.orientation = "h"
_t.layout.legend.y = -0.15
_t.layout.title.font.size = 16
pio.templates["radar"] = _t
pio.templates.default = "radar"

_plotly_original = st.plotly_chart
def _plotly_chart(fig, **kw):
    kw.setdefault("theme", None)  # usa o nosso visual, e não o padrão do Streamlit
    kw.setdefault("config", {"displayModeBar": False})
    return _plotly_original(fig, **kw)
st.plotly_chart = _plotly_chart

st.markdown("""
<style>
@import url("https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap");
html, body, [class*="css"], .stMarkdown, button, input, select, textarea {font-family: 'Plus Jakarta Sans', Verdana, sans-serif !important;}
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 1.4rem; max-width: 1440px;}
h1, h2, h3 {color: #0B2A20; letter-spacing: -0.01em; font-weight: 400 !important;}
h3 {font-size: 1.25rem !important; margin-top: 0.4rem;}
.hero {background: linear-gradient(90deg, rgba(0,61,43,.97) 0%, rgba(0,77,54,.90) 45%, rgba(0,108,76,.35) 100%), url("https://unsplash.com/photos/fTQHPb6r4wQ/download?w=1600") center 40%/cover, #00563D; color: #fff; padding: 30px 34px; border-radius: 6px; margin-bottom: 18px;}
.hero .credito {position: relative; font-size: .62rem; opacity: .55; margin-top: 10px;}
.hero {display: flex; align-items: center; gap: 28px;} .hero .texto {flex: 1; min-width: 0;}
.radar {width: 190px; height: 190px; flex-shrink: 0; filter: drop-shadow(0 0 18px rgba(98,181,90,.35));}
.radar .varre {transform-origin: 110px 110px; animation: pg-gira 4s linear infinite;}
.radar .blip {opacity: 0; animation: pg-pisca 4s ease-out infinite;}
.radar .b1 {animation-delay: .5s;} .radar .b2 {animation-delay: 3.0s;} .radar .b3 {animation-delay: 1.5s;} .radar .b4 {animation-delay: 2.3s;} .radar .b5 {animation-delay: 1.0s;}
@keyframes pg-gira {to {transform: rotate(360deg);}}
@keyframes pg-pisca {0% {opacity: 0;} 4% {opacity: 1;} 45% {opacity: .15;} 100% {opacity: 0;}}
@media (max-width: 900px) {.radar {display: none;}}
.hero .kicker {font-size: .72rem; letter-spacing: .22em; text-transform: uppercase; color: #62B55A; font-weight: 500;}
.hero h1 {color: #fff; margin: 6px 0 0; font-size: 2.1rem; font-weight: 300 !important;}
.hero h1 b {font-weight: 500;}
.hero p {margin: 8px 0 14px; font-size: 1.02rem; opacity: .92; max-width: 760px;}
.chip {display: inline-block; background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.25); color: #fff; padding: 4px 12px; border-radius: 3px; font-size: .8rem; margin-right: 8px;}
.card {background: #fff; border: 1px solid #E3E8E5; border-radius: 6px; padding: 16px 18px; height: 100%;}
.card {border-top: 3px solid #006C4C;}
.card .pos {font-size: .72rem; letter-spacing: .12em; text-transform: uppercase; color: #62B55A; font-weight: 500;}
.card .nome {font-size: 1.05rem; font-weight: 500; color: #0B2A20; margin: 6px 0 2px;}
.card .nota {font-size: 2rem; font-weight: 300; color: #006C4C; line-height: 1.1;}
.card .nota small {font-size: .8rem; font-weight: 400; color: #6B7A73;}
.card .det {margin-top: 10px; font-size: .8rem; color: #3E4C49;}
.card .det .r {display: flex; justify-content: space-between; gap: 8px; border-top: 1px solid #EEF1EF; padding: 5px 0;}
.card .det .r span {color: #6B7A73;}
div[data-testid="stMetricLabel"] p {font-size: .72rem !important; letter-spacing: .1em; text-transform: uppercase; color: #6B7A73 !important;}
div[data-testid="stMetricValue"] {font-weight: 300 !important;}

.kpis {display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin: 6px 0 14px;}
.kpi {background: #fff; border: 1px solid #E3E8E5; border-radius: 6px; padding: 12px 14px; min-width: 0;}
.kpi .k {font-size: .68rem; letter-spacing: .1em; text-transform: uppercase; color: #6B7A73; line-height: 1.3;}
.kpi .v {font-size: 1.45rem; font-weight: 300; color: #006C4C; margin-top: 4px; line-height: 1.15; overflow-wrap: anywhere;}
.kpi .s {font-size: .74rem; color: #6B7A73; margin-top: 2px; line-height: 1.3;}
.top10 {width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #E3E8E5; border-radius: 6px; font-size: .86rem; margin-bottom: 8px;}
.top10 th {text-align: left; font-size: .66rem; letter-spacing: .1em; text-transform: uppercase; color: #6B7A73; font-weight: 500; padding: 10px 12px; border-bottom: 1px solid #E3E8E5; white-space: nowrap;}
.top10 td {padding: 9px 12px; border-bottom: 1px solid #F0F3F1; vertical-align: middle; white-space: nowrap;}
.top10 tr:last-child td {border-bottom: 0;}
.top10 .p {color: #006C4C; font-weight: 500; width: 44px;}
.top10 .n {font-weight: 500; color: #0B2A20; white-space: normal;} .top10 .m {font-size: .72rem; color: #6B7A73;}
.top10 .num {text-align: right; font-variant-numeric: tabular-nums;}
.top10 .barra {display: inline-block; width: 110px; height: 6px; background: #EEF1EF; border-radius: 3px; margin-right: 8px; vertical-align: middle;}
.top10 .barra div {height: 6px; background: #006C4C; border-radius: 3px;}
.cmp {display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin: 8px 0 6px;}
.cmpc .det .r {align-items: baseline;} .cmpc .det .r b {font-weight: 500; color: #0B2A20; white-space: nowrap;}
.secao {font-size: .72rem; letter-spacing: .14em; text-transform: uppercase; color: #006C4C; font-weight: 500; margin: 18px 0 4px; border-top: 1px solid #E3E8E5; padding-top: 14px;}
/* ===== Visual moderno: escuro + verde SENAR, cantos arredondados, pílulas ===== */
.stApp {background: #F2F4F3;}
h1, h2, h3 {font-weight: 700 !important; letter-spacing: -0.02em; color: #0B1410;}
.hero {background: radial-gradient(520px 260px at 4% 100%, rgba(98,181,90,.40), transparent 70%),
       linear-gradient(90deg, rgba(11,20,16,.97) 0%, rgba(11,20,16,.93) 50%, rgba(11,20,16,.70) 100%),
       url("https://unsplash.com/photos/fTQHPb6r4wQ/download?w=1600") center 40%/cover, #0B1410 !important;
       border-radius: 24px !important; padding: 36px 40px !important;}
.hero h1 {font-size: 2.6rem !important; font-weight: 300 !important; letter-spacing: -0.03em;}
.hero h1 b {font-weight: 700; color: #62B55A;}
.hero .kicker {color: #62B55A;}
.chip {border-radius: 999px !important; border-color: rgba(98,181,90,.45) !important; background: rgba(98,181,90,.10) !important;}
div[data-baseweb="tab-list"] {gap: 8px; border-bottom: 0 !important;}
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] {display: none !important;}
button[data-baseweb="tab"] {border-radius: 999px !important; padding: 8px 18px !important; background: #fff !important; border: 1px solid #DDE3E0 !important; height: auto !important;}
button[data-baseweb="tab"] p {font-size: .92rem !important;}
button[data-baseweb="tab"][aria-selected="true"] {background: #0B1410 !important; border-color: #0B1410 !important;}
button[data-baseweb="tab"][aria-selected="true"] p {color: #fff !important;}
.kpi, .card, .top10, div[data-testid="stExpander"], div[data-testid="stMetric"] {border-radius: 18px !important;}
.kpi {border: 0 !important; box-shadow: 0 1px 2px rgba(11,20,16,.05), 0 8px 24px rgba(11,20,16,.05);}
.kpi .v {font-weight: 700 !important; letter-spacing: -0.02em; color: #0B1410 !important;}
.kpi:first-child {background: radial-gradient(260px 140px at 100% 0%, rgba(98,181,90,.28), transparent 70%), #0B1410 !important;}
.kpi:first-child .k, .kpi:first-child .s {color: #A9C7B4 !important;} .kpi:first-child .v {color: #fff !important;}
.kpi {transition: transform .18s ease, box-shadow .18s ease; padding: 16px !important;}
.kpi:hover {transform: translateY(-3px); box-shadow: 0 2px 4px rgba(11,20,16,.06), 0 16px 36px rgba(11,20,16,.10) !important;}
.kpi .kt {display: flex; align-items: center; gap: 10px;}
.kic {width: 36px; height: 36px; border-radius: 11px; background: #E7F3E4; display: grid; place-items: center; flex-shrink: 0;} .kic svg {stroke: #006C4C;}
.kpi:first-child .kic {background: rgba(98,181,90,.16);} .kpi:first-child .kic svg {stroke: #62B55A;}
.kpi .v {margin-top: 12px !important; font-size: 1.6rem !important;}
.top10 {overflow: hidden; border: 0 !important; box-shadow: 0 8px 24px rgba(11,20,16,.05);}
.top10 .barra div {background: linear-gradient(90deg, #006C4C, #62B55A) !important;}
.card {border: 0 !important; border-top: 0 !important; box-shadow: 0 8px 24px rgba(11,20,16,.06);}
.cmp .card:first-child {background: #0B1410; color: #fff;}
.cmp .card:first-child .nome, .cmp .card:first-child .det .r b {color: #fff !important;}
.cmp .card:first-child .nota {color: #62B55A !important;} .cmp .card:first-child .det .r {border-color: rgba(255,255,255,.08);}
.secao {border-top: 0 !important; color: #0B1410 !important; font-weight: 700 !important;}
.stButton button, .stDownloadButton button {border-radius: 999px !important;}
span[data-baseweb="tag"] {border-radius: 999px !important; background: #0B1410 !important;}
iframe {border-radius: 24px !important; border: 0 !important;}
/* barra lateral escura em blocos de vidro */
section[data-testid="stSidebar"] {background: radial-gradient(420px 300px at 0% 0%, rgba(98,181,90,.16), transparent 70%), #0B1410 !important; border-right: 0 !important;}
section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] span:not(.sb-ic) {color: #DCE9E1;}
section[data-testid="stSidebar"] [class*="st-key-sb_"] {background: linear-gradient(180deg, rgba(255,255,255,.055), rgba(255,255,255,.02)) !important;
    border: 1px solid rgba(98,181,90,.20) !important; border-radius: 18px !important; padding: 14px 14px 10px !important; box-shadow: 0 10px 30px rgba(0,0,0,.25);}
.sb-topo {display: flex; gap: 10px; align-items: center; margin: -8px 0 14px;}
.sb-logo {width: 34px; height: 34px; border-radius: 10px; background: #62B55A; display: grid; place-items: center; flex-shrink: 0;}
.sb-topo b {display: block; font-size: 1rem; color: #fff; letter-spacing: -0.01em;} .sb-topo span {font-size: .74rem; color: #8FAF9C !important; line-height: 1.3; display: block;}
.sb-tit {display: flex; align-items: center; gap: 8px; font-size: .7rem; letter-spacing: .14em; text-transform: uppercase; color: #62B55A !important; font-weight: 700;}
.sb-ic {width: 26px; height: 26px; border-radius: 8px; background: rgba(98,181,90,.14); display: grid; place-items: center;}
.sb-sub {font-size: .74rem; color: #8FAF9C !important; margin: 6px 0 2px; line-height: 1.35;}
.sb-info {display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px; font-size: .74rem; background: rgba(98,181,90,.10);
    border: 1px solid rgba(98,181,90,.18); border-radius: 12px; padding: 8px 11px; margin-top: 4px;}
.sb-info span {color: #BFD6C8 !important;} .sb-info b {color: #fff;} .sb-info .ok {color: #62B55A !important; font-weight: 700;} .sb-info .aviso {color: #F59E0B !important; font-weight: 700;}
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {font-size: .83rem !important; color: #DCE9E1 !important;}
section[data-testid="stSidebar"] [data-testid="stSliderTickBar"], section[data-testid="stSidebar"] [data-testid="stSliderTickBarMin"],
section[data-testid="stSidebar"] [data-testid="stSliderTickBarMax"] {display: none !important;}
section[data-testid="stSidebar"] [data-testid="stSliderThumbValue"], section[data-testid="stSidebar"] [data-testid="stSliderThumbValue"] * {font-size: .78rem; font-weight: 700; color: #62B55A !important;}
section[data-testid="stSidebar"] [data-baseweb="slider"] [role="slider"] {background: #62B55A !important; box-shadow: 0 0 0 4px rgba(98,181,90,.22) !important;}
section[data-testid="stSidebar"] input {background: #15261E !important; color: #fff !important; border-radius: 10px !important;}
section[data-testid="stSidebar"] [data-testid="stNumberInputContainer"] {background: #15261E !important; border-color: rgba(98,181,90,.25) !important; border-radius: 10px !important;}
section[data-testid="stSidebar"] [data-testid="stNumberInputContainer"] button {background: transparent !important; color: #DCE9E1 !important;}
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] svg, section[data-testid="stSidebar"] [data-testid="stIconMaterial"] {color: #DCE9E1 !important;}
section[data-testid="stSidebar"] [data-testid="stTooltipIcon"] svg {stroke: #8FAF9C !important; color: #8FAF9C !important;}
section[data-testid="stSidebar"] .stSlider {padding-bottom: 2px;}
div[role="tablist"] {gap: 8px !important; border-bottom: 0 !important; box-shadow: none !important; flex-wrap: wrap;}
div[role="tablist"]::after, div[role="tablist"]::before {display: none !important;}
[data-testid="stTab"] {border-radius: 999px !important; padding: 8px 18px !important; background: #fff !important; border: 1px solid #DDE3E0 !important; margin: 0 !important;}
[data-testid="stTab"]::after, [data-testid="stTab"]::before {display: none !important;}
[data-testid="stTab"] p {font-size: .92rem !important; color: #0B1410 !important;}
[data-testid="stTab"][aria-selected="true"] {background: #0B1410 !important; border-color: #0B1410 !important;}
[data-testid="stTab"][aria-selected="true"] p {color: #fff !important;}
/* medidores circulares */
.gauges {display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 14px; margin: 8px 0 6px;}
.gauge {background: #fff; border-radius: 18px; padding: 18px 10px 14px; text-align: center; box-shadow: 0 8px 24px rgba(11,20,16,.05);}
.gauge .anel {width: 112px; height: 112px; margin: 0 auto; border-radius: 50%; display: grid; place-items: center;
              background: conic-gradient(var(--cor) calc(var(--v) * 1%), #E6EBE8 0);}
.gauge .anel div {width: 86px; height: 86px; border-radius: 50%; background: #fff; display: grid; place-items: center;
                  font-size: 1.5rem; font-weight: 700; letter-spacing: -0.03em; color: #0B1410;}
.gauge .t {margin-top: 10px; font-size: .8rem; font-weight: 700; color: #0B1410; text-transform: uppercase; letter-spacing: .06em;}
.gauge .s {font-size: .74rem; color: #6B7A73; margin-top: 2px;}
/* etapas do processo e faixa de destaque */
.etapas {display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 14px; margin: 6px 0 18px;}
.etapa {background: #fff; border-radius: 18px; padding: 18px; box-shadow: 0 8px 24px rgba(11,20,16,.05);}
.etapa .ic {width: 44px; height: 44px; border-radius: 12px; background: #E7F3E4; display: grid; place-items: center; margin-bottom: 10px;}
.etapa .n {font-size: .7rem; color: #62B55A; font-weight: 700; letter-spacing: .12em;}
.etapa h4 {margin: 2px 0 4px; font-size: 1rem; font-weight: 700; color: #0B1410;}
.etapa p {font-size: .8rem; color: #5B6B64; margin: 0; line-height: 1.45;}
.faixa {background: linear-gradient(90deg, #006C4C, #62B55A); color: #fff; border-radius: 24px; padding: 26px 30px; margin: 10px 0 22px;}
.faixa b {font-size: 1.35rem; letter-spacing: -0.02em;} .faixa p {margin: 6px 0 0; opacity: .92; font-size: .9rem;}
iframe {border-radius: 6px; border: 1px solid #E3E8E5 !important; background: #F5F7F6;}
div[data-testid="stMetric"] {background: #fff; border: 1px solid #E3E8E5; border-radius: 6px; padding: 14px 18px;}
div[data-testid="stMetricValue"] {color: #006C4C;}
button[data-baseweb="tab"] {font-weight: 400; font-size: .98rem; padding: 10px 16px;}
button[data-baseweb="tab"][aria-selected="true"] {color: #006C4C;}
div[data-baseweb="tab-highlight"] {background-color: #006C4C;}
section[data-testid="stSidebar"] {background: #F3F7F5; border-right: 1px solid #E3E8E5;}
section[data-testid="stSidebar"] h2 {font-size: 1.05rem; color: #0B2A20;}
div[data-testid="stExpander"] {background: #fff; border-radius: 6px; border: 1px solid #E3E8E5;}
div[data-testid="stAlert"] {border-radius: 6px;}
/* ===== Acabamento: tipografia e cartões ===== */
.stApp, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp p, .stApp label, .stApp li, .stApp td, .stApp th {font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif !important;}
.stApp {-webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility;}
.hero h1 {font-weight: 800 !important; font-size: 2.7rem !important; letter-spacing: -0.035em; line-height: 1.1;}
.hero h1 b {font-weight: 800; background: linear-gradient(90deg, #62B55A, #B9F2A8); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;}
.hero p {font-weight: 400; line-height: 1.6;}
.hero .kicker {font-weight: 700;}
.chip {font-weight: 600; padding: 6px 14px;}
h3 {font-size: 1.4rem !important; font-weight: 800 !important;}
.secao {font-size: .8rem; font-weight: 800 !important;}
[data-testid="stTab"] {transition: transform .15s ease, box-shadow .15s ease;}
[data-testid="stTab"]:hover {transform: translateY(-2px); box-shadow: 0 6px 16px rgba(11,20,16,.10); border-color: #62B55A !important;}
[data-testid="stTab"] p {font-weight: 600 !important;}
.top10 {font-size: .92rem; border-radius: 18px !important;}
.top10 th {background: #F6F9F7; font-weight: 700; color: #4E5F57; padding: 13px 12px;}
.top10 td {padding: 12px 12px;}
.top10 tbody tr {transition: background .15s ease;}
.top10 tbody tr:hover {background: #F1F8EF;}
.top10 .p {font-weight: 800;}
.top10 .p::before {content: "";}
.top10 .n {font-weight: 700; font-size: .95rem;}
.top10 .barra, .top10 .barra div {height: 8px; border-radius: 99px;}
.top10 b {font-weight: 800;}
.card .nome {font-weight: 700; font-size: 1.15rem;}
.card .nota {font-weight: 800; letter-spacing: -0.03em; font-size: 2.3rem;}
.card .pos, .kpi .k {font-weight: 700;}
.kpi .v {font-weight: 800 !important;}
div[data-testid="stExpander"], div[data-testid="stMetric"] {border-radius: 16px !important;}
div[data-testid="stAlert"] {border-radius: 14px;}
iframe {border-radius: 24px !important; border: 0 !important;}
.react-aria-SelectionIndicator {display: none !important;}
section[data-testid="stSidebar"] [class*="st-key-sb_"] {height: auto !important; min-height: max-content; flex-shrink: 0 !important;}
section[data-testid="stSidebar"] .sb-info {margin-bottom: 16px;}
/* ===== Menu lateral e Síntese em cartões ===== */
.block-container {padding-top: 1rem !important;}
.marca {display: flex; align-items: center; gap: 12px; margin: -6px 0 14px;}
.marca .selo {width: 42px; height: 42px; border-radius: 13px; background: #62B55A; display: grid; place-items: center; flex-shrink: 0;}
.marca b {display: block; font-size: 1.08rem; color: #fff;} .marca span {display: block; font-size: .76rem; color: #8FAF9C !important;}
section[data-testid="stSidebar"] .st-key-pagina [role="radiogroup"] {gap: 4px; width: 100%;}
section[data-testid="stSidebar"] .st-key-pagina, section[data-testid="stSidebar"] .st-key-pagina [data-testid="stRadio"] {width: 100% !important;}
section[data-testid="stSidebar"] .st-key-pagina [role="radiogroup"] label {width: 100%; margin: 0; padding: 10px 14px; border-radius: 12px; cursor: pointer;}
section[data-testid="stSidebar"] .st-key-pagina [role="radiogroup"] label:hover {background: rgba(255,255,255,.07);}
section[data-testid="stSidebar"] .st-key-pagina [role="radiogroup"] label:has(input:checked) {background: linear-gradient(90deg, #006C4C, #2E8B57); box-shadow: inset 4px 0 0 #B9F2A8;}
section[data-testid="stSidebar"] .st-key-pagina label p {font-size: .92rem !important; font-weight: 600; color: #fff !important;}
section[data-testid="stSidebar"] .st-key-pagina label > div:first-child:not(:only-child) {display: none !important;}
.topo {display: flex; align-items: center; gap: 16px; background: #fff; border-radius: 20px; padding: 18px 22px; box-shadow: 0 8px 24px rgba(11,20,16,.06);}
.topo .selo {width: 56px; height: 56px; border-radius: 18px; background: linear-gradient(135deg, #006C4C, #62B55A); display: grid; place-items: center; flex-shrink: 0;}
.topo .t {flex: 1;} .topo h1 {margin: 0 !important; padding: 0 !important; font-size: 1.9rem !important; font-weight: 800 !important;} .topo p {margin: 2px 0 0; color: #6B7A73;}
.topo .data {font-size: .8rem; color: #6B7A73; text-align: right;} .topo .data b {display: block; color: #0B2A20; font-size: .95rem;}
.ind {display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px;}
.ind .i {display: flex; align-items: center; gap: 14px; background: #fff; border-radius: 18px; padding: 18px; border-bottom: 4px solid var(--c); box-shadow: 0 8px 24px rgba(11,20,16,.06);}
.ind .bola {width: 52px; height: 52px; border-radius: 50%; background: var(--c); display: grid; place-items: center; flex-shrink: 0;}
.ind span {display: block; font-size: .78rem; color: #6B7A73; line-height: 1.3;} .ind b {display: block; font-size: 1.5rem; font-weight: 800; color: #0B2A20; white-space: nowrap;}
.destaque {display: flex; align-items: center; gap: 22px; flex-wrap: wrap; border-radius: 20px; padding: 22px 28px; color: #fff;
  background: radial-gradient(400px 200px at 90% 0%, rgba(185,242,168,.28), transparent 70%), linear-gradient(100deg, #003D2B, #006C4C 60%, #2E8B57);}
.destaque .taca {width: 84px; height: 84px; border-radius: 50%; background: #FFE7A3; display: grid; place-items: center;}
.destaque .p {flex: 1; min-width: 240px;} .destaque .p span, .destaque .o span {display: block; font-size: .85rem; opacity: .85;}
.destaque .p b {display: block; font-size: 2.3rem; font-weight: 800; line-height: 1.15;} .destaque small {font-size: .95rem;} .destaque small strong {color: #FFE7A3;}
.destaque .o {border-left: 1px solid rgba(255,255,255,.25); padding-left: 24px; max-width: 420px;} .destaque .o p {margin: 6px 0 0; color: #fff;}
.st-key-bloco_concl, .st-key-bloco_top {background: #fff; border: 0 !important; border-radius: 20px !important; box-shadow: 0 8px 24px rgba(11,20,16,.06); padding: 20px !important;}
.bt {display: flex; align-items: center; gap: 8px; font-weight: 800; font-size: 1.05rem; color: #0B2A20; margin-bottom: 6px;}
.concl {display: flex; gap: 12px; align-items: flex-start; padding: 9px 0; border-bottom: 1px solid #EEF1EF;}
.concl i {font-style: normal; font-weight: 800; font-size: .75rem; color: #006C4C; background: #E7F3E4; border-radius: 9px; padding: 4px 8px;}
.concl p {margin: 0; font-size: .9rem; line-height: 1.5;}
.mini {width: 100%; border-collapse: collapse;} .mini th, .mini td {border: 0 !important; border-bottom: 1px solid #EEF1EF !important; padding: 8px 6px; text-align: left;}
.mini th {font-size: .72rem; color: #6B7A73; text-transform: uppercase;} .mini th:last-child, .mini td:last-child {text-align: right; font-weight: 800;}
.mini b {display: block; font-size: .92rem;} .mini small {color: #6B7A73; font-size: .72rem;}
.mini i {font-style: normal; font-weight: 800; font-size: .8rem; width: 28px; height: 28px; border-radius: 50%; background: #EEF1EF; display: grid; place-items: center;}
.mini i.m1 {background: #F6C445;} .mini i.m2 {background: #D5DBE0;} .mini i.m3 {background: #E3A36B;}
.recom {display: flex; gap: 18px; align-items: center; background: linear-gradient(90deg, #EAF5E6, #F7FBF5); border: 1px solid #CFE6C8; border-radius: 20px; padding: 18px 22px;}
.recom .bola {width: 56px; height: 56px; border-radius: 50%; background: #FFE7A3; display: grid; place-items: center; flex-shrink: 0;}
.recom b {font-size: 1.05rem; color: #0B2A20;} .recom p {margin: 4px 0 0; font-size: .92rem;}
.block-container {padding-top: 3.6rem !important;}
.topo, .ind, .destaque {margin-bottom: 8px;} .recom {margin: 4px 0 10px;}
section[data-testid="stSidebar"] .st-key-pagina, section[data-testid="stSidebar"] .st-key-pagina [data-testid="stRadioGroup"],
section[data-testid="stSidebar"] .st-key-pagina [data-testid="stRadioGroup"] > div {width: 100% !important;}
section[data-testid="stSidebar"] .st-key-pagina [data-testid="stRadioOption"] {width: 100%; box-sizing: border-box;}
section[data-testid="stSidebar"] .st-key-pagina [data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) {display: none !important;}
section[data-testid="stSidebar"] .st-key-pagina [data-testid="stRadioOption"][data-selected="true"] {background: linear-gradient(90deg, #006C4C, #2E8B57); box-shadow: inset 4px 0 0 #B9F2A8;}
.ind.cinco {grid-template-columns: repeat(5, minmax(0, 1fr));} .ind.cinco .i {flex-direction: column; align-items: flex-start; gap: 8px; padding: 16px;}
.ind.cinco .bola {width: 42px; height: 42px;} .ind.cinco span {min-height: 2.6em;}
@media (max-width: 1100px) {.ind.cinco {grid-template-columns: repeat(2, minmax(0, 1fr));}}
.st-key-bloco_graf, .st-key-bloco_dest {background: #fff; border: 0 !important; border-radius: 20px !important; box-shadow: 0 8px 24px rgba(11,20,16,.06); padding: 20px !important;}
.dq {display: flex; gap: 12px; padding: 12px 0; border-bottom: 1px solid #EEF1EF;}
.dq > div {width: 42px; height: 42px; border-radius: 13px; background: #E7F3E4; display: grid; place-items: center; flex-shrink: 0;}
.dq p {margin: 0; font-size: .87rem; line-height: 1.45;} .dq b {display: block; font-size: .95rem; color: #0B2A20;}
.st-key-bloco_rank, .st-key-bloco_reg, .st-key-bloco_ins {background: #fff; border: 0 !important; border-radius: 20px !important; box-shadow: 0 8px 24px rgba(11,20,16,.06); padding: 20px !important;}
.rola {overflow-x: auto;}
.grande {width: 100%; border-collapse: collapse; font-size: .88rem;} .grande th, .grande td {border: 0 !important; border-bottom: 1px solid #EEF1EF !important; padding: 7px 8px; text-align: right; white-space: nowrap;}
.grande th {background: #EAF3EE; color: #0B5A40; font-size: .72rem; font-weight: 800;} .grande th:nth-child(-n+2), .grande td:nth-child(-n+2) {text-align: left;}
.grande b {display: block; font-size: .9rem;} .grande small {color: #6B7A73; font-size: .7rem;}
.grande i {font-style: normal; font-weight: 800; font-size: .8rem; width: 28px; height: 28px; border-radius: 50%; background: #EEF1EF; display: grid; place-items: center;}
.grande i.m1 {background: #F6C445;} .grande i.m2 {background: #D5DBE0;} .grande i.m3 {background: #E3A36B;}
.grande .pill {background: #E7F3E4; color: #006C4C; font-weight: 800; border-radius: 99px; padding: 3px 11px;}
.grande td.pos {color: #006C4C; font-weight: 700;} .grande td.neg {color: #D64545; font-weight: 700;}
.pilha {display: flex; flex-direction: column; gap: 14px;} .pilha .ind {grid-template-columns: 1fr; margin: 0;}
.ind small {display: block; font-size: .72rem; color: #6B7A73;} .ind .bola svg {stroke: #fff;}
.st-key-bloco_notas, .st-key-bloco_mun, .st-key-bloco_explorar {background: #fff; border: 0 !important; border-radius: 20px !important; box-shadow: 0 8px 24px rgba(11,20,16,.06); padding: 20px !important;}
.st-key-bloco_notas .gauges {grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));} .st-key-bloco_notas .gauge {box-shadow: none; border: 1px solid #EEF1EF;}
.ind .bola .kic {background: transparent !important; width: 26px; height: 26px;} .ind .bola .kic svg {stroke: #fff !important; width: 24px; height: 24px;}
.st-key-bloco_notas .gauges {grid-template-columns: repeat(5, minmax(0, 1fr)) !important; gap: 8px;} .st-key-bloco_notas .gauge .anel {width: 88px; height: 88px;} .st-key-bloco_notas .gauge .anel div {width: 68px; height: 68px; font-size: 1.2rem;} .st-key-bloco_notas .gauge .t {font-size: .68rem;}
.stApp section[data-testid="stSidebar"] div[data-testid="stExpander"] {background: rgba(255,255,255,.04) !important; border: 1px solid rgba(98,181,90,.20) !important; border-radius: 14px !important;}
.stApp section[data-testid="stSidebar"] div[data-testid="stExpander"] details, .stApp section[data-testid="stSidebar"] div[data-testid="stExpander"] summary {background: transparent !important; border: 0 !important;}
section[data-testid="stSidebar"] div[data-testid="stExpander"] summary p {font-weight: 700; color: #fff !important;}
.st-key-pagina, .st-key-pagina [data-testid="stRadio"], .st-key-pagina [data-testid="stRadioGroup"] {width: 100% !important;}
.st-key-pagina [data-testid="stRadioGroup"] {display: flex; flex-direction: row; flex-wrap: wrap; gap: 8px; background: #fff; border-radius: 18px; padding: 8px; box-shadow: 0 8px 24px rgba(11,20,16,.06);}
.st-key-pagina [data-testid="stRadioGroup"] > div {width: auto !important;}
.st-key-pagina [data-testid="stRadioOption"] {margin: 0; padding: 9px 13px; border-radius: 12px; cursor: pointer;}
.st-key-pagina [data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) {display: none !important;}
.st-key-pagina [data-testid="stRadioOption"]:hover {background: #EAF3EE;}
.st-key-pagina [data-testid="stRadioOption"][data-selected="true"] {background: linear-gradient(90deg, #006C4C, #2E8B57);}
.st-key-pagina [data-testid="stRadioOption"] p {font-size: .9rem !important; font-weight: 700; color: #0B2A20;}
.st-key-pagina [data-testid="stRadioOption"][data-selected="true"] p {color: #fff !important;}
/* ocupar a tela toda */
.stApp .block-container, .stApp [data-testid="stMainBlockContainer"] {max-width: 100% !important; padding-left: 1.2rem !important; padding-right: 1.2rem !important;}
/* botões das páginas */
.st-key-menu {background: #fff; border-radius: 18px; padding: 8px; box-shadow: 0 8px 24px rgba(11,20,16,.06);}
.st-key-menu button {border-radius: 12px !important; min-height: 44px; border: 1px solid #DDE3E0 !important; background: #fff !important; white-space: nowrap;}
.st-key-menu button p {font-weight: 700; font-size: .9rem; color: #0B2A20 !important;} .st-key-menu button span {color: #006C4C !important;}
.st-key-menu button:hover {background: #EAF3EE !important; border-color: #62B55A !important;}
.st-key-menu button[kind="primary"] {background: linear-gradient(90deg, #006C4C, #2E8B57) !important; border-color: #006C4C !important;}
.st-key-menu button[kind="primary"] p, .st-key-menu button[kind="primary"] span {color: #fff !important;}
.ind {grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));} .ind .i {min-width: 0;} .ind .i > div:last-child {min-width: 0;}
.ind b {font-size: clamp(1.1rem, 1.6vw, 1.6rem) !important;}
.stApp .hero {padding: 22px 34px !important;} .stApp .hero h1 {font-size: clamp(1.7rem, 2.8vw, 2.6rem) !important; margin-top: 4px;} .stApp .hero p {margin: 6px 0 10px;} .stApp .hero .radar {width: 170px; height: 170px;}
/* ===== Cores: verde vivo, filtros em cartão claro ===== */
.stApp section[data-testid="stSidebar"] {background: radial-gradient(420px 320px at 0% 100%, rgba(185,242,168,.30), transparent 70%), linear-gradient(175deg, #0B7A3B 0%, #046B39 55%, #03502C 100%) !important;}
.marca .selo {background: linear-gradient(135deg, #B9F2A8, #3DBB4F) !important;} .marca span {color: #DDF5D8 !important;}
.stApp section[data-testid="stSidebar"] [class*="st-key-sb_"] {background: #fff !important; border: 0 !important; box-shadow: 0 12px 30px rgba(0,0,0,.18);}
.stApp section[data-testid="stSidebar"] [class*="st-key-sb_"] p, .stApp section[data-testid="stSidebar"] [class*="st-key-sb_"] label,
.stApp section[data-testid="stSidebar"] [class*="st-key-sb_"] [data-testid="stWidgetLabel"] p {color: #0B2A20 !important;}
.stApp section[data-testid="stSidebar"] [class*="st-key-sb_"] .sb-tit {color: #0B7A3B !important; background: #E3F6DE; border-radius: 10px; padding: 6px 8px;}
.stApp section[data-testid="stSidebar"] [class*="st-key-sb_"] .sb-ic {background: #fff;}
.stApp section[data-testid="stSidebar"] [class*="st-key-sb_"] [data-baseweb="select"] > div,
.stApp section[data-testid="stSidebar"] [class*="st-key-sb_"] [data-testid="stSelectbox"] div[role="group"] {background: #F2FAF0 !important; color: #0B2A20 !important; border-color: #CFE6C8 !important;}
.stApp section[data-testid="stSidebar"] [class*="st-key-sb_"] input {background: transparent !important; color: #0B2A20 !important; -webkit-text-fill-color: #0B2A20;}
.stApp section[data-testid="stSidebar"] [class*="st-key-sb_"] [data-testid="stSliderThumbValue"] * {color: #0B7A3B !important;}
.stApp section[data-testid="stSidebar"] [class*="st-key-sb_"] [data-testid="stTooltipIcon"] svg {stroke: #6B7A73 !important; color: #6B7A73 !important;}
.stApp section[data-testid="stSidebar"] div[data-testid="stExpander"] {background: rgba(255,255,255,.12) !important; border-color: rgba(255,255,255,.22) !important;}
.stApp section[data-testid="stSidebar"] div[data-testid="stExpander"] [data-testid="stExpanderDetails"] {background: #05381F; border-radius: 12px;}
.st-key-menu button {border-radius: 999px !important; box-shadow: 0 2px 8px rgba(11,20,16,.07); transition: transform .15s ease;}
.st-key-menu button:hover {transform: translateY(-2px);}
.st-key-menu button[kind="primary"] {background: linear-gradient(90deg, #0B7A3B, #3DBB4F) !important; border-color: #0B7A3B !important;}
.stApp .topo .selo {background: linear-gradient(135deg, #0B7A3B, #3DBB4F);}
.stApp .destaque {background: radial-gradient(400px 200px at 90% 0%, rgba(185,242,168,.35), transparent 70%), linear-gradient(100deg, #046B39, #0B8A42 55%, #3DAA4A);}
.stApp .radar.mini {width: 78px; height: 78px;}
/* cantos mais retos */
.st-key-menu, .st-key-menu button, .stApp .hero, .stApp .topo, .stApp .ind .i, .stApp .destaque, .stApp .recom, .stApp .kpi, .stApp .gauge, .stApp .etapa, .stApp .faixa, .stApp .chip,
.stApp [class*="st-key-bloco_"], .stApp section[data-testid="stSidebar"] [class*="st-key-sb_"], .stApp div[data-testid="stExpander"], .stApp section[data-testid="stSidebar"] div[data-testid="stExpander"],
.stApp .topo .selo, .stApp .marca .selo, .stApp iframe, .stApp .stButton button, .stApp .stDownloadButton button {border-radius: 8px !important;}
.stApp .sb-tit, .stApp .sb-ic, .stApp .concl i, .stApp .dq > div, .stApp .grande .pill, .stApp [data-baseweb="select"] > div, .stApp [data-testid="stSelectbox"] div[role="group"] {border-radius: 6px !important;}
/* botões das páginas: blocos com ícone em cima */
.stApp .st-key-menu {background: transparent !important; box-shadow: none !important; padding: 0 !important; gap: 10px !important;}
.stApp .st-key-menu > div {flex: 1 1 0 !important; min-width: 118px; width: auto !important;}
.stApp .st-key-menu button {height: 92px; width: 100%; padding: 10px 6px !important; white-space: normal; border: 1px solid #E1EAE4 !important; border-bottom: 4px solid #CFE6C8 !important; box-shadow: 0 6px 16px rgba(11,20,16,.07);}
.stApp .st-key-menu button > div, .stApp .st-key-menu button > div > span {display: flex !important; flex-direction: column !important; align-items: center; justify-content: center; gap: 7px; margin: 0 !important;}
.stApp .st-key-menu button [data-testid="stIconMaterial"] {width: 38px; height: 38px; border-radius: 10px; background: #E3F6DE; display: grid !important; place-items: center; font-size: 22px !important; margin: 0 !important; color: #0B7A3B !important;}
.stApp .st-key-menu button p {font-size: .82rem !important; line-height: 1.15; text-align: center; margin: 0;}
.stApp .st-key-menu button:hover {border-bottom-color: #3DBB4F !important; box-shadow: 0 10px 22px rgba(11,122,59,.18);}
.stApp .st-key-menu button[kind="primary"] {background: linear-gradient(160deg, #0B7A3B, #2FA84A) !important; border-color: #0B7A3B !important; border-bottom-color: #B9F2A8 !important; box-shadow: 0 10px 22px rgba(11,122,59,.30);}
.stApp .st-key-menu button[kind="primary"] [data-testid="stIconMaterial"] {background: rgba(255,255,255,.20); color: #fff !important;}
.stApp .st-key-menu button * {white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}
.stApp .st-key-menu button {height: 100px;} .stApp .st-key-menu button [data-testid="stIconMaterial"] {min-width: 38px; flex-shrink: 0; white-space: nowrap !important;}
.stApp .st-key-menu button > div, .stApp .st-key-menu button > div > span, .stApp .st-key-menu button [data-testid="stMarkdownContainer"] {width: 100%;}
.concl p {font-size: .96rem !important; line-height: 1.55;} .concl p b:first-child {display: block; color: #0B2A20; font-size: 1rem;}
.stApp .st-key-menu button p {font-size: .9rem !important; white-space: nowrap !important;} .stApp .st-key-menu button {height: 92px;}
.recom p {font-size: 1rem !important; line-height: 1.55;}
/* botões menores, com o ícone ao lado do nome */
.stApp .st-key-menu {gap: 8px !important;} .stApp .st-key-menu > div {min-width: 112px;}
.stApp .st-key-menu button {height: 46px !important; min-height: 46px; padding: 6px 8px !important; border-bottom-width: 3px !important;}
.stApp .st-key-menu button > div, .stApp .st-key-menu button > div > span {flex-direction: row !important; justify-content: center; align-items: center; gap: 7px !important;}
.stApp .st-key-menu button [data-testid="stMarkdownContainer"] {width: auto !important;}
.stApp .st-key-menu button [data-testid="stIconMaterial"] {width: 26px; min-width: 26px; height: 26px; border-radius: 6px; font-size: 17px !important;}
.stApp .st-key-menu button p {font-size: .86rem !important;}
.stApp .st-key-menu button p {line-height: 26px !important; margin: 0 !important;} .stApp .st-key-menu button [data-testid="stMarkdownContainer"] {margin: 0 !important; height: 26px; display: flex; align-items: center;}
/* lista branca */
[data-testid="stSelectboxVirtualDropdown"] {background:#FFFFFF !important; border:1px solid #CFE3D4 !important; border-radius:6px !important; box-shadow:0 10px 28px rgba(0,40,25,.28) !important;}
[data-testid="stSelectboxVirtualDropdown"] [role="option"] div {color:#0B2A20 !important; font-size:.88rem !important; border-radius:4px !important; white-space:nowrap;}
[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover div[data-item-hl], [data-testid="stSelectboxVirtualDropdown"] [role="option"][data-focused="true"] div[data-item-hl] {background:#E7F3E4 !important;}
[data-testid="stSelectboxVirtualDropdown"] [role="option"][data-selected="true"] div[data-item-hl] {background:#006C4C !important;}
[data-testid="stSelectboxVirtualDropdown"] [role="option"][data-selected="true"] div {color:#FFFFFF !important;}
</style>
""", unsafe_allow_html=True)


def url_do_banco() -> str:
    try:
        return st.secrets["DATABASE_URL"]  # Streamlit Cloud
    except Exception:
        return os.environ["DATABASE_URL"]  # no seu computador: arquivo .env


def ler(sql: str) -> pd.DataFrame:
    """Lê o banco; se a conexão falhar, mostra uma explicação clara em vez do erro técnico e para o app."""
    try:
        return _ler_banco(sql)
    except psycopg.OperationalError as erro:
        texto = str(erro)
        if "tenant" in texto.lower() or "not found" in texto.lower() or "não encontrado" in texto.lower():
            st.error("**Não foi possível conectar ao banco do Supabase.** O servidor de conexões respondeu que o projeto "
                     "não foi encontrado. Isso quase sempre significa que o projeto foi **pausado** (no plano gratuito, "
                     "o Supabase pausa projetos sem uso por alguns dias).")
            st.markdown("**Como resolver:**\n"
                        "1. Entre em [supabase.com/dashboard](https://supabase.com/dashboard) e abra o projeto do Radar.\n"
                        "2. Se aparecer *Project paused*, clique em **Restore project** e espere alguns minutos.\n"
                        "3. Volte aqui e recarregue a página (F5).\n\n"
                        "Se o projeto não estiver pausado, confira em *Connect* se o endereço de conexão (pooler) ainda é o "
                        "mesmo do arquivo `.env`.")
        else:
            st.error("**Não foi possível conectar ao banco.** Verifique a internet e o `DATABASE_URL` no arquivo `.env`, "
                     "depois recarregue a página (F5).")
        with st.expander("Detalhe técnico do erro"):
            st.code(texto)
        st.stop()


@st.cache_data(ttl=600, show_spinner="Lendo o banco...")
def _ler_banco(sql: str) -> pd.DataFrame:
    with psycopg.connect(url_do_banco(), prepare_threshold=None, connect_timeout=20) as con:
        cur = con.execute(sql)
        df = pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])
    for c in df.columns:
        achados = df[c].dropna()
        if df[c].dtype == object and len(achados) and isinstance(achados.iloc[0], Decimal):
            df[c] = df[c].astype(float)
    return df


def inteiro(v) -> str:
    return "—" if pd.isna(v) else f"{v:,.0f}".replace(",", ".")


def decimal(v, casas=1) -> str:
    return "—" if pd.isna(v) else f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def reais_abrev(v) -> str:
    """R$ em formato curto: R$ 6,59 bi, R$ 850,2 mi."""
    if pd.isna(v):
        return "—"
    if abs(v) >= 1e9:
        return f"R$ {decimal(v / 1e9, 2)} bi"
    if abs(v) >= 1e6:
        return f"R$ {decimal(v / 1e6, 1)} mi"
    return f"R$ {inteiro(v)}"


_ICONES_CARD = [  # (palavra no rótulo, desenho do ícone)
    ("elegí", "M20 6 9 17l-5-5"),
    ("favor", "M7 11v9H4v-9zM7 11l4-8a2 2 0 0 1 2 2v4h6a2 2 0 0 1 2 2l-2 7a2 2 0 0 1-2 2H7"),
    ("atenç", "M12 3 2 21h20zM12 10v5M12 18h.01"),
    ("meses", "M4 5h16v16H4zM4 10h16M9 3v4M15 3v4"),
    ("dinamismo", "M3 21h18M5 21V10M10 21V5M15 21v-8M20 21V8"),
    ("saúde", "M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21zM12 7v5M9.5 9.5h5"),
    ("município", "M3 21h18M5 21V10M19 21V10M9 21V10M15 21V10M2 10l10-7 10 7z"),
    ("popula", "M16 19v-1a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v1M9 10a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM22 19v-1a4 4 0 0 0-3-3.9M16 3.1a3.5 3.5 0 0 1 0 6.8"),
    ("cresc", "M3 17l6-6 4 4 8-8M14 7h7v7"),
    ("pib", "M3 21h18M5 21V10M10 21V5M15 21v-8M20 21V8"),
    ("65", "M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21zM12 7v5M9.5 9.5h5"),
    ("posi", "M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0z"),
    ("selic", "M19 5 5 19M7.5 7.5m-2.5 0a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0M16.5 16.5m-2.5 0a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0"),
    ("dólar", "M12 2v20M17 6H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"),
    ("ipca", "M4 5h16v16H4zM4 10h16M9 3v4M15 3v4"),
    ("mediana", "M4 12h16M12 4v16"),
    ("média", "M3 12h4l3-8 4 16 3-8h4"),
    ("maior", "M12 2l3 7h7l-5.5 4.5 2 7.5L12 16.5 5.5 21l2-7.5L2 9h7z"),
    ("acima", "M12 19V5M5 12l7-7 7 7"),
]


def _icone_card(rotulo: str) -> str:
    r = rotulo.lower()
    d = next((d for k, d in _ICONES_CARD if k in r), "M4 4h16v16H4z")
    return (f'<div class="kic"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round"><path d="{d}"/></svg></div>')


def cartoes(itens) -> None:
    """Cartões de indicador com ícone redondo, no padrão do painel. itens: lista de (rótulo, valor, complemento)."""
    cores = ["#006C4C", "#2E8B57", "#C8930F", "#3B6E8F", "#0B5A40"]
    classe = "ind cinco" if len(itens) == 5 else "ind"
    st.markdown(f'<div class="{classe}">' + "".join(
        f'<div class="i" style="--c:{cores[n % 5]}"><div class="bola">{_icone_card(str(r))}</div><div><span>{html.escape(str(r))}</span>'
        f'<b>{html.escape(str(v))}</b>' + (f'<small>{html.escape(str(s))}</small>' if s else "") + "</div></div>"
        for n, (r, v, s) in enumerate(itens)) + "</div>", unsafe_allow_html=True)


def vermelho_negativo(fig, valores):
    """Barras abaixo de zero ficam vermelhas; as outras ficam azuis."""
    fig.update_traces(marker_color=[COR_NEGATIVA if (v is not None and v < 0) else COR_POSITIVA for v in valores])
    return fig


# ---------- dados (só gold) ----------
ranking = ler("""select r.*, i.mesorregiao, i.populacao, i.ano_populacao, i.pib_mil_reais, i.ano_pib,
                        i.pib_per_capita, i.ano_populacao_per_capita, i.crescimento_pop_pct,
                        i.ano_populacao_inicial, i.idosos_pct
                 from gold.ranking_expansao r join gold.indicadores_municipio i using (id_municipio)""")
indicadores = ler("select * from gold.indicadores_municipio order by nome")
pesos = ler("select criterio, peso, descricao from gold.pesos_ranking").set_index("criterio")
macro = ler("select * from gold.contexto_macro order by ano_mes")
macro["ano_mes"] = pd.to_datetime(macro["ano_mes"])

ano_pop = int(indicadores["ano_populacao"].dropna().iloc[0])
ano_pop_ini = int(indicadores["ano_populacao_inicial"].dropna().iloc[0])
ano_pib = int(indicadores["ano_pib"].dropna().iloc[0])
ano_pc = int(indicadores["ano_populacao_per_capita"].dropna().iloc[0])

# ---------- barra lateral: cenário, pesos, filtros e classificação ----------
def _no_passo(valor, minimo, maximo, passo):
    """Encaixa o último dado da gold no passo do controle deslizante."""
    return round(min(max(round(valor / passo) * passo, minimo), maximo), 2)

def _ultimo(coluna, padrao):
    serie = macro[coluna].dropna()
    return float(serie.iloc[-1]) if len(serie) else padrao

_ICONES_SB = {
    "macro": "M3 17l6-6 4 4 8-8M14 7h7v7",
    "pesos": "M12 3v18M5 7h14M7 7l-3 7h6zM17 7l-3 7h6z",
    "filtros": "M3 5h18l-7 8v6l-4 2v-8z",
    "mapa": "M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14",
}


PAGINAS = {"Síntese executiva": ":material/dashboard:", "Cenário macroeconômico": ":material/monitoring:",
           "Atratividade territorial": ":material/map:", "Ranking municipal": ":material/leaderboard:",
           "Município": ":material/location_city:", "Explorar os dados": ":material/search:", "Metodologia": ":material/menu_book:"}
st.sidebar.markdown('<div class="marca"><div class="selo"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#0B1410" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21zM12 7v5M9.5 9.5h5"/></svg></div>'
                    '<div><b>Radar de Expansão</b><span>PharmaGeo BI · Brasil</span></div></div>', unsafe_allow_html=True)
if st.session_state.get("pagina") not in PAGINAS:
    st.session_state["pagina"] = next(iter(PAGINAS))

def _abrir(nome):
    st.session_state["pagina"] = nome

pagina = st.session_state["pagina"]
slot_filtros = st.sidebar.container()

def _grupo(chave, titulo, subtitulo=None):
    """Bloco (cartão) da barra lateral com ícone, título e explicação curta."""
    if chave != "filtros":
        caixa = st.sidebar.expander(titulo)
        if subtitulo:
            caixa.markdown(f'<div class="sb-sub">{subtitulo}</div>', unsafe_allow_html=True)
        return caixa
    caixa = slot_filtros.container(border=True, key=f"sb_{chave}")
    icone = (f'<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="#62B55A" stroke-width="2" '
             f'stroke-linecap="round" stroke-linejoin="round"><path d="{_ICONES_SB[chave]}"/></svg>')
    caixa.markdown(f'<div class="sb-tit"><span class="sb-ic">{icone}</span>{titulo}</div>'
                   + (f'<div class="sb-sub">{subtitulo}</div>' if subtitulo else ""), unsafe_allow_html=True)
    return caixa

g = _grupo("macro", "Cenário macroeconômico", "Começa no último dado da gold. Mova para simular.")
selic_sim = g.slider("Selic – meta (ao ano)", 8.0, 18.0, _no_passo(_ultimo("selic_meta_media", 13.75), 8, 18, 0.25), 0.25, format="%.2f%%")
dolar_sim = g.slider("Dólar – venda", 4.5, 6.8, _no_passo(_ultimo("dolar_venda_medio", 5.61), 4.5, 6.8, 0.05), 0.05, format="R$ %.2f")
ipca_sim = g.slider("IPCA mensal", 0.0, 1.5, _no_passo(_ultimo("ipca_variacao_pct", 0.14), 0, 1.5, 0.02), 0.02, format="%.2f%%")
_ipca_ano = ((1 + ipca_sim / 100) ** 12 - 1) * 100
g.markdown(f'<div class="sb-info"><span title="Taxa Mínima de Atratividade: retorno mínimo exigido para investir (Selic + 4,5 p.p.)">TMA (Taxa Mínima de Atratividade) <b>{decimal(selic_sim + 4.5, 2)}%</b></span>'
           f'<span>IPCA anualizado <b>{decimal(_ipca_ano, 2)}%</b></span></div>', unsafe_allow_html=True)

g = _grupo("pesos", "Pesos do ranking", "O ranking é recalculado na hora.")
w_pop = g.slider("Tamanho do mercado (população)", 0, 100, int(pesos.loc["populacao", "peso"]), format="%d%%")
w_pc = g.slider("Poder de compra (PIB per capita)", 0, 100, int(pesos.loc["pib_per_capita", "peso"]), format="%d%%")
w_cr = g.slider(f"Crescimento da população ({ano_pop_ini}–{ano_pop})", 0, 100, int(pesos.loc["crescimento_pop", "peso"]), format="%d%%")
w_pib = g.slider("Dinamismo econômico (PIB total)", 0, 100, int(pesos.loc["pib_total", "peso"]), format="%d%%")
w_id = g.slider("Perfil de saúde (65+ anos)", 0, 100, int(pesos.loc["idosos", "peso"]), format="%d%%")
_soma = w_pop + w_pc + w_cr + w_pib + w_id
g.markdown(f'<div class="sb-info"><span>Soma dos pesos <b>{_soma}%</b></span>'
           + ('<span class="ok">✓ 100%</span>' if _soma == 100 else '<span class="aviso">normalizado para 100%</span>') + "</div>",
           unsafe_allow_html=True)

g = _grupo("filtros", "Filtros")
if "id_uf" in indicadores.columns and "regiao" in indicadores.columns and indicadores["id_uf"].notna().any():
    _ordem_reg = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
    _regs_br = [r for r in _ordem_reg if r in set(indicadores["regiao"].dropna())]
    _TODAS = "Todas as regiões"
    _regs_br = [_TODAS] + _regs_br
    _reg_br = g.selectbox("Região do Brasil", _regs_br, index=_regs_br.index("Nordeste") if "Nordeste" in _regs_br else 0,
                          help="Escolha a região do país; o filtro abaixo mostra só os estados dela. Com \"Todas as regiões\" você pode comparar estados de regiões diferentes.")
    _base_ufs = indicadores if _reg_br == _TODAS else indicadores.loc[indicadores["regiao"] == _reg_br]
    _ufs = _base_ufs[["id_uf", "estado", "uf"]].dropna().drop_duplicates().sort_values("estado")
    _lista_ufs = _ufs["estado"].tolist()
    _padrao_uf = ["Ceará"] if "Ceará" in _lista_ufs else _lista_ufs[:1]
    _sel = g.multiselect("Estado", _lista_ufs, default=_padrao_uf,
                         help="Escolha um ou mais estados para compará-los. As notas têm a mesma escala para o Brasil inteiro, então a comparação é justa.")
    if not _sel:
        _sel = _padrao_uf
        g.caption("Escolha ao menos um estado. Mostrando " + ", ".join(_sel) + ".")
    _sel_ufs = _ufs[_ufs["estado"].isin(_sel)]
    _ids_uf = [int(x) for x in _sel_ufs["id_uf"]]
    _id_uf = _ids_uf[0] if len(_ids_uf) == 1 else 0  # 0 = vários estados
    _uf_nome = _sel_ufs["estado"].iloc[0] if len(_ids_uf) == 1 else ", ".join(_sel_ufs["uf"])
    _ref_br = referencia_nacional(indicadores)  # escala nacional das notas (antes de filtrar os estados)
    indicadores = indicadores[indicadores["id_uf"].isin(_ids_uf)].reset_index(drop=True)
    if len(_ids_uf) > 1:  # com mais de um estado, a sigla evita confundir cidades de mesmo nome
        indicadores["nome"] = indicadores["nome"] + " (" + indicadores["uf"] + ")"
    _nome_por_id = dict(zip(indicadores["id_municipio"], indicadores["nome"]))
    ranking = ranking[ranking["id_municipio"].isin(indicadores["id_municipio"])].reset_index(drop=True)
    ranking["nome"] = ranking["id_municipio"].map(_nome_por_id)
else:  # gold antiga (só Ceará)
    _uf_nome, _id_uf, _ref_br, _ids_uf, _nome_por_id = "Ceará", 23, None, [23], {}
    g.selectbox("Estado", ["Ceará"], help="A gold ainda não tem os outros estados: rode a ingestão do Brasil.")
_em_uf, _de_uf = preposicao_uf(_uf_nome)
_tem_ce = 23 in _ids_uf
_txt_rm = "na Região Metropolitana de Fortaleza" if _id_uf == 23 else "em mesorregiões metropolitanas"
_perto_cap = "perto de Fortaleza" if _id_uf == 23 else "em mesorregiões metropolitanas"
_regiao = g.selectbox(f"Mesorregião {_de_uf}", ["Todas as regiões"] + sorted(ranking["mesorregiao"].dropna().unique()),
                     help="Filtra a Síntese e o Ranking. A posição continua sendo a do ranking geral.")
regioes = [] if _regiao == "Todas as regiões" else [_regiao]
so_medias = g.checkbox("Só cidades médias", value=True, help="População entre 50 mil e 500 mil habitantes (estimativa mais recente).")
so_acima = g.checkbox("Só acima da mediana em PIB per capita", value=True, help=f"PIB per capita maior que a mediana dos municípios {_de_uf}.")
_opcoes_qtd = [5, 10, 20, 50, max(len(ranking), 51)]
qtd = g.select_slider("Quantas cidades mostrar", options=_opcoes_qtd, value=10,
                      format_func=lambda v: "Todas" if v >= len(ranking) else str(v))

g = _grupo("mapa", "Classificação no mapa", "Pelo IAT (Índice de Atratividade Territorial, 0 a 100). Abaixo do limite de Atenção, o município é Desfavorável e fica em branco.")
_c1, _c2 = g.columns(2)
lim_fav = _c1.number_input("Favorável ≥", 1, 100, 55, help="IAT = Índice de Atratividade Territorial, de 0 a 100.")
lim_att = _c2.number_input("Atenção ≥", 0, 99, 40)
ajuste_macro = g.toggle("Ajuste macroeconômico", value=False,
    help="Com Selic ≥ 13% e dólar ≥ R$ 5,50, os limites sobem +4 (Favorável) e +8 (Atenção); com só uma condição, sobem a metade.")
if lim_att >= lim_fav:
    g.warning("Atenção precisa ser menor que Favorável; o painel ajusta automaticamente.")

def painel(nome: str, altura: int) -> None:
    """Mostra um painel do PharmaGeo BI com os dados da gold e os parâmetros da barra lateral."""
    components.html(montar_html(
        indicadores, macro,
        pesos={"pop": w_pop, "ppc": w_pc, "cres": w_cr, "pib": w_pib, "idosos": w_id},
        filtros={"porte": so_medias, "mediana": so_acima, "topn": "all" if qtd >= len(ranking) else str(qtd)},
        geo=malha, painel=nome, uf_id=_id_uf, uf_nome=_uf_nome, ref=_ref_br,
        cenario={"selic": selic_sim, "dolar": dolar_sim, "ipca": ipca_sim},
        limites={"fav": int(lim_fav), "att": int(min(lim_att, lim_fav - 1)), "ajuste": ajuste_macro}),
        height=altura, scrolling=True)

soma = w_pop + w_pc + w_cr + w_pib + w_id

_SUB = {"Síntese executiva": f"Panorama estratégico dos municípios {_de_uf}",
        "Cenário macroeconômico": "O momento favorece investir?",
        "Atratividade territorial": "Onde estão os municípios mais atrativos",
        "Ranking municipal": "Municípios ordenados pelos cinco critérios",
        "Município": "Os números de cada cidade",
        "Explorar os dados": "Consulte e baixe os dados",
        "Metodologia": "Como a nota é calculada e de onde vêm os dados"}
_MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
_ult = macro["ano_mes"].max()

def _ico(caminho, cor="#fff", tam=26):
    return (f'<svg viewBox="0 0 24 24" width="{tam}" height="{tam}" fill="none" stroke="{cor}" stroke-width="1.9" '
            f'stroke-linecap="round" stroke-linejoin="round"><path d="{caminho}"/></svg>')

_I_GRAF = "M4 20V11M10 20V5M16 20v-7M22 20H2"
_I_CIDADE = "M3 21h18M5 21V10M19 21V10M9 21V10M15 21V10M2 10l10-7 10 7z"
_I_PESSOAS = "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM2 21c0-4 3-6 7-6s7 2 7 6M17 4a4 4 0 0 1 0 7M22 21c0-3-1.5-5-4-5.700"
_I_DINHEIRO = "M12 2v20M17 6H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"
_I_ESTRELA = "M12 3l2.700 5.600 6.100.900-4.400 4.300 1 6.100-5.400-2.900-5.400 2.900 1-6.100-4.400-4.300 6.100-.900z"
_I_TACA = "M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0zM17 5h3v2a3 3 0 0 1-3 3M7 5H4v2a3 3 0 0 0 3 3"
_I_IDEIA = "M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.500c.700.700 1 1.500 1 2.500h6c0-1 .300-1.800 1-2.500A6 6 0 0 0 12 3z"

_ICONE_PAGINA = {"Síntese executiva": _I_GRAF, "Ranking municipal": _I_TACA, "Município": _I_CIDADE, "Metodologia": _I_IDEIA}
_RADAR_MINI = '''<svg class="radar mini" viewBox="0 0 220 220" aria-hidden="true">  <defs>    <radialGradient id="rfundo2" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#0B5A40"/><stop offset="100%" stop-color="#022E21"/></radialGradient>    <linearGradient id="rvarre2" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#62B55A" stop-opacity="0"/><stop offset="100%" stop-color="#62B55A" stop-opacity=".75"/></linearGradient>  </defs>  <circle cx="110" cy="110" r="104" fill="url(#rfundo2)" stroke="#62B55A" stroke-opacity=".7" stroke-width="1.5"/>  <g fill="none" stroke="#62B55A" stroke-opacity=".35" stroke-width="1">    <circle cx="110" cy="110" r="80"/><circle cx="110" cy="110" r="56"/><circle cx="110" cy="110" r="32"/>    <path d="M110 6V214M6 110H214M36.5 36.5L183.5 183.5M183.5 36.5L36.5 183.5" stroke-opacity=".18"/>  </g>  <g fill="#62B55A" fill-opacity=".55" font-size="7" font-family="'Plus Jakarta Sans', sans-serif" text-anchor="middle">    <text x="110" y="16">N</text><text x="110" y="210">S</text><text x="206" y="113">L</text><text x="14" y="113">O</text>  </g>  <g class="varre"><path d="M110 110 L110 6 A104 104 0 0 1 183.5 36.5 Z" fill="url(#rvarre2)"/><line x1="110" y1="110" x2="183.5" y2="36.5" stroke="#9BE08F" stroke-width="1.5"/></g>  <g fill="#B9F2A8">    <circle class="blip b1" cx="146" cy="66" r="3.2"/><circle class="blip b2" cx="72" cy="88" r="2.6"/>    <circle class="blip b3" cx="134" cy="150" r="3"/><circle class="blip b4" cx="88" cy="160" r="2.4"/><circle class="blip b5" cx="166" cy="118" r="2.6"/>  </g>  <circle cx="110" cy="110" r="3" fill="#B9F2A8"/></svg>'''

_chip_fort = '<span class="chip">Sem Fortaleza: a rede já está lá</span>' if _tem_ce else ''
if pagina == "Síntese executiva":
    st.markdown(f"""
<div class="hero"><div class="texto">
  <div class="kicker">Relatório de inteligência · Varejo farmacêutico</div>
  <h1>Radar de Expansão <b>· PharmaGeo BI</b></h1>
  <p>Onde abrir as próximas farmácias {_em_uf}, e se agora é uma boa hora para investir.</p>
  <span class="chip">{len(ranking)} cidades comparadas</span>
  <span class="chip">Dados do IBGE e do Banco Central</span>
  {_chip_fort}
  <div class="credito">Foto de fundo: Unsplash</div>
</div>
<svg class="radar" viewBox="0 0 220 220" aria-hidden="true">  <defs>    <radialGradient id="rfundo" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#0B5A40"/><stop offset="100%" stop-color="#022E21"/></radialGradient>    <linearGradient id="rvarre" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#62B55A" stop-opacity="0"/><stop offset="100%" stop-color="#62B55A" stop-opacity=".75"/></linearGradient>  </defs>  <circle cx="110" cy="110" r="104" fill="url(#rfundo)" stroke="#62B55A" stroke-opacity=".7" stroke-width="1.5"/>  <g fill="none" stroke="#62B55A" stroke-opacity=".35" stroke-width="1">    <circle cx="110" cy="110" r="80"/><circle cx="110" cy="110" r="56"/><circle cx="110" cy="110" r="32"/>    <path d="M110 6V214M6 110H214M36.5 36.5L183.5 183.5M183.5 36.5L36.5 183.5" stroke-opacity=".18"/>  </g>  <g fill="#62B55A" fill-opacity=".55" font-size="7" font-family="'Plus Jakarta Sans', sans-serif" text-anchor="middle">    <text x="110" y="16">N</text><text x="110" y="210">S</text><text x="206" y="113">L</text><text x="14" y="113">O</text>  </g>  <g class="varre"><path d="M110 110 L110 6 A104 104 0 0 1 183.5 36.5 Z" fill="url(#rvarre)"/><line x1="110" y1="110" x2="183.5" y2="36.5" stroke="#9BE08F" stroke-width="1.5"/></g>  <g fill="#B9F2A8">    <circle class="blip b1" cx="146" cy="66" r="3.2"/><circle class="blip b2" cx="72" cy="88" r="2.6"/>    <circle class="blip b3" cx="134" cy="150" r="3"/><circle class="blip b4" cx="88" cy="160" r="2.4"/><circle class="blip b5" cx="166" cy="118" r="2.6"/>  </g>  <circle cx="110" cy="110" r="3" fill="#B9F2A8"/></svg>
</div>
""", unsafe_allow_html=True)
else:
    st.markdown(f'<div class="topo"><div class="selo">{_ico(_ICONE_PAGINA.get(pagina, _I_GRAF))}</div><div class="t"><h1>{pagina}</h1><p>{_SUB[pagina]}</p></div>'
                f'<div class="data">Indicadores econômicos até <b>{_MESES[_ult.month - 1]}/{_ult.year}</b></div>' + _RADAR_MINI + '</div>', unsafe_allow_html=True)

# botões das páginas, logo abaixo do título
with st.container(horizontal=True, key="menu", gap="small"):
    for _nome, _icone in PAGINAS.items():
        _curto = {"Síntese executiva": "Início", "Cenário macroeconômico": "Economia", "Atratividade territorial": "Mapa",
                  "Ranking municipal": "Ranking", "Município": "Cidade", "Explorar os dados": "Dados", "Metodologia": "Método"}[_nome]
        st.button(_curto, key=f"ir_{_nome}", icon=_icone, on_click=_abrir, args=(_nome,),
                  type="primary" if _nome == pagina else "secondary", width="stretch")

def _ir_para_ranking():
    st.session_state["pagina"] = "Ranking municipal"

def _momento():
    """Mesma regra de risco usada no relatório: Selic, dólar e IPCA anualizado."""
    risco = (2 if selic_sim >= 12 else 1 if selic_sim >= 9 else 0) + (2 if dolar_sim >= 5.6 else 1 if dolar_sim >= 5.0 else 0) + (1 if _ipca_ano > 4.5 else 0)
    return "desfavorável" if risco >= 4 else "de atenção" if risco >= 2 else "favorável"

def cenario_cartoes():
    """Cartões, gráfico histórico, destaques e recomendação do cenário macroeconômico."""
    ipca = macro.dropna(subset=["ipca_variacao_pct"])
    ipca12 = ((1 + ipca["ipca_variacao_pct"].astype(float).tail(12) / 100).prod() - 1) * 100
    ate_ipca = ipca["ano_mes"].iloc[-1].strftime("%m/%Y")
    cards = [(_I_GRAF, "#006C4C", "Selic (ao ano)", f"{decimal(selic_sim, 2)}%"),
             (_I_DINHEIRO, "#2E8B57", "Dólar (venda)", f"R$ {decimal(dolar_sim, 2)}"),
             (_I_ESTRELA, "#C8930F", "IPCA do mês", f"{decimal(ipca_sim, 2)}%"),
             (_I_GRAF, "#3B6E8F", f"IPCA 12 meses (até {ate_ipca})", f"{decimal(ipca12, 1)}%"),
             (_I_TACA, "#0B5A40", "Retorno mínimo da loja", f"{decimal(selic_sim + 4.5, 2)}%")]
    st.markdown('<div class="ind cinco">' + "".join(
        f'<div class="i" style="--c:{c}"><div class="bola">{_ico(ic)}</div><div><span>{t}</span><b>{v}</b></div></div>'
        for ic, c, t, v in cards) + "</div>", unsafe_allow_html=True)

    def _mudou(coluna, casas, antes="", depois=""):
        serie = macro.dropna(subset=[coluna])
        hoje, ano = float(serie[coluna].iloc[-1]), float(serie[coluna].iloc[-13])
        sentido = "subiu" if hoje > ano else "caiu" if hoje < ano else "ficou igual"
        return f"Em 12 meses {sentido}: de {antes}{decimal(ano, casas)}{depois} para {antes}{decimal(hoje, casas)}{depois}."

    esq, dir_ = st.columns([1.5, 1], gap="medium")
    with esq:
        with st.container(border=True, key="bloco_graf", height="stretch"):
            st.markdown(f'<div class="bt">{_ico(_I_GRAF, "#006C4C", 20)} Série histórica</div>', unsafe_allow_html=True)
            opcoes = {"Selic (%)": ("selic_meta_media", "%{y:.2f}%"), "Dólar (R$)": ("dolar_venda_medio", "R$ %{y:.2f}"),
                      "IPCA do mês (%)": ("ipca_variacao_pct", "%{y:.2f}%")}
            escolha = st.segmented_control("Indicador", list(opcoes), default="Selic (%)", key="serie_topo", label_visibility="collapsed") or "Selic (%)"
            coluna, fmt = opcoes[escolha]
            serie = macro.dropna(subset=[coluna])
            fig = px.line(serie, x="ano_mes", y=coluna, labels={"ano_mes": "", coluna: ""})
            fig.update_traces(line=dict(color="#006C4C", width=3), fill="tozeroy", fillcolor="rgba(98,181,90,.14)",
                              hovertemplate="%{x|%m/%Y}: " + fmt + "<extra></extra>")
            fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10), yaxis=dict(gridcolor="#EEF1EF"))
            st.plotly_chart(fig, use_container_width=True)
    with dir_:
        with st.container(border=True, key="bloco_dest", height="stretch"):
            itens = [(_I_GRAF, "Juros (Selic)", _mudou("selic_meta_media", 2, depois="%") + " Juros altos encarecem abrir uma loja."),
                     (_I_DINHEIRO, "Dólar", _mudou("dolar_venda_medio", 2, antes="R$ ") + " Pesa em equipamentos e importados."),
                     (_I_ESTRELA, "Inflação (IPCA)", f"Acumulada em 12 meses: {decimal(ipca12, 1)}%. " + ("Acima do teto da meta (4,5%)." if ipca12 > 4.5 else "Dentro do limite da meta (4,5%)."))]
            st.markdown(f'<div class="bt">{_ico(_I_IDEIA, "#C8930F", 20)} Principais destaques</div>'
                        + "".join(f'<div class="dq"><div>{_ico(ic, "#006C4C", 20)}</div><p><b>{t}</b>{x}</p></div>' for ic, t, x in itens), unsafe_allow_html=True)

    momento = _momento()
    conselho = {"favorável": "Momento bom para abrir lojas: avance nas cidades do topo do ranking.",
                "de atenção": "Expandir aos poucos: comece pelas cidades mais bem colocadas e confira o caixa a cada abertura.",
                "desfavorável": "Ter cautela: abrir somente onde o retorno esperado superar o mínimo exigido, uma loja de cada vez."}[momento]
    st.markdown(f'<div class="recom"><div class="bola">{_ico(_I_IDEIA, "#8A6A12", 28)}</div><div><b>Recomendação estratégica: cenário {momento}</b><p>{conselho}</p></div></div>',
                unsafe_allow_html=True)

def ranking_cartoes(todos, top):
    """Top 10, indicadores ao lado, comparação entre regiões e destaques."""
    esq, dir_ = st.columns([2.6, 1], gap="medium")
    with esq:
        linhas = "".join(
            f'<tr><td><i class="m{int(l["pos"])}">{int(l["pos"])}</i></td><td><b>{html.escape(str(l["nome"]))}</b><small>{html.escape(str(l["mesorregiao"]))}</small></td>'
            f'<td><span class="pill">{decimal(l["nota"], 1)}</span></td><td>R$ {inteiro(l["pib_per_capita"])}</td>'
            f'<td class="{"neg" if l["crescimento_pop_pct"] < 0 else "pos"}">{decimal(l["crescimento_pop_pct"], 1)}%</td><td>{inteiro(l["populacao"])}</td></tr>'
            for _, l in top.iterrows())
        with st.container(border=True, key="bloco_rank", height="stretch"):
            st.markdown(f'<div class="bt">{_ico(_I_TACA, "#C8930F", 20)} Top {len(top)} municípios</div><div class="rola"><table class="grande"><thead><tr><th>Posição</th><th>Município</th>'
                        f'<th>Índice</th><th>PIB per capita</th><th>Cresc. pop.</th><th>População</th></tr></thead><tbody>{linhas}</tbody></table></div>', unsafe_allow_html=True)
    with dir_:
        cards = [(_I_GRAF, "#006C4C", f"Índice médio do top {len(top)}", decimal(top["nota"].mean(), 1)),
                 (_I_DINHEIRO, "#C8930F", f"PIB per capita médio", f'R$ {inteiro(top["pib_per_capita"].mean())}'),
                 (_I_PESSOAS, "#2E8B57", f"População somada", f'{decimal(top["populacao"].sum() / 1e6, 2)} mi')]
        st.markdown('<div class="pilha">' + "".join(
            f'<div class="ind"><div class="i" style="--c:{c}"><div class="bola">{_ico(ic)}</div><div><span>{t}</span><b>{v}</b></div></div></div>'
            for ic, c, t, v in cards) + "</div>", unsafe_allow_html=True)

    esq, dir_ = st.columns([1.5, 1], gap="medium")
    with esq:
        with st.container(border=True, key="bloco_reg", height="stretch"):
            st.markdown(f'<div class="bt">{_ico(_I_GRAF, "#006C4C", 20)} Comparativo entre regiões (índice médio)</div>', unsafe_allow_html=True)
            reg = todos.groupby("mesorregiao", as_index=False)["nota"].mean().sort_values("nota")
            media = float(todos["nota"].mean())
            fig = px.bar(reg, x="nota", y="mesorregiao", orientation="h", labels={"nota": "", "mesorregiao": ""})
            fig.update_traces(marker_color="#2E8B57", texttemplate="%{x:.1f}", textposition="outside", cliponaxis=False,
                              hovertemplate="%{y}: %{x:.1f}<extra></extra>")
            fig.add_vline(x=media, line_dash="dash", line_color="#C8930F")
            fig.update_layout(height=320, margin=dict(l=10, r=40, t=10, b=10), xaxis=dict(visible=False, range=[0, float(reg["nota"].max()) * 1.15]))
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"Média de todos os municípios do ranking {_em_uf}: {decimal(media, 1)} (linha tracejada).")
    with dir_:
        with st.container(border=True, key="bloco_ins", height="stretch"):
            lider = top.iloc[0]
            pop_ce = indicadores["populacao"].sum()
            itens = [(_I_TACA, "Líder", f'{html.escape(str(lider["nome"]))} está na frente, com {decimal(lider["nota"], 1)} pontos.'),
                     (_I_DINHEIRO, "Poder de compra", f'O PIB per capita médio do top {len(top)} é R$ {inteiro(top["pib_per_capita"].mean())}; a mediana {_de_uf} é R$ {inteiro(indicadores["pib_per_capita"].median())}.'),
                     (_I_PESSOAS, "Mercado", f'Juntas, essas cidades têm {decimal(100 * top["populacao"].sum() / pop_ce, 1)}% da população {_de_uf}.'),
                     (_I_CIDADE, "Localização", f'{int(top["mesorregiao"].str.contains("Metropolitana").sum())} das {len(top)} ficam {_txt_rm}.')]
            st.markdown(f'<div class="bt">{_ico(_I_IDEIA, "#C8930F", 20)} Principais destaques</div>'
                        + "".join(f'<div class="dq"><div>{_ico(ic, "#006C4C", 20)}</div><p><b>{t}</b>{x}</p></div>' for ic, t, x in itens), unsafe_allow_html=True)

def destaques(itens, titulo="Principais destaques"):
    """Lista de destaques: (ícone, título, texto)."""
    st.markdown(f'<div class="bt">{_ico(_I_IDEIA, "#C8930F", 20)} {titulo}</div>'
                + "".join(f'<div class="dq"><div>{_ico(ic, "#006C4C", 20)}</div><p><b>{t}</b>{x}</p></div>' for ic, t, x in itens), unsafe_allow_html=True)

def recomendacao(texto, titulo="Recomendação estratégica"):
    st.markdown(f'<div class="recom"><div class="bola">{_ico(_I_IDEIA, "#8A6A12", 28)}</div><div><b>{titulo}</b><p>{texto}</p></div></div>', unsafe_allow_html=True)

def sintese():
    """Tela principal: indicadores, destaque, conclusões, top 5 e recomendação."""
    if soma == 0:
        st.error("Coloque peso maior que zero em pelo menos um critério.")
        return
    rk = ranking.copy()
    rk["nota"] = (w_pop * rk["nota_populacao"] + w_pc * rk["nota_pib_per_capita"] + w_cr * rk["nota_crescimento"]
                  + w_pib * rk["nota_pib_total"] + w_id * rk["nota_idosos"]) / soma
    mediana = rk["pib_per_capita"].median()
    if regioes:
        rk = rk[rk["mesorregiao"].isin(regioes)]
    if so_medias:
        rk = rk[(rk["populacao"] >= 50_000) & (rk["populacao"] <= 500_000)]
    if so_acima:
        rk = rk[rk["pib_per_capita"] > mediana]
    rk = rk.sort_values(["nota", "nome"], ascending=[False, True], kind="mergesort").reset_index(drop=True)
    if rk.empty:
        st.warning("Nenhum município passa nos filtros escolhidos.")
        return
    top = rk.head(5)

    momento = _momento()
    nivel = (((selic_sim >= 13) + (dolar_sim >= 5.5)) / 2) if ajuste_macro else 0
    fav = min(100, int(lim_fav) + round(4 * nivel))
    n_fav = int((rk["nota"] >= fav).sum())

    cards = [(_I_CIDADE, "#006C4C", "Cidades analisadas", inteiro(len(indicadores))),
             (_I_PESSOAS, "#2E8B57", f"Moradores {_em_uf}", f'{decimal(indicadores["populacao"].sum() / 1e6, 1)} milhões'),
             (_I_DINHEIRO, "#C8930F", f"PIB por habitante (top {len(top)})", f'R$ {inteiro(top["pib_per_capita"].mean())}'),
             (_I_ESTRELA, "#0B5A40", "Melhor nota (de 0 a 100)", decimal(top.iloc[0]["nota"], 1))]
    st.markdown('<div class="ind">' + "".join(
        f'<div class="i" style="--c:{c}"><div class="bola">{_ico(ic)}</div><div><span>{t}</span><b>{v}</b></div></div>'
        for ic, c, t, v in cards) + "</div>", unsafe_allow_html=True)

    outros = " e ".join(f'<b>{html.escape(l["nome"])}</b> ({decimal(l["nota"], 1)})' for _, l in top.iloc[1:3].iterrows())
    st.markdown(f'<div class="destaque"><div class="taca">{_ico(_I_TACA, "#8A6A12", 46)}</div><div class="p"><span>Cidade em 1º lugar no ranking</span>'
                f'<b>{html.escape(top.iloc[0]["nome"])}</b><small>Nota: <strong>{decimal(top.iloc[0]["nota"], 1)}</strong></small></div>'
                + (f'<div class="o"><span>Logo atrás</span><p>{outros}</p></div>' if outros else "") + "</div>", unsafe_allow_html=True)

    n_rm = int(top["mesorregiao"].str.contains("Metropolitana").sum())
    concl = [("Quem lidera", f'{html.escape(top.iloc[0]["nome"])} tem a melhor nota: {decimal(top.iloc[0]["nota"], 1)} de 100.'),
             ("Tamanho do mercado", f'As {len(top)} primeiras cidades somam {inteiro(top["populacao"].sum())} moradores. {n_rm} delas ficam {_perto_cap}.'),
             ("Momento da economia", f'Cenário {momento}. Os juros (Selic) estão em {decimal(selic_sim, 2)}% ao ano, então uma loja nova precisa render mais que {decimal(selic_sim + 4.5, 2)}%.'),
             ("Força das notas", f'{n_fav} cidade(s) chegam à nota de Favorável ({fav}).' if n_fav else
              f'Nenhuma cidade chega à nota {fav} (Favorável). Use o ranking para decidir a ordem das visitas.'),
             ("O que falta olhar", "O ranking não conta as farmácias que já existem nem a renda das famílias. Confira isso no local.")]
    esq, dir_ = st.columns([1.1, 1], gap="medium")
    with esq:
        with st.container(border=True, key="bloco_concl", height="stretch"):
            st.markdown(f'<div class="bt">{_ico(_I_ESTRELA, "#C8930F", 20)} Principais conclusões</div>'
                        + "".join(f'<div class="concl"><i>{n:02d}</i><p><b>{t}</b>{x}</p></div>' for n, (t, x) in enumerate(concl, 1)), unsafe_allow_html=True)
    with dir_:
        with st.container(border=True, key="bloco_top", height="stretch"):
            st.markdown(f'<div class="bt">{_ico(_I_TACA, "#C8930F", 20)} Ranking municipal</div><table class="mini"><thead><tr><th>#</th><th>Município</th><th>Nota</th></tr></thead><tbody>'
                        + "".join(f'<tr><td><i class="m{n}">{n}</i></td><td><b>{html.escape(l["nome"])}</b><small>{html.escape(str(l["mesorregiao"]))}</small></td><td>{decimal(l["nota"], 1)}</td></tr>'
                                  for n, (_, l) in enumerate(top.iterrows(), 1)) + "</tbody></table>", unsafe_allow_html=True)
            st.button("Ver ranking completo", icon=":material/arrow_forward:", on_click=_ir_para_ranking, key="ver_ranking")

    st.markdown(f'<div class="recom"><div class="bola">{_ico(_I_IDEIA, "#8A6A12", 28)}</div><div><b>O que fazer agora</b>'
                f'<p>Comece visitando <b>{html.escape(top["nome"].iloc[0])}</b>{"".join(f", <b>{html.escape(n)}</b>" for n in top["nome"].iloc[1:3])}. '
                f'Antes de abrir, veja quantas farmácias já existem e como é a renda de quem mora lá.</p></div></div>',
                unsafe_allow_html=True)

malha = buscar_malhas(_ids_uf)  # API de malhas do IBGE (guardada em cache por 7 dias)

# ---------- síntese executiva e atratividade territorial (PharmaGeo BI) ----------
if pagina == "Síntese executiva":
    sintese()
    with st.expander("Ver o relatório completo (perfil da expansão e veredito)"):
        painel("sintese", 1250)
if pagina == "Atratividade territorial":
    if soma > 0:
        at = ranking.copy()
        at["nota"] = (w_pop * at["nota_populacao"] + w_pc * at["nota_pib_per_capita"] + w_cr * at["nota_crescimento"]
                      + w_pib * at["nota_pib_total"] + w_id * at["nota_idosos"]) / soma
        mediana_at = at["pib_per_capita"].median()
        if so_medias:
            at = at[(at["populacao"] >= 50_000) & (at["populacao"] <= 500_000)]
        if so_acima:
            at = at[at["pib_per_capita"] > mediana_at]
        if len(at):
            nivel = (((selic_sim >= 13) + (dolar_sim >= 5.5)) / 2) if ajuste_macro else 0
            fav = min(100, int(lim_fav) + round(4 * nivel))
            att = min(int(lim_att) + round(8 * nivel), fav - 1)
            melhor = at.loc[at["nota"].idxmax()]
            cartoes([("Municípios elegíveis", inteiro(len(at)), "passam nos filtros"),
                     ("Favoráveis", inteiro((at["nota"] >= fav).sum()), f"índice a partir de {fav}"),
                     ("Em atenção", inteiro(((at["nota"] >= att) & (at["nota"] < fav)).sum()), f"de {att} até {fav - 1}"),
                     ("Maior índice", decimal(melhor["nota"], 1), str(melhor["nome"]))])
    if malha is None:
        st.warning("Não foi possível buscar a malha municipal na API do IBGE agora. O mapa fica indisponível; o restante funciona.")
    painel("territorio", 2450)

# ---------- aba 1: ranking ----------
if pagina == "Ranking municipal":
    if soma == 0:
        st.error("Coloque peso maior que zero em pelo menos um critério.")
    else:
        rk = ranking.copy()
        rk["c_pop"] = w_pop * rk["nota_populacao"] / soma
        rk["c_pc"] = w_pc * rk["nota_pib_per_capita"] / soma
        rk["c_cr"] = w_cr * rk["nota_crescimento"] / soma
        rk["c_pib"] = w_pib * rk["nota_pib_total"] / soma
        rk["c_id"] = w_id * rk["nota_idosos"] / soma
        rk["nota"] = rk[["c_pop", "c_pc", "c_cr", "c_pib", "c_id"]].sum(axis=1)
        mediana_pc = rk["pib_per_capita"].median()
        rk = rk.sort_values(["nota", "nome"], ascending=[False, True], kind="mergesort").reset_index(drop=True)
        rk["pos_geral"] = rk.index + 1  # posição entre TODAS as cidades, antes de qualquer filtro
        vis = rk
        if regioes:
            vis = vis[vis["mesorregiao"].isin(regioes)]
        if so_medias:
            vis = vis[(vis["populacao"] >= 50_000) & (vis["populacao"] <= 500_000)]
        if so_acima:
            vis = vis[vis["pib_per_capita"] > mediana_pc]
        vis = vis.reset_index(drop=True)
        vis["pos"] = vis["pos_geral"]  # a posição não muda quando você aplica filtros

        top10 = vis.head(10)
        if len(top10):
            ranking_cartoes(rk, top10)

            st.markdown('<div class="secao">Comparar municípios do top 10</div>', unsafe_allow_html=True)
            escolhidos_top = st.multiselect("Escolha até 5 municípios", list(top10["nome"]), default=list(top10["nome"].head(3)),
                                            max_selections=5, key="cmp_top10")
            comp = top10[top10["nome"].isin(escolhidos_top)]
            if len(comp):
                st.markdown('<div class="cmp">' + "".join(f"""<div class="card cmpc">
  <div class="pos">{int(l['pos'])}º lugar</div><div class="nome">{html.escape(str(l['nome']))}</div>
  <div class="nota">{decimal(l['nota'], 1)}<small> pontos</small></div>
  <div class="det">
    <div class="r"><span>População</span><b>{inteiro(l['populacao'])}</b></div>
    <div class="r"><span>PIB per capita</span><b>R$ {decimal(l['pib_per_capita'] / 1000, 1)} mil</b></div>
    <div class="r"><span>Crescimento</span><b>{decimal(l['crescimento_pop_pct'], 2)}%</b></div>
    <div class="r"><span>65+ anos</span><b>{decimal(l['idosos_pct'], 1)}%</b></div>
    <div class="r"><span>PIB total</span><b>{reais_abrev(l['pib_mil_reais'] * 1000)}</b></div>
  </div></div>""" for _, l in comp.iterrows()) + "</div>", unsafe_allow_html=True)
                crit = {"nota_populacao": "População", "nota_pib_per_capita": "PIB per capita", "nota_crescimento": "Crescimento",
                        "nota_pib_total": "PIB total", "nota_idosos": "Idosos (65+)"}
                longo = comp.melt(id_vars=["nome"], value_vars=list(crit), var_name="Critério", value_name="Nota")
                longo["Critério"] = longo["Critério"].map(crit)
                fig = px.bar(longo, x="Nota", y="Critério", color="nome", orientation="h", barmode="group", text="Nota",
                             color_discrete_sequence=["#006C4C", "#62B55A", "#E0A526", "#3B6E8F", "#8E7CC3"],
                             category_orders={"Critério": list(crit.values())[::-1], "nome": list(comp["nome"])})
                fig.update_traces(texttemplate="%{x:.0f}", textposition="outside", cliponaxis=False, marker_line_width=0,
                                  hovertemplate="%{fullData.name} · %{y}: %{x:.1f}<extra></extra>")
                fig.update_layout(height=120 + 70 * len(crit), legend=dict(title="", orientation="h", y=1.08, x=0),
                                  margin=dict(l=10, r=40, t=40, b=10), bargap=0.25, bargroupgap=0.08,
                                  xaxis=dict(range=[0, 108], title="nota no critério (0 a 100)", gridcolor="#EEF1EF"), yaxis=dict(title="", autorange="reversed"))
                st.plotly_chart(fig, use_container_width=True)
                st.caption("Cada cor é um município. A nota de cada critério vai de 0 a 100: é a posição da cidade entre as do Brasil.")
        if len(vis) == 0:
            st.warning("Nenhum município passa nos filtros escolhidos.")
        else:
            topo = vis.head(qtd)
            st.subheader(f"Por que cada cidade está no topo (top {len(topo)})")
            graf = topo.melt(id_vars=["nome"], value_vars=["c_pop", "c_pc", "c_cr", "c_pib", "c_id"], var_name="critério", value_name="pontos")
            graf["critério"] = graf["critério"].map({"c_pop": "População", "c_pc": "PIB per capita", "c_cr": "Crescimento", "c_pib": "PIB total", "c_id": "Idosos (65+)"})
            CORES_CRITERIOS = {"População": "#006C4C", "PIB per capita": "#62B55A", "Crescimento": "#E0A526", "PIB total": "#3B6E8F", "Idosos (65+)": "#8E7CC3"}
            fig = px.bar(graf, x="pontos", y="nome", color="critério", orientation="h",
                         color_discrete_map=CORES_CRITERIOS,
                         category_orders={"critério": list(CORES_CRITERIOS)},
                         labels={"pontos": "pontos na nota final", "nome": ""})
            fig.update_traces(hovertemplate="%{y}<br>%{fullData.name}: %{x:.1f} pontos<extra></extra>", marker_line_width=0)
            # melhor cidade em cima: a lista vai de baixo para cima, então invertemos
            fig.update_yaxes(categoryorder="array", categoryarray=list(topo["nome"])[::-1])
            for _, linha in topo.iterrows():
                fig.add_annotation(x=linha["nota"], y=linha["nome"], text=f"<b>{decimal(linha['nota'], 1)}</b>", showarrow=False, xanchor="left", xshift=6, font=dict(size=12, color="#0B2A20"))
            fig.update_layout(height=max(380, 28 * len(topo) + 140), bargap=0.25,
                              legend=dict(title="", orientation="h", y=1.04, yanchor="bottom", x=0),
                              xaxis=dict(title="pontos na nota final", range=[0, float(topo["nota"].max()) * 1.12]))
            st.plotly_chart(fig, use_container_width=True)
            zerados = [n for n, w in [("População", w_pop), ("PIB per capita", w_pc), ("Crescimento", w_cr), ("PIB total", w_pib), ("Idosos (65+)", w_id)] if w == 0]
            st.caption("Cada cor é um critério, e o número no fim da barra é a nota final. A melhor cidade está no topo."
                       + (f" Critérios com peso 0 na barra lateral (por isso não aparecem): {', '.join(zerados)}." if zerados else ""))

            tabela = topo[["pos", "nome", "nota", "populacao", "pib_per_capita", "crescimento_pop_pct", "idosos_pct", "mesorregiao"]].rename(columns={
                "pos": "Posição", "nome": "Município", "nota": "Nota final", "populacao": f"População {ano_pop}",
                "pib_per_capita": "PIB per capita (R$)", "crescimento_pop_pct": f"Crescimento {ano_pop_ini}–{ano_pop} (%)", "idosos_pct": "Idosos 65+ (%)", "mesorregiao": "Mesorregião"})
            st.dataframe(tabela, hide_index=True, use_container_width=True, column_config={
                "Nota final": st.column_config.ProgressColumn(format="%.1f", min_value=0, max_value=100),
                f"População {ano_pop}": st.column_config.NumberColumn(format="%d"),
                "PIB per capita (R$)": st.column_config.NumberColumn(format="%.0f"),
                f"Crescimento {ano_pop_ini}–{ano_pop} (%)": st.column_config.NumberColumn(format="%.2f")})
            with st.expander(f"Ver o ranking completo ({len(vis)} municípios)"):
                completo = vis[["pos", "nome", "nota", "populacao", "pib_per_capita", "crescimento_pop_pct", "idosos_pct", "mesorregiao"]].rename(columns={
                    "pos": "Posição", "nome": "Município", "nota": "Nota final", "populacao": f"População {ano_pop}",
                    "pib_per_capita": "PIB per capita (R$)", "crescimento_pop_pct": f"Crescimento {ano_pop_ini}–{ano_pop} (%)", "idosos_pct": "Idosos 65+ (%)", "mesorregiao": "Mesorregião"})
                st.dataframe(completo, hide_index=True, use_container_width=True)
                st.download_button("Baixar ranking completo (CSV)", completo.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), file_name="ranking_completo.csv", mime="text/csv")
        fora = indicadores[~indicadores["elegivel"]]
        if len(fora):
            with st.expander(f"{len(fora)} município(s) fora do ranking"):
                st.dataframe(fora[["nome", "motivo_fora"]].rename(columns={"nome": "Município", "motivo_fora": "Motivo"}), hide_index=True)

# ---------- aba 2: município ----------
if pagina == "Município":
    nome = st.selectbox("Escolha um município", list(indicadores["nome"]), index=list(indicadores["nome"]).index("Sobral") if "Sobral" in set(indicadores["nome"]) else 0)
    m = indicadores[indicadores["nome"] == nome].iloc[0]
    linha = ranking[ranking["nome"] == nome]
    cartoes([
        ("População", f"{inteiro(m['populacao'])} hab.", f"estimativa IBGE {ano_pop}"),
        ("Crescimento", f"{decimal(m['crescimento_pop_pct'], 2)}%", f"{ano_pop_ini} a {ano_pop}"),
        ("PIB total", reais_abrev(m["pib_mil_reais"] * 1000), f"PIB dos Municípios {ano_pib}"),
        ("65 anos ou mais", f"{decimal(m['idosos_pct'], 1)}%", "da população (Censo 2022)"),
        ("Posição no ranking", f"{int(linha.iloc[0]['posicao'])}º" if len(linha) else "fora",
         f"nota {decimal(linha.iloc[0]['nota_final'], 1)} de 100" if len(linha) else (m["motivo_fora"] or "não entra no ranking")),
    ])
    if len(linha):
        l = linha.iloc[0]
        criterios = [("População", "nota_populacao"), ("PIB per capita", "nota_pib_per_capita"), ("Crescimento", "nota_crescimento"),
                     ("PIB total", "nota_pib_total"), ("Idosos (65+)", "nota_idosos")]
        cores = {"População": "#006C4C", "PIB per capita": "#62B55A", "Crescimento": "#E0A526", "PIB total": "#3B6E8F", "Idosos (65+)": "#8E7CC3"}
        notas = pd.DataFrame({"Critério": [c for c, _ in criterios],
                              "Nota": [float(l[col]) for _, col in criterios],
                              "Média do ranking": [float(ranking[col].mean()) for _, col in criterios]})
        esq, dir_ = st.columns([1.7, 1], gap="medium")
        with esq:
            with st.container(border=True, key="bloco_notas", height="stretch"):
                st.markdown(f'<div class="bt">{_ico(_I_ESTRELA, "#C8930F", 20)} Nota em cada critério (0 a 100)</div>', unsafe_allow_html=True)
                st.markdown('<div class="gauges">' + "".join(
                    f'<div class="gauge"><div class="anel" style="--v:{max(0.0, min(100.0, n)):.1f};--cor:{cores[c]}"><div>{decimal(n, 0)}</div></div>'
                    f'<div class="t">{html.escape(c)}</div><div class="s">média do ranking: {decimal(md, 0)}</div></div>'
                    for c, n, md in zip(notas["Critério"], notas["Nota"], notas["Média do ranking"])) + "</div>", unsafe_allow_html=True)
                st.caption("Nota de 0 a 100 pela posição entre os municípios do Brasil (80 = melhor que 80% deles).")
        forte = notas.loc[notas["Nota"].idxmax()]
        fraco = notas.loc[notas["Nota"].idxmin()]
        with dir_:
            with st.container(border=True, key="bloco_mun", height="stretch"):
                destaques([(_I_TACA, "Ponto forte", f'{forte["Critério"]}: nota {decimal(forte["Nota"], 0)}.'),
                           (_I_GRAF, "Ponto fraco", f'{fraco["Critério"]}: nota {decimal(fraco["Nota"], 0)}.'),
                           (_I_DINHEIRO, "PIB per capita", f'R$ {inteiro(m["pib_per_capita"])}; a mediana {_de_uf} é R$ {inteiro(indicadores["pib_per_capita"].median())}.'),
                           (_I_CIDADE, "Região", str(m["mesorregiao"]))])
        recomendacao(f'{html.escape(nome)} está em {int(l["posicao"])}º lugar entre {len(ranking)} municípios. O ponto mais fraco é {fraco["Critério"]}. Antes de decidir, visite a cidade e confira a concorrência.')
        # ---- Análise escrita por um LLM (Claude): recebe só os números do banco ----
        with st.container(border=True, key="bloco_ia"):
            st.markdown("**Análise com IA (LLM)**")
            st.caption("Um LLM transforma os números desta cidade em um texto curto. Ele não calcula a nota: usa só os dados do banco e pode errar, então confira antes de decidir.")
            if st.button("Gerar análise com IA", key="btn_ia"):
                _dados_ia = {
                    "municipio": str(m["nome"]), "uf": str(m.get("uf", "")), "mesorregiao": str(m["mesorregiao"]),
                    "posicao_no_ranking_nacional": int(l["posicao"]), "nota_final_0_a_100": round(float(l["nota_final"]), 1),
                    "notas_por_criterio_0_a_100": {c: round(float(l[col]), 1) for c, col in criterios},
                    "pesos_do_ranking_pct": {str(k): float(v) for k, v in pesos["peso"].items()},
                    "populacao": int(m["populacao"]), "ano_populacao": ano_pop,
                    "crescimento_populacao_pct": round(float(m["crescimento_pop_pct"]), 2), "periodo_crescimento": f"{ano_pop_ini} a {ano_pop}",
                    "pib_per_capita_reais": round(float(m["pib_per_capita"])), "pib_total_reais": round(float(m["pib_mil_reais"]) * 1000), "ano_pib": ano_pib,
                    "idosos_65_mais_pct": round(float(m["idosos_pct"]), 1),
                    "ponto_forte": str(forte["Critério"]), "ponto_fraco": str(fraco["Critério"]),
                }
                with st.spinner("Gerando a análise..."):
                    _texto_ia = gerar_analise(_dados_ia)
                if _texto_ia == "__SEM_CHAVE__":
                    st.warning("Falta a chave da API do LLM. Coloque ANTHROPIC_API_KEY no arquivo .env (ou nos Secrets do Streamlit) e rode de novo.")
                else:
                    st.markdown(_texto_ia)
                    st.caption(f"Texto gerado por IA (modelo {_MODELO_IA}) a partir dos números acima. Não substitui a visita ao local.")
    else:
        st.info(m["motivo_fora"] or "Este município não entra no ranking.")

# ---------- aba 3: cenário econômico ----------
if pagina == "Cenário macroeconômico":
    cenario_cartoes()
    with st.expander("Ver a leitura detalhada do cenário (índice ICM)"):
        painel("macro", 1320)

    st.subheader("Poder de compra regional: PIB per capita")
    ppc = indicadores.dropna(subset=["pib_per_capita"])
    no_rank = ppc[ppc["id_municipio"].isin(ranking["id_municipio"])]
    maior = ppc.loc[ppc["pib_per_capita"].idxmax()]
    cartoes([
        (f"Mediana {_de_uf}", f"R$ {inteiro(ppc['pib_per_capita'].median())}", f"{len(ppc)} municípios"),
        ("Média do ranking", f"R$ {inteiro(no_rank['pib_per_capita'].mean())}", f"{len(no_rank)} municípios" + (" (sem Fortaleza)" if _tem_ce else "")),
        ("Maior PIB per capita", f"R$ {inteiro(maior['pib_per_capita'])}", str(maior["nome"])),
        ("Acima da mediana", f"{int((ppc['pib_per_capita'] > ppc['pib_per_capita'].median()).sum())} municípios", "filtro de poder de compra"),
    ])
    quantos_pc = st.slider("Quantos municípios mostrar no gráfico", 10, 40, 15, key="qtd_ppc")
    top_pc = ppc.nlargest(quantos_pc, "pib_per_capita")
    fig = px.bar(top_pc, x="pib_per_capita", y="nome", orientation="h", text="pib_per_capita",
                 labels={"pib_per_capita": "", "nome": ""})
    fig.update_traces(marker_color="#006C4C", marker_line_width=0, texttemplate="R$ %{x:,.0f}", textposition="outside", cliponaxis=False,
                      hovertemplate="%{y}: R$ %{x:,.0f}<extra></extra>")
    fig.add_vline(x=ppc["pib_per_capita"].median(), line_dash="dash", line_color="#E0A526")
    fig.add_annotation(x=ppc["pib_per_capita"].median(), y=1, yref="paper", yanchor="bottom", xanchor="left", showarrow=False,
                       text=f"mediana do estado: R$ {inteiro(ppc['pib_per_capita'].median())}", font=dict(color="#8A6A12", size=11))
    fig.update_layout(height=max(360, 26 * len(top_pc) + 90), margin=dict(l=10, r=70, t=40, b=10),
                      xaxis=dict(gridcolor="#EEF1EF", tickprefix="R$ ", tickformat=",.0f"), yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig, use_container_width=True)
    st.caption(f"PIB per capita = PIB de {ano_pib} dividido pela população de {ano_pc} (IBGE). É a medida de poder de compra usada no ranking; "
               "municípios com grande indústria ou porto podem ter PIB per capita alto sem que a renda das famílias seja maior.")

    st.subheader("Séries históricas detalhadas")
    ult = macro.dropna(subset=["selic_meta_media"]).iloc[-1]
    ult_d = macro.dropna(subset=["dolar_venda_medio"]).iloc[-1]
    ult_i = macro.dropna(subset=["ipca_variacao_pct"]).iloc[-1]
    cartoes([
        ("Selic (meta, média do mês)", f"{decimal(ult['selic_meta_media'], 2)}%", ult["ano_mes"].strftime("%m/%Y")),
        ("Dólar (venda, média do mês)", f"R$ {decimal(ult_d['dolar_venda_medio'], 2)}", ult_d["ano_mes"].strftime("%m/%Y")),
        ("IPCA do mês", f"{decimal(ult_i['ipca_variacao_pct'], 2)}%", ult_i["ano_mes"].strftime("%m/%Y")),
    ])
    st.plotly_chart(px.line(macro, x="ano_mes", y="selic_meta_media", title="Meta da Selic (% ao ano)", labels={"ano_mes": "", "selic_meta_media": "%"}), use_container_width=True)
    st.plotly_chart(px.line(macro, x="ano_mes", y="dolar_venda_medio", title="Dólar (R$)", labels={"ano_mes": "", "dolar_venda_medio": "R$"}), use_container_width=True)
    ipca_ok = macro.dropna(subset=["ipca_variacao_pct"])
    st.plotly_chart(vermelho_negativo(px.bar(ipca_ok, x="ano_mes", y="ipca_variacao_pct", title="IPCA: variação mensal (%) — vermelho = preços caíram", labels={"ano_mes": "", "ipca_variacao_pct": "%"}), list(ipca_ok["ipca_variacao_pct"])), use_container_width=True)
    st.caption("Selic alta encarece o financiamento da loja. Dólar alto encarece equipamentos e produtos importados. Estes dados não entram na nota do ranking.")

# ---------- aba 5: explorar os dados ----------
if pagina == "Explorar os dados":
    cartoes([("Municípios", inteiro(len(indicadores)), f"todos {_de_uf}"),
             ("População total", f'{decimal(indicadores["populacao"].sum() / 1e6, 1)} milhões', f"estimativa {ano_pop}"),
             ("PIB per capita mediano", f'R$ {inteiro(indicadores["pib_per_capita"].median())}', f"PIB de {ano_pib}"),
             ("Meses de série econômica", inteiro(len(macro)), "Banco Central e IBGE")])
    with st.container(border=True, key="bloco_explorar"):
        st.subheader("Veja cada variável do jeito que quiser")
        variavel = st.selectbox("Qual variável?", [
            "População", "PIB total (R$ mil)", "PIB per capita (R$)",
            "Idosos 65+ (% da população, Censo 2022)",
            "Selic (meta, % ao ano)", "Dólar (venda, R$)", "IPCA (variação mensal, %)", "INPC (variação mensal, %)", "IPCA por grupo (alimentação, habitação, saúde...)"])
        EXPLICA = {
            "População": "**O que é:** estimativa de habitantes do município (IBGE). **Por que importa:** mais gente, mais clientes possíveis para a farmácia. **Cuidado:** cidade grande não é sempre melhor, porque a concorrência também é maior.",
            "PIB total (R$ mil)": "**O que é:** soma de tudo o que o município produz em um ano (IBGE, em milhares de reais). **Por que importa:** mostra a força da economia local e o movimento do comércio. **Cuidado:** municípios com uma grande indústria ou porto têm PIB alto sem que a população tenha mais renda.",
            "PIB per capita (R$)": "**O que é:** PIB dividido pela população, ou seja, a riqueza média por habitante. **Por que importa:** é o nosso substituto para o poder de compra, usado para vender produtos que não são de receita. **Cuidado:** é uma média, e não diz como a renda está distribuída.",
            "Selic (meta, % ao ano)": "**O que é:** a taxa básica de juros definida pelo Banco Central. **Por que importa:** com Selic alta, o financiamento da obra e do estoque fica mais caro. **Não entra na nota do ranking**, só ajuda a decidir o momento de expandir.",
            "Dólar (venda, R$)": "**O que é:** preço do dólar em reais (Banco Central). **Por que importa:** dólar alto encarece equipamentos e medicamentos importados. **Não entra na nota do ranking.**",
            "IPCA (variação mensal, %)": "**O que é:** a inflação oficial, medida mês a mês (IBGE). **Por que importa:** inflação alta corrói o poder de compra e aumenta o custo de operar. **Não entra na nota do ranking.**",
        }
        EXPLICA["Idosos 65+ (% da população, Censo 2022)"] = "**O que é:** a parte da população que tem 65 anos ou mais (Censo 2022, IBGE). **Por que importa:** a hipótese é que pessoas mais velhas usam mais medicamentos de uso contínuo, o que sustenta a venda recorrente. **Cuidado:** é um indicador de perfil, não de renda: uma cidade com muitos idosos e pouca renda vende menos produtos de maior valor."
        EXPLICA["IPCA por grupo (alimentação, habitação, saúde...)"] = "**O que é:** o IPCA do mês separado por grupo de despesa (IBGE), disponível a partir de 2020. **Por que importa:** mostra o que puxou a inflação ou a deflação de cada mês, por exemplo a energia elétrica (grupo Habitação). O grupo **Saúde e cuidados pessoais** é o mais próximo do negócio de farmácia."
        EXPLICA["INPC (variação mensal, %)"] = "**O que é:** inflação medida para famílias com renda de 1 a 5 salários mínimos (IBGE). **Por que importa:** mostra o aperto no orçamento de quem tem menos renda, o que pesa na capacidade de pagar mensalidade. Disponível a partir de 2020."
        st.info(EXPLICA[variavel])
        colunas_mun = {"População": "populacao", "PIB total (R$ mil)": "pib_mil_reais", "PIB per capita (R$)": "pib_per_capita"}
        colunas_macro = {"Selic (meta, % ao ano)": "selic_meta_media", "Dólar (venda, R$)": "dolar_venda_medio", "IPCA (variação mensal, %)": "ipca_variacao_pct", "INPC (variação mensal, %)": "inpc_variacao_pct"}

        if variavel.startswith("IPCA por grupo"):
            ig = ler("select * from gold.ipca_grupo order by ano_mes, grupo")
            ig["ano_mes"] = pd.to_datetime(ig["ano_mes"])
            st.markdown("**1) Evolução dos grupos**")
            grupos = sorted(ig["grupo"].unique())
            padrao = [g for g in grupos if ("Saúde" in g or "Alimenta" in g or "Habita" in g)]
            esc = st.multiselect("Grupos", grupos, default=padrao)
            if esc:
                st.plotly_chart(px.line(ig[ig["grupo"].isin(esc)], x="ano_mes", y="variacao_pct", color="grupo", labels={"ano_mes": "", "variacao_pct": "variação no mês (%)", "grupo": "Grupo"}), use_container_width=True)
            st.markdown("**2) O que puxou o IPCA em um mês específico**")
            meses = sorted(ig["ano_mes"].dt.strftime("%Y-%m").unique(), reverse=True)
            mes = st.selectbox("Mês", meses)
            um = ig[ig["ano_mes"].dt.strftime("%Y-%m") == mes].sort_values("variacao_pct")
            st.plotly_chart(vermelho_negativo(px.bar(um, x="variacao_pct", y="grupo", orientation="h", labels={"variacao_pct": "variação no mês (%) — vermelho = preços caíram", "grupo": ""}, category_orders={"grupo": list(um["grupo"])}), list(um["variacao_pct"])), use_container_width=True)
            st.caption("Cada barra é a variação do grupo naquele mês. O IPCA geral é uma média ponderada, e grupos com peso maior (alimentação, habitação, transportes) puxam mais o resultado.")
            st.download_button("Baixar IPCA por grupo (CSV)", ig.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), file_name="ipca_por_grupo.csv", mime="text/csv")
        elif variavel.startswith("Idosos"):
            quantos = st.slider("Quantos municípios mostrar", 5, 50, 15)
            sentido = st.radio("Ordem", ["Maiores", "Menores"], horizontal=True)
            d = indicadores.dropna(subset=["idosos_pct"]).sort_values("idosos_pct", ascending=(sentido == "Menores")).head(quantos)
            st.plotly_chart(px.bar(d, x="idosos_pct", y="nome", orientation="h", labels={"idosos_pct": "% com 65 anos ou mais", "nome": ""}, category_orders={"nome": list(d["nome"])}).update_yaxes(autorange="reversed"), use_container_width=True)
            st.dataframe(d[["nome", "mesorregiao", "populacao_censo_2022", "idosos_65_mais", "idosos_pct"]].rename(columns={"nome": "Município", "mesorregiao": "Mesorregião", "populacao_censo_2022": "População (Censo 2022)", "idosos_65_mais": "Pessoas com 65+", "idosos_pct": "% com 65+"}), hide_index=True, use_container_width=True)
            st.download_button("Baixar todos os municípios (CSV)", indicadores[["nome", "mesorregiao", "populacao_censo_2022", "idosos_65_mais", "idosos_pct"]].to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), file_name="idosos_65_mais.csv", mime="text/csv")
        elif variavel in colunas_mun:
            col = colunas_mun[variavel]
            serie = ler("select * from gold.serie_municipio order by nome, ano")
            serie = serie[serie["id_municipio"].isin(indicadores["id_municipio"])]  # só os estados escolhidos
            if _nome_por_id:
                serie["nome"] = serie["id_municipio"].map(_nome_por_id)
            serie = serie.dropna(subset=[col])
            modo = st.radio("O que ver?", ["Evolução ao longo dos anos", "Comparar municípios em um ano"], horizontal=True)
            if modo == "Evolução ao longo dos anos":
                nomes = sorted(serie["nome"].unique())
                padrao = [n for n in ["Sobral", "Juazeiro do Norte", "Caucaia"] if n in nomes]
                escolhidos = st.multiselect("Municípios (pode escolher vários)", nomes, default=padrao)
                dados = serie[serie["nome"].isin(escolhidos)]
                if len(dados):
                    st.plotly_chart(px.line(dados, x="ano", y=col, color="nome", markers=True, labels={col: variavel, "ano": "", "nome": "Município"}), use_container_width=True)
                    st.dataframe(dados.pivot(index="ano", columns="nome", values=col), use_container_width=True)
                else:
                    st.info("Escolha pelo menos um município.")
            else:
                anos_disp = sorted(serie["ano"].unique(), reverse=True)
                ano = st.selectbox("Ano", anos_disp)
                quantos = st.slider("Quantos municípios mostrar", 5, 50, 15)
                sentido = st.radio("Ordem", ["Maiores", "Menores"], horizontal=True)
                dados = serie[serie["ano"] == ano].sort_values(col, ascending=(sentido == "Menores")).head(quantos)
                st.plotly_chart(px.bar(dados, x=col, y="nome", orientation="h", labels={col: variavel, "nome": ""}, category_orders={"nome": list(dados["nome"])}).update_yaxes(autorange="reversed"), use_container_width=True)
                st.dataframe(dados[["nome", "mesorregiao", "ano", col]].rename(columns={"nome": "Município", "mesorregiao": "Mesorregião", col: variavel}), hide_index=True, use_container_width=True)
            st.caption("Dados de população do IBGE não existem para 2022 e 2023 (anos do Censo). O PIB per capita só aparece nos anos em que existem população e PIB juntos.")
            todos = serie[["nome", "mesorregiao", "ano", col]].rename(columns={"nome": "municipio", col: col})
            st.download_button("Baixar todos os anos e municípios (CSV)", todos.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), file_name=f"{col}.csv", mime="text/csv")
        else:
            col = colunas_macro[variavel]
            m2 = macro.dropna(subset=[col])
            anos_m = sorted(m2["ano_mes"].dt.year.unique())
            faixa = st.select_slider("Período (anos)", options=anos_m, value=(anos_m[0], anos_m[-1]))
            m2 = m2[(m2["ano_mes"].dt.year >= faixa[0]) & (m2["ano_mes"].dt.year <= faixa[1])]
            figura = vermelho_negativo(px.bar(m2, x="ano_mes", y=col, labels={"ano_mes": "", col: variavel}), list(m2[col])) if col in ("ipca_variacao_pct", "inpc_variacao_pct") else px.line(m2, x="ano_mes", y=col, labels={"ano_mes": "", col: variavel})
            st.plotly_chart(figura, use_container_width=True)
            st.dataframe(m2[["ano_mes", col]].rename(columns={"ano_mes": "Mês", col: variavel}), hide_index=True, use_container_width=True)
            st.download_button("Baixar esta série (CSV)", m2[["ano_mes", col]].to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), file_name=f"{col}.csv", mime="text/csv")

# ---------- aba 4: método ----------
if pagina == "Metodologia":
    cartoes([("Tamanho do mercado (população)", f"{w_pop}%", "peso na nota"), ("Poder de compra (PIB per capita)", f"{w_pc}%", "peso na nota"),
             ("Crescimento da população", f"{w_cr}%", "peso na nota"), ("Dinamismo (PIB total)", f"{w_pib}%", "peso na nota"),
             ("Perfil de saúde (65+ anos)", f"{w_id}%", "peso na nota")])
    st.markdown('<div class="secao">Como funciona</div><div class="etapas"><div class="etapa"><div class="ic"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#006C4C" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6h16M4 12h16M4 18h10" /></svg></div><div class="n">01</div><h4>Busca</h4><p>APIs do IBGE e do Banco Central; a resposta exata vai para a camada bronze.</p></div><div class="etapa"><div class="ic"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#006C4C" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4h16v4l-6 6v6l-4-2v-4L4 8z" /></svg></div><div class="n">02</div><h4>Trata</h4><p>Achata o JSON, corrige tipos e nulos e organiza o modelo estrela (silver).</p></div><div class="etapa"><div class="ic"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#006C4C" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 3h14v18H5zM8 7h8M8 11h2M12 11h2M16 11h0M8 15h2M12 15h2M8 19h8" /></svg></div><div class="n">03</div><h4>Calcula</h4><p>Indicadores, notas de 0 a 100 e ranking em tabelas de consumo (gold).</p></div><div class="etapa"><div class="ic"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#006C4C" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18M7 15l4-4 3 3 5-6" /></svg></div><div class="n">04</div><h4>Mostra</h4><p>Este painel lê só a gold; o n8n atualiza tudo toda segunda-feira.</p></div></div>'
                '<div class="faixa"><b>Dados oficiais, do início ao fim.</b><p>Qualquer número do painel pode ser rastreado até a resposta original da API, guardada na bronze.</p></div>',
                unsafe_allow_html=True)
    _tma = selic_sim + 4.5
    st.markdown(f"""<div class="secao">Glossário: o que significam IAT e TMA</div>
<div class="etapas">
  <div class="etapa"><div class="n">IAT</div><h4>Índice de Atratividade Territorial</h4>
    <p>Nota de <b>0 a 100</b> que diz quão atraente cada município é para abrir uma farmácia. Cada critério (população, PIB per capita,
    crescimento, população com 65+ anos e PIB total) vira uma nota de 0 a 100, pela posição do município entre todos os do Brasil (80 = melhor que 80% deles);
    as notas são somadas conforme os pesos da barra lateral.</p>
    <p style="margin-top:8px">Ordena o ranking e define a cor no mapa: hoje, <b>Favorável ≥ {int(lim_fav)}</b>, <b>Atenção ≥ {int(min(lim_att, lim_fav - 1))}</b>
    e Desfavorável abaixo disso.</p></div>
  <div class="etapa"><div class="n">TMA</div><h4>Taxa Mínima de Atratividade</h4>
    <p>Retorno mínimo que um novo investimento, como uma loja, precisa dar para valer a pena. Aqui é calculada de forma simplificada:
    <b>Selic + 4,5 pontos percentuais</b> de prêmio de risco.</p>
    <p style="margin-top:8px"><b>Por extenso:</b> TMA = <b>T</b>axa <b>M</b>ínima de <b>A</b>tratividade. <b>Taxa</b> porque é um percentual de retorno ao ano; <b>Mínima</b> porque é o piso aceitável; <b>Atratividade</b> porque o investimento só é atraente se render acima dela.</p>
    <p style="margin-top:8px">Com a Selic em {decimal(selic_sim, 2)}%, a TMA fica em <b>{decimal(_tma, 2)}% ao ano</b>: uma loja que renda menos que isso
    seria pior do que deixar o dinheiro aplicado. É um parâmetro de referência, não um cálculo formal de custo de capital (WACC).</p></div>
</div>""", unsafe_allow_html=True)
    st.markdown(f"""
**Cada município recebe uma nota de 0 a 100 em cinco critérios.** Em cada critério, a nota é a posição do município entre todos os do Brasil: 80 significa que ele está melhor que 80% dos municípios. Por isso dá para comparar cidades de estados diferentes. A nota final é a média dessas cinco notas, usando os pesos da barra lateral.

| Critério | Peso padrão | Por que importa para farmácia |
|---|---|---|
| Tamanho do mercado (população {ano_pop}) | {int(pesos.loc['populacao','peso'])}% | Mais habitantes, mais clientes |
| Poder de compra (PIB per capita) | {int(pesos.loc['pib_per_capita','peso'])}% | Renda local sustenta produtos de venda livre |
| Crescimento da população ({ano_pop_ini}–{ano_pop}) | {int(pesos.loc['crescimento_pop','peso'])}% | Mercado em expansão sustenta a loja por anos |
| Dinamismo econômico (PIB total) | {int(pesos.loc['pib_total','peso'])}% | Comércio ativo atrai movimento |
| Perfil de saúde (% com 65+ anos, Censo 2022) | {int(pesos.loc['idosos','peso'])}% | Idosos tendem a usar mais medicamentos de uso contínuo |

**Limitações dos dados**
- O PIB dos municípios mais recente é de **{ano_pib}**. O IBGE publica com cerca de 2 anos de atraso.
- Não existe estimativa de população para {ano_pib}. O PIB per capita usa o PIB de {ano_pib} dividido pela população de **{ano_pc}**, o ano mais próximo.
- O crescimento compara só estimativas de {ano_pop_ini} e {ano_pop}, porque as anteriores a 2022 usam outra base (o Censo 2022 aconteceu no meio).
- **O ranking ainda não considera a concorrência** (quantas farmácias já existem em cada cidade). A tabela de empresas do IBGE (CEMPRE) não separa por atividade, então esse dado precisa vir de outra fonte, como o CNES. Antes de decidir, confira a concorrência na cidade.
- A porcentagem de idosos é do Censo 2022 (um único ano).
- Fortaleza fica fora do ranking: a rede já atua nela e o mercado da capital é de outra natureza. As demais capitais entram normalmente.
- É uma ferramenta de apoio. Ela não substitui a visita ao local e a análise do ponto comercial.

**De onde vêm os números:** IBGE (população, PIB, IPCA) e Banco Central (Selic e dólar), guardados na camada bronze, tratados na silver e calculados na gold. Este painel lê apenas a gold.
""")

# ---------- complementos do PharmaGeo BI nas abas de ranking e metodologia ----------
if pagina == "Ranking municipal":
    st.subheader("Classificação IAT e diagnóstico por município")
    st.caption("Clique em uma linha para abrir o diagnóstico: contribuição de cada critério, filtros e recomendação.")
    painel("ranking", min(1200, 260 + 66 * (len(ranking) if qtd >= len(ranking) else qtd)))
if pagina == "Metodologia":
    st.subheader("Índices do painel (IAT e ICM) e fontes")
    painel("metodologia", 1350)
