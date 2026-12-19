# Exploração das APIs (evidências)

Registro do que foi observado nas APIs do IBGE e do Banco Central antes de construir o pipeline. As regras do `spec.md` (divisão das chamadas, anos usados, tratamento de nulos) vêm daqui.

## IBGE (`servicodados.ibge.gov.br`)

| Tabela (agregado) | Variável | O que traz | O que foi observado |
|---|---|---|---|
| 6579 | 9324 | População residente estimada por município | Períodos 2001 a 2021 e 2024 a 2026. **Não existem 2022 e 2023** (anos do Censo e de transição) |
| 5938 | 37 | PIB dos Municípios (mil R$) | Vai até **2023**, com cerca de 2 anos de atraso em relação à população |
| 9514 | 93 | População por faixa de idade (Censo 2022) | Um único ano (2022). Serve para calcular a % de pessoas com 65 anos ou mais |
| 7060 | 63 | IPCA (variação mensal, Brasil) | Começa em **janeiro de 2020**; para 2015 a 2019 usa-se a série **1737** (mesma variável, mesmo formato) |
| 7063 | 44 | INPC (variação mensal, Brasil) | Mesma estrutura do IPCA |
| `/api/v1/localidades/municipios` | — | Lista de municípios com UF, região, mesorregião e microrregião | Trouxe **5.571** municípios, e não 5.570: o número não deve ser fixado no código |

### Formato da resposta
```
[{"variavel", "unidade", "resultados":[{"series":[{"localidade":{"id","nome"}, "serie":{"2025":"2578483"}}]}]}]
```
- Os valores vêm como **texto**.
- Valores ausentes chegam como `"-"`, `"..."` ou `"X"`. Na silver viram nulo.
- Exemplo de conferência: Fortaleza, população de 2025 = 2.578.483.

### Consequências para o projeto
1. **PIB per capita:** não há população de 2023. Usa-se `PIB 2023 ÷ população 2024` (ano mais próximo), e os dois anos aparecem no painel.
2. **Crescimento populacional:** as estimativas até 2021 e as de 2024 em diante usam bases diferentes (o Censo 2022 aconteceu no meio). A comparação usa só anos pós-Censo.
3. **Limite de volume:** pedir muitos anos ou variáveis de uma vez derruba a resposta. A regra é **uma variável e um período por chamada**, com `N6[all]` (todos os municípios) e pausa de 1 segundo entre chamadas.
4. **Períodos novos:** a lista de períodos de cada tabela é consultada em `/agregados/{id}/periodos`, para o pipeline pegar anos novos sem mudar o código.

## Banco Central (`api.bcb.gov.br`, SGS)

| Série | Dado | Periodicidade |
|---|---|---|
| 432 | Meta da Selic | Diária (muda nas reuniões do Copom) |
| 10813 | Dólar (venda) | Diária |

- Formato: `[{"data":"dd/MM/aaaa","valor":"13.75"}]`, com o valor em texto.
- **As datas são obrigatórias** e cada chamada aceita no máximo **10 anos**. A carga inicial usa lotes de 5 anos, desde 2015. Nas execuções seguintes, só o período depois da última data guardada.
- Se uma janela falhar, o script repete a chamada **ano a ano**.

## Como foi feita a conferência
- As chamadas foram testadas primeiro no navegador, depois em Python.
- Depois da ingestão, as contagens da silver foram conferidas (27 estados, 5 regiões e 5.571 municípios), e o script `conferir_qualidade.py` passou a repetir essa conferência a cada execução.
