-- Posicao do codigo curricular no periodo (spec 006, ticket 08).
-- Optativo e eletivo podem se repetir no mesmo periodo (ex.: ELL0900 duas
-- vezes), e cada ocorrencia e uma posicao propria da grade, como nos
-- prototipos. `ordem` numera as ocorrencias do mesmo codigo no periodo.

alter table codigo
    add column ordem smallint not null default 1 check (ordem >= 1);

alter table codigo drop constraint codigo_id_periodo_codigo_key;

alter table codigo
    add constraint codigo_posicao_unica unique (id_periodo, codigo, ordem);
