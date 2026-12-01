# 03: Schema de turmas e STATUS

Status: ready-for-agent
Blocked by: 01

Requisitos: RN-07, RN-08, RF-50, RF-51, RNF-16; TO-DO 0.1 (sala); Apêndice B.
Spec: `spec.md` desta pasta.

## O que construir

A Coordenação passa a ter onde guardar a oferta: turmas por disciplina e período letivo, com capacidade e horários com sala. `STATUS` guarda a situação do aluno em disciplina, sem linhas ainda.

## Critérios de aceitação

- [ ] Migração nova cria `STATUS` (sigla como chave, descrição não vazia), `TURMA` e `TURMA_HORARIO`.
- [ ] `TURMA` tem disciplina, código da turma, ano e semestre (1 ou 2) e capacidade; não tem coluna de status nem de quantidade de alunos.
- [ ] Exceção: o banco recusa capacidade menor ou igual a zero, semestre fora de 1 e 2, e código de turma repetido na mesma disciplina e período letivo.
- [ ] `TURMA_HORARIO` tem dia da semana de 1 (segunda) a 5 (sexta), hora de início menor que a de fim e sala não vazia.
- [ ] Exceção: o banco recusa dia fora de 1 a 5, início maior ou igual ao fim, sala vazia e o mesmo dia e hora de início repetidos na turma.
- [ ] Uma turma pode ter vários horários; apagar a turma apaga os horários; apagar disciplina com turma é recusado.
- [ ] Cada restrição tem um teste contra o banco de teste.

## Comentários

