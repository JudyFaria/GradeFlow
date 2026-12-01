# 05: Schema de planejamentos

Status: ready-for-agent
Blocked by: 02, 04

Requisitos: RN-12, RF-34 a RF-39, RNF-12, RNF-16; §5.13, §7.1, §7.6.
Spec: `spec.md` desta pasta.

## O que construir

O banco guarda o plano atual de cada aluno por curso e os planejamentos salvos, com o status de cada disciplina, as escolhas de optativa e de grupo de pré-requisito e as colunas extras.

## Critérios de aceitação

- [ ] Migração nova cria `PLANEJAMENTO`, `PLANEJAMENTO_DISCIPLINA` e `PLANEJAMENTO_COLUNA_EXTRA`.
- [ ] `PLANEJAMENTO` pertence a um aluno e a um curso, tem indicador de plano atual, nome e datas de criação e de atualização.
- [ ] Exceção: o banco recusa um segundo plano atual para o mesmo aluno e curso, plano atual com nome e planejamento salvo com nome vazio ou ausente.
- [ ] `PLANEJAMENTO_DISCIPLINA` guarda disciplina ou código curricular optativo, exatamente um dos dois, com status `planejada`, `concluida` ou `sem_periodo`.
- [ ] Exceção: o banco recusa ano e semestre ausentes quando o status é `planejada`, presentes nos outros status, os dois códigos juntos ou nenhum, e item repetido no mesmo planejamento.
- [ ] A opção de optativa escolhida e o grupo de pré-requisito escolhido são nulos ou referências válidas; a escolha do grupo é pelo id estável.
- [ ] `PLANEJAMENTO_COLUNA_EXTRA` é única por planejamento, ano e semestre.
- [ ] Apagar o planejamento apaga as linhas filhas; apagar o aluno apaga seus planejamentos.
- [ ] Cada restrição tem teste contra o banco de teste.

## Comentários

