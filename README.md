# Radar de Expansão — PharmaGeo BI

## ▶️ [VER A APRESENTAÇÃO (clique aqui)](https://view.officeapps.live.com/op/view.aspx?src=https%3A%2F%2Fraw.githubusercontent.com%2Feqdatachallengexperium-max%2Fradar-expansao%2Fmain%2Fapresentacao.ppsx)

Cliente: rede de farmácias com sede em Fortaleza (CE).
Pergunta: **onde abrir as próximas 5 unidades no Brasil?** O painel cobre os 27 estados: dá para escolher a região, um ou mais estados e comparar as cidades.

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

### Como a ingestão respeita o limite da API do IBGE
O IBGE derruba a resposta quando se pede muito de uma vez. Por isso o Radar **nunca pede tudo numa chamada só**. Cada chamada traz **uma variável e um período**: um ano de população (agregado 6579), um ano de PIB (5938), o Censo 2022 de idosos (9514) e um mês de cada índice de preços (IPCA e INPC). Os 5.570 municípios vêm juntos (`N6[all]`) porque, para um único ano e uma única variável, a resposta cabe no limite. Se alguma chamada falhar, o script espera e tenta de novo, uma por vez, e registra o erro em `bronze.log_execucao`. Para o Banco Central, as datas são obrigatórias e cada chamada cobre no máximo 10 anos; a carga seguinte pede só o período depois da última data já guardada.

## Fontes de dados
| Dado | Fonte |
|---|---|
| Municípios do Brasil (5.570, com estado e região), população (estimativas 2012–2021 e 2024–2026) | IBGE |
| PIB dos municípios (2010–2023) | IBGE |
| Pessoas com 65 anos ou mais (Censo 2022) | IBGE |
| IPCA, IPCA por grupo e INPC | IBGE |
| Selic (meta) e dólar | Banco Central (SGS 432 e 10813) |
| Matrículas e escolas (Censo Escolar, MEC/INEP) | IBGE (pesquisa Cidades) |

## Como o ranking é calculado
Cada município recebe uma nota de 0 a 100 em cinco critérios. Em cada critério, a nota é a posição do município entre todos os do Brasil (percentil): 80 significa que ele está melhor que 80% dos municípios. Assim dá para comparar cidades de estados diferentes, e uma cidade muito grande não estica a escala das outras. A nota final é a média ponderada.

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
| `base_dados/csv/` | Base de dados em CSV: **recorte do Ceará (184 municípios)** do início do projeto. A base do Brasil inteiro está no banco e é gerada pelo pipeline |
| `base_dados/radar_expansao_base.sql` | A mesma base em um único SQL para colar no SQL Editor do Supabase (cria a silver, grava os dados e recalcula a gold) |
| `base_dados/dados_radar.xlsx` | Planilha exportada do banco, uma aba por assunto |
| `base_dados/malha_ceara_municipios.geojson` | Limites dos municípios do Ceará (IBGE), para o mapa do Ceará abrir sem internet. Os outros estados baixam a malha do IBGE |
| `pharmageo/PharmaGeo_BI.html` | Versão do painel em um único HTML, com os dados embutidos (abre direto no navegador) |
| `.vscode/` | Configuração do VS Code: extensões recomendadas, botões de execução (F5) e tarefas |
| `.github/workflows/` | GitHub Actions: conferência do código a cada push e atualização semanal dos dados |
| `.env.example` | Modelo do arquivo de conexão com o Supabase |
| `docs/` | Exploração das APIs, com o que foi observado e que sustenta as regras do `spec.md` |
| `prints/` | Prints do painel e da execução do fluxo no n8n |
| `src/transformacao/conferir_qualidade.py` | Testes de qualidade das três camadas (usado no fim do fluxo do n8n) |
| `src/ingestao/verificar_novidades.py` | Verifica se há dado novo nas APIs (usado no começo do fluxo do n8n) |

### Tabelas da base (`base_dados/csv/`, recorte do Ceará)
As contagens abaixo são do recorte do Ceará. No banco, depois do pipeline, a silver tem os 5.570 municípios do Brasil. A tabela de escolas é do início do projeto e não é mais usada.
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
O arquivo [`n8n/radar_expansao.json`](n8n/radar_expansao.json) é um fluxo que roda toda segunda-feira, às 6h: primeiro **verifica se há dado novo** nas APIs; se houver, busca só o que é novo (bronze), atualiza a silver, recalcula a gold e roda os **testes de qualidade**. Se não houver nada novo, o fluxo termina sem mexer no banco. Cada execução é registrada em `bronze.log_execucao`. Se uma etapa falhar, o fluxo para e envia um e-mail de aviso.

**Como o fluxo sabe se há dado novo:** o primeiro bloco roda `python -m src.ingestao.verificar_novidades`. Ele pergunta ao IBGE quais períodos existem hoje (`/agregados/{tabela}/periodos`), confere no banco se cada chamada (endereço mais parâmetros) já está na bronze e vê se a última data do Banco Central ficou para trás. Ele não grava nada e imprime `NOVIDADE=sim` ou `NOVIDADE=nao`. O bloco **Há dado novo?** decide o caminho: com novidade, segue para as etapas 1 a 4; sem novidade, vai para **Sem dado novo (nada a fazer)**. Qualquer erro, inclusive de teste de qualidade, para o fluxo e envia um e-mail.

Execução do fluxo no n8n, sem dado novo: o bloco **0. Verificar dados novos** responde `NOVIDADE=nao`, e o fluxo termina em **Sem dado novo (nada a fazer)**.

![Execução do fluxo no n8n](prints/n8n_execucao_sem_novidade.png)

Como usar (Windows):
1. Inicie o n8n liberando o bloco de comandos: `set NODES_EXCLUDE=[]` e depois `n8n start`.
2. Em http://localhost:5678, crie um workflow e use **Import from file** com `n8n/radar_expansao.json`.
3. Confira o caminho da pasta do projeto e do Python (`venv-radar`) nos cinco blocos de comando (0 a 4).
4. No bloco **Avisar erro por e-mail**, escolha sua credencial do Gmail e o destinatário.
5. Teste com **Execute workflow** e, para ativar a rotina semanal, clique em **Publish**. O n8n precisa estar aberto e o computador ligado na segunda-feira.

## Como conferir a qualidade e rastrear um número
**Testes de qualidade.** O script [`src/transformacao/conferir_qualidade.py`](src/transformacao/conferir_qualidade.py) confere as três camadas e **falha** (código de saída 1) se algo estiver errado, em vez de dizer "sucesso" com uma gold vazia. Ele verifica, entre outras coisas: respostas do IBGE e do Banco Central na bronze, todas com HTTP 200; 27 estados, 5 regiões e cerca de 5.570 municípios na silver; todos os municípios na gold; ranking sem repetidos, com notas entre 0 e 100 e sem Fortaleza; e contexto macro preenchido. Para rodar:

```bash
python -m src.transformacao.conferir_qualidade
```

No n8n, esse teste é o último bloco do fluxo (**4. Testes de qualidade**): se algum teste falhar, o fluxo para e envia o e-mail de aviso.

**Rastreabilidade (do painel até a resposta original).** A silver e a gold são calculadas só a partir da bronze, que guarda o JSON exatamente como o IBGE e o Banco Central enviaram, com a fonte, o endereço e os parâmetros usados, a data e o status HTTP. Para conferir um número, compare a silver com a bronze. Exemplo com a população de Sobral (código IBGE 2312908) em 2025, no SQL Editor do Supabase:

```sql
-- o que está na silver (e na gold)
select populacao from silver.fato_populacao where id_municipio = '2312908' and ano = 2025;

-- o que veio da API, na bronze
select r.id, r.ingerido_em, r.endpoint, s->'localidade'->>'nome' as municipio, s->'serie'->>'2025' as populacao_original
from bronze.respostas_api r,
     jsonb_array_elements(r.resposta->0->'resultados'->0->'series') s
where r.endpoint like '%/agregados/6579/variaveis/9324'
  and r.parametros->>'periodo' = '2025'
  and s->'localidade'->>'id' = '2312908';
```

O elo entre as camadas é o código do município e o período, e a chave de cada resposta na bronze é o endereço mais os parâmetros. A silver ainda não guarda o número da linha da bronze em cada registro (um próximo passo possível).

## Limitações
- **Concorrência:** o ranking não mede quantas farmácias já existem em cada cidade, nem a renda real das famílias. O IBGE não tem uma tabela municipal simples de farmácias; a fonte natural seria o CNES. É o próximo passo mais importante.
- **PIB per capita inflado:** em cidades com muita arrecadação de petróleo, o PIB per capita é alto sem refletir o poder de compra. A nota por percentil e o peso de 25% limitam o efeito, mas é preciso conferir em visita.
- **Cidades pequenas:** sem filtro de porte, municípios com poucos habitantes podem aparecer bem colocados. Por isso o painel traz o filtro "Só cidades médias" (50 a 500 mil habitantes), ligado por padrão. Ele também deixa de fora as capitais maiores, como Manaus e Maceió: desmarque o filtro para vê-las.
- **Defasagem dos dados:** o PIB mais recente é de 2023 (o IBGE publica com cerca de 2 anos de atraso). Não há estimativa de população para 2022 e 2023 (anos do Censo), então o PIB per capita usa a população de 2024.
- **Idosos:** a porcentagem de pessoas com 65 anos ou mais vem do Censo 2022 (um único ano).
- É uma ferramenta de apoio, e não substitui a visita ao local e a análise do ponto comercial.

## Expansão para o Brasil
O projeto começou só com o Ceará e foi ampliado para o país inteiro, sem mudar o painel:
- **Dados:** a ingestão busca os 5.570 municípios (`N6[all]`), com estado e região. A gold ganhou `uf`, `estado`, `regiao`, `capital` e `posicao_uf`.
- **Painel:** os filtros são **Região do Brasil**, **Estado** (um ou mais, para comparar) e **Mesorregião**. Com mais de um estado, o nome da cidade aparece com a sigla, como "Natal (RN)".
- **Nota:** posição percentual entre todos os municípios elegíveis do Brasil. Como a escala é a mesma para o país, dá para comparar cidades de estados diferentes, por exemplo Ceará e Rio Grande do Norte.
- **Capitais:** entram no ranking e ficam marcadas na coluna `capital`. Só Fortaleza fica fora, porque a rede já atua lá.
- **Escolas:** o Censo Escolar foi retirado do pipeline, porque o foco é farmácia.
- **`base_dados/`:** é a cópia de entrega, só do Ceará. Para ter o Brasil inteiro, rode a ingestão, a silver e a gold.

## Documentos
| Documento | O que responde |
|---|---|
| [`prd.md`](prd.md) | **O quê e por quê:** cliente, perguntas de negócio, critérios e pesos do ranking, escopo e limitações |
| [`spec.md`](spec.md) | **Como:** arquitetura, endpoints, modelo das tabelas, regras de transformação, n8n, testes de qualidade e decisões do projeto |
| [`docs/exploracao-apis.md`](docs/exploracao-apis.md) | **Evidências:** o que foi observado nas APIs e que sustenta as regras do `spec.md` |
| [`agents.md`](agents.md) | **Regras de trabalho** da IA neste repositório |
| [`prompts/`](prompts/) | **Registro do uso de IA:** o prompt, o que a IA entregou e o que eu ajustei |

## Como eu usei IA neste projeto
Usei um LLM (Claude, da Anthropic) como parceiro de desenvolvimento, em conversas passo a passo. Eu defini o cliente, a pergunta e as decisões; o LLM ajudou a escrever, explicar e acelerar. O registro dos prompts está em [`prompts/`](prompts/): um arquivo por etapa, com o prompt, o que a IA entregou e os meus ajustes. A IA guardou uma cópia `.bak_*` de cada arquivo antes de alterá-lo.

**Onde o LLM ajudou**
- **Planejamento:** primeiro rascunho do `prd.md`, do `spec.md` e do `agents.md`, que eu li e ajustei para o meu projeto.
- **Exploração das APIs:** entender o formato do JSON do IBGE e as séries do Banco Central (limites, valores ausentes, períodos).
- **Código:** scripts de ingestão (bronze), transformação (silver), SQL da gold e o painel Streamlit.
- **Automação:** montagem do fluxo semanal no n8n, com aviso de erro por e-mail.
- **Expansão para o Brasil:** adaptar a ingestão (todos os municípios, `N6[all]`), a silver, a gold (estado, região e capital), o painel (filtros de região e estado) e os textos.
- **Entrega:** textos do README e a apresentação de 6 slides.

**O que eu conferi e decidi sozinha**
- Escolhi o cliente (rede de farmácias), comecei pelo Ceará (base menor), depois ampliei para o Brasil inteiro, e deixei Fortaleza fora do ranking, porque a rede já atua lá.
- Quis poder comparar estados, por exemplo Ceará e Rio Grande do Norte, e pedi as regiões do Brasil no topo dos filtros.
- Mantive o foco em farmácia e pedi para tirar os dados de escolas.
- Defini os critérios e os pesos do ranking, e testei os resultados no painel.
- Rodei cada etapa no meu terminal e conferi a saída: as contagens da silver (5.570 municípios e 27 estados) e o Top 10 da gold.
- Configurei meu próprio banco no Supabase, com usuários separados (um de escrita e um só de leitura para o painel).
- Mantive o visual do painel que eu queria, pedindo só o que faltava.
- Fiz eu mesma os commits e o `git push`, e nunca coloquei chaves no código (`.env` fica fora do GitHub).

**Onde precisei corrigir o LLM**
- A IA tirou todas as capitais do ranking. Corrigi: só Fortaleza fica fora, porque a rede já atua lá; as outras capitais podem ser bons mercados.
- O painel mostrava um estado por vez e não dava para comparar Ceará e Rio Grande do Norte. Pedi o filtro com mais de um estado.
- O primeiro ranking do Brasil colocava São Paulo à frente de cidades pequenas de petróleo, porque a escala min-max era esticada pelos extremos. Perguntei como resolver, e a IA propôs a nota por posição percentual, que aceitei.
- Textos do painel, do README e da apresentação ainda falavam só do Ceará. Pedi para revisar tudo.
- Os demais ajustes estão anotados em cada arquivo de `prompts/`, na parte "Ajustes meus".

**Aprendizado:** o LLM acelera, mas erra e não vê o meu banco nem o meu painel. Por isso li cada entrega, rodei o pipeline do início ao fim, conferi os números e as saídas de cada etapa antes de aceitar.
