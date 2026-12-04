-- Rode UMA vez no SQL Editor do Supabase.
-- Antes de rodar, troque TROQUE_AQUI por uma senha forte (só letras e números, sem símbolos).

create role radar_app login password 'TROQUE_AQUI';
grant radar_app to postgres;               -- permite ao postgres criar schemas de propriedade do radar_app

create schema if not exists bronze authorization radar_app;
create schema if not exists silver authorization radar_app;
create schema if not exists gold   authorization radar_app;

alter role radar_app set search_path = bronze, silver, gold, public;
