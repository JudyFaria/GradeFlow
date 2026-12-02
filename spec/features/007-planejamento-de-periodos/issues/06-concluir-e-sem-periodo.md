# 06: Concluir, desfazer conclusão e "Sem período fixo"

Status: ready-for-agent
Blocked by: 05

Requisitos: RN-04, RF-18, RNF-15, RNF-16; TO-DO 4 (mover / concluir / retirar); §5.8, §7.1; decisão com o usuário em 02/12/2026 (desfazer conclusão com cascata automática).
Spec: `spec.md` desta pasta ("Operações e recusa").

## O que construir

As operações que tiram o cartão das colunas e o devolvem: concluir (sem validação, sem cascata), desfazer conclusão levando o cartão para um semestre (mesma regra de mover, com bloqueio, cascata e validação final) e retirar para "Sem período fixo" (só cartão sem período de referência).

## Critérios de aceitação

- [ ] Concluir um cartão planejado ou sem período o leva para "Concluídas", sem validar nada e sem mexer nos outros cartões.
- [ ] Concluir um pré-requisito com dependentes planejados mantém os dependentes onde estão e deixa de bloqueá-los (T10).
- [ ] Desfazer a conclusão de `INF1010` para o período atual, com um dependente também no período atual, empurra o dependente para `+1` automaticamente e devolve os dois como alterados.
- [ ] Desfazer a conclusão para um semestre bloqueado (pré-requisito no mesmo semestre ou créditos) é recusado com a mensagem de bloqueio, e o cartão continua em "Concluídas".
- [ ] Desfazer conclusão cuja cascata violaria créditos ou requisitos é recusado inteiro, e o estado fica igual.
- [ ] Retirar para "Sem período fixo" aceita cartão sem período de referência e recusa cartão da grade ou com período do Falta Cursar, com mensagem que explica a regra.
- [ ] Um cartão em "Sem período fixo" pode ser movido para um semestre (com as regras de mover) e concluído.
- [ ] `pytest` e `flake8` passam.

## Comentários
