# Spec: Modelo do catálogo de disciplinas e da grade curricular

- **ID**: 005
- **Status**: Implementada
- **Data**: 2026-11-16

Requisitos: RN-02, RN-03, RN-05, RN-06, RF-24, RF-25, RNF-16, RNF-17 (SRS); Apêndice B (estrutura curricular e `DISCIPLINA`).
TO-DO: seção 2.1 "Modelo" (os dois itens). Documento ponte: §3.1, §3.3, §4.1, §5.5, §10.

## História de usuário

**Como** pessoa que desenvolve o GradeFlow,
**quero** as disciplinas do catálogo e a grade curricular (curso, grade, períodos e códigos curriculares normais, optativos e eletivos) representadas no domínio e no banco, conforme o modelo relacional do SRS,
**para que** a carga dos dados (TO-DO 2.3), o grafo de planejamento e o catálogo trabalhem sobre um modelo único, validado e guardado no banco, sem grade nem disciplina no código (RNF-17).

Não há ator final (Aluno ou Coordenação) nem tela nesta feature. Os beneficiados são o Aluno (grafo, RF-24/RF-25) e a Coordenação (grades no banco), nas features seguintes.

## Critérios de aceitação

### Disciplina

- [x] CA1: Dado código no formato de três letras maiúsculas e quatro dígitos (ex.: `INF1039`), nome e créditos, quando se cria a disciplina, então ela guarda esses dados exatamente como informados (nome sem normalizar caixa nem acento).
- [x] CA2 (exceção): Dado código fora do formato (ex.: `inf1039`, `INF139`, `INF10390`, vazio), quando se cria a disciplina, então a criação é recusada com mensagem em português que mostra o código recebido e o formato esperado.
- [x] CA3 (exceção): Dado nome vazio, quando se cria a disciplina, então a criação é recusada indicando o código da disciplina.
- [x] CA4: Dada disciplina com créditos ausentes, quando se consultam os créditos que contam para o limite do período, então o valor é 0; os créditos ausentes continuam distinguíveis de "0 créditos".
- [x] CA5 (exceção): Dados créditos negativos, quando se cria a disciplina, então a criação é recusada.
- [x] CA6: Dada disciplina com grupos de pré-requisito, quando se consultam, então os grupos vêm na ordem informada, cada um é uma alternativa (OU) e os itens de um grupo são exigidos juntos (E). Ex.: `INF1039` tem dois grupos, `CTC4002` OU `INF1025`.
- [x] CA7: Dado item de pré-requisito do tipo disciplina, créditos mínimos, nível ou texto (ex.: `"118 créditos"`, `"PORTUGUÊS (nivel 3)"`), quando se consulta se o item bloqueia movimentação, então só o tipo disciplina bloqueia; os demais são só exibidos.
- [x] CA8 (exceção): Dado grupo de pré-requisito sem itens, item de disciplina com código fora do formato ou item informativo (créditos mínimos, nível ou texto) sem texto, quando o grupo ou o item é criado, então a criação é recusada indicando o que está errado (D11).
- [x] CA9: Dado item de pré-requisito que cita disciplina inexistente no catálogo, quando se cria a disciplina, então ela é aceita (o registro dos 64 códigos ausentes é da carga, TO-DO 2.3).
- [x] CA10: Dados co-requisitos repetidos (ex.: `INF1039` com `INF1403` duas vezes), quando se cria a disciplina, então cada co-requisito aparece uma vez, na ordem da primeira ocorrência.
- [x] CA11 (exceção): Dada disciplina que se lista como o próprio pré-requisito ou co-requisito, ou com co-requisito fora do formato de código, quando se cria, então a criação é recusada.

### Grade curricular

- [x] CA12: Dado código curricular normal, quando é criado, então corresponde a exatamente uma disciplina (RN-05).
- [x] CA13: Dado código curricular optativo, quando é criado, então tem as disciplinas que podem satisfazê-lo (uma ou mais; vazio só enquanto a coleta não trouxe o conjunto, spec 006 ticket 08), sem repetição, na ordem informada, e pode ter nome e créditos próprios (créditos ausentes contam 0 até a escolha da optativa) (RN-05, RF-24; §3.3 item 5).
- [x] CA14: Dado código curricular eletivo (grupo de eletivas), quando é criado, então tem o código do grupo, o tipo de eletiva (livre ou orientação) e o total de créditos a completar, maior que zero; não traz lista de disciplinas, pois elas são inseridas pelo aluno (RN-05, RN-15, RF-25; D8, D9).
- [x] CA14b: Dado grupo eletivo de 16 créditos, quando se informa uma disciplina de 4 créditos adicionada a ele, então faltam 12 créditos para concluir o grupo; com disciplinas que somam 16 ou mais, faltam 0, nunca um valor negativo (o excedente não é contabilizado, RN-15). Créditos ausentes contam 0.
- [x] CA15 (exceção): Dado código normal sem disciplina, optativo com disciplina repetida entre as opções, ou eletivo sem tipo de eletiva ou com total de créditos ausente, zero ou negativo, quando é criado, então a criação é recusada explicando o problema e o código.
- [x] CA16: Dado período da grade, quando é criado sem informar o limite de créditos, então o limite é 30, o mesmo para todo aluno e toda grade (D5).
- [x] CA17 (exceção): Dado período com número menor que 1, limite de créditos diferente de 30 ou sem códigos curriculares, quando é criado, então a criação é recusada (RN-02, D5).
- [x] CA18: Dada grade curricular de um curso com ano de vigência e um ou mais períodos, quando é criada, então guarda os períodos em ordem de número (RN-02).
- [x] CA19 (exceção): Dada grade sem períodos, com dois períodos de mesmo número ou com o mesmo código normal repetido (no período ou em mais de um período), quando é criada, então a criação é recusada indicando o período ou o código repetido. Código optativo e eletivo podem se repetir, no mesmo período ou em períodos diferentes: cada ocorrência é uma posição da grade (spec 006, ticket 08).

### Banco

> Transferido para a spec 006: CA20 a CA22 têm testes escritos (`tests/infra/test_migracao_estrutura_curricular.py`), mas só rodam com `TEST_DATABASE_URL`. A criação do banco de teste e a execução desses testes são da spec 006; esta spec foi encerrada sem eles, por decisão do usuário.

- [x] (spec 006) CA20: Dado banco vazio, quando se roda o comando de migração, então são criadas as tabelas `CURSO`, `GRADE_CURRICULAR`, `PERIODO`, `CODIGO`, `NORMAL`, `CONJUNTO_OPTATIVAS`, `OPTATIVA_DISCIPLINA`, `CONJUNTO_ELETIVAS`, `ELETIVA_DISCIPLINA` e `DISCIPLINA`, e só elas; rodar de novo não altera nada.
- [x] (spec 006) CA21 (exceção): Dado banco migrado, quando se tenta gravar disciplina com código fora do formato ou créditos negativos, período com limite de créditos diferente de 30 ou número < 1, código curricular com tipo fora de normal/optativo/eletivo, ou conjunto de eletivas com créditos mínimos ≤ 0 ou tipo de eletiva fora de livre/orientação, então o banco recusa a gravação.
- [x] (spec 006) CA22: Dado período gravado sem limite de créditos, quando é lido, então o limite é 30.
- [x] CA23: Dado o projeto, quando se roda `pytest` e `flake8`, então ambos passam sem erros, sem exigir banco (testes de banco só com `TEST_DATABASE_URL`).

## Regras de negócio

- RN-02 (SRS): um curso tem uma ou mais grades curriculares; cada grade, um ou mais períodos; cada período, um ou mais códigos curriculares. A escolha da grade mais atual no cadastro fica para a feature de carga/cadastro (ver "Fora do escopo").
- RN-03 (SRS): uma disciplina pode ter nenhum ou vários pré-requisitos e/ou co-requisitos.
- RN-05 (SRS): código normal = uma disciplina; optativo = uma ou mais disciplinas que podem satisfazê-lo; eletivo = quantidade determinada de créditos.
- RN-06 (SRS, alterada pelo TO-DO 0.1): o limite de créditos é atributo do período e vale 30 para todo aluno e toda grade (D5). O bloqueio de movimentação acima do limite (`> 30`) é do agregado `Plano` (TO-DO seção 4), não desta feature.
- RNF-17 (SRS): grades, disciplinas e o limite de créditos do período ficam no banco, nunca no código; esta feature cria as tabelas, não os dados.
- R1: código de disciplina segue `^[A-Z]{3}\d{4}$` (TO-DO 2.1, **[P]**). Códigos curriculares normais, optativos e eletivos seguem o mesmo formato (D6; os 14 códigos optativos do protótipo, como `INF0308`, já seguem).
- R2: créditos de disciplina podem ser ausentes e contam como 0 no limite do período (§3.3 item 5, **[P]**).
- R3: nomes ficam como vierem, sem normalizar caixa ou acento (§3.3 item 4, **[P]**).
- R4: pré-requisitos são grupos alternativos (OU) de itens exigidos juntos (E) (§4.1, **[P]**; TO-DO 0.1). Item tem tipo `disciplina`, `creditos_minimos`, `nivel` ou `texto` (§3.3 item 1, **[N]**). Só o tipo `disciplina` bloqueia; os demais só são exibidos (AGENTS.md; TO-DO 0.1).
- R5: co-requisitos sem repetição (§3.3 item 3). A simetria é garantida na tabela de co-requisitos (TO-DO 2.2).
- R6: o código de optativa do protótipo (`grupo_disciplinas` não vazio) é um código curricular optativo, não uma disciplina do catálogo; suas opções são as disciplinas do conjunto de optativas (decisão D1). O comportamento do código optativo no grafo (cartão com o código curricular e o nome da opção escolhida, §5.5) é do agregado `Plano`.
- R7: os limites máximos de créditos contabilizados por tipo de eletiva (RN-15, RF-26, alteradas pelo TO-DO 0.1: 8 de livre e 16 de orientação; D10), a busca e a inclusão de disciplinas eletivas pelo aluno e a marca de orientação de cada disciplina adicionada são do planejamento (feature de eletivas), não desta feature. Aqui o grupo eletivo só guarda o próprio tipo e sabe calcular quanto falta dado o que foi adicionado (CA14b).

## Fora do escopo

- Tabelas `GRUPO_PREREQUISITO`, `GRUPO_PREREQUISITO_ITEM` e de co-requisitos, e o `id` estável do grupo (TO-DO 2.2). Aqui os grupos e co-requisitos existem só no domínio.
- Carga (seed) dos JSONs, classificação dos 19 itens de texto, registro dos 64 códigos ausentes, vários cursos e escolha da grade mais atual (TO-DO 2.3; RN-01, RN-02 no cadastro).
- Porta e repositório PostgreSQL de leitura do catálogo e da grade: entram com o primeiro caso de uso que os consumir (decisão D2).
- `Semestre`, agregado `Plano`, verificação de pré/co-requisitos em movimento, limite de créditos em movimento, escolha de optativa e de eletiva (TO-DO seções 3 e 4).
- `TURMA`, `TURMA_HORARIO`, `STATUS`, `ALUNO*`, `FALTA_CURSAR`, `PLANEJAMENTO*`.
- Telas, rotas e `frontend/`.

## Dúvidas em aberto

- Nenhuma que bloqueie esta feature.
- Para a carga (TO-DO 2.3, não esta feature): o scraper da grade (§3.4) captura, por curso, se o código é optativo ou eletivo e, no eletivo, o código do grupo e o total de créditos.
- Para a feature de eletivas (não esta): a tabela `ELETIVA_DISCIPLINA` (SRS, com o indicador de orientação) é criada aqui, vazia, mas falta definir o que ela guarda, já que as disciplinas eletivas são inseridas pelo aluno: as disciplinas que cada aluno adicionou (exigiria vínculo com o aluno ou o planejamento) ou as aprovadas pelo coordenador como orientação. Como o scraper não será portado agora (TO-DO 0.1), a 2.3 precisa decidir como gravar os 14 códigos optativos do protótipo enquanto isso.

## Decisões

- D1 (resolvida, pelo usuário): `Disciplina` (catálogo) e `CodigoCurricular` (normal/optativo/eletivo, com as opções) são entidades separadas, espelhando o SRS; o comportamento do código optativo no grafo continua o do protótipo.
- D2 (resolvida, pelo usuário): escopo = domínio + migração SQL das tabelas da estrutura curricular e de `DISCIPLINA`; sem repositório nem caso de uso.
- D3 (resolvida, pelo usuário): o atributo "créditos" de `PERIODO` (SRS) guarda o limite máximo de créditos do período, padrão 30.
- D4: `CURSO` e `GRADE_CURRICULAR` entram nesta migração porque `PERIODO` depende delas; só com as colunas do SRS (curso: código e nome; grade: ano de vigência).
- D5 (resolvida, pelo usuário; antiga Q1): o limite é 30 para todo aluno. A coluna do período existe (atributo do SRS), mas só aceita 30; nenhuma grade define outro valor.
- D6 (resolvida, pelo usuário; antiga Q2): códigos eletivos seguem o mesmo formato `^[A-Z]{3}\d{4}$`.
- D8 (resolvida, pelo usuário): um código eletivo é um grupo; a grade (scraper) traz só o código do grupo e o total de créditos a completar (ex.: eletiva livre 12, eletiva de orientação 16). As disciplinas são inseridas pelo aluno; cada uma abate seus créditos do total, e o que falta é o total menos a soma, com mínimo 0. A coluna `creditos_minimos` de `CONJUNTO_ELETIVAS` (SRS) guarda esse total.
- D9 (resolvida, pelo usuário): há só dois tipos de eletiva, livre e orientação (lista fechada). O tipo pertence ao grupo (código eletivo da grade) e a disciplina adicionada pelo aluno também pode ter marca própria de orientação (aprovação do coordenador, feature de eletivas). Para isso, `CONJUNTO_ELETIVAS` ganha a coluna `tipo` (ajuste ao Apêndice B do SRS, que lista só os créditos mínimos).
- D10 (resolvida, pelo usuário): contam no máximo 8 créditos de eletiva livre e 16 de orientação, no lugar dos 12 de livre do SRS; registrado na seção 0.1 do `TO-DO.md` e no `AGENTS.md`. A verificação é da feature de eletivas.
- D11 (decidida na implementação, a confirmar): item e grupo de pré-requisito validam a si mesmos, então um item ou grupo inválido não chega a formar uma disciplina; por isso o CA8 indica o item, e não a disciplina (antes dizia "indicando a disciplina e o item"). A validação que depende da disciplina (não ser pré ou co-requisito de si mesma, CA11) continua em `Disciplina` e a cita.
- D7 (resolvida, pelo usuário; antiga Q3): `DISCIPLINA.ementa` (SRS) fica anulável e vazia, pois os JSONs do protótipo não a trazem.
