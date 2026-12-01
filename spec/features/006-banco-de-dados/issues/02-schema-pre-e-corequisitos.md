# 02: Schema de pré e co-requisitos

Status: ready-for-agent
Blocked by: 01

Requisitos: RN-03, RN-04, RNF-16, RNF-17; TO-DO 2.2; §7.6.
Spec: `spec.md` desta pasta.

## O que construir

O banco guarda os pré-requisitos como grupos alternativos (OU) de itens exigidos juntos (E), com id de grupo estável, e os co-requisitos como pares simétricos sem repetição.

## Critérios de aceitação

- [ ] Migração nova (a 0001 não é editada) cria `GRUPO_PREREQUISITO`, `GRUPO_PREREQUISITO_ITEM` e `DISCIPLINA_COREQUISITO`.
- [ ] Ordem do grupo única por disciplina e ordem do item única no grupo.
- [ ] Item do tipo `disciplina` guarda o código citado no formato `^[A-Z]{3}\d{4}$` e a referência à disciplina, que pode ser nula (código ausente do catálogo).
- [ ] Itens `creditos_minimos`, `nivel` e `texto` guardam o texto original, não vazio, sem código nem referência.
- [ ] Exceção: o banco recusa item `disciplina` sem código ou com código fora do formato, item informativo sem texto ou com código, tipo fora dos quatro valores e ordem repetida.
- [ ] Co-requisito é gravado uma vez, com o menor id primeiro; o banco recusa o par invertido, o repetido e o de uma disciplina consigo mesma.
- [ ] Apagar uma disciplina é recusado enquanto houver grupo ou co-requisito que a referencie; apagar a dona apaga seus grupos e itens.
- [ ] Cada restrição tem um teste contra o banco de teste.

## Comentários

