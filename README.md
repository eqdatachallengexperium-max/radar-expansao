# Radar de Expansão — PharmaGeo BI

## ▶️ [VER A APRESENTAÇÃO (clique aqui)](https://view.officeapps.live.com/op/view.aspx?src=https%3A%2F%2Fraw.githubusercontent.com%2Feqdatachallengexperium-max%2Fradar-expansao%2Fmain%2Fapresentacao.ppsx)

Cliente: rede de farmácias com sede em Fortaleza (CE).
Pergunta: **onde abrir as próximas 5 unidades no Ceará?**

O projeto busca dados públicos (IBGE e Banco Central), organiza em um banco de dados e mostra um **ranking de municípios** em um painel, com um cenário econômico para ajudar a decidir o momento da expansão.

> Link do painel: https://radar-expansao-ktpja6ap3ufajdn72jzwn2.streamlit.app

**Apresentação (slides):** [abrir a apresentação](https://github.com/eqdatachallengexperium-max/radar-expansao/blob/main/apresentacao.pdf) · [ver como slides no navegador](https://view.officeapps.live.com/op/view.aspx?src=https%3A%2F%2Fraw.githubusercontent.com%2Feqdatachallengexperium-max%2Fradar-expansao%2Fmain%2Fapresentacao.ppsx)

## Telas do painel

**Início**

![Início](prints/inicio.png)

**Ranking municipal**

![Ranking](prints/ranking.png)

**Mapa de atratividade**

![Mapa](prints/mapa.png)

**Município**

![Município](prints/cidade.png)

**Cenário macroeconômico**

![Economia](prints/economia.png)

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

## Conteúdo do pacote
| Pasta / arquivo | O que é |
|---|---|
| `src/app/` | Painel Streamlit **Radar de Expansão · PharmaGeo BI** (`app.py`, `painel_pharmageo.py`, `pharmageo_template.html`) |
| `src/ingestao/`, `src/transformacao/` | Pipeline: APIs → bronze → silver → gold, e os SQL de criação das camadas |
| `src/carregar_base.py` | Carrega a base trabalhada (`base_dados/csv`) no Supabase, sem chamar as APIs |
| `base_dados/csv/` | A base de dados trabalhada, em CSV: as tabelas da silver e uma cópia do ranking e do contexto macro publicados |
| `base_dados/radar_expansao_base.sql` | A mesma base em um único SQL para colar no SQL Editor do Supabase (cria a silver, grava os dados e recalcula a gold) |
| `base_dados/dados_radar.xlsx` | Planilha exportada do banco, uma aba por assunto |
| `base_dados/malha_ceara_municipios.geojson` | Limites dos 184 municípios (IBGE), para o mapa abrir mesmo sem internet |
| `pharmageo/PharmaGeo_BI.html` | Versão do painel em um único HTML, com os dados embutidos (abre direto no navegador) |
| `.vscode/` | Configuração do VS Code: extensões recomendadas, botões de execução (F5) e tarefas |
| `.github/workflows/` | GitHub Actions: conferência do código a cada push e atualização semanal dos dados |
| `.env.example` | Modelo do arquivo de conexão com o Supabase |

### Tabelas da base (`base_dados/csv/`)
| Arquivo | Linhas | Conteúdo |
|---|---:|---|
| `silver_dim_municipio.csv` | 184 | Municípios do Ceará, mesorregião e microrregião |
| `silver_fato_populacao.csv` | 2.392 | População estimada, 2012–2021 e 2024–2026 |
| `silver_fato_pib_municipio.csv` | 2.576 | PIB municipal (mil R$), 2010–2023 |
| `silver_fato_idosos_censo.csv` | 184 | População total e com 65+ anos (Censo 2022) |
| `silver_fato_macro_diario.csv` | 7.347 | Selic meta e dólar venda, diários desde 2015 |
| `silver_dim_calendario.csv` | 4.356 | Datas da série diária |
| `silver_fato_ipca_mensal.csv` | 142 | IPCA mensal |
| `silver_fato_inpc_mensal.csv` | 82 | INPC mensal |
| `silver_fato_escola_municipio.csv` | 3.312 | Matrículas e escolas (Censo Escolar) |
| `gold_ranking_snapshot.csv` | 183 | Ranking publicado (para conferência) |
| `gold_contexto_macro_snapshot.csv` | 144 | Selic, dólar, IPCA e INPC por mês (para conferência) |

O IPCA por grupo de despesa não está nos CSVs (o painel não usa). Ele vem no pipeline completo pelas APIs.

## Como rodar no VS Code
Pré-requisitos: [Python 3.12+](https://www.python.org/downloads/), [Git](https://git-scm.com/) e o [VS Code](https://code.visualstudio.com/).

1. **Abra a pasta** no VS Code (`Arquivo > Abrir Pasta…`). Aceite instalar as extensões recomendadas.
2. **Crie o ambiente**: `Terminal > Executar Tarefa… > 1. Criar ambiente e instalar pacotes`. Ou, no terminal:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate             # PowerShell / CMD   (Git Bash: source .venv/Scripts/activate)
   pip install -r requirements.txt
   ```
   Depois escolha o interpretador `.venv` (`Ctrl+Shift+P > Python: Select Interpreter`).
3. **Ligue ao Supabase** (passos abaixo) e crie o arquivo `.env` a partir do `.env.example`.
4. **Carregue a base**: tarefa `2. Carregar a base no Supabase` (ou `python -m src.carregar_base`).
5. **Abra o painel**: aperte **F5** com "Painel (Streamlit)" selecionado, ou rode `streamlit run src/app/app.py`. Ele abre em http://localhost:8501.

## Como ligar ao Supabase
1. Em [supabase.com](https://supabase.com/dashboard), abra o projeto (se aparecer **Paused**, clique em **Restore project**) ou crie um novo na região São Paulo.
2. No **SQL Editor**, rode o `src/transformacao/sql/01_cria_schemas.sql`, trocando `TROQUE_AQUI` por uma senha forte (só letras e números). Isso cria o usuário `radar_app` e os schemas `bronze`, `silver` e `gold`. Se o projeto já tem esse usuário, pule este passo.
3. Carregue a base de **um** destes jeitos:
   - **Pelo VS Code:** `python -m src.carregar_base` (precisa do `.env`); ou
   - **Pelo navegador:** cole o `base_dados/radar_expansao_base.sql` no SQL Editor e clique em **Run**.
4. Em **Project Settings > Database > Connection string > Transaction pooler**, copie a conexão (porta 6543), troque o usuário por `radar_app.<ref-do-projeto>` e a senha pela do passo 2, e cole no `.env`.
5. Confira: `python -m src.transformacao.conferir_gold` mostra o top 10.

Para atualizar tudo direto das APIs (bronze → silver → gold), em vez dos CSVs:
```bash
python -m src.transformacao.executar_sql src/transformacao/sql/02_cria_bronze.sql
python -m src.transformacao.executar_sql src/transformacao/sql/03_cria_silver.sql
python -m src.ingestao.rodar_tudo                  # bronze
python -m src.transformacao.bronze_para_silver     # silver
python -m src.transformacao.executar_sql src/transformacao/sql/04_cria_gold.sql   # gold
```
Para exportar tudo para o Excel: `python -m src.exportar_excel`.

## Como publicar no GitHub
```bash
git init
git add .
git commit -m "Radar de Expansão - PharmaGeo BI"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/radar-expansao.git
git push -u origin main
```
Antes do commit, confira com `git status` que o `.env` **não** aparece na lista (ele está no `.gitignore`).

No GitHub:
- **Verificar código** roda sozinho a cada push.
- **Atualizar dados** roda toda segunda às 7h e pelo botão *Run workflow*. Para funcionar, cadastre o segredo `DATABASE_URL` em *Settings > Secrets and variables > Actions*.
- **Streamlit Cloud** (opcional): em [share.streamlit.io](https://share.streamlit.io), crie um app apontando para `src/app/app.py` e cole o conteúdo do `.streamlit/secrets.toml.example` (com a sua conexão) em *Secrets*.

## Atualização automática (n8n)
O arquivo [`n8n/radar_expansao.json`](n8n/radar_expansao.json) é um fluxo que roda toda segunda-feira, às 6h: busca só os dados novos (bronze), atualiza a silver e recalcula a gold. Cada execução é registrada em `bronze.log_execucao`. Se uma etapa falhar, o fluxo para e envia um e-mail de aviso.

Como usar (Windows):
1. Inicie o n8n liberando o bloco de comandos: `set NODES_EXCLUDE=[]` e depois `n8n start`.
2. Em http://localhost:5678, crie um workflow e use **Import from file** com `n8n/radar_expansao.json`.
3. Confira o caminho da pasta do projeto e do Python (`venv-radar`) nos três blocos de comando.
4. No bloco **Avisar erro por e-mail**, escolha sua credencial do Gmail e o destinatário.
5. Teste com **Execute workflow** e, para ativar a rotina semanal, clique em **Publish**. O n8n precisa estar aberto e o computador ligado na segunda-feira.

## Limitações
- O PIB dos municípios mais recente é de 2023 (o IBGE publica com cerca de 2 anos de atraso).
- Não há estimativa de população para 2022 e 2023 (anos do Censo). O PIB per capita usa a população de 2024.
- **O ranking não mede a concorrência** (quantas farmácias já existem) nem a renda real das famílias.
- É uma ferramenta de apoio, e não substitui a visita ao local e a análise do ponto comercial.

## Documentos
[`prd.md`](prd.md) · [`spec.md`](spec.md) · [`agents.md`](agents.md) · [`prompts/`](prompts/)

## Como eu usei IA neste projeto
_(Preencher com as suas palavras: o que você pediu, o que a IA sugeriu, o que você conferiu e o que mudou por decisão sua.)_
