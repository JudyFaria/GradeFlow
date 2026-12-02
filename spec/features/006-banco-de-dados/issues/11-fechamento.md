# 11: Fechamento da spec 006

Status: ready-for-agent
Blocked by: 01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 12

Requisitos: RNF-16; spec 005; TO-DO 0.1, 1.2, 2.2, 2.3.
Spec: `spec.md` desta pasta.

## O que construir

Os documentos refletem o que foi construído e o projeto está verde.

## Critérios de aceitação

- [ ] `AGENTS.md`: "Comandos" (banco de teste, carga) e "Modelo de dados" (tabelas a mais, `DISCIPLINA_COREQUISITO` no lugar do tipo `CO`, quantidade de alunos derivada, `STATUS` como situação do aluno na turma).
- [ ] `TO-DO.md`: itens 1.2, 2.2 e 2.3 marcados, e a seção 0.1 registra a decisão sobre `STATUS` que difere do SRS.
- [ ] Spec 005: CA20 a CA22 marcados.
- [ ] Os critérios de todos os tickets estão marcados e o status da spec passa a `done`.
- [ ] `pytest` passa com e sem `TEST_DATABASE_URL`, e `flake8` não aponta erros.

## Comentários

