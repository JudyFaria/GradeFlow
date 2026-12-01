-- Alunos, cursos vinculados, Falta Cursar e matriculas (spec 006, ticket 04;
-- RN-01, RN-12, RN-14, RNF-08, RNF-12, RF-02, RF-45, RF-47).
-- Apagar o aluno apaga tudo o que e dele; apagar curso, grade ou turma com
-- dado de aluno e recusado.

-- Permite a chave composta de aluno_curso: a grade em uso e do curso.
alter table grade_curricular add unique (id, id_curso);

-- Senha so como hash com salt (RNF-08); sem coluna de texto claro.
-- Os campos legados existem so durante a migracao dos usuarios do prototipo.
create table aluno (
    id integer generated always as identity primary key,
    email text not null check (email <> ''),
    usuario text not null check (usuario <> ''),
    senha_hash text,
    senha_hash_legado text,
    senha_salt_legado text,
    firebase_uid text unique,
    numero_matricula text unique,
    cr numeric(4, 2) check (cr between 0 and 10),
    criado_em timestamptz not null default now(),
    check (senha_hash is not null or senha_hash_legado is not null)
);
create unique index aluno_email_unico on aluno (lower(email));
create unique index aluno_usuario_unico on aluno (lower(usuario));

create table aluno_curso (
    id_aluno integer not null references aluno (id) on delete cascade,
    id_curso integer not null references curso (id) on delete restrict,
    id_grade integer not null,
    primary key (id_aluno, id_curso),
    foreign key (id_grade, id_curso)
        references grade_curricular (id, id_curso) on delete restrict
);

-- Matricula: cancelar apaga a linha. A quantidade de alunos da turma e a
-- contagem desta tabela. A sigla de "em andamento" (EA) vem da carga.
create table aluno_turma (
    id_aluno integer not null references aluno (id) on delete cascade,
    id_turma integer not null references turma (id) on delete restrict,
    registrada_em timestamptz not null default now(),
    sigla_status text not null references status (sigla) on delete restrict,
    primary key (id_aluno, id_turma)
);

-- Codigo curricular da planilha (disciplina ou codigo optativo); o periodo
-- e nulo quando ausente.
create table falta_cursar (
    id_aluno integer not null,
    id_curso integer not null,
    codigo text not null check (codigo ~ '^[A-Z]{3}[0-9]{4}$'),
    periodo smallint check (periodo >= 0),
    primary key (id_aluno, id_curso, codigo),
    foreign key (id_aluno, id_curso)
        references aluno_curso (id_aluno, id_curso) on delete cascade
);
