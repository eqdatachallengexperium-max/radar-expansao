# PRD — Radar de Expansão (Bússola Pública)

## 1. Cliente e vertical
**Cliente (fictício):** rede de farmácias de médio porte com sede em Fortaleza (CE), com lojas na capital e na região metropolitana.
**Vertical:** varejo farmacêutico.
**Responsável pela decisão:** Diretor(a) de Expansão, que precisa escolher **5 municípios do Brasil** para abrir novas unidades no próximo ano, podendo comparar estados como Ceará e Rio Grande do Norte.

## 2. Problema
Hoje a escolha das cidades é feita "no feeling": quem conhece alguém, onde o concorrente abriu, onde "parece que está crescendo". Os dados oficiais existem (IBGE e Banco Central), são públicos e gratuitos, mas estão espalhados, em JSON aninhado, com periodicidades diferentes e sem histórico organizado.

## 3. Perguntas de negócio
1. Quais 10 municípios do Brasil, ou de um estado ou região escolhidos (fora Fortaleza), têm o maior potencial para uma nova farmácia?
2. Quais municípios mais cresceram em população nos últimos anos?
3. Quais têm o maior PIB per capita, ou seja, maior poder de compra por habitante?
4. Quais cidades médias (cerca de 50 a 500 mil habitantes) estão acima da mediana do estado em PIB per capita?
5. Se a rede abrir 5 unidades no próximo ano, quais são as 5 melhores candidatas?
6. O momento econômico favorece expandir agora ou esperar? (Selic, IPCA e câmbio)

## 4. Critérios do ranking e justificativa
O ranking é uma nota de 0 a 100 por município, combinando cinco critérios, cada um com nota pela posição percentual entre os municípios do Brasil (80 = melhor que 80% deles):

| Critério | Peso | Por que importa para farmácia |
|---|---|---|
| **Tamanho do mercado** (população estimada, ano mais recente) | 25% | Mais habitantes, mais clientes e mais receitas médicas |
| **Poder de compra** (PIB per capita) | 25% | Medicamentos de venda livre, dermocosméticos e higiene dependem da renda local |
| **Crescimento populacional** (variação % de 2024 a 2026) | 20% | Mercado em expansão sustenta uma loja nova por muitos anos |
| **Perfil de saúde** (% de pessoas com 65 anos ou mais, Censo 2022) | 20% | Idosos tendem a usar mais medicamentos de uso contínuo |
| **Dinamismo econômico** (PIB total do município) | 10% | Comércio e serviços ativos atraem fluxo de pessoas e a vizinhança |

Os pesos são parâmetros de negócio: o diretor pode ajustá-los no dashboard e o ranking é recalculado. O padrão acima é o ponto de partida e fica documentado aqui.

**Regras de elegibilidade:**
- Fortaleza fica **fora** do ranking: a rede já atua nela e o mercado da capital é de natureza diferente.
- Municípios sem população ou sem PIB no período usado ficam fora, com aviso na tela.
- O ranking mostra a nota de cada critério, para o diretor entender por que uma cidade subiu ou desceu.

**Contexto macro (não entra na nota):** Selic, IPCA e câmbio aparecem em uma aba à parte e respondem à pergunta 6. Selic alta encarece o financiamento da loja, e câmbio alto encarece equipamentos e produtos importados.

## 5. Escopo
**Dentro:**
- Os 5.570 municípios do Brasil (27 estados e 5 regiões). O projeto começou com os 184 do Ceará (código de UF 23 no IBGE) e foi ampliado.
- Dados do IBGE: população estimada (agregado 6579), PIB dos Municípios (agregado 5938), pessoas com 65 anos ou mais (agregado 9514) e IPCA mensal (agregados 7060 e 1737).
- Dados do Banco Central: meta da Selic (série 432) e dólar (série 10813).
- Pipeline em três camadas (bronze, silver, gold), automação no n8n e dashboard no Streamlit.

**Fora:**
- Dados privados da rede (vendas, localização de lojas).
- Mapa de concorrentes (outras farmácias) e análise de aluguel de pontos.
- Previsão estatística ou de machine learning.
- Histórico dos rankings ao longo do tempo (cada execução recalcula a gold por inteiro).

## 6. Como saber que deu certo
- O pipeline roda do início ao fim, sem intervenção, com as duas APIs.
- Dá para rastrear qualquer número do dashboard até o registro original na bronze.
- O diretor abre o link e, em 30 segundos, entende quais 5 cidades priorizar e por quê.
- O n8n atualiza os dados sozinho, toda segunda-feira, e só busca o que é novo.
- Todas as tabelas da gold respondem a uma pergunta deste documento.

## 7. Limitações conhecidas
- A estimativa de população não existe para todos os anos, e o PIB dos Municípios sai com cerca de dois anos de atraso. O ranking usa o **ano mais recente de cada fonte** (população 2024 a 2026; PIB até 2023) e isso fica visível no dashboard.
- O PIB per capita é calculado com o PIB e a população do **mesmo ano** sempre que possível. Quando não for, o ano de cada um é mostrado.
- O ranking é uma ferramenta de apoio. Ele não substitui a visita ao local e a análise de ponto comercial.
- **O ranking não mede a concorrência** (quantas farmácias já existem em cada cidade) nem a renda real das famílias. O IBGE não tem uma tabela municipal simples de farmácias; a fonte natural seria o CNES, e isso fica como próximo passo.
- **Cidades com PIB per capita inflado.** Em municípios com muita arrecadação de petróleo, o PIB per capita é alto sem refletir o poder de compra da população. A nota por percentil e o peso de 25% limitam o efeito, mas ele existe e deve ser conferido em visita.
- **Cidades muito pequenas.** Sem filtro de porte, municípios pequenos com poucos habitantes podem aparecer bem colocados em crescimento e PIB per capita. Por isso o painel traz o filtro "Só cidades médias" (50 a 500 mil habitantes).
- **Fortaleza fica de fora de propósito** (a rede já atua nela). As outras capitais entram no ranking normalmente, e o filtro de porte do painel é que decide se aparecem.
- O ranking é uma ferramenta de apoio. Não substitui a visita ao local nem a análise do ponto comercial.
