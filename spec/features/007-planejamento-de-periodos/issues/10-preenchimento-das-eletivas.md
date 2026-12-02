# 10: Preenchimento dos cartões eletivos e abas de eletiva

Status: ready-for-agent
Blocked by: 02

Requisitos: RN-15, RF-25, RF-26, RNF-16; TO-DO 4 (eletivas, só a contagem); decisão 0.1 (8 livre, 16 orientação); decisões com o usuário em 02/12/2026 (cartão eletivo por coluna e aba global por tipo; entra onde tem espaço; orientação transborda para a livre).
Spec: `spec.md` desta pasta ("Cartão e identidade": cartão eletivo e aba de eletiva; "Eletivas").

## O que construir

A função pura de preenchimento e a visão das abas de eletiva do planejamento. Ela recebe os cartões eletivos em ordem de coluna (concluídos já cheios), com tipo e créditos a preencher, e as disciplinas de eletiva em ordem, com créditos e tipo (orientação se tem a marca aprovada pelo coordenador). Devolve, por cartão, adicionados e faltando, e por tipo (aba) o total, o contabilizado, o faltando e o excedente.

## Critérios de aceitação

- [ ] Aba de orientação em CC: total 16 (4 + 8 + 4), aba livre: total 8 (4 + 4), somando os cartões eletivos planejados, concluídos e em "Sem período fixo".
- [ ] Cartão eletivo concluído conta como cheio: em CC, com os dois últimos `ELO0900` concluídos, a aba de orientação mostra 12 contabilizados e 4 faltando.
- [ ] Disciplina de orientação de 4 créditos entra no primeiro cartão de orientação com espaço, que passa a `4/4`.
- [ ] Disciplina que não cabe inteira entra com a parte que cabe e o resto vai para o próximo cartão com espaço do mesmo tipo.
- [ ] Transbordo: com todos os cartões de orientação cheios, a disciplina de orientação entra num cartão livre com espaço; sem espaço, é excedente.
- [ ] Disciplina livre nunca entra em cartão de orientação, mesmo com espaço; com os livres cheios, é excedente.
- [ ] O contabilizado nunca passa de 8 na livre nem de 16 na orientação, mesmo com grade que some mais; grade que soma menos (livre 4 + 2 = 6) limita pelo próprio total.
- [ ] Grade sem eletiva de um tipo não tem aba desse tipo, e a disciplina daquele tipo vira excedente (a de orientação ainda transborda para a livre).
- [ ] Créditos ausentes contam 0; sem disciplinas, o faltando da aba é a soma dos cartões não concluídos e o excedente é 0.
- [ ] Os testes existentes de `CodigoEletivo.creditos_faltantes` continuam verdes, ou o ticket registra por que a função foi substituída.
- [ ] `pytest` e `flake8` passam.

## Comentários
