# Radar de Expansão — Bússola Pública

Cliente: rede de farmácias com sede em Fortaleza (CE).
Pergunta: **onde abrir as próximas 5 unidades no Ceará?**

O projeto busca dados públicos (IBGE e Banco Central), organiza em um banco de dados e mostra um **ranking de municípios** em um painel, com um cenário econômico para ajudar a decidir o momento da expansão.

> Link do painel: _(preencher depois do deploy no Streamlit Cloud)_

## Como funciona (4 passos)
1. **Busca** os dados nas APIs públicas e guarda **exatamente como vieram** (camada **bronze**).
2. **Trata** os dados e organiza em tabelas limpas (camada **silver**).
3. **Calcula** a nota de cada município e as tabelas prontas para o painel (camada **gold**).
4. **Mostra** o resultado no painel Streamlit, que lê apenas a gold.

```
IBGE / Banco Central  →  bronze  →  silver  →  gold  →  painel (Streamlit)
        (APIs)         (JSON cru)  (tabelas)  (notas)
```

Banco de dados: PostgreSQL no Supabase, com os schemas `bronze`, `silver` e `gold`.

## Fontes de dados
| Dado | Fonte |
|---|---|
| Municípios do Ceará, população (estimativas 2012–2021 e 2024–2026) | IBGE |
| PIB dos municípios (2010–2023) | IBGE |
| Pessoas com 65 anos ou mais (Censo 2022) | IBGE |
| IPCA, IPCA por grupo e INPC | IBGE |
| Selic (meta) e dólar | Banco Central (SGS 432 e 10813) |
| Matrículas e escolas (Censo Escolar, MEC/INEP) | IBGE (pesquisa Cidades) |

## Como o ranking é calculado
Cada município recebe uma nota de 0 a 100 em cinco critérios. O melhor do estado em cada critério ganha 100 e o pior ganha 0. A nota final é a média ponderada.

| Critério | Peso padrão |
|---|---|
| População (tamanho do mercado) | 25 |
| PIB per capita (poder de compra) | 25 |
| Crescimento da população (2024–2026) | 20 |
| Pessoas com 65+ anos (uso de remédios contínuos) | 20 |
| PIB total (dinamismo econômico) | 10 |

Os pesos podem ser mudados no painel e o ranking é recalculado na hora. Fortaleza fica fora, porque a rede já atua nela.

## Como rodar no seu computador
Pré-requisitos: Python 3.12 ou mais novo e um arquivo `.env` (copie o `.env.example` e coloque a sua conexão do Supabase; **nunca** envie o `.env` para o GitHub).

```bash
python -m venv .venv
source .venv/Scripts/activate        # Git Bash no Windows
pip install -r requirements.txt

python -m src.transformacao.executar_sql src/transformacao/sql/02_cria_bronze.sql
python -m src.transformacao.executar_sql src/transformacao/sql/03_cria_silver.sql
python -m src.ingestao.rodar_tudo                  # bronze
python -m src.transformacao.bronze_para_silver     # silver
python -m src.transformacao.executar_sql src/transformacao/sql/04_cria_gold.sql   # gold
streamlit run src/app/app.py                       # painel
```

Para exportar tudo para o Excel: `python -m src.exportar_excel`.

## Atualização automática (n8n)
O arquivo [`n8n/radar_expansao.json`](n8n/radar_expansao.json) é um fluxo que roda toda segunda-feira de manhã: busca os dados, atualiza a silver e recalcula a gold. Importe no n8n e troque `CAMINHO_DO_PROJETO` pelo caminho da pasta.

## Limitações
- O PIB dos municípios mais recente é de 2023 (o IBGE publica com cerca de 2 anos de atraso).
- Não há estimativa de população para 2022 e 2023 (anos do Censo). O PIB per capita usa a população de 2024.
- **O ranking não mede a concorrência** (quantas farmácias já existem) nem a renda real das famílias.
- É uma ferramenta de apoio, e não substitui a visita ao local e a análise do ponto comercial.

## Documentos
[`prd.md`](prd.md) · [`spec.md`](spec.md) · [`agents.md`](agents.md) · [`prompts/`](prompts/)

## Como eu usei IA neste projeto
_(Preencher com as suas palavras: o que você pediu, o que a IA sugeriu, o que você conferiu e o que mudou por decisão sua.)_
