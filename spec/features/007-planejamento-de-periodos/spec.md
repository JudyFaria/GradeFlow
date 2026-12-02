# Spec 007: Planejamento de períodos (domínio)

Status: ready-for-agent

Requisitos: RN-03, RN-04, RN-05, RN-06, RN-15, RF-14, RF-15, RF-16, RF-18, RF-19, RF-20, RF-21, RF-22, RF-23, RF-24, RF-26, RNF-01, RNF-15, RNF-16, RNF-17 (SRS).
TO-DO: seção 3 (objeto de valor `Semestre`) e seção 4 (agregado do planejamento), menos a busca de eletivas.
Documento ponte: §4, §5.1 a §5.12, §6.1 (só os efeitos sobre o plano), §7.1 a §7.12, §7.20, §12 (T1 a T10, T12 a T14).

## Problema

O GradeFlow já tem o catálogo e as grades no domínio e no banco (specs 005 e 006), mas não tem o que o aluno usa: o planejamento dos semestres que faltam. Sem esse agregado, não há como montar o grafo, validar a movimentação de um cartão, aplicar a cascata nem escolher uma optativa. Todas as features seguintes (importação do Falta Cursar, planejamentos salvos, reset, API e grafo) dependem dele.

O protótipo tem essa lógica (`EstadoGrafo`, §5), mas:

- ela foi escrita para um catálogo plano (disciplina com `periodo` e `grupo_disciplinas`), e o GradeFlow monta o plano a partir da grade curricular, em que optativo e eletivo são posições que podem se repetir (ADR 0001);
- tem quirks que as decisões do TO-DO (seção 0.1) mandam corrigir: a cascata e a escolha de optativa podem deixar o plano com requisito violado ou acima de 30 créditos (§7.7, §7.8), o grupo de pré-requisito escolhido é um índice instável (§7.6), as dependências ficam em cache defasado (§7.10), a restauração não valida nada (§7.2, §7.11) e um ciclo trunca a cascata em silêncio (§7.20);
- usa `DateTime.now()` direto, sem relógio injetado.

## Solução

Uma feature só de domínio, sem caso de uso, rota, banco nem tela, que entrega:

1. **`Semestre`**: objeto de valor ordenável (`AA.S`), com avanço e rótulo relativo ao período atual ("Período atual", "+1", "+2"…, RF-15).
2. **Agregado `Planejamento`**: os cartões do aluno (um por posição da grade ou item do Falta Cursar), cada um planejado num semestre, concluído ou sem período fixo. Ele é construído a partir da grade, do catálogo e, se houver, do Falta Cursar, e oferece as operações do grafo: mover, concluir, desfazer conclusão, retirar para "Sem período fixo", escolher ou desfazer optativa, escolher grupo de pré-requisito e adicionar ou remover coluna.
3. **Regras**: pré e co-requisitos em relação ao semestre de destino (RN-04, RNF-15), limite de 30 créditos por período (decisão 0.1), cascata com validação do estado final e detecção de ciclo, e mensagens que dizem qual dependência e em que período ela está (RF-20).
4. **Visões derivadas** para a interface: colunas, cartões por coluna, créditos, concluídas, sem período fixo, arestas de pré e co-requisito, e vizinhos do foco.
5. **Eletivas**: um cartão eletivo em cada coluna onde a grade põe a eletiva, com os créditos daquele período, e uma aba por tipo (livre e orientação) com o total global. A regra de preenchimento: a disciplina entra num cartão do seu tipo que ainda tem créditos faltando; a de orientação transborda para a livre; contam no máximo 8 créditos de livre e 16 de orientação; o excedente não conta (RN-15, RF-26, decisão 0.1).
6. **Estado e restauração**: o agregado exporta o próprio estado (o que a feature de planejamentos salvos vai gravar) e é restaurado a partir dele, validado contra o catálogo e a grade, com relatório do que foi descartado.

O beneficiado é o Aluno, mas sem tela nesta feature: as regras ficam prontas e testadas para as features de API e de grafo consumirem.

## Histórias de usuário

### Semestre e colunas

1. Como Aluno, quero ver cada coluna do grafo com o rótulo relativo e o semestre (ex.: `Período atual · 26.2`, `+1 · 27.1`), para saber quando vou cursar cada disciplina (RF-15).
2. Como Aluno, quero que o período atual apareça sempre, mesmo vazio, para ter uma referência fixa no grafo (RF-15).
3. Como Aluno, quero que as colunas formem uma faixa contínua do menor ao maior semestre usado, sem buracos, para enxergar os semestres vazios entre dois cheios (§5.11).
4. Como Aluno, quero adicionar o próximo período ao fim das colunas, para ter onde colocar disciplinas mais adiante (RF-16).
5. Como Aluno, quero remover uma coluna vazia que adicionei, numa das pontas, e só ver a opção de remover quando ela funcionar, para não clicar num botão que não faz nada (§7.5).

### Montagem do planejamento

6. Como Aluno sem Falta Cursar importado, quero que o planejamento comece com a grade sugerida mais atual do curso, cada período `p` da grade no semestre `atual + (p − 1)`, para ter um ponto de partida (RF-14, §5.2).
7. Como Aluno que importou o Falta Cursar, quero que o menor período pendente vá para o período atual e os demais sigam a partir dele, para que o grafo comece de onde estou no curso (decisão 0.1, §7.4).
8. Como Aluno que importou o Falta Cursar, quero que o que não está na planilha apareça em "Concluídas", e o que a planilha marca sem período fique em "Sem período fixo", para ver o que já cumpri e o que ainda não tem período (§6.1).
9. Como Aluno, quero que uma disciplina do Falta Cursar com período apareça no grafo mesmo que não tenha período na grade oficial, para não perder nada do que falta cursar (§7.3).
10. Como Aluno, quero que um código optativo que a grade repete em períodos diferentes (ex.: `EXT0100` nos períodos 7 e 8) apareça como um cartão por período, cada um com seus créditos e sua escolha, para que o grafo mostre a distribuição da grade (ADR 0001).
10b. Como Aluno, quero ver um cartão eletivo em cada período em que a grade põe a eletiva (ex.: `ELO0900` com 4 créditos no período 6 e 8 no período 7), identificado pelos créditos a preencher ("Faltam 8 créditos"), para planejar quanto de eletiva curso em cada período (RF-25).
10c. Como Aluno, quero uma aba por tipo de eletiva ("Eletivas de orientação", "Eletivas livres") com o total global a preencher, o contabilizado, o que falta e o excedente, somando os cartões das colunas, para enxergar quanto ainda devo de cada tipo (RF-26).

### Pré e co-requisitos

11. Como Aluno, quero que a movimentação de um cartão seja recusada quando um pré-requisito estiver no mesmo período ou depois do destino, com a mensagem dizendo qual pré-requisito e em que período ele está, para entender o motivo e como resolver (RN-04, RF-20).
12. Como Aluno, quero que um pré-requisito concluído, ou que não está no planejamento, nunca bloqueie a movimentação, para não ser impedido por algo que já cumpri ou que não faz parte do meu curso (§5.7).
13. Como Aluno, quero que os pré-requisitos que não são disciplina ("118 créditos", "PORTUGUÊS (nivel 3)") apareçam no cartão sem bloquear nada (AGENTS.md).
14. Como Aluno, quero que, numa disciplina com pré-requisitos alternativos, o sistema use o grupo mais adiantado no meu planejamento, e que eu possa fixar outro grupo, para que a validação siga o caminho que escolhi (§5.4, RN-03).
15. Como Aluno, quero que o grupo que fixei continue o mesmo depois de uma nova carga do catálogo, ou volte ao automático se o grupo mudou, para que a escolha nunca troque de grupo em silêncio (§7.6).
16. Como Aluno, quero que co-requisitos valham nos dois sentidos e acompanhem a opção escolhida num código optativo, para que fiquem sempre no mesmo período (§7.9).

### Créditos

17. Como Aluno, quero que a movimentação que levaria um período a mais de 30 créditos seja recusada com o total que ficaria, para não planejar um período impossível (decisão 0.1, RF-21).
18. Como Aluno, quero ver o total de créditos de cada coluna e saber quando uma coluna já está acima do limite (por exemplo, vinda da grade ou da importação), para ajustar (RF-22).

### Mover, concluir e retirar

19. Como Aluno, quero mover um cartão para outro período e que os dependentes avancem e os co-requisitos se alinhem sozinhos, para não ter de arrastar um por um (§5.9).
20. Como Aluno, quero que a movimentação inteira seja recusada, com o motivo, quando a cascata deixaria algum período acima de 30 créditos ou algum requisito violado, para que o planejamento nunca fique inválido (RNF-15, §7.7).
21. Como Aluno, quero ser avisado quando os requisitos formam um ciclo, em vez de ver uma cascata pela metade, para saber que o problema está nos dados (§7.20).
22. Como Aluno, quero marcar uma disciplina como cursada levando-a para "Concluídas", sem validação, para registrar o que já fiz.
23. Como Aluno, quero tirar uma disciplina de "Concluídas" e colocá-la num período (marquei por engano ou reprovei), e que os dependentes sejam empurrados automaticamente, como num movimento, para não ter de reorganizar à mão.
24. Como Aluno, quero mandar para "Sem período fixo" só as disciplinas que não têm período definido, para que as da grade não sumam das colunas por engano (§5.8).

### Optativos

25. Como Aluno, quero escolher a disciplina de um código optativo e ver no cartão o nome, os créditos e os requisitos dela, mantendo o código da posição, para planejar a optativa de verdade (RN-05, RF-24, §5.5).
26. Como Aluno, quero trocar ou desfazer a escolha, e que desfazer limpe o grupo de pré-requisito que eu tinha fixado para a opção, para que nada da escolha antiga fique valendo (§7.6).
27. Como Aluno, quero que a escolha seja recusada, com o motivo, se levar o período a mais de 30 créditos ou violar requisitos depois do reencaixe, para que escolher uma optativa nunca deixe o planejamento inválido (decisão 0.1, §7.8).
28. Como Aluno, quero que, depois de escolher uma optativa ou um grupo, o cartão avance sozinho se os novos pré-requisitos exigirem, para não ter de corrigir à mão (§5.10).
29. Como Aluno, quero que uma disciplina não possa ser escolhida em dois códigos optativos, nem num optativo se ela já estiver no planejamento, para não contar a mesma disciplina duas vezes.

### Eletivas

30. Como Aluno, quero que contem no máximo 8 créditos de eletiva livre e 16 de eletiva de orientação, e que o excedente apareça como cursado mas não contabilizado, para saber quanto ainda falta (RN-15, RF-26, decisão 0.1).
30b. Como Aluno, quero que uma disciplina de eletiva entre num cartão do seu tipo que ainda tem créditos faltando e que a de orientação, com a orientação cheia, conte na livre, para não perder créditos que a regra permite aproveitar.

### Estado e restauração

31. Como Aluno, quero que o estado do planejamento (posição e status de cada cartão, escolhas e colunas extras) possa ser guardado e reaberto exatamente como deixei, inclusive "Sem período fixo" (§7.1, §5.13).
32. Como Aluno, quero que, ao reabrir um planejamento, o que não existe mais no catálogo ou na grade seja descartado e reportado, em vez de virar coluna fantasma ou escolha que some em silêncio (§7.2, §7.11).

### Desenvolvimento

33. Como pessoa que desenvolve, quero que as regras do planejamento fiquem no domínio, sem FastAPI nem banco, testadas isoladamente, para que a interface só as consuma (RNF-16).
34. Como pessoa que desenvolve, quero mover um cartão num planejamento de 80 disciplinas bem abaixo de 1 s, para que a API cumpra o RNF-01 com folga.

## Decisões de implementação

### Nomes e módulos

- O agregado se chama **`Planejamento`**, como no `GLOSSARY.md` ("plano" é termo a evitar), e não `Plano` como no TO-DO e no documento ponte. A raiz é a única porta de entrada: os cartões só mudam por operações dela.
- Módulos sugeridos (o ticket pode ajustar): `domain/semestre.py`, `domain/planejamento.py` (raiz, estado e operações), `domain/requisitos_do_planejamento.py` (grupo ativo, dependências, bloqueio), `domain/cascata.py`, `domain/colunas.py`, `domain/eletivas.py`. Nenhum importa nada fora de `domain/` (teste de pureza existente).
- O domínio não lê o relógio: o construtor recebe o `Semestre` atual. O caso de uso futuro o obtém da porta `Relogio` (`use_cases/portas/relogio.py`) com `Semestre.de_data(relogio.hoje())`.

### `Semestre` (TO-DO 3, §4.1)

- Objeto de valor imutável `(ano, periodo)`, `periodo ∈ {1, 2}` e ano de quatro dígitos; fora disso, `DadoCurricularInvalido` (ou um erro de domínio novo, a critério do ticket), com mensagem em português.
- Ordenável e com hash por `ano * 2 + periodo`.
- `de_data(data)`: janeiro a junho = 1, julho a dezembro = 2.
- `avancar(n)`: `n <= 0` devolve o mesmo semestre (paridade com o Dart).
- Rótulo `AA.S` (`2026.2 → "26.2"`).
- Rótulo relativo a um semestre de referência: igual → "Período atual"; `k` depois → `+k`; antes → `−k` (planejamento antigo aberto num semestre posterior, §5.11). O rótulo de coluna junta os dois: `Período atual · 26.2`, `+1 · 27.1`.

### Cartão e identidade

- Um **cartão** é o que as colunas do grafo mostram: corresponde a uma posição da grade (código normal, optativo ou eletivo) ou a um item do Falta Cursar que não está na grade.
- Identidade: código curricular (ou código da disciplina) mais o **número da repetição** do mesmo código no planejamento (1, 2…), contado na ordem da grade (período e ocorrência). Código normal tem sempre repetição 1. Optativo quase nunca se repete; a exceção conhecida é `EXT0100` em `ciencia_computacao` (períodos 7 e 8), que vira um cartão por período, cada um com a própria escolha (decidido com o usuário em 02/12/2026). Eletivo se repete por natureza (`ELO0900` nos períodos 6, 7 e 8), e cada linha é um cartão. A repetição não depende do período da grade, que o Falta Cursar pode mudar.
- Conteúdo efetivo do cartão, que define nome, créditos, pré e co-requisitos:
  - normal: a disciplina do catálogo;
  - optativo sem escolha: nome e créditos da posição (créditos ausentes valem 0, §3.3), sem requisitos;
  - optativo com escolha: a disciplina escolhida, mantendo o código da posição (§5.5); a escolha é só entre as opções do conjunto (TO-DO 0.1). "Adicionar outra disciplina (código)", do protótipo, é da eletiva, não do optativo;
  - eletivo: nome da posição e os créditos a preencher (créditos mínimos), sem requisitos;
  - item do Falta Cursar fora da grade: a disciplina do catálogo.
- **Cartão eletivo** (decidido com o usuário em 02/12/2026): um por linha eletiva da grade, na coluna do seu período.
  - É identificado na tela pelos créditos a preencher (`Faltam 8 créditos`, `0/8 créditos adicionados`).
  - Conta os créditos mínimos da posição no total da coluna e no limite de 30.
  - Não tem pré nem co-requisitos.
  - Move, conclui e vai para "Sem período fixo" como qualquer cartão.
  - As disciplinas que o aluno adicionar ficam dentro do cartão (feature do catálogo).
- **Aba de eletiva**: uma por tipo de eletiva (livre e orientação) que a grade tem, fora das colunas. Ela mostra o global do tipo:
  - total a preencher = soma dos créditos mínimos dos cartões eletivos daquele tipo. Em `ciencia_computacao`, orientação = 4 + 8 + 4 = 16 e livre = 4 + 4 = 8;
  - contabilizado, faltando e excedente (ver "Eletivas").
  - Os cartões eletivos concluídos contam como já cumpridos.
- **Resolver para o cartão** (o antigo `resolver_codigo_efetivo`): um código de disciplina citado como pré ou co-requisito corresponde ao cartão cujo conteúdo efetivo é essa disciplina (normal, opção escolhida ou item fora da grade). Código que não corresponde a nenhum cartão está "fora do planejamento" e nunca bloqueia.
- Uma disciplina só pode ser conteúdo efetivo de um cartão. Por isso, escolher uma opção que já é conteúdo de outro cartão é recusado (história 29).
- Status de cada cartão: `planejada` (com semestre), `concluida` ou `sem_periodo`. O estado é explícito e exportado, então "Sem período fixo" não some ao reabrir (corrige §7.1).
- O cartão guarda também o **período de referência**: o do Falta Cursar, se houver, senão o da grade, senão nenhum. Ele decide se o cartão pode ir para "Sem período fixo" (§5.8) e passa a valer depois de reabrir, porque faz parte do estado.

### Construção (§5.1, §5.2, §6.1, §7.3, §7.4)

- Entradas: grade curricular, catálogo (`Mapping[código, Disciplina]`), semestre atual e, opcionalmente, os itens do Falta Cursar `(código, período | None)`. Período `None` significa "sem período fixo". A regra "período > 10 vira sem período" é da feature de importação, que entrega o item já como `None`.
- O filtro "fora do currículo" e as "opções-apenas" do protótipo deixam de existir como cálculo à parte: só viram cartão as posições da grade e os itens do Falta Cursar. Uma opção de optativo que não é posição nem item do Falta Cursar nunca vira cartão. Uma opção que é também posição normal da grade é um cartão normal (como no protótipo, opção com período se comporta como disciplina normal).
- **Sem Falta Cursar**: cada posição do período `p` vai para `atual.avancar(p − 1)`; nenhuma concluída.
- **Com Falta Cursar**:
  - O k-ésimo item de um código casa com a k-ésima posição desse código na grade (ordem de período e ocorrência).
  - Posição casada fica `planejada` em `atual.avancar(p − p_min)`, em que `p` é o período do item e `p_min` o menor período entre os itens com período. Se o item não tem período, a posição fica `sem_periodo`.
  - Posição da grade sem item casado fica `concluida` ("o que não está na planilha vira concluído", §6.1).
  - Item cujo código não está na grade e existe no catálogo vira cartão, com o período do item ou `sem_periodo` (corrige §7.3).
  - Item cujo código não está na grade nem no catálogo não vira cartão e entra no relatório da construção.
  - Código eletivo segue a mesma regra, confirmada com o usuário em 02/12/2026. Os itens do Falta Cursar não trazem créditos: a posição eletiva casada fica planejada e a sem item fica concluída, contando como cumprida na aba. Exemplo: em CC, com o Falta Cursar listando só um `ELO0900`, que casa com a 1ª posição (4 créditos), a aba de orientação começa com 12 cumpridos e 4 faltando.
- A ordem dos cartões é determinística (§7.12): a da grade (período, ocorrência na ordem da carga) e, depois, a dos itens extras do Falta Cursar na ordem recebida. "Concluídas" é ordenada por código.

### Pré-requisitos e grupo ativo (§5.4, §7.6)

- Grupo **válido** = tem ao menos um item de disciplina e todos os itens de disciplina correspondem a cartões. Itens informativos não contam para a validade, não bloqueiam e são expostos para o cartão e o diálogo.
- Grupo de **referência** (paridade com o Dart):
  - sem grupos: nenhum pré-requisito;
  - sem grupo válido: fallback de §5.4(a) (interseção dos grupos; se vazia, a união), restrito aos códigos que correspondem a cartões;
  - um grupo válido: ele;
  - vários válidos com escolha explícita: o escolhido;
  - vários válidos sem escolha: o único satisfeito (todos os itens planejados ou concluídos); se nenhum estiver satisfeito, o com mais itens satisfeitos (empate fica com o primeiro); se houver mais de um satisfeito, o primeiro grupo válido (decisão 0.1, §5.4c).
- A escolha explícita guarda o **id estável do grupo** (o `id` de `GRUPO_PREREQUISITO`), nunca o índice. `GrupoPrerequisito` ganha um `id` opcional, que não entra na comparação de igualdade e é preenchido pelo repositório. Escolha de id que não é grupo válido da disciplina efetiva é descartada na restauração e reportada.
- Co-requisitos: simétricos, resolvidos para o cartão dos dois lados (corrige §7.9) e restritos aos que correspondem a cartões.
- **Dependências derivadas sob demanda** do estado corrente, sem cache que possa ficar defasado (corrige §7.10). Se a medição do ticket de fechamento mostrar que não cabe no RNF-01, um cache invalidado a cada operação é aceitável.

### Bloqueio de movimento (§5.7, RF-20, RF-21)

- `motivo_bloqueio(cartão, destino) -> str | None` avalia só o cartão movido, para a interface pintar a coluna durante o arrasto.
- Pré-requisito: cada item do grupo ativo, na ordem do grupo, que esteja `planejada` num semestre `>= destino` bloqueia. Mensagem: `Precisa vir depois de {código} ({rótulo da coluna do pré-requisito})`, ex.: `Precisa vir depois de INF1010 (+1 · 27.1)`. O código é o do cartão do pré-requisito (o do código optativo, se for a opção escolhida). Concluído ou fora do planejamento não bloqueia.
- Créditos: `créditos do destino sem o cartão + créditos do cartão > 30` bloqueia. Mensagem: `Passaria de 30 créditos nesse período ({n})`. O limite é a constante `LIMITE_DE_CREDITOS_POR_PERIODO`, já existente em `domain/grade_curricular.py`, reaproveitada e não duplicada.
- O pré-requisito é verificado antes dos créditos, e a primeira violação na ordem determinística é a reportada (§7.12).
- Mover para semestres passados é permitido (paridade, §5.7).
- Co-requisito não bloqueia no `motivo_bloqueio`, porque a cascata o alinha. A violação que sobrar depois da cascata é tratada na validação final.

### Operações e recusa

- Toda operação que muda o planejamento é **atômica**: calcula o resultado, valida e só então aplica. Se recusar, o planejamento fica exatamente como estava e a operação levanta um erro de domínio novo, `OperacaoRecusada(ErroDeDominio)`, com a mensagem do motivo (RNF-13, RF-20). A operação aceita devolve os cartões alterados, para o destaque de 2 s na interface (§5.8).
- **Mover** `planejada | concluida → semestre`: recusa se `motivo_bloqueio`; senão aplica, roda a cascata e faz a validação final.
- **Concluir** `planejada | sem_periodo → concluida`: sem validação e sem cascata (paridade, §5.8). Concluir não invalida dependentes, porque pré-requisito concluído sempre satisfaz.
- **Desfazer conclusão**: é mover um cartão `concluida` para um semestre, com bloqueio, cascata e validação final, decidido com o usuário em 02/12/2026. Os dependentes planejados no mesmo semestre ou antes são empurrados automaticamente, como no protótipo.
- **Retirar para "Sem período fixo"**: só cartão sem período de referência. Senão recusa com `Só disciplinas sem período definido podem ficar em "Sem período fixo"` (texto exato a conferir no Apêndice A). Sem cascata.

### Cascata (§5.9, §7.7, §7.20)

- BFS a partir do cartão movido: dependentes planejados antes de `s + 1` avançam para `s + 1` (só para frente); co-requisitos planejados em outro semestre vão para o mesmo semestre `s`, inclusive recuando. Concluídos e sem período não são tocados.
- **Validação final** (corrige §7.7, RNF-15): depois da cascata, para cada cartão alterado, nenhum pré-requisito do grupo ativo pode estar planejado no mesmo semestre ou depois, nenhum co-requisito planejado pode estar em outro semestre e nenhum semestre tocado pode passar de 30 créditos. Violação recusa a operação inteira, com mensagem que cita o cartão e o período, ex.: `INF1018 iria para +2 · 27.2 e o período passaria de 30 créditos (34)`. Violações que já existiam fora dos cartões alterados não bloqueiam (o plano pode vir assim da grade ou da importação; a visão de colunas as sinaliza).
- **Ciclo** (corrige §7.20): a propagação que não converge é recusada com aviso, em vez de truncada. O critério é o mesmo cartão alterado mais vezes do que o número de cartões, ou um ciclo de dependência detectado diretamente. A mensagem cita os cartões envolvidos, ex.: `Os requisitos de INF1010 e INF1040 formam um ciclo; a movimentação foi cancelada`.

### Optativos e reencaixe (§5.5, §5.10, §7.6, §7.8)

- **Escolher** (ou trocar) a opção de um cartão optativo: a opção precisa pertencer ao conjunto da posição e não ser conteúdo efetivo de outro cartão; se não, recusa. Aplica a escolha, faz o reencaixe e a validação final; o período do cartão não pode passar de 30 créditos com os créditos da opção.
- **Reencaixe**: se o cartão está planejado e algum pré-requisito do novo grupo ativo está no mesmo semestre ou depois, o cartão avança para o primeiro semestre depois do último pré-requisito e a cascata roda a partir dele. Concluído ou sem período: nada a fazer.
- **Desfazer** a escolha: volta ao conteúdo da posição e limpa o grupo de pré-requisito escolhido do cartão (corrige §7.6). Sem reencaixe, porque a posição sem escolha não tem requisitos. Recusa só se os créditos da posição levarem o período do cartão a mais de 30 (a posição pode ter mais créditos que a opção).
- **Escolher grupo de pré-requisito**: o id precisa ser de um grupo válido da disciplina efetiva do cartão; aplica, faz o reencaixe e a validação final.

### Colunas (§5.11, §7.5, RF-15, RF-16)

- Colunas visíveis: faixa contínua do menor ao maior semestre entre o semestre atual, os semestres dos cartões planejados e as colunas extras.
- **Adicionar período**: inclui `maior semestre usado + 1` nas colunas extras.
- **Remover coluna**: só coluna vazia, que está nas colunas extras e é a primeira ou a última da faixa. Cada coluna da visão traz a flag `removivel`. Remover uma coluna que não é removível recusa com motivo (corrige §7.5).

### Visões derivadas (§5.12, RF-22, RF-23)

- Por coluna: semestre, rótulo (`Período atual · 26.2`), cartões na ordem determinística, total de créditos, flag `acima_do_limite` (`> 30`) e flag `removivel`.
- "Concluídas" ordenada por código; "Sem período fixo" na ordem determinística.
- Abas de eletiva: uma por tipo que a grade tem, com nome do tipo, código curricular (`ELO0900`, `ELL0900`), total a preencher, créditos contabilizados, faltando e excedente.
- Cartão eletivo: além dos campos de cartão, créditos a preencher, adicionados e faltando naquele cartão.
- Por cartão: código da posição, número da repetição, nome, créditos, tipo (normal, optativo, eletivo), opção escolhida, grupos de pré-requisito (com os informativos e o ativo marcado), se tem mais de um grupo válido (ícone de alternativa) e status.
- Arestas: pré-requisito (origem = cartão do pré-requisito, destino = dependente, só entre cartões planejados) e co-requisito (par sem direção, só entre planejados). A interface desenha a primeira em linha contínua e a segunda em tracejada (RF-23).
- `vizinhos(cartão)`: os cartões do outro lado de qualquer aresta, nos dois sentidos, para o destaque em laranja (RF-23).

### Eletivas (RN-15, RF-26, decisão 0.1)

- Função pura de **preenchimento** (decidida com o usuário em 02/12/2026). Recebe:
  - os cartões eletivos, em ordem de coluna (concluídos primeiro, que já estão cheios), cada um com tipo e créditos a preencher;
  - as disciplinas de eletiva em ordem, cada uma com créditos e tipo (orientação, se tem a marca aprovada pelo coordenador; senão livre).

  Devolve, por cartão, os créditos adicionados e faltando, e, por tipo (a aba), o total, o contabilizado, o faltando e o excedente.
- Regras do preenchimento:
  - Cada disciplina entra no primeiro cartão do seu tipo que ainda tem créditos faltando.
  - Disciplina de orientação, com todos os cartões de orientação cheios, transborda para um cartão livre com espaço.
  - Disciplina livre nunca conta como orientação.
  - Disciplina que não cabe inteira entra com a parte que cabe, e o resto segue para o próximo cartão com espaço (do mesmo tipo e, para a de orientação, depois os livres).
  - O que não couber em nenhum cartão é excedente: cursado, mas não contabilizado (RN-15).
- Limites: o contabilizado de cada tipo nunca passa do limite da decisão 0.1 (8 na livre, 16 na orientação), mesmo que a grade some mais. Grade que soma menos (ex.: `eng_computacao`, livre 4 + 2 = 6) limita pelo próprio total.
- Grade sem eletiva de um tipo não tem cartão nem aba desse tipo, e a disciplina daquele tipo vira excedente (a de orientação ainda pode transbordar para a livre).
- A aba soma também os cartões em "Sem período fixo" e os planejados: o global é do planejamento inteiro, não só das colunas visíveis.
- Interação com `CodigoEletivo.creditos_faltantes` (spec 005): o ticket decide se a função nova o usa ou o substitui, mantendo os testes existentes verdes.
- A adição das disciplinas ao planejamento (busca em qualquer curso, "Adicionar outra disciplina (código)") é da feature do catálogo. Nesta spec, a função é testada com listas montadas à mão.

### Estado e restauração (§5.3, §5.13, §7.1, §7.2, §7.11)

- O agregado exporta um **estado** imutável e serializável sem dependências: por cartão (identidade, status, semestre, opção escolhida, id do grupo escolhido, período de referência) e as colunas extras. As abas de eletiva são derivadas dos cartões, não estado. É o que a feature de planejamentos salvos vai gravar.
- **Restaurar** recebe grade, catálogo, semestre atual e um estado. Valida contra a grade e o catálogo: cartão que não existe mais, opção que não pertence ao conjunto ou não está no catálogo, e grupo que não é válido são descartados e reportados num relatório de restauração. O cartão descartado volta ao inicial padrão da sua posição; a opção e o grupo descartados voltam a "sem escolha". Posição nova da grade que não está no estado entra como na construção sem Falta Cursar e também é reportada.
- A restauração não valida requisitos nem créditos do estado salvo: ele pode ter sido salvo assim. A visão sinaliza as colunas acima do limite.

## Decisões de teste

- Um bom teste verifica o comportamento observável do agregado: o estado e as visões depois de uma operação, a mensagem de recusa e o planejamento intacto depois dela. Não verifica funções internas, estruturas de cache nem a ordem das chamadas.
- **Seam único**: a API pública do `Planejamento` (construir, restaurar, operações, consultas e visões) e de `Semestre`. As funções puras de eletivas e de rótulo são testadas pela própria interface pública.
- **Dados de teste**: um construtor de cenários em `tests/domain/` monta grades e catálogos pequenos com as entidades da spec 005 (prior art: `tests/domain/test_montagem_da_grade.py`, `tests/domain/test_grade_curricular.py`). O semestre atual é fixo (`2026.2`, §12 item 2).
- **Paridade** (§12): o ticket de fechamento roda os cenários T1 a T10 e T12 a T14 com a grade real de `ciencia_computacao` lida de `dados/` (sem banco), declarando em cada teste se o comportamento é o herdado ou o corrigido. T11 (importação com planilha) fica com a feature de importação, mas os efeitos do Falta Cursar no plano já são cobertos aqui com itens montados à mão.
- Cada fluxo de exceção tem pelo menos um teste (RNF-16): movimento bloqueado por pré-requisito e por créditos, cascata recusada por créditos e por requisito, ciclo, escolha de optativa recusada (fora do conjunto, repetida, créditos, requisito), grupo inválido, "Sem período fixo" recusado, remover coluna não removível, `Semestre` inválido, restauração com itens descartados, item do Falta Cursar fora do catálogo.
- Toda recusa tem teste que confere que o estado exportado antes e depois é igual.
- **Desempenho** (RNF-01): teste com um planejamento de 80 cartões encadeados que mede `mover` com cascata longa e falha acima de um limite folgado (ex.: 100 ms por operação), para pegar regressão de complexidade sem ficar instável.
- `pytest` e `flake8` passam; o teste de pureza do domínio continua verde.

## Fora do escopo

- Casos de uso, portas de repositório, persistência, rotas e telas do planejamento (features seguintes: importação, planejamentos salvos, reset, API e grafo).
- Leitura do `.xlsx`, extração da matrícula e a regra "período > 10 é sem período fixo" (feature de importação, TO-DO 5).
- Busca de disciplinas de qualquer curso para um código eletivo e a adição delas ao planejamento (RF-25; feature do catálogo), decidido com o usuário em 02/12/2026. Aqui só a contagem.
- Situação do aluno na disciplina (siglas do SAU em `ALUNO_TURMA`) e as marcações de reprovação, cancelamento e trancamento. Para o planejamento só existem as três posições do cartão; ver "Observações".
- Matrícula, turmas, vagas e choque de horário.
- Gravação do status e do estado no banco (feature de planejamentos salvos, TO-DO 6), mesmo com a tabela pronta desde a 006.

## Observações

- **Situação no SAU × posição no planejamento** (conversa de 02/12/2026). A situação do aluno na disciplina (sigla de `STATUS`) é histórico e fica em `ALUNO_TURMA`; o planejamento só sabe a posição do cartão. Quando a feature de matrícula ou do SAU simulado registrar uma situação, ela se traduz numa operação deste agregado:

  | Situação (sigla) | Efeito no planejamento |
  |---|---|
  | AP, CP, CC, CT (aprovado, cumpriu, crédito creditado, crédito transferido) | concluir o cartão |
  | RM, RF, CA, AT e demais cancelamentos e trancamentos | desfazer a conclusão (ou manter planejado), levando o cartão para um período, com cascata automática |

  A lista completa sai de `dados/siglas.json` (lista "Situação em disciplina", Graduação) e o mapeamento é decisão daquela feature.
- **Schema a revisar na feature de planejamentos salvos**: `PLANEJAMENTO_DISCIPLINA` tem `unique (id_planejamento, codigo_optativo)`, o que não comporta o optativo repetido (`EXT0100`; ADR 0001, migração 0006 posterior à 0005). Também não prevê cartão eletivo (só disciplina ou código optativo) nem o período de referência do cartão. A identidade do cartão definida aqui (código + repetição) é o que a tabela precisa guardar. `FALTA_CURSAR` tem chave `(aluno, curso, código)`, o que impede o mesmo código optativo ou eletivo pendente em dois períodos; a feature de importação precisa revisar isso.
- **Disciplinas dentro do cartão eletivo** (decidido com o usuário em 02/12/2026, para a feature do catálogo implementar):
  - Os pré e co-requisitos das disciplinas adicionadas valem para o cartão eletivo: bloqueiam o movimento, entram na cascata e geram arestas, como os de um cartão normal.
  - O total da coluna conta os créditos efetivamente cursados naquele período, `max(créditos a preencher, créditos adicionados)`, inclusive o excedente, e isso entra no limite de 30.

  Nesta spec ainda não há disciplinas adicionadas, então o cartão eletivo conta só os créditos a preencher e não tem requisitos. A estrutura do cartão deve deixar espaço para essas duas regras sem mudar as operações.
- O protótipo mostra "Contam no máximo 12 créditos de eletiva livre" no diálogo da eletiva; vale 8 (decisão 0.1).
- **Reset para a grade oficial** (TO-DO 7) é construir sem Falta Cursar; não precisa de operação própria aqui.
- O TO-DO (seção 4) chama o agregado de `Plano`; esta spec usa `Planejamento` (GLOSSARY). O fechamento atualiza o TO-DO.
