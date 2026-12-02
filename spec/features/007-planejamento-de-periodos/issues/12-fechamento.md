# 12: Fechamento da spec 007 (paridade, desempenho e documentação)

Status: ready-for-agent
Blocked by: 01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11

Requisitos: RNF-01, RNF-15, RNF-16; TO-DO 3 e 4; §12.
Spec: `spec.md` desta pasta ("Decisões de teste").

## O que construir

Os testes de paridade com a grade real de `ciencia_computacao` (lida de `dados/`, sem banco), o teste de desempenho e a atualização da documentação.

## Critérios de aceitação

- [ ] Cenários T1 a T10 e T12 a T14 (§12) com a grade real de `ciencia_computacao` e atual `26.2`; cada teste diz se o comportamento é o herdado ou o corrigido (§7.x).
- [ ] T1: as posições da grade distribuídas em 8 semestres a partir do atual, nenhuma concluída.
- [ ] Desempenho: mover com cascata longa num planejamento de 80 cartões fica abaixo do limite folgado da spec (ex.: 100 ms); se não ficar, aplicar o cache invalidado por operação previsto na spec.
- [ ] `TO-DO.md`: itens das seções 3 e 4 marcados (menos a busca de eletivas, que fica pendente com referência à feature de catálogo) e nota de que o agregado se chama `Planejamento`.
- [ ] `GLOSSARY.md`: termos novos, como Cartão, Cartão eletivo, Aba de eletiva, Repetição, Grupo ativo, Cascata, Reencaixe, Transbordo, Concluídas e Sem período fixo, sem conflitar com Ocorrência, Período e Vaga.
- [ ] `TO-DO.md`, seção 0.1: as decisões de 02/12/2026 (optativo só do conjunto e repetido só como `EXT0100`; cartão eletivo por coluna e aba global por tipo; preenchimento com transbordo da orientação para a livre; desfazer conclusão com cascata; requisitos das disciplinas adicionadas valem para o cartão eletivo e a coluna conta os créditos cursados no período, inclusive o excedente).
- [ ] Observações da spec sobre o schema (`PLANEJAMENTO_DISCIPLINA`, `FALTA_CURSAR`) registradas no TO-DO, nas seções 5 e 6.
- [ ] Spec com `Status: done`; `pytest` e `flake8` passam.

## Comentários
