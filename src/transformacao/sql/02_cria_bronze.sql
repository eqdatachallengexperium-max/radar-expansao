-- Camada bronze: guarda a resposta das APIs exatamente como veio. Só recebe inserts.
create table if not exists bronze.respostas_api (
    id           bigint generated always as identity primary key,
    fonte        text        not null,            -- 'IBGE' ou 'BCB'
    endpoint     text        not null,            -- URL base, sem parâmetros
    parametros   jsonb       not null,            -- período, variável, localidades, datas
    status_http  int         not null,
    resposta     jsonb       not null,            -- corpo inteiro, sem alteração
    ingerido_em  timestamptz not null default now()
);

create index if not exists respostas_api_chave_idx
    on bronze.respostas_api (endpoint, ((parametros)::text));

-- Registro de cada execução da ingestão (usado também pelo n8n)
create table if not exists bronze.log_execucao (
    id               bigint generated always as identity primary key,
    executado_em     timestamptz not null default now(),
    fonte            text        not null,
    linhas_inseridas int         not null default 0,
    status           text        not null,        -- 'ok' ou 'erro'
    mensagem         text
);
