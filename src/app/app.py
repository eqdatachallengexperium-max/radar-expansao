"""Radar de Expansão — painel Streamlit. Lê SOMENTE o schema gold.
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
from dotenv import load_dotenv

st.set_page_config(page_title="Radar de Expansão", page_icon="📍", layout="wide")
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

PALETA = ["#0F766E", "#F59E0B", "#2563EB", "#DB2777", "#7C3AED"]
COR_POSITIVA, COR_NEGATIVA = "#0F766E", "#D64545"

_t = copy.deepcopy(pio.templates["plotly_white"])
_t.layout.colorway = PALETA
_t.layout.font.family = "Inter, Segoe UI, Helvetica, Arial, sans-serif"
_t.layout.font.color = "#1F2933"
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
    return _plotly_original(fig, **kw)
st.plotly_chart = _plotly_chart

st.markdown("""
<style>
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 1.4rem; max-width: 1280px;}
h1, h2, h3 {color: #12332E; letter-spacing: -0.01em;}
h3 {font-size: 1.25rem !important; margin-top: 0.4rem;}
.hero {background: linear-gradient(120deg, #0B4F4A 0%, #14917F 100%); color: #fff; padding: 28px 32px; border-radius: 18px; margin-bottom: 18px;}
.hero h1 {color: #fff; margin: 0; font-size: 2.1rem; font-weight: 700;}
.hero p {margin: 8px 0 14px; font-size: 1.02rem; opacity: .92; max-width: 760px;}
.chip {display: inline-block; background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.28); color: #fff; padding: 4px 12px; border-radius: 999px; font-size: .82rem; margin-right: 8px;}
.card {background: #fff; border: 1px solid #DDE7E4; border-radius: 16px; padding: 16px 18px; height: 100%;}
.card .pos {display: inline-block; background: #0F766E; color: #fff; font-weight: 700; border-radius: 999px; padding: 2px 12px; font-size: .9rem;}
.card .nome {font-size: 1.12rem; font-weight: 700; color: #12332E; margin: 10px 0 2px;}
.card .nota {font-size: 2rem; font-weight: 800; color: #0F766E; line-height: 1.1;}
.card .nota small {font-size: .9rem; font-weight: 500; color: #5B6B68;}
.card .det {margin-top: 10px; font-size: .86rem; color: #3E4C49; line-height: 1.7;}
div[data-testid="stMetric"] {background: #fff; border: 1px solid #DDE7E4; border-radius: 16px; padding: 14px 18px;}
div[data-testid="stMetricValue"] {color: #0F766E; font-weight: 800;}
button[data-baseweb="tab"] {font-weight: 600; font-size: 1rem; padding: 10px 16px;}
section[data-testid="stSidebar"] {background: #E8F0EE; border-right: 1px solid #D3E1DD;}
section[data-testid="stSidebar"] h2 {font-size: 1.05rem; color: #12332E;}
div[data-testid="stExpander"] {background: #fff; border-radius: 12px; border: 1px solid #DDE7E4;}
div[data-testid="stAlert"] {border-radius: 12px;}
</style>
""", unsafe_allow_html=True)


def url_do_banco() -> str:
    try:
        return st.secrets["DATABASE_URL"]  # Streamlit Cloud
    except Exception:
        return os.environ["DATABASE_URL"]  # no seu computador: arquivo .env


@st.cache_data(ttl=600, show_spinner="Lendo o banco...")
def ler(sql: str) -> pd.DataFrame:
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

# ---------- barra lateral: pesos e filtros ----------
st.sidebar.header("Pesos do ranking")
st.sidebar.caption("Mexa nos pesos e o ranking é recalculado na hora.")
w_pop = st.sidebar.slider("Tamanho do mercado (população)", 0, 100, int(pesos.loc["populacao", "peso"]))
w_pc = st.sidebar.slider("Poder de compra (PIB per capita)", 0, 100, int(pesos.loc["pib_per_capita", "peso"]))
w_cr = st.sidebar.slider(f"Crescimento da população ({ano_pop_ini}–{ano_pop})", 0, 100, int(pesos.loc["crescimento_pop", "peso"]))
w_pib = st.sidebar.slider("Dinamismo econômico (PIB total)", 0, 100, int(pesos.loc["pib_total", "peso"]))
w_id = st.sidebar.slider("Perfil de saúde (população com 65+ anos)", 0, 100, int(pesos.loc["idosos", "peso"]))
st.sidebar.header("Filtros")
so_medias = st.sidebar.checkbox("Só cidades médias (50 a 500 mil habitantes)")
so_acima = st.sidebar.checkbox("Só acima da mediana do estado em PIB per capita")
qtd = st.sidebar.slider("Quantas cidades mostrar", 5, max(len(ranking), 6), 10)

soma = w_pop + w_pc + w_cr + w_pib + w_id
st.markdown(f"""
<div class="hero">
  <h1>📍 Radar de Expansão</h1>
  <p>Onde abrir as próximas farmácias no Ceará. O painel compara os municípios em cinco critérios e mostra o cenário econômico do momento.</p>
  <span class="chip">{len(ranking)} municípios no ranking</span>
  <span class="chip">Fontes: IBGE e Banco Central</span>
  <span class="chip">Fortaleza fora: a rede já atua nela</span>
</div>
""", unsafe_allow_html=True)

aba1, aba2, aba3, aba5, aba4 = st.tabs(["Ranking", "Município", "Cenário econômico", "Explorar os dados", "Como o ranking é calculado"])

# ---------- aba 1: ranking ----------
with aba1:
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
        if so_medias:
            vis = vis[(vis["populacao"] >= 50_000) & (vis["populacao"] <= 500_000)]
        if so_acima:
            vis = vis[vis["pib_per_capita"] > mediana_pc]
        vis = vis.reset_index(drop=True)
        vis["pos"] = vis["pos_geral"]  # a posição não muda quando você aplica filtros

        st.subheader("As 5 melhores candidatas")
        cols = st.columns(5)
        for c, (_, l) in zip(cols, vis.head(5).iterrows()):
            c.markdown(f"""<div class="card">
  <span class="pos">{int(l['pos'])}º</span>
  <div class="nome">{html.escape(str(l['nome']))}</div>
  <div class="nota">{l['nota']:.1f}<small> pontos</small></div>
  <div class="det">👥 {inteiro(l['populacao'])} habitantes<br>💰 R$ {inteiro(l['pib_per_capita'])} por pessoa<br>📈 {decimal(l['crescimento_pop_pct'], 2)}% de crescimento<br>🧓 {decimal(l['idosos_pct'], 1)}% com 65+ anos</div>
</div>""", unsafe_allow_html=True)
        if len(vis) == 0:
            st.warning("Nenhum município passa nos filtros escolhidos.")
        else:
            topo = vis.head(qtd)
            st.subheader(f"Por que cada cidade está no topo (top {len(topo)})")
            graf = topo.melt(id_vars=["nome"], value_vars=["c_pop", "c_pc", "c_cr", "c_pib", "c_id"], var_name="critério", value_name="pontos")
            graf["critério"] = graf["critério"].map({"c_pop": "População", "c_pc": "PIB per capita", "c_cr": "Crescimento", "c_pib": "PIB total", "c_id": "Idosos (65+)"})
            CORES_CRITERIOS = {"População": "#0F766E", "PIB per capita": "#F59E0B", "Crescimento": "#2563EB", "PIB total": "#DB2777", "Idosos (65+)": "#7C3AED"}
            fig = px.bar(graf, x="pontos", y="nome", color="critério", orientation="h",
                         color_discrete_map=CORES_CRITERIOS,
                         category_orders={"critério": list(CORES_CRITERIOS)},
                         labels={"pontos": "pontos na nota final", "nome": ""})
            fig.update_traces(hovertemplate="%{y}<br>%{fullData.name}: %{x:.1f} pontos<extra></extra>", marker_line_width=0)
            # melhor cidade em cima: a lista vai de baixo para cima, então invertemos
            fig.update_yaxes(categoryorder="array", categoryarray=list(topo["nome"])[::-1])
            for _, linha in topo.iterrows():
                fig.add_annotation(x=linha["nota"], y=linha["nome"], text=f"<b>{linha['nota']:.1f}</b>", showarrow=False, xanchor="left", xshift=6, font=dict(size=12, color="#12332E"))
            fig.update_layout(height=max(380, 28 * len(topo) + 140), bargap=0.25,
                              legend=dict(orientation="h", y=1.04, yanchor="bottom", x=0),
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
with aba2:
    nome = st.selectbox("Escolha um município", list(indicadores["nome"]), index=list(indicadores["nome"]).index("Sobral") if "Sobral" in set(indicadores["nome"]) else 0)
    m = indicadores[indicadores["nome"] == nome].iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"População {ano_pop}", inteiro(m["populacao"]))
    c2.metric(f"PIB {ano_pib} (R$ mil)", inteiro(m["pib_mil_reais"]))
    c3.metric("PIB per capita (R$)", inteiro(m["pib_per_capita"]))
    c4.metric(f"Crescimento {ano_pop_ini}–{ano_pop}", f"{decimal(m['crescimento_pop_pct'], 2)}%")
    st.caption(f"PIB per capita = PIB de {ano_pib} dividido pela população de {ano_pc}. Mesorregião: {m['mesorregiao']}. População com 65 anos ou mais (Censo 2022): {decimal(m['idosos_pct'], 1)}%.")
    linha = ranking[ranking["nome"] == nome]
    if len(linha):
        l = linha.iloc[0]
        st.write(f"**Posição no ranking padrão:** {int(l['posicao'])}º, com nota {l['nota_final']:.1f}.")
        notas = pd.DataFrame({"Critério": ["População", "PIB per capita", "Crescimento", "PIB total", "Idosos (65+)"],
                              "Nota (0 a 100)": [l["nota_populacao"], l["nota_pib_per_capita"], l["nota_crescimento"], l["nota_pib_total"], l["nota_idosos"]]})
        st.plotly_chart(px.bar(notas, x="Critério", y="Nota (0 a 100)", range_y=[0, 100]), use_container_width=True)
    else:
        st.info(m["motivo_fora"] or "Este município não entra no ranking.")

# ---------- aba 3: cenário econômico ----------
with aba3:
    st.subheader("O momento favorece expandir agora ou esperar?")
    ult = macro.dropna(subset=["selic_meta_media"]).iloc[-1]
    ult_d = macro.dropna(subset=["dolar_venda_medio"]).iloc[-1]
    ult_i = macro.dropna(subset=["ipca_variacao_pct"]).iloc[-1]
    c1, c2, c3 = st.columns(3)
    c1.metric("Selic (meta, média do mês)", f"{decimal(ult['selic_meta_media'], 2)}%", ult["ano_mes"].strftime("%m/%Y"))
    c2.metric("Dólar (venda, média do mês)", f"R$ {decimal(ult_d['dolar_venda_medio'], 2)}", ult_d["ano_mes"].strftime("%m/%Y"))
    c3.metric("IPCA do mês", f"{decimal(ult_i['ipca_variacao_pct'], 2)}%", ult_i["ano_mes"].strftime("%m/%Y"))
    st.plotly_chart(px.line(macro, x="ano_mes", y="selic_meta_media", title="Meta da Selic (% ao ano)", labels={"ano_mes": "", "selic_meta_media": "%"}), use_container_width=True)
    st.plotly_chart(px.line(macro, x="ano_mes", y="dolar_venda_medio", title="Dólar (R$)", labels={"ano_mes": "", "dolar_venda_medio": "R$"}), use_container_width=True)
    ipca_ok = macro.dropna(subset=["ipca_variacao_pct"])
    st.plotly_chart(vermelho_negativo(px.bar(ipca_ok, x="ano_mes", y="ipca_variacao_pct", title="IPCA: variação mensal (%) — vermelho = preços caíram", labels={"ano_mes": "", "ipca_variacao_pct": "%"}), list(ipca_ok["ipca_variacao_pct"])), use_container_width=True)
    st.caption("Selic alta encarece o financiamento da loja. Dólar alto encarece equipamentos e produtos importados. Estes dados não entram na nota do ranking.")

# ---------- aba 5: explorar os dados ----------
with aba5:
    st.subheader("Veja cada variável do jeito que quiser")
    variavel = st.selectbox("Qual variável?", [
        "População", "PIB total (R$ mil)", "PIB per capita (R$)",
        "Matrículas no ensino fundamental", "Matrículas no ensino médio", "Escolas de ensino fundamental", "Escolas de ensino médio",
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
    EXPLICA["Matrículas no ensino fundamental"] = "**O que é:** número de alunos matriculados no ensino fundamental (Censo Escolar, MEC/INEP, republicado pelo IBGE). **Por que importa:** mostra o tamanho do público que já estuda na cidade. **Cuidado:** inclui escolas públicas e particulares, então não é só o seu mercado."
    EXPLICA["Matrículas no ensino médio"] = "**O que é:** número de alunos matriculados no ensino médio (Censo Escolar). **Por que importa:** é o público do ensino médio. **Cuidado:** em várias cidades essa matrícula está caindo, então olhe a evolução."
    EXPLICA["Escolas de ensino fundamental"] = "**O que é:** quantidade de escolas com ensino fundamental (Censo Escolar). **Por que importa:** é a medida de concorrência. Divida as matrículas pelo número de escolas para ver quantos alunos há por escola."
    EXPLICA["Escolas de ensino médio"] = "**O que é:** quantidade de escolas com ensino médio (Censo Escolar). **Por que importa:** a oferta de ensino médio costuma ser bem menor, então cada escola nova pesa mais."
    EXPLICA["INPC (variação mensal, %)"] = "**O que é:** inflação medida para famílias com renda de 1 a 5 salários mínimos (IBGE). **Por que importa:** mostra o aperto no orçamento de quem tem menos renda, o que pesa na capacidade de pagar mensalidade. Disponível a partir de 2020."
    st.info(EXPLICA[variavel])
    colunas_mun = {"População": "populacao", "PIB total (R$ mil)": "pib_mil_reais", "PIB per capita (R$)": "pib_per_capita",
                   "Matrículas no ensino fundamental": "matriculas_fundamental", "Matrículas no ensino médio": "matriculas_medio",
                   "Escolas de ensino fundamental": "escolas_fundamental", "Escolas de ensino médio": "escolas_medio"}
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
        serie = ler("select * from gold.serie_municipio order by nome, ano").dropna(subset=[col])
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
with aba4:
    st.markdown(f"""
**Cada município recebe uma nota de 0 a 100 em cinco critérios.** O melhor do estado em cada critério ganha 100, o pior ganha 0, e os outros ficam proporcionalmente no meio. A nota final é a média dessas cinco notas, usando os pesos da barra lateral.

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
- Fortaleza fica fora do ranking: a rede já atua nela e o mercado da capital é de outra natureza.
- É uma ferramenta de apoio. Ela não substitui a visita ao local e a análise do ponto comercial.

**De onde vêm os números:** IBGE (população, PIB, IPCA) e Banco Central (Selic e dólar), guardados na camada bronze, tratados na silver e calculados na gold. Este painel lê apenas a gold.
""")
