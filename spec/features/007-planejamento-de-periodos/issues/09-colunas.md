# 09: Colunas (faixa, adicionar, remover, rótulos)

Status: ready-for-agent
Blocked by: 02

Requisitos: RF-15, RF-16, RF-22, RNF-16; TO-DO 4 (colunas, visões por coluna); §5.11, §5.12, §7.5.
Spec: `spec.md` desta pasta ("Colunas", "Visões derivadas").

## O que construir

A visão de colunas do planejamento e as operações de adicionar o próximo período e remover uma coluna. Cada coluna traz o semestre, o rótulo relativo (`Período atual · 26.2`, `+1 · 27.1`), os cartões, o total de créditos, `acima_do_limite` e `removivel`.

## Critérios de aceitação

- [ ] As colunas formam a faixa contínua do menor ao maior semestre entre o atual, os cartões planejados e as colunas extras, sem buracos (T13).
- [ ] O semestre atual aparece mesmo vazio; um planejamento com cartões em semestres passados mostra as colunas passadas com rótulo `−k`.
- [ ] Adicionar período inclui `maior semestre usado + 1`; adicionar de novo inclui o seguinte.
- [ ] `removivel` só em coluna vazia, extra e numa das pontas; remover uma coluna removível a tira da faixa.
- [ ] Remover coluna não removível (com cartão, não extra ou no meio) é recusado com motivo e o estado fica igual (corrige §7.5).
- [ ] `acima_do_limite` liga quando o total da coluna passa de 30 (ex.: coluna vinda da grade com 32).
- [ ] O estado exportado traz as colunas extras.
- [ ] `pytest` e `flake8` passam.

## Comentários
