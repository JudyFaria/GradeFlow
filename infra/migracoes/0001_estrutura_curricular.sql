-- Estrutura curricular e catalogo de disciplinas (spec 005; SRS, Apendice B).
-- Grades, disciplinas e limites ficam no banco, nunca no codigo (RNF-17).

create table curso (
    id integer generated always as identity primary key,
    codigo text not null unique,
    nome text not null check (nome <> '')
);

create table grade_curricular (
    id integer generated always as identity primary key,
    id_curso integer not null references curso (id) on delete cascade,
    ano_vigencia smallint not null,
    unique (id_curso, ano_vigencia)
);

-- O SRS chama de "creditos" o atributo do periodo: aqui e o limite maximo,
-- que vale 30 para todo aluno (spec 005, D3 e D5).
create table periodo (
    id integer generated always as identity primary key,
    id_grade integer not null
        references grade_curricular (id) on delete cascade,
    numero smallint not null check (numero >= 1),
    creditos_maximos smallint not null default 30
        check (creditos_maximos = 30),
    unique (id_grade, numero)
);

create table disciplina (
    id integer generated always as identity primary key,
    codigo text not null unique check (codigo ~ '^[A-Z]{3}[0-9]{4}$'),
    nome text not null check (nome <> ''),
    ementa text,
    creditos smallint check (creditos >= 0)
);

create table codigo (
    id integer generated always as identity primary key,
    id_periodo integer not null references periodo (id) on delete cascade,
    codigo text not null check (codigo ~ '^[A-Z]{3}[0-9]{4}$'),
    tipo text not null check (tipo in ('normal', 'optativo', 'eletivo')),
    nome text,
    creditos smallint check (creditos >= 0),
    unique (id_periodo, codigo)
);

create table normal (
    id_codigo integer primary key references codigo (id) on delete cascade,
    id_disciplina integer not null
        references disciplina (id) on delete restrict
);

create table conjunto_optativas (
    id integer generated always as identity primary key,
    id_codigo integer not null unique
        references codigo (id) on delete cascade
);

create table optativa_disciplina (
    id_conjunto integer not null
        references conjunto_optativas (id) on delete cascade,
    id_disciplina integer not null
        references disciplina (id) on delete restrict,
    ordem smallint not null,
    primary key (id_conjunto, id_disciplina),
    unique (id_conjunto, ordem)
);

-- creditos_minimos e o total do grupo a completar; tipo e livre ou
-- orientacao (spec 005, D8 e D9; a coluna tipo ajusta o Apendice B).
create table conjunto_eletivas (
    id integer generated always as identity primary key,
    id_codigo integer not null unique
        references codigo (id) on delete cascade,
    tipo text not null check (tipo in ('livre', 'orientacao')),
    creditos_minimos smallint not null check (creditos_minimos > 0)
);

-- Criada vazia: o uso fica para a feature de eletivas (spec 005).
create table eletiva_disciplina (
    id_conjunto integer not null
        references conjunto_eletivas (id) on delete cascade,
    id_disciplina integer not null
        references disciplina (id) on delete restrict,
    orientacao boolean not null default false,
    primary key (id_conjunto, id_disciplina)
);
