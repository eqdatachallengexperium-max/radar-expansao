-- Camada silver: dado tratado, em modelo estrela (dimensões + fatos).

create table if not exists silver.dim_regiao (
    id_regiao int  primary key,
    nome      text not null,
    sigla     text not null
);

create table if not exists silver.dim_estado (
    id_uf     int  primary key,
    nome      text not null,
    sigla     text not null,
    id_regiao int  references silver.dim_regiao (id_regiao)
);

create table if not exists silver.dim_municipio (
    id_municipio text primary key check (length(id_municipio) = 7),  -- código IBGE de 7 dígitos
    nome         text not null,
    id_uf        int  references silver.dim_estado (id_uf),
    mesorregiao  text,
    microrregiao text
);

create table if not exists silver.dim_calendario (
    data      date primary key,
    ano       int  not null,
    mes       int  not null,
    trimestre int  not null,
    semestre  int  not null
);

create table if not exists silver.fato_populacao (
    id_municipio text not null references silver.dim_municipio (id_municipio),
    ano          int  not null,
    populacao    int,
    primary key (id_municipio, ano)
);

create table if not exists silver.fato_pib_municipio (
    id_municipio  text not null references silver.dim_municipio (id_municipio),
    ano           int  not null,
    pib_mil_reais numeric,
    primary key (id_municipio, ano)
);

create table if not exists silver.fato_macro_diario (
    data      date not null references silver.dim_calendario (data),
    indicador text not null check (indicador in ('selic_meta', 'dolar_venda')),
    valor     numeric,
    primary key (data, indicador)
);

create table if not exists silver.fato_ipca_mensal (
    ano_mes       date primary key,   -- sempre o dia 1 do mês
    variacao_pct  numeric
);

-- Censo 2022: população total e de 65 anos ou mais por município
create table if not exists silver.fato_idosos_censo (
    id_municipio      text primary key references silver.dim_municipio (id_municipio),
    ano               int  not null,
    populacao_total   int,
    populacao_65_mais int
);

-- IPCA mensal separado por grupo de despesa
create table if not exists silver.fato_ipca_grupo (
    ano_mes      date not null,
    grupo        text not null,
    variacao_pct numeric,
    primary key (ano_mes, grupo)
);

-- INPC mensal (inflação das famílias de renda mais baixa)
create table if not exists silver.fato_inpc_mensal (
    ano_mes      date primary key,
    variacao_pct numeric
);

-- Censo Escolar (MEC/INEP via IBGE): tabela do início do projeto. O Radar agora é só de farmácias e NÃO a usa mais.
create table if not exists silver.fato_escola_municipio (
    id_municipio          text not null references silver.dim_municipio (id_municipio),
    ano                   int  not null,
    matriculas_fundamental int,
    matriculas_medio       int,
    escolas_fundamental    int,
    escolas_medio          int,
    primary key (id_municipio, ano)
);
