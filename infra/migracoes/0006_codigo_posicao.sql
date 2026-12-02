-- Posicao do codigo curricular no periodo (spec 006, tickets 08 e 12).
-- Optativo e eletivo podem se repetir no mesmo periodo (ex.: ELL0900 duas
-- vezes), e cada ocorrencia e uma posicao propria da grade, como nos
-- prototipos. `ordem` numera as ocorrencias do mesmo codigo no periodo.

alter table codigo
    add column ordem smallint not null default 1 check (ordem >= 1);

-- Remove a unicidade antiga (id_periodo, codigo) pelas colunas, sem depender
-- do nome que o PostgreSQL deu a ela.
do $$
declare
    restricao text;
begin
    for restricao in
        select c.conname
        from pg_constraint c
        where c.conrelid = 'codigo'::regclass
          and c.contype = 'u'
          and (select array_agg(a.attname::text order by a.attname)
               from pg_attribute a
               where a.attrelid = c.conrelid and a.attnum = any (c.conkey))
              = array['codigo', 'id_periodo']
    loop
        execute format('alter table codigo drop constraint %I', restricao);
    end loop;
end $$;

alter table codigo
    add constraint codigo_posicao_unica unique (id_periodo, codigo, ordem);
