# 04: Schema de alunos

Status: ready-for-agent
Blocked by: 01, 03

Requisitos: RN-01, RN-12, RN-13, RN-14, RNF-08, RNF-12, RF-02, RF-45, RF-47; TO-DO 8 e 13; §7.18.
Spec: `spec.md` desta pasta.

## O que construir

O banco guarda contas (com a senha só como hash), cursos vinculados, Falta Cursar e matrículas, e apagar o aluno apaga tudo o que é dele.

## Critérios de aceitação

- [ ] Migração nova cria `ALUNO`, `ALUNO_CURSO`, `ALUNO_TURMA` e `FALTA_CURSAR`.
- [ ] `ALUNO` tem e-mail único (sem diferença de caixa), usuário único por `lower()`, hash da senha, matrícula única e nula até a primeira importação, CR nulo, data de criação, `firebase_uid` único e nulo, hash e salt legados nulos; não há coluna de senha em texto claro.
- [ ] Exceção: o banco recusa aluno sem hash novo e sem hash legado, e e-mail ou usuário repetidos, inclusive só pela caixa.
- [ ] `ALUNO_CURSO` tem um vínculo por aluno e curso, com a grade em uso; um aluno pode ter vários cursos.
- [ ] `ALUNO_TURMA` tem aluno, turma, data do registro e situação (referência a `STATUS`), um registro por aluno e turma; cancelar é apagar a linha.
- [ ] A quantidade de alunos de uma turma é a contagem de `ALUNO_TURMA`: um teste mostra a contagem subindo ao matricular e descendo ao cancelar.
- [ ] `FALTA_CURSAR` tem uma linha por aluno, curso e código; o período informado pode ser nulo.
- [ ] Apagar o aluno apaga vínculos, Falta Cursar e matrículas; apagar curso, grade, disciplina ou turma com dados de aluno é recusado.
- [ ] Cada restrição e a cascata têm teste contra o banco de teste.

## Comentários

