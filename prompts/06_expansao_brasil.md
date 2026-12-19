# Etapa 7 — Expansão para o Brasil inteiro

## Prompt 1
**Prompt:** Pedi para expandir o Radar para todos os estados e regiões do Brasil.

**Entrega da IA:** leitura do código da ingestão, da silver, da gold e do painel para ver o que estava preso ao Ceará, e uma lista de decisões que dependiam de mim (abrangência, forma do ranking e tratamento das capitais).

## Prompt 2
**Prompt:** Respondi às decisões: Brasil inteiro (27 UFs), ranking nacional com filtros por estado e região, e capitais no ranking, só Fortaleza fora.

**Entrega da IA:**
- `src/ingestao/rodar_tudo.py`: lista de municípios do Brasil (`/localidades/municipios`), consultas de população, PIB e Censo com `N6[all]` e Censo Escolar em lotes de 200 municípios (o Brasil inteiro não cabe numa URL só).
- `src/transformacao/bronze_para_silver.py`: lê a nova lista de municípios, junta os lotes do Censo Escolar e deduz a UF pelos dois primeiros dígitos do código quando o IBGE não informa.
- `src/transformacao/sql/04_cria_gold.sql`: colunas `uf`, `estado`, `regiao` e `capital`, a marcação das capitais (só Fortaleza fica fora do ranking, porque a rede já atua lá) e a coluna `posicao_uf` (posição dentro do estado).

**Ajustes meus:**
- Escolhi o Brasil inteiro, e não só o Nordeste ou alguns estados.
- Escolhi ranking nacional com filtros, em vez de uma nota separada por estado.
- Corrigi a IA: ela tinha tirado as 27 capitais do ranking. Só Fortaleza deve ficar fora, porque a rede já atua lá; as outras capitais podem ser bons mercados.

## Prompt 3
**Prompt:** Mostrei o Top 10 do Brasil inteiro (São Paulo em 1º, depois cidades pequenas de petróleo) e perguntei como resolver. Pedi para fazer o que a IA achasse mais coerente e colocar isso no trabalho.

**Entrega da IA:** troca da nota min-max por posição percentual (percentil) em `04_cria_gold.sql`, no `app.py` e no painel em HTML (`pharmageo_template.html`, com a referência nacional enviada por `painel_pharmageo.py`). Também atualizou o README, o `spec.md` e o `prd.md`.

**Ajustes meus:**
- Percebi que o ranking do Brasil ficava sem sentido: a escala entre o pior e o melhor município era esticada por São Paulo e pelas cidades de petróleo.
- Perguntei qual solução era mais coerente e aceitei os percentis, porque a mesma escala vale para qualquer estado e permite comparar cidades de estados diferentes (por exemplo, Ceará e Rio Grande do Norte).
- Mantive os pesos, os filtros e o layout do painel como estavam.

## Prompt 4
**Prompt:** Pedi um filtro com as regiões do Brasil em cima, para poder decidir entre Ceará e Rio Grande do Norte, e depois pedi para mudar todos os textos do trabalho, que ainda falavam só do Ceará.

**Entrega da IA:**
- `src/app/app.py`: filtro **Região do Brasil** em cima, filtro **Estado** com mais de um estado (para comparar) e **Mesorregião** como antes. Com vários estados, o nome da cidade aparece com a sigla, como "Natal (RN)".
- `src/app/painel_pharmageo.py`: malha do mapa de vários estados juntos e a referência nacional das notas.
- Textos do painel, do README, do `prd.md`, do `spec.md` e do `agents.md` atualizados para o Brasil (endpoints `localidades/municipios` e `N6[all]`, 5.570 municípios, escala nacional da nota).

**Ajustes meus:**
- Pedi as regiões do Brasil em cima porque faz mais sentido escolher a região antes do estado.
- Percebi que um estado por vez não permitia comparar Ceará e Rio Grande do Norte, e pedi o filtro com mais de um estado.
- Pedi para trocar os textos que ainda falavam só do Ceará, e mantive os textos históricos da pasta `prompts/` como registro.

## Prompt 5
**Prompt:** Disse que o foco é farmácia e não escola, e pedi para tirar os dados do Censo Escolar. Depois pedi para mudar todos os textos descritivos: apresentação, painel, README e os comentários do banco e dos scripts.

**Entrega da IA:**
- Remoção do Censo Escolar da ingestão, da silver, da gold, do painel e da planilha de exportação (a tabela antiga continua no banco, sem uso).
- Apresentação de 6 slides refeita para o Brasil (era feita de imagens e não dava para editar o texto), com `apresentacao.ppsx`, `.pdf` e uma versão editável.
- Revisão dos comentários dos scripts e do SQL, e das notas sobre o recorte do Ceará em `base_dados/`.

**Ajustes meus:**
- Pedi para tirar o nome de Fortaleza dos slides e para dizer "cidades" em vez de "municípios" no cartão do cliente.
- Percebi que o slide do ranking destacava o Ceará e pedi o foco no Brasil todo.
- A IA tinha colocado notas inventadas no slide do ranking. Só a primeira vinha dos meus dados, e as outras foram tiradas.

## Prompt 6
**Prompt:** Disse que preciso usar LLM e explicar, e escolhi um LLM dentro do painel, além de ter usado IA para construir o projeto.

**Entrega da IA:** `src/app/analise_ia.py` e o botão **Gerar análise com IA** na página Município. O LLM (Claude) recebe só os números da cidade que vêm do banco, e a instrução é não inventar dados e dizer o que precisa ser conferido em visita. Se não houver chave, o painel avisa e o resto funciona.

**Ajustes meus:**
- Decidi que o LLM só explica a nota e não a calcula, para o ranking continuar sendo auditável.
- Configurei a minha própria chave da API no `.env` e nos Secrets do Streamlit, e nunca no código.
