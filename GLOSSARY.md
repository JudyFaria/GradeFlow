# GradeFlow

Módulo do SAU em que o aluno da PUC-Rio planeja os períodos que faltam cursar e se matricula em turmas, e a coordenação define a oferta de turmas. Parte do §2 do `DOCUMENTO_PONTE.md`; onde divergir, vale este arquivo.

## Language

### Grade e currículo

**Curso**:
Graduação da PUC-Rio identificada por um código curto (ex.: `ciencia_computacao`).
_Avoid_: carreira, habilitação

**Grade curricular**:
Periodização de um curso numa vigência: a lista de períodos e dos códigos curriculares de cada um. Uma vigência nova cria grade nova; as antigas continuam existindo.
_Avoid_: currículo (é o nome que a página da PUC dá ao rótulo da grade, não ao objeto), matriz

**Vigência**:
Ano que identifica a grade de um curso, tirado do rótulo do currículo na página do curso.
_Avoid_: versão, ano da grade

**Período**:
Número de ordem (1, 2, …) de um bloco da grade curricular. Não confundir com **Semestre**.
_Avoid_: semestre (quando for posição na grade)

**Semestre**:
Par ano e período letivo, exibido como `AA.S` (ex.: `27.1`). É onde o aluno coloca uma disciplina no planejamento.
_Avoid_: período (quando for `AA.S`)

**Período atual**:
Semestre em que o aluno está; as colunas do grafo seguem a partir dele (+1, +2…).

**Disciplina**:
Item do catálogo, identificado por um código `AAA9999` (três letras e quatro dígitos), com nome, ementa e créditos.
_Avoid_: matéria

**Código curricular**:
Posição de uma grade que o aluno precisa preencher. Pode ser normal, optativo ou eletivo. Cada ocorrência de optativo ou eletivo é uma posição própria, mesmo com o mesmo código.
_Avoid_: slot, vaga (de grade), contêiner

**Código normal**:
Código curricular que corresponde a exatamente uma disciplina. Aparece uma só vez na grade.

**Código optativo**:
Código curricular em que o aluno escolhe uma disciplina de um conjunto de opções.
_Avoid_: optativa (como substantivo da posição)

**Opção**:
Disciplina que pode preencher um código optativo.

**Código eletivo**:
Código curricular que o aluno completa com disciplinas de qualquer curso até somar os créditos mínimos da posição. É livre ou de orientação.

**Eletiva livre**:
Eletiva sem aprovação da coordenação; conta no máximo 8 créditos.

**Eletiva de orientação**:
Eletiva aprovada pelo coordenador; conta no máximo 16 créditos.

**Montagem da grade**:
Cruzamento das linhas da grade com o catálogo: cada linha vira um código curricular, ou fica de fora e é registrada como anomalia.

**Classificação**:
Decisão do tipo de um código (normal, optativo ou eletivo, e livre ou de orientação) pelo código e pelo nome, porque a PUC não informa o tipo.

**Ocorrência**:
Número de ordem (1, 2, …) de um mesmo código repetido dentro de um período. Com o período e o código, identifica a posição na grade (é a coluna `ordem` do código curricular).
_Avoid_: repetição, índice

**Entrada do catálogo**:
O que o catálogo sabe sobre um código: nome, créditos e, se houver, o conjunto de opções. A montagem da grade a cruza com a linha da grade.

**Linha da grade**:
Linha da tabela de periodização na página do curso (período, código, nome e créditos). É dado coletado; a carga a transforma em código curricular.
_Avoid_: vaga, slot

### Requisitos

**Pré-requisito**:
Condição para cursar uma disciplina, escrita como grupos alternativos (OU) de itens exigidos juntos (E). Item que não é disciplina ("118 créditos", "PORTUGUÊS (nivel 3)") só é exibido e nunca bloqueia.

**Co-requisito**:
Disciplina que deve ser cursada no mesmo semestre; a relação é simétrica.

### Aluno e planejamento

**Falta Cursar**:
Relatório `.xlsx` do SAU com as disciplinas que o aluno ainda não cumpriu.

**Planejamento**:
Conjunto de decisões do aluno sobre onde cada disciplina fica. Um planejamento salvo pertence a um aluno e só ele o vê.
_Avoid_: plano, momento

**Grafo**:
Visualização do planejamento em colunas de semestre, com os pré-requisitos (linha contínua) e co-requisitos (tracejada) entre cartões.

### Turma e matrícula

**Turma**:
Oferta de uma disciplina num período letivo, com capacidade e um ou mais horários.

**Vaga**:
Lugar disponível numa turma (capacidade menos matrículas). Só tem este sentido.
_Avoid_: slot, posição da grade

**Matrícula**:
Registro de um aluno numa turma, feito só por ação explícita. Consome uma vaga; cancelar a libera.

**Micro-horário**:
Quadro de horários usado para escolher turmas. É diferente da **Agenda**, que mostra as turmas em que o aluno já está matriculado.

**Status**:
Situação do aluno em relação à turma e à disciplina (AP, CP, CL, EA, LT, RF, RM, entre outras).

**Oferta**:
Conjunto de turmas definido só pela coordenação; o aluno apenas consulta.

### Dados

**Coleta**:
Obtenção dos dados da PUC (catálogo, grades, siglas) por scripts offline, a partir das páginas públicas, gravados no diretório de dados.

**Carga**:
Gravação do diretório de dados no banco, por comando, de forma idempotente e numa transação só.

**Anomalia**:
Dado coletado que a carga não pôde usar como veio (código fora do catálogo, eletivo sem créditos, nome vazio) e que ela corrige ou deixa de fora e registra.

**Relatório da carga**:
Texto impresso ao fim da carga, com as contagens e as anomalias de cada tipo.
