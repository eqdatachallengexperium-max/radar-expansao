# Especificação Técnica — Radar de Expansão

Leia antes o `prd.md`. Este documento diz **como** construir.

## 1. Arquitetura

```
 IBGE (agregados 6579, 5938, 7060; localidades)      Banco Central (SGS 432, 10813)
              │                                                  │
              └────────────── src/ingestao (Python, requests) ───┘
                                      │  JSON exatamente como veio
                                      ▼
                           BRONZE  (schema bronze, jsonb)
                                      │  src/transformacao (Pandas + SQL)
                                      ▼
                           SILVER  (schema silver, modelo estrela)
                                      │  SQL
                                      ▼
                           GOLD    (schema gold, tabelas de consumo)
                                      │
                                      ▼
                          Streamlit (src/app) — link público
             n8n (segunda-feira) → dispara ingestão → silver → gold
```

Banco: **Supabase** (PostgreSQL), três schemas no mesmo banco: `bronze`, `silver`, `gold`. Acesso por um usuário próprio do Radar (`radar_app`), com permissão só nesses schemas. Nunca usar a senha do usuário `postgres`.

## 2. Fontes e endpoints

### 2.1 IBGE
| Dado | Endpoint | Observação |
|---|---|---|
| Municípios do Brasil | `GET /api/v1/localidades/municipios` | Base da dimensão (5.570). Cada um traz microrregião, mesorregião, UF e região |
| Municípios com micro/meso/região | `GET /api/v1/localidades/municipios` (aninhado) | Usar para região e mesorregião |
| População estimada | `GET /api/v3/agregados/6579/periodos/{ano}/variaveis/9324?localidades=N6[all]` | **Um ano por chamada.** Ver anos em `/api/v3/agregados/6579/periodos` |
| PIB dos Municípios (mil R$) | `GET /api/v3/agregados/5938/periodos/{ano}/variaveis/37?localidades=N6[all]` | Um ano por chamada. Atraso de cerca de 2 anos |
| IPCA mensal (Brasil) | `GET /api/v3/agregados/7060/periodos/{aaaamm}/variaveis/63?localidades=N1[all]` | Variação mensal. Buscar em lotes de 12 meses |

Base: `https://servicodados.ibge.gov.br`. Confirmar a lista de períodos disponíveis antes de ingerir (`.../agregados/{id}/periodos`).

### 2.2 Banco Central (SGS)
`https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa`

| Dado | Série | Periodicidade |
|---|---|---|
| Meta da Selic | 432 | Diária (muda em reuniões do Copom) |
| Dólar (venda) | 10813 | Diária |

**Regras:** datas obrigatórias; máximo de **10 anos por chamada**. Janela inicial: 2015 em diante, em lotes de 5 anos.

### 2.3 Achados da exploração das APIs (04/12/2026)
- **População (6579):** períodos 2001–2021, **2024, 2025 e 2026**. Não existem 2007, 2010, 2022 e 2023 (anos de Censo ou de transição).
- **PIB dos Municípios (5938):** vai de 2002 até **2023** (último ano publicado).
- **Consequência 1 — PIB per capita:** não há população estimada para 2023. Regra adotada: `PIB 2023 ÷ população 2024` (ano mais próximo), com os dois anos exibidos no dashboard.
- **Consequência 2 — crescimento:** as estimativas até 2021 e as de 2024 em diante usam bases diferentes (houve o Censo 2022 no meio). Comparar 2021 com 2024 distorce. Regra adotada: crescimento = **2024 → 2026** (as duas já pós-Censo).
- **Formato da resposta do IBGE:** `[{"variavel", "unidade", "resultados":[{"series":[{"localidade":{"id","nome"}, "serie":{"2025":"2578483"}}]}]}]`. Valores vêm como **texto**. Exemplo: Fortaleza 2025 = 2.578.483; PIB 2023 = 86.939.832 mil reais.
- **IPCA (7060):** a tabela só começa em janeiro de 2020. Para 2015–2019 usa-se a série histórica **1737** (mesma variável 63, variação mensal, mesmo formato). Na silver as duas viram uma série só (`fato_ipca_mensal`).
- **Banco Central (432):** responde JSON simples `[{"data":"dd/MM/aaaa","valor":"13.75"}]`, com valor em texto. Selic meta em 13,75 em nov/2026.

## 3. Como lidar com o limite da API do IBGE
- Nunca pedir "todos os anos" ou "várias variáveis" juntas: **uma variável + um período por chamada**.
- Os 5.570 municípios do Brasil cabem numa chamada por ano com `N6[all]` (no início do projeto eram os 184 do Ceará, com `N6[N3[23]]`).
- Pausa de 1 segundo entre chamadas, 3 tentativas com espera crescente (2 s, 4 s, 8 s) em caso de timeout ou erro 5xx.
- Cada chamada gera **um registro** na bronze, o que facilita reprocessar só o que falhou.

## 4. Modelo das tabelas

### 4.1 Bronze (dado como veio)
`bronze.respostas_api`

| Coluna | Tipo | Descrição |
|---|---|---|
| id | bigint identity PK | |
| fonte | text | `IBGE` ou `BCB` |
| endpoint | text | URL base sem parâmetros |
| parametros | jsonb | Parâmetros usados (período, variável, localidades, datas) |
| status_http | int | Código de retorno |
| resposta | jsonb | Corpo **inteiro**, sem alteração |
| ingerido_em | timestamptz default now() | |

Chave natural de controle: (`endpoint`, `parametros`). A bronze **só recebe inserts**, nunca update ou delete.

### 4.2 Silver (dado tratado, modelo estrela)
**Dimensões**
- `silver.dim_regiao` (id_regiao PK, nome, sigla)
- `silver.dim_estado` (id_uf PK, nome, sigla, id_regiao FK)
- `silver.dim_municipio` (id_municipio PK — código IBGE de 7 dígitos, nome, id_uf FK, mesorregiao, microrregiao)
- `silver.dim_calendario` (data PK, ano, mes, trimestre, semestre)

**Fatos**
- `silver.fato_populacao` (id_municipio FK, ano, populacao int) — PK (id_municipio, ano)
- `silver.fato_pib_municipio` (id_municipio FK, ano, pib_mil_reais numeric) — PK (id_municipio, ano)
- `silver.fato_macro_diario` (data FK, indicador text [`selic_meta` | `dolar_venda`], valor numeric) — PK (data, indicador)
- `silver.fato_ipca_mensal` (ano_mes date, variacao_pct numeric) — PK (ano_mes)

### 4.3 Gold (pronto para consumo)
| Tabela | Pergunta do PRD que responde |
|---|---|
| `gold.indicadores_municipio` | 2, 3, 4: uma linha por município, com população (último ano), PIB (último ano), PIB per capita, crescimento da população, e os anos usados |
| `gold.ranking_expansao` | 1 e 5: nota de cada critério (0 a 100), nota final, posição |
| `gold.contexto_macro` | 6: evolução mensal da Selic, do dólar e do IPCA |
| `gold.pesos_ranking` | Pesos usados, para o dashboard recalcular |

## 5. Regras de transformação

### Bronze para Silver
1. "Achatar" o JSON do IBGE: cada linha = localidade + período + valor.
2. Converter tipos: ano como inteiro, valores como numérico, datas do BCB (`dd/MM/aaaa`) como `date`.
3. Valores `"-"`, `"..."`, `"X"` e vazios viram **NULL**.
4. Padronizar o código do município em 7 dígitos (texto) para ligar todas as tabelas.
5. Remover duplicados, mantendo o registro com `ingerido_em` mais recente.
6. Bronze nunca é alterada. O reprocessamento lê dela de novo.

### Silver para Gold
1. `pib_per_capita = pib_mil_reais * 1000 / populacao`, com PIB 2023 e população do ano mais próximo (2024); gravar `ano_pib` e `ano_populacao` na linha.
2. `crescimento_pop_pct = (pop_2026 / pop_2024 - 1) * 100` (as duas estimativas são pós-Censo 2022 e comparáveis).
3. Nota de cada critério pela posição percentual (`percent_rank`, 0 a 100) entre todos os municípios elegíveis do Brasil (Fortaleza e municípios sem dados ficam fora). Escolhida no lugar do min-max porque, com o país inteiro, um município muito grande (São Paulo) ou muito rico (cidades de petróleo) estica a escala e distorce o ranking.
4. `nota_final = soma(peso_i * nota_i)` com os pesos de `gold.pesos_ranking` (padrão: população 25, PIB per capita 25, crescimento 20, PIB total 10, idosos 20).
5. `gold.contexto_macro`: Selic e dólar com a média do mês; IPCA já mensal.

## 6. Carga de dados novos (n8n)
Fluxo semanal (segunda-feira, 6h), exportado em `n8n/radar_expansao.json`:

| Bloco | Comando | O que faz |
|---|---|---|
| 0. Verificar dados novos | `python -m src.ingestao.verificar_novidades` | Pergunta ao IBGE os períodos de cada tabela (`/agregados/{id}/periodos`), confere na bronze se cada chamada (endpoint + parâmetros) já existe e vê se a última data do BCB ficou para trás. **Não grava nada.** Imprime `NOVIDADE=sim` ou `NOVIDADE=nao` |
| Há dado novo? | (bloco "se" do n8n) | Com `NOVIDADE=sim` segue para os blocos 1 a 4. Com `NOVIDADE=nao`, termina em "Sem dado novo (nada a fazer)" |
| 1. Buscar dados (bronze) | `python -m src.ingestao.rodar_tudo` | Busca **só o que é novo** (o que já está na bronze é pulado) e registra em `bronze.log_execucao` |
| 2. Tratar dados (silver) | `python -m src.transformacao.bronze_para_silver` | Achata o JSON e faz "inserir ou atualizar" |
| 3. Recalcular ranking (gold) | `python -m src.transformacao.executar_sql src/transformacao/sql/04_cria_gold.sql` | Recria a gold por inteiro a partir da silver |
| 4. Testes de qualidade | `python -m src.transformacao.conferir_qualidade` | Falha se alguma verificação da Seção 6.1 não passar |

Qualquer bloco que falhe leva ao **e-mail de aviso** e interrompe o fluxo. Guardar print de uma execução bem-sucedida em `prints/`.

### 6.1 Testes de qualidade
`src/transformacao/conferir_qualidade.py` sai com código 1 se alguma verificação falhar (e o n8n interrompe o fluxo):
- **Bronze:** há respostas do IBGE e do BCB, e todas as guardadas têm HTTP 200.
- **Silver:** `dim_municipio` com cerca de 5.570 municípios (hoje 5.571), `dim_estado` com 27 estados, `dim_regiao` com 5 regiões, fatos de população, PIB e macro não vazios.
- **Gold:** `indicadores_municipio` com o mesmo número de municípios da silver; ranking não vazio, com todos os elegíveis, sem município repetido, com notas entre 0 e 100, posição 1 existente, sem Fortaleza; pesos com soma maior que zero; contexto macro não vazio.
- **Aviso (não falha):** contexto macro com mais de 120 dias de atraso.

### 6.2 Rastreabilidade
Qualquer número do painel chega ao dado original: gold, silver (por código de município e ano) e bronze (por endpoint e parâmetros), onde está o JSON exatamente como a API devolveu. O README traz uma consulta de exemplo. A silver ainda não guarda o `id` da linha da bronze em cada registro; isso fica como evolução possível.

## 7. Stack e como rodar
- Python 3.11+, `requests`, `pandas`, `psycopg[binary]` (ou `SQLAlchemy`), `python-dotenv`, `streamlit`, `plotly`.
- Banco: Supabase (PostgreSQL).
- Automação: n8n.
- Dashboard: Streamlit Cloud.

```
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      # preencher DATABASE_URL
python -m src.ingestao.rodar_tudo
python -m src.transformacao.bronze_para_silver
python -m src.transformacao.executar_sql src/transformacao/sql/04_cria_gold.sql
streamlit run src/app/app.py
```

## 8. Dashboard (Streamlit)
Filtros da barra lateral: **Região do Brasil** (inclui "Todas as regiões"), **Estado** (um ou mais, para comparar estados, mesmo de regiões diferentes) e **Mesorregião**. As notas têm a mesma escala nacional, então a comparação entre estados é válida. Abas: **Síntese executiva**, **Cenário macroeconômico**, **Atratividade territorial**, **Ranking municipal** (com filtros por estado e região, sliders de peso), **Município**, **Explorar os dados** e **Metodologia**. Lê **apenas** o schema `gold`, com um usuário de leitura.

## 9. Segurança
- Nenhuma senha ou URL de banco no código ou no GitHub; só em `.env` (fora do Git) e nos Secrets do Streamlit Cloud e do n8n.
- O Streamlit usa um usuário só com `SELECT` no schema `gold`.


## Atualização: mais dados
- População 2012–2021 e 2024–2026; PIB 2010–2023 (IBGE não publicou população de 2022 e 2023 por causa do Censo).
- Novo critério do ranking: **% de pessoas com 65+ anos** (Censo 2022, tabela 9514, variável 93, classificações 2[6794], 287[idades], 286[113635]). Pesos padrão: população 25, PIB per capita 25, crescimento 20, PIB total 10, idosos 20.
- IPCA por grupo: tabela 7060, variável 63, classificação 315 (grupos 7170, 7445, 7486, 7558, 7625, 7660, 7712, 7766, 7786), de 2020 em diante. Tabelas: `silver.fato_ipca_grupo`, `gold.ipca_grupo`.
- Novas tabelas: `silver.fato_idosos_censo`, `gold.serie_municipio`.
- Concorrência (nº de farmácias) fica fora por falta de fonte municipal simples no IBGE.

## 10. Decisões de projeto (e por quê)
| Decisão | Motivo |
|---|---|
| Nota por **percentil** (`percent_rank`), e não min-max | No Brasil inteiro, São Paulo e as cidades de petróleo esticavam a escala do min-max, e o primeiro ranking nacional ficou sem sentido. O percentil não é distorcido por valores extremos |
| Escala **nacional** com filtros, e não uma nota por estado | Permite comparar cidades de estados diferentes (por exemplo, Ceará e Rio Grande do Norte) |
| Só **Fortaleza** fora do ranking | A rede já atua nela. As outras capitais podem ser bons mercados, e o filtro de porte do painel decide se aparecem |
| Concorrência **fora** da nota | Não há fonte municipal simples no IBGE. Registrado como limitação e próximo passo |
| **Sem Censo Escolar** | O cliente é uma rede de farmácias. A tabela `silver.fato_escola_municipio` ficou no banco, sem uso |
| Uma variável e um período por chamada ao IBGE | Respeita o limite da API e permite reprocessar só o que falhou |
| Bronze só recebe `INSERT` | É o "cofre": se algo der errado nas camadas de cima, recomeça-se dali sem chamar a API |
