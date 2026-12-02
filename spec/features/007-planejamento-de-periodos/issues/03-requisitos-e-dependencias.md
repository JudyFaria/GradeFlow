# 03: Grupo ativo de pré-requisito, co-requisitos e arestas

Status: ready-for-agent
Blocked by: 02

Requisitos: RN-03, RN-04, RF-23, RNF-16; TO-DO 4 (grupos de pré-requisito, dependências derivadas, visões: arestas e vizinhos); §5.4, §5.6, §5.12, §7.6, §7.9, §7.10, §7.12.
Spec: `spec.md` desta pasta ("Pré-requisitos e grupo ativo", "Visões derivadas").

## O que construir

As regras que dizem, para cada cartão, qual grupo de pré-requisito vale e quais cartões são seus pré e co-requisitos, derivadas sob demanda do estado corrente. `GrupoPrerequisito` ganha um `id` opcional e estável, fora da igualdade, que a escolha explícita usa. O agregado expõe os grupos de cada cartão (com os informativos e o ativo marcado), se há mais de um grupo válido, as arestas de pré e co-requisito entre cartões planejados e os vizinhos de um cartão.

## Critérios de aceitação

- [ ] Grupo com item de disciplina sem cartão é inválido inteiro (não é reduzido); itens informativos não afetam a validade e aparecem nos grupos do cartão.
- [ ] Sem grupo válido: vale o fallback de §5.4(a) (interseção; se vazia, união), restrito a códigos com cartão.
- [ ] Cenário `INF1039` (`CTC4002` OU `INF1025`) sem escolha: nenhum satisfeito → o com mais itens satisfeitos (empate fica com o primeiro); um satisfeito → ele; os dois satisfeitos → o primeiro grupo válido (paridade, decisão 0.1).
- [ ] Com escolha explícita por id de grupo válido, vale o escolhido; a escolha não depende da posição do grupo na lista.
- [ ] Mais de um grupo válido liga a indicação de alternativa no cartão; um só, não.
- [ ] Código de pré ou co-requisito que é a opção escolhida num optativo resolve para o cartão do optativo (corrige §7.9) — testável quando a escolha existir (ticket 07). Aqui basta a resolução para cartões normais e extras.
- [ ] Co-requisitos são simétricos: o dado num só lado gera o par nos dois.
- [ ] Arestas de pré-requisito (origem = pré-requisito) e de co-requisito só entre cartões planejados, em ordem determinística; `vizinhos` devolve os cartões dos dois lados.
- [ ] Mudar o estado (ex.: concluir um pré-requisito) muda o grupo ativo na consulta seguinte, sem passo de recálculo (corrige §7.10).
- [ ] Os testes existentes de `GrupoPrerequisito` e da carga continuam verdes com o `id` novo; `pytest` e `flake8` passam.

## Comentários
