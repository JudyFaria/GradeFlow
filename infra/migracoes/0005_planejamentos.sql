-- Planejamentos (spec 006, ticket 05; RN-12, RF-34 a RF-39, RNF-12;
-- prototipo 5.13, 7.1, 7.6). O plano atual e os salvos tem a mesma forma.

create table planejamento (
    id integer generated always as identity primary key,
    id_aluno integer not null,
    id_curso integer not null,
    atual boolean not null default false,
    nome text,
    criado_em timestamptz not null default now(),
    atualizado_em timestamptz not null default now(),
    foreign key (id_aluno, id_curso)
        references aluno_curso (id_aluno, id_curso) on delete cascade,
    -- O plano atual nao tem nome; o salvo exige nome nao vazio.
    check ((atual and nome is null)
        or (not atual and nome is not null and nome <> ''))
);
create unique index planejamento_atual_unico
    on planejamento (id_aluno, id_curso) where atual;

-- Disciplina OU codigo curricular optativo (o cartao do slot mantem o codigo
-- do slot, 5.5). Ano e semestre so existem quando o status e 'planejada'.
-- O grupo de pre-requisito escolhido e referenciado pelo id estavel; se a
-- carga recriar o grupo, a escolha volta a nula.
create table planejamento_disciplina (
    id integer generated always as identity primary key,
    id_planejamento integer not null
        references planejamento (id) on delete cascade,
    id_disciplina integer references disciplina (id) on delete restrict,
    codigo_optativo text check (codigo_optativo ~ '^[A-Z]{3}[0-9]{4}$'),
    status text not null
        check (status in ('planejada', 'concluida', 'sem_periodo')),
    ano smallint,
    semestre smallint check (semestre in (1, 2)),
    id_opcao_optativa integer references disciplina (id) on delete restrict,
    id_grupo_prerequisito integer
        references grupo_prerequisito (id) on delete set null,
    unique (id_planejamento, id_disciplina),
    unique (id_planejamento, codigo_optativo),
    check ((id_disciplina is null) <> (codigo_optativo is null)),
    check ((status = 'planejada') = (ano is not null and semestre is not null)
        and (status = 'planejada' or (ano is null and semestre is null)))
);

create table planejamento_coluna_extra (
    id_planejamento integer not null
        references planejamento (id) on delete cascade,
    ano smallint not null,
    semestre smallint not null check (semestre in (1, 2)),
    primary key (id_planejamento, ano, semestre)
);
