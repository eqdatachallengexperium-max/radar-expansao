# Etapas 3 a 5 — Bronze, silver e gold

## Prompt 1
**Prompt:** Criar as três camadas no banco, buscar os dados do IBGE e do Banco Central e calcular o ranking.

**Entrega da IA:** scripts de ingestão (bronze), tratamento (silver) e SQL da gold, com um usuário próprio do Radar no banco.

## Prompt 2
**Prompt:** Pedi uma explicação simples, porque não tinha entendido o que estava sendo feito, e como ver os dados no banco.

**Entrega da IA:** explicação das camadas comparando com uma cozinha e o passo a passo para ver as tabelas no Supabase.

**Ajustes meus:**
- Conferi no Supabase que cada camada tem as suas tabelas e que a bronze guarda a resposta das APIs exatamente como veio.
- Conferi que a ingestão pode rodar de novo sem duplicar: o que já está na bronze é pulado, e cada execução fica registrada em `bronze.log_execucao`.
