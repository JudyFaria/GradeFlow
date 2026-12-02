# 07: Optativos (escolher, trocar, desfazer) e reencaixe

Status: ready-for-agent
Blocked by: 05

Requisitos: RN-05, RN-06, RF-21, RF-24, RNF-15, RNF-16; TO-DO 4 (slots de optativa e as duas correções, reencaixe); §5.5, §5.10, §7.6, §7.8, §7.9.
Spec: `spec.md` desta pasta ("Cartão e identidade", "Optativos e reencaixe").

## O que construir

As operações de escolher, trocar e desfazer a opção de um cartão optativo, com o reencaixe (o cartão avança se os pré-requisitos da opção exigirem, com cascata a partir dele) e a validação final. O cartão mantém o código da posição e passa a ter nome, créditos e requisitos da opção. Desfazer limpa o grupo de pré-requisito escolhido.

## Critérios de aceitação

- [ ] Escolher uma opção do conjunto: o cartão mantém o código da posição e mostra nome, créditos e grupos da opção; os totais da coluna mudam com os créditos (T8, posição com créditos nulos).
- [ ] Opção que é pré-requisito de outra disciplina passa a resolver para o cartão do optativo, em arestas, bloqueio e cascata (T9); co-requisito da opção também resolve para o cartão (corrige §7.9).
- [ ] Opção cujo pré-requisito está no mesmo semestre do cartão faz o cartão avançar para o semestre seguinte ao pré-requisito, com cascata, e o retorno lista os alterados.
- [ ] Escolha recusada, com o estado intacto: opção fora do conjunto; opção que já é conteúdo efetivo de outro cartão; período acima de 30 créditos depois do reencaixe; cascata do reencaixe que viola requisito ou créditos.
- [ ] Trocar a opção aplica as mesmas regras da escolha.
- [ ] Desfazer volta nome e créditos da posição, sem requisitos, e limpa o grupo de pré-requisito escolhido (corrige §7.6); é recusado só se os créditos da posição levarem o período a mais de 30.
- [ ] O estado exportado passa a trazer a opção escolhida por cartão.
- [ ] `pytest` e `flake8` passam.

## Comentários
