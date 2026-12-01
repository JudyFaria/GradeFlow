-- Turmas e STATUS (spec 006, ticket 03; RN-07, RN-08, RF-50, RF-51).
-- STATUS e a situacao do aluno na turma (EA, AP, RF...), nao da oferta:
-- diverge do SRS, que a liga a TURMA. As linhas vem da carga das siglas.
-- A quantidade de alunos da turma nao e coluna: vem de ALUNO_TURMA.

create table status (
    sigla text primary key check (sigla <> ''),
    descricao text not null check (descricao <> '')
);

create table turma (
    id integer generated always as identity primary key,
    id_disciplina integer not null
        references disciplina (id) on delete restrict,
    codigo text not null check (codigo <> ''),
    ano smallint not null,
    semestre smallint not null check (semestre in (1, 2)),
    capacidade integer not null check (capacidade > 0),
    unique (id_disciplina, ano, semestre, codigo)
);

-- Dia 1 (segunda) a 5 (sexta). O choque entre turmas e regra de dominio.
create table turma_horario (
    id integer generated always as identity primary key,
    id_turma integer not null references turma (id) on delete cascade,
    dia_semana smallint not null check (dia_semana between 1 and 5),
    hora_inicio time not null,
    hora_fim time not null,
    sala text not null check (sala <> ''),
    check (hora_inicio < hora_fim),
    unique (id_turma, dia_semana, hora_inicio)
);
