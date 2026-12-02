# 02: Construção do planejamento e estado exportado

Status: ready-for-agent
Blocked by: 01

Requisitos: RN-05, RF-14, RF-15, RF-22, RNF-16; TO-DO 4 (construção, inicialização padrão, inicialização após importar, status persistido); §5.1, §5.2, §6.1 (efeitos sobre o plano), §7.1, §7.3, §7.4; ADR 0001.
Spec: `spec.md` desta pasta ("Cartão e identidade", "Construção", "Estado e restauração", primeira parte de "Visões derivadas").

## O que construir

O agregado `Planejamento` construído a partir da grade, do catálogo, do semestre atual e, opcionalmente, dos itens do Falta Cursar. Cada posição da grade (ou item extra do Falta Cursar) vira um cartão identificado por código + número da repetição, com status `planejada`, `concluida` ou `sem_periodo`, conteúdo efetivo e período de referência. O agregado exporta o próprio estado e oferece as visões básicas: cartões por semestre, créditos por semestre, "Concluídas" e "Sem período fixo".

## Critérios de aceitação

- [ ] Sem Falta Cursar, com atual `26.2`: posição do período 1 fica em `26.2`, do período 3 em `27.2`; nenhuma concluída; nenhuma em "Sem período fixo".
- [ ] Optativo repetido na grade (`EXT0100` nos períodos 7 e 8 no cenário de teste) vira um cartão por posição, com repetições 1 e 2 na ordem da grade e os créditos de cada posição.
- [ ] Cada linha eletiva da grade vira um cartão eletivo na coluna do seu período, com repetições 1, 2… e os créditos a preencher da linha (`ELO0900` com 4, 8 e 4 nos períodos 6, 7 e 8), contados no total da coluna.
- [ ] Com Falta Cursar, o eletivo casado fica planejado e o sem item fica em "Concluídas" (ex.: só um `ELO0900` na planilha → o 1º planejado, os outros dois concluídos).
- [ ] Opção de optativo que não é posição nem item do Falta Cursar não vira cartão; opção que também é posição normal vira cartão normal.
- [ ] Com Falta Cursar cujos períodos vão de 3 a 6: o item do período 3 fica no semestre atual, o do 6 em `atual + 3`.
- [ ] Com Falta Cursar: posição da grade sem item casado fica em "Concluídas"; item sem período fica em "Sem período fixo"; o k-ésimo item de um código repetido casa com a k-ésima posição desse código.
- [ ] Item do Falta Cursar com período, fora da grade e presente no catálogo vira cartão planejado (corrige §7.3); item fora da grade e do catálogo não vira cartão e aparece no relatório da construção.
- [ ] Conteúdo efetivo: normal usa nome e créditos da disciplina; optativo sem escolha e eletivo usam nome e créditos da posição; créditos ausentes contam 0.
- [ ] Visões: cartões por semestre na ordem da grade (e depois na dos extras), total de créditos por semestre, "Concluídas" ordenada por código, "Sem período fixo" na ordem determinística.
- [ ] O estado exportado traz, por cartão, identidade, status, semestre (só quando planejado) e período de referência, e é imutável e comparável por igualdade.
- [ ] `pytest` e `flake8` passam.

## Comentários
