# agents.md — Regras da casa para a IA

Este arquivo diz como a IA deve trabalhar neste repositório. Leia-o inteiro antes de cada tarefa.

## 1. Antes de qualquer tarefa
1. Leia `prd.md` (o que o cliente quer) e `spec.md` (como construir).
2. Se a tarefa mudar o modelo de tabelas, as fontes ou os critérios do ranking, **atualize o `spec.md` ou o `prd.md` na mesma entrega**.
3. Em caso de dúvida sobre regra de negócio, pergunte. Não invente.

## 2. Estrutura de pastas
```
radar-expansao/
├── prd.md, spec.md, agents.md, README.md
├── prompts/            registro dos prompts usados (um arquivo por etapa)
├── src/
│   ├── ingestao/       chamadas às APIs e gravação na bronze
│   ├── transformacao/  bronze → silver → gold (Python e SQL)
│   │   └── sql/        scripts .sql numerados (01_..., 02_...)
│   └── app/            Streamlit (só lê a gold)
├── n8n/                workflow exportado (.json)
├── prints/             prints do painel e da execução do n8n
├── requirements.txt, .env.example, .gitignore
```

## 3. Convenções de nomes
- Tabelas e colunas em **snake_case**, sem acento, em português: `fato_populacao`, `pib_per_capita`.
- Prefixos: `dim_` para dimensões, `fato_` para fatos (silver); a gold usa nomes de negócio.
- Códigos de município: **texto de 7 dígitos** (código IBGE).
- Arquivos Python em snake_case; funções em verbo no infinitivo: `buscar_populacao`, `gravar_bronze`.
- Scripts SQL numerados na ordem de execução: `01_cria_schemas.sql`, `02_bronze.sql`...

## 4. O que a IA SEMPRE deve fazer
- Ler `prd.md` e `spec.md` antes de começar.
- Gravar na bronze **a resposta exata** da API, junto com fonte, endpoint, parâmetros e data/hora.
- Dividir as chamadas ao IBGE: **uma variável e um período por vez**.
- Tratar erros de rede (`try/except`, novas tentativas, `timeout`) e registrar o que falhou.
- Fazer scripts **idempotentes**: rodar duas vezes não pode duplicar dados.
- Ler segredos de variáveis de ambiente (`.env`), nunca do código.
- Explicar, em uma frase, o que mudou e por quê, na mensagem do commit.
- Salvar em `prompts/` o prompt usado, o que a IA entregou e o que foi ajustado.

## 5. O que a IA NUNCA deve fazer
- Apagar, atualizar ou transformar dados da **bronze** (só `INSERT`).
- Colocar senhas, chaves, URLs de banco ou tokens no código, no README ou em commits.
- Usar o usuário `postgres` ou conceder permissões amplas. O Radar usa o usuário próprio `radar_app`.
- Alterar o modelo de tabelas sem atualizar o `spec.md`.
- Criar tabela na gold que não responda a uma pergunta do `prd.md`.
- Copiar dados da internet para dentro do código (tudo vem das APIs oficiais).
- Fazer `git push --force`, commitar `.env` ou arquivos de dados grandes.
- Considerar uma tarefa concluída sem rodar o código ou a consulta e conferir o resultado.
- Inventar números, notas ou resultados (em slides, README ou painel): todo número vem do banco ou da API.
- Mexer em telas ou partes do sistema que não foram pedidas.

## 6. Padrão de commits
Formato: `tipo: resumo curto no imperativo`
Tipos: `docs`, `feat`, `fix`, `refactor`, `data`, `chore`.
Exemplos:
- `docs: escreve prd.md com critérios do ranking`
- `feat: ingere população do IBGE por ano na bronze`
- `fix: trata "-" como nulo na silver`
Commits pequenos e frequentes, um assunto por commit.

## 7. Qualidade
- Depois de cada carga, rodar `python -m src.transformacao.conferir_qualidade` e conferir contagens (ex.: 5.570 municípios do Brasil) e valores nulos. Se um teste falhar, corrigir antes de seguir.
- Comentários em português, só onde o "porquê" não é óbvio.
- Funções curtas e com nome claro; sem código repetido entre ingestão da população e do PIB.
