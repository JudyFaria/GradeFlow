# 09: Carga de pré e co-requisitos

Status: ready-for-agent
Blocked by: 02, 08, 12

Requisitos: RN-03, RN-04, RF-20, RNF-17; TO-DO 2.2 e 2.3; §3.3, §7.6.
Spec: `spec.md` desta pasta.

## O que construir

A carga passa a gravar os pré-requisitos como grupos e itens tipados e os co-requisitos como pares simétricos, tratando a qualidade dos dados e relatando cada anomalia.

## Critérios de aceitação

- [ ] Cada grupo coletado vira um grupo na ordem informada; cada item, um item na ordem, e `INF1039` termina com dois grupos (`CTC4002` OU `INF1025`).
- [ ] Itens que não são código são classificados: "N créditos" vira `creditos_minimos`, "(nivel N)" vira `nivel`, o resto (inclusive "120 créditose PORTUGUÊS (nivel 3)") vira `texto`, todos com o texto original.
- [ ] Item `disciplina` cujo código não existe no catálogo é gravado sem referência e aparece no relatório com o código.
- [ ] Co-requisitos repetidos são gravados uma vez e o par fica simétrico (consulta pelos dois lados devolve o mesmo par); co-requisito fora do catálogo vai para o relatório e não é gravado.
- [ ] Id estável: rodar a carga de novo mantém o id de cada grupo cujo conteúdo não mudou; só o grupo alterado é recriado.
- [ ] Após uma carga que coleta uma disciplina antes ausente, o item que a citava passa a referenciá-la.
- [ ] O relatório lista, com os códigos: pré-requisitos ausentes do catálogo, itens não disciplina com o tipo atribuído, co-requisitos repetidos e fora do catálogo.
- [ ] Exceção: disciplina que cita a si mesma como pré ou co-requisito interrompe a carga, que é desfeita por completo.
- [ ] Idempotência e atomicidade continuam valendo, com teste.

## Comentários

