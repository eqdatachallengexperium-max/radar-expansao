# Etapa 1 — Planejamento

## Prompt 1
**Prompt:** Li o enunciado do Projeto Integrador 2 (Radar de Expansão). Meu cliente é uma rede de farmácias no Ceará. Escreva um `prd.md`, um `spec.md` e um `agents.md` para este projeto, usando os agregados 6579, 5938 e 7060 do IBGE e as séries 432 e 10813 do Banco Central.

**Entrega da IA:** primeira versão dos três documentos, com critérios do ranking (população, PIB per capita, crescimento, PIB total), modelo bronze/silver/gold, plano do n8n e regras para a IA.

**Ajustes meus:**
- Fiquei com a rede de farmácias; cheguei a considerar academia.
- Usei o Supabase porque o professor pediu.
- Perguntei se dava para usar um schema só e decidi manter os três (bronze, silver e gold).
- Os pesos do ranking mudaram depois da primeira versão: entrou o critério de idosos (65+).
- Escolhi o Ceará porque é uma base menor e mais fácil de conferir, e a arquitetura permite expandir depois para outros estados.
- Concordo com os pesos (população 25, PIB per capita 25, crescimento 20, idosos 20, PIB total 10): a rede quer cidades com muita gente, dinheiro circulando e crescimento, e o critério de idosos entra porque esse público compra mais medicamentos. No painel dá para mexer nos pesos e ver o ranking mudar.
- Deixei Fortaleza fora do ranking por decisão minha: a capital já tem muitas farmácias, e o objetivo é achar cidades novas para expandir. Isso também ajuda a nota, porque Fortaleza é muito maior que as outras e distorceria as notas de todas (cada critério é calculado entre os municípios, de 0 a 100). O projeto não mede concorrência, então essa é uma escolha de negócio, e não um resultado dos dados.
