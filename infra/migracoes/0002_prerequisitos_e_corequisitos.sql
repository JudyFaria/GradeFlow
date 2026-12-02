-- Pre e co-requisitos (spec 006, ticket 02; RN-03, RN-04).
-- Pre-requisito: grupos alternativos (OU) de itens exigidos juntos (E).
-- O id do grupo e estavel: a carga reaproveita o grupo pela ordem.

create table grupo_prerequisito (
    id integer generated always as identity primary key,
    id_disciplina integer not null
        references disciplina (id) on delete cascade,
    ordem smallint not null check (ordem >= 1),
    unique (id_disciplina, ordem)
);

-- Item "disciplina": guarda o codigo citado e a referencia, nula quando a
-- disciplina ainda nao esta no catalogo. Demais itens (creditos_minimos,
-- nivel, texto) so exibem o texto original e nunca bloqueiam.
create table grupo_prerequisito_item (
    id integer generated always as identity primary key,
    id_grupo integer not null
        references grupo_prerequisito (id) on delete cascade,
    ordem smallint not null check (ordem >= 1),
    tipo text not null check (
        tipo in ('disciplina', 'creditos_minimos', 'nivel', 'texto')),
    codigo text,
    id_disciplina integer references disciplina (id) on delete restrict,
    texto text,
    unique (id_grupo, ordem),
    check (
        (tipo = 'disciplina'
            and codigo is not null and codigo ~ '^[A-Z]{3}[0-9]{4}$')
        or (tipo <> 'disciplina'
            and codigo is null and id_disciplina is null
            and texto is not null and texto <> '')
    )
);

-- Simetrico, gravado uma vez: o menor id vem primeiro.
create table disciplina_corequisito (
    id_disciplina_menor integer not null
        references disciplina (id) on delete restrict,
    id_disciplina_maior integer not null
        references disciplina (id) on delete restrict,
    primary key (id_disciplina_menor, id_disciplina_maior),
    check (id_disciplina_menor < id_disciplina_maior)
);
