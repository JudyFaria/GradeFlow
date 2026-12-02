# 05: Mover com cascata, validação final e ciclo

Status: ready-for-agent
Blocked by: 04

Requisitos: RN-04, RN-06, RF-18, RF-19, RF-20, RF-21, RNF-13, RNF-15, RNF-16; TO-DO 4 (mover, cascata BFS e as duas correções); §5.8, §5.9, §7.7, §7.20.
Spec: `spec.md` desta pasta ("Operações e recusa", "Cascata").

## O que construir

A operação mover um cartão planejado para outro semestre, atômica: recusa pelo `motivo_bloqueio`; senão, aplica, propaga em cascata (dependentes só avançam, co-requisitos se alinham no mesmo semestre) e valida o estado final. Qualquer violação, ou propagação que não converge, recusa a operação inteira com `OperacaoRecusada` e deixa o planejamento como estava. Aceita, devolve os cartões alterados.

## Critérios de aceitação

- [ ] Mover um pré-requisito para frente empurra os dependentes em cadeia para `s + 1`, e o retorno lista o movido e todos os empurrados (T4).
- [ ] Dependentes nunca recuam quando o pré-requisito volta para trás.
- [ ] Co-requisitos (`INF1040` ↔ `INF1010`/`INF1018` no cenário de teste) vão para o mesmo semestre, inclusive para trás (T5).
- [ ] Movimento bloqueado pelo `motivo_bloqueio` levanta `OperacaoRecusada` com a mesma mensagem.
- [ ] Cascata que levaria algum semestre tocado a mais de 30 créditos é recusada inteira, com mensagem que cita o cartão e o período (ex.: `INF1018 iria para +2 · 27.2 e o período passaria de 30 créditos (34)`).
- [ ] Co-requisito que recua para antes do próprio pré-requisito é recusado inteiro, com mensagem que cita o requisito violado e o período.
- [ ] Violação que já existia em cartões não alterados não recusa o movimento.
- [ ] Ciclo artificial de requisitos é recusado com aviso que cita os cartões envolvidos, sem truncar em silêncio (T14, corrige §7.20).
- [ ] Toda recusa deixa o estado exportado igual ao de antes.
- [ ] `OperacaoRecusada` deriva de `ErroDeDominio`; `pytest` e `flake8` passam.

## Comentários
