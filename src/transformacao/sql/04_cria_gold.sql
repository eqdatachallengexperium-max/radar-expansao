-- Camada gold: tabelas prontas para o dashboard. Pode rodar de novo: recria tudo a partir da silver.
-- Os pesos padrão são regravados a cada execução (no painel você muda os pesos na hora, sem mexer aqui).

create table if not exists gold.pesos_ranking (
    criterio  text    primary key,
    peso      numeric not null check (peso >= 0),
    descricao text    not null
);

insert into gold.pesos_ranking (criterio, peso, descricao) values
    ('populacao',       25, 'Tamanho do mercado (população estimada mais recente)'),
    ('pib_per_capita',  25, 'Poder de compra (PIB per capita)'),
    ('crescimento_pop', 20, 'Crescimento populacional (do primeiro ao último ano de estimativa)'),
    ('pib_total',       10, 'Dinamismo econômico (PIB total do município)'),
    ('idosos',          20, 'Perfil de saúde: % da população com 65 anos ou mais (Censo 2022)')
on conflict (criterio) do update set peso = excluded.peso, descricao = excluded.descricao;

drop table if exists gold.ranking_expansao;
drop table if exists gold.indicadores_municipio;
drop table if exists gold.contexto_macro;

-- Perguntas 2, 3 e 4: uma linha por município, com os anos usados em cada número
create table gold.indicadores_municipio as
with anos as (
    select (select max(ano) from silver.fato_populacao  where populacao     is not null) as ano_pop_fim,
           (select min(ano) from silver.fato_populacao  where populacao     is not null
              and ano >= (select max(ano) from silver.fato_populacao where populacao is not null) - 2) as ano_pop_ini,  -- janela do ranking: últimos 2 anos (2024 a 2026), sem misturar com a série antiga
           (select max(ano) from silver.fato_pib_municipio where pib_mil_reais is not null) as ano_pib
), anos2 as (
    select a.*,
           -- população do ano mais próximo do ano do PIB (PIB 2023 usa população 2024)
           (select ano from silver.fato_populacao where populacao is not null
             order by abs(ano - a.ano_pib), ano limit 1) as ano_pop_pc
    from anos a
)
select m.id_municipio,
       m.nome,
       m.mesorregiao,
       m.microrregiao,
       pf.populacao                                   as populacao,
       c.ano_pop_fim                                  as ano_populacao,
       pib.pib_mil_reais                              as pib_mil_reais,
       c.ano_pib                                      as ano_pib,
       ppc.populacao                                  as populacao_para_per_capita,
       c.ano_pop_pc                                   as ano_populacao_per_capita,
       round(pib.pib_mil_reais * 1000 / nullif(ppc.populacao, 0), 2) as pib_per_capita,
       pi.populacao                                   as populacao_inicial,
       c.ano_pop_ini                                  as ano_populacao_inicial,
       ci.populacao_total                             as populacao_censo_2022,
       ci.populacao_65_mais                           as idosos_65_mais,
       round(ci.populacao_65_mais * 100.0 / nullif(ci.populacao_total, 0), 2) as idosos_pct,
       round((pf.populacao::numeric / nullif(pi.populacao, 0) - 1) * 100, 3) as crescimento_pop_pct,
       (m.id_municipio <> '2304400'
        and pf.populacao is not null and pi.populacao is not null
        and ppc.populacao is not null and pib.pib_mil_reais is not null
        and ci.populacao_65_mais is not null)     as elegivel,
       case when m.id_municipio = '2304400' then 'Fortaleza fica fora do ranking'
            when pf.populacao is null or pi.populacao is null or ppc.populacao is null or pib.pib_mil_reais is null or ci.populacao_65_mais is null
                 then 'Sem população ou PIB no período usado'
       end                                            as motivo_fora
from silver.dim_municipio m
cross join anos2 c
left join silver.fato_populacao  pf  on pf.id_municipio  = m.id_municipio and pf.ano  = c.ano_pop_fim
left join silver.fato_populacao  pi  on pi.id_municipio  = m.id_municipio and pi.ano  = c.ano_pop_ini
left join silver.fato_populacao  ppc on ppc.id_municipio = m.id_municipio and ppc.ano = c.ano_pop_pc
left join silver.fato_pib_municipio pib on pib.id_municipio = m.id_municipio and pib.ano = c.ano_pib
left join silver.fato_idosos_censo ci on ci.id_municipio = m.id_municipio;

alter table gold.indicadores_municipio add primary key (id_municipio);

-- Perguntas 1 e 5: nota de 0 a 100 por critério (min-max), nota final ponderada e posição
create table gold.ranking_expansao as
with base as (
    select * from gold.indicadores_municipio where elegivel
), lim as (
    select min(populacao) p0, max(populacao) p1,
           min(pib_per_capita) c0, max(pib_per_capita) c1,
           min(crescimento_pop_pct) g0, max(crescimento_pop_pct) g1,
           min(pib_mil_reais) t0, max(pib_mil_reais) t1,
           min(idosos_pct) i0, max(idosos_pct) i1
    from base
), w as (
    select coalesce(max(peso) filter (where criterio = 'populacao'), 0)       as w_pop,
           coalesce(max(peso) filter (where criterio = 'pib_per_capita'), 0)  as w_pc,
           coalesce(max(peso) filter (where criterio = 'crescimento_pop'), 0) as w_cr,
           coalesce(max(peso) filter (where criterio = 'pib_total'), 0)       as w_pib,
           coalesce(max(peso) filter (where criterio = 'idosos'), 0)          as w_id
    from gold.pesos_ranking
), notas as (
    select b.id_municipio, b.nome,
           round(100 * (b.populacao - l.p0)::numeric            / nullif(l.p1 - l.p0, 0), 2) as nota_populacao,
           round(100 * (b.pib_per_capita - l.c0)::numeric       / nullif(l.c1 - l.c0, 0), 2) as nota_pib_per_capita,
           round(100 * (b.crescimento_pop_pct - l.g0)::numeric  / nullif(l.g1 - l.g0, 0), 2) as nota_crescimento,
           round(100 * (b.pib_mil_reais - l.t0)::numeric        / nullif(l.t1 - l.t0, 0), 2) as nota_pib_total,
           round(100 * (b.idosos_pct - l.i0)::numeric           / nullif(l.i1 - l.i0, 0), 2) as nota_idosos
    from base b cross join lim l
), final as (
    select n.*,
           round((w.w_pop * n.nota_populacao + w.w_pc * n.nota_pib_per_capita
                + w.w_cr * n.nota_crescimento + w.w_pib * n.nota_pib_total + w.w_id * n.nota_idosos)
                 / nullif(w.w_pop + w.w_pc + w.w_cr + w.w_pib + w.w_id, 0), 2) as nota_final
    from notas n cross join w
)
select f.*, rank() over (order by f.nota_final desc) as posicao
from final f;

alter table gold.ranking_expansao add primary key (id_municipio);

-- Pergunta 6: Selic, dólar e IPCA por mês
create table gold.contexto_macro as
with d as (
    select date_trunc('month', data)::date as ano_mes,
           avg(valor) filter (where indicador = 'selic_meta')   as selic_meta_media,
           avg(valor) filter (where indicador = 'dolar_venda')  as dolar_venda_medio
    from silver.fato_macro_diario
    group by 1
), base as (
    select coalesce(d.ano_mes, i.ano_mes)   as ano_mes,
           round(d.selic_meta_media, 2)     as selic_meta_media,
           round(d.dolar_venda_medio, 4)    as dolar_venda_medio,
           i.variacao_pct                   as ipca_variacao_pct
    from d
    full join silver.fato_ipca_mensal i on i.ano_mes = d.ano_mes
)
select coalesce(b.ano_mes, n.ano_mes)       as ano_mes,
       b.selic_meta_media, b.dolar_venda_medio, b.ipca_variacao_pct,
       n.variacao_pct                       as inpc_variacao_pct
from base b
full join silver.fato_inpc_mensal n on n.ano_mes = b.ano_mes
order by 1;

-- Séries por município e ano (para explorar a evolução de cada variável no painel)
drop table if exists gold.serie_municipio;
create table gold.serie_municipio as
with anos as (
    select ano from silver.fato_populacao
    union
    select ano from silver.fato_pib_municipio
    union
    select ano from silver.fato_escola_municipio
)
select m.id_municipio, m.nome, m.mesorregiao, m.microrregiao, a.ano,
       p.populacao,
       b.pib_mil_reais,
       round(b.pib_mil_reais * 1000 / nullif(p.populacao, 0), 2) as pib_per_capita,  -- só quando população e PIB existem no mesmo ano
       e.matriculas_fundamental, e.matriculas_medio, e.escolas_fundamental, e.escolas_medio
from silver.dim_municipio m
cross join anos a
left join silver.fato_populacao     p on p.id_municipio = m.id_municipio and p.ano = a.ano
left join silver.fato_pib_municipio b on b.id_municipio = m.id_municipio and b.ano = a.ano
left join silver.fato_escola_municipio e on e.id_municipio = m.id_municipio and e.ano = a.ano
where p.populacao is not null or b.pib_mil_reais is not null or e.id_municipio is not null;

alter table gold.serie_municipio add primary key (id_municipio, ano);

-- IPCA por grupo de despesa (para ver o que puxou a inflação de cada mês)
drop table if exists gold.ipca_grupo;
create table gold.ipca_grupo as
select ano_mes, grupo, variacao_pct from silver.fato_ipca_grupo order by ano_mes, grupo;
alter table gold.ipca_grupo add primary key (ano_mes, grupo);

-- Usuário só de leitura (usado pelo painel na internet): se ele existir, recebe permissão de LER a gold a cada recálculo
do $$
begin
    if exists (select 1 from pg_roles where rolname = 'radar_leitura') then
        grant usage on schema gold to radar_leitura;
        grant select on all tables in schema gold to radar_leitura;
    end if;
end $$;
