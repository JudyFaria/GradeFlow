# 08: Escolher grupo de pré-requisito

Status: ready-for-agent
Blocked by: 07

Requisitos: RN-03, RN-04, RNF-15, RNF-16; TO-DO 4 (grupo ativo: escolha explícita; reencaixe); §5.4(d), §5.10, §7.6.
Spec: `spec.md` desta pasta ("Pré-requisitos e grupo ativo", "Optativos e reencaixe").

## O que construir

A operação de fixar o grupo de pré-requisito de um cartão pelo id estável do grupo, seguida do reencaixe (o mesmo do ticket 07) e da validação final.

## Critérios de aceitação

- [ ] Fixar um grupo válido muda o grupo ativo, as arestas e o bloqueio do cartão (T7).
- [ ] Se o grupo fixado tem um pré-requisito no mesmo semestre do cartão, o cartão avança, com cascata, e o retorno lista os alterados.
- [ ] Recusado, com o estado intacto: id que não é de grupo válido da disciplina efetiva do cartão; reencaixe que viola créditos ou requisitos.
- [ ] Num cartão optativo, o grupo é o da opção escolhida, e desfazer a escolha limpa o grupo (integração com o ticket 07).
- [ ] O estado exportado traz o id do grupo escolhido por cartão.
- [ ] `pytest` e `flake8` passam.

## Comentários
