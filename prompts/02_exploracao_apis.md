# Etapa 2 — Exploração das APIs

## Prompt 1
**Prompt:** Teste as chamadas do IBGE (agregados 6579, 5938, 7060) e do Banco Central (432, 10813) e me diga quais anos existem e como é o formato da resposta.

**Entrega da IA:** lista de períodos de cada agregado, exemplo real de resposta (Fortaleza e Caucaia), o script `src/ingestao/explorar_apis.py` e uma seção de achados no `spec.md`.

**Descobertas:**
- População (6579) só tem 2024, 2025 e 2026 depois de 2021; PIB (5938) vai até 2023.
- Comparar população antes e depois do Censo 2022 distorce o crescimento; usar 2024 → 2026.
- Valores vêm como texto e precisam de conversão na silver.

**Ajustes meus:**
- A tabela 7060 só tem IPCA a partir de 2020; para 2015 a 2019 passou a ser usada a série 1737.
- Conferi nas respostas reais (Fortaleza e Caucaia) que os valores vêm como texto, que não existe população de 2022 e 2023 e que o PIB só vai até 2023. Por isso a silver converte os tipos e a gold usa o PIB de 2023 com a população de 2024.
