# 12: Refatoração da carga do catálogo

Status: done
Blocked by: 08

Requisitos: RNF-16, RNF-17; AGENTS.md ("Arquitetura": regras puras em `domain/`; "Testes"); spec 005; `GLOSSARY.md`.
Spec: `spec.md` desta pasta.

## O que construir

Mover as regras de montagem da grade para o domínio, tirar as duplicações e as ramificações por tipo da carga e alinhar o vocabulário ao `GLOSSARY.md`, **sem mudar o comportamento**: todos os testes do ticket 08 continuam passando, sem alteração de asserção. Origem: a revisão do ticket 08 (padrões e spec). Os tickets 09 e 10 acrescentam código nos mesmos módulos, por isso este vem antes deles.

## Critérios de aceitação

Regras para o domínio:
- [x] As regras de montagem que hoje estão em `infra/leitura_do_catalogo.py` passam para `domain/` e ganham testes de domínio isolados (sem banco, sem arquivos): "eletivo sem créditos na grade fica fora e é reportado", "disciplina normal repetida vale o menor período", "créditos do optativo: os da linha, senão os do catálogo; nome: o do catálogo, senão o da linha". A leitura em `infra/` só converte JSON em dados simples e chama o domínio.
- [x] A checagem de créditos do eletivo deixa de ser duplicada: `CodigoEletivo` continua recusando créditos ≤ 0 e a montagem decide antes, em um só lugar, quando o código fica fora.
- [x] A classificação do código recebe valores do domínio (`classificar_codigo(linha da grade, entrada do catálogo)`, que devolve tipo e tipo de eletiva de uma só vez) e a montagem faz uma só chamada por linha.
- [x] `Periodo` e `GradeCurricular` deixam de usar `isinstance(c, CodigoNormal)` para decidir o que pode repetir: o próprio código curricular informa (ex.: `pode_repetir`), com teste.

Duplicações e ramificações em `infra/`:
- [x] `carregar._TIPO_DO_CODIGO` e `_contar_codigos` somem: o tipo vem do domínio (`TipoDeCodigo`), numa só definição. Um tipo novo de código exige uma classe no domínio, a classificação, o ramo na montagem (um tipo desconhecido levanta `NotImplementedError`) e um gravador; o relatório o conta sem alteração, porque o rótulo vem do próprio `TipoDeCodigo` (`Códigos do tipo <valor>`). O teste `test_todo_tipo_de_codigo_tem_gravador` falha se faltar o gravador.
- [x] `_gravar_codigo` deixa de ramificar por tipo em três lugares: um gravador por tipo (normal, optativo, eletivo) atrás de uma interface pequena, com a troca de tipo no lugar (o `id` se mantém) preservada.
- [x] `infra/carregar.py` é dividido por motivo de mudança: comando e transação, gravação (SQL por agregado: disciplina, curso, grade, período, código) e o `Relatorio`. A formatação em português do relatório fica fora do módulo de SQL.
- [x] `DIRETORIO_DADOS` deixa de existir em dois lugares (`infra/carregar.py` e `scrapers/dados.py`), sem `infra/` importar `scrapers/`.
- [x] As anomalias deixam de ser tuplas anônimas `(curso, código)` e `(código, opção)`: viram tipos pequenos com nome, e o relatório os usa.

Banco e dados:
- [x] A migração 0006 não depende do nome gerado da restrição (`codigo_id_periodo_codigo_key`): descobre-a pelo catálogo do PostgreSQL ou passa a nomear a restrição na origem, com teste de migração num banco vazio e num banco já migrado até a 0005.
- [x] Decidir e registrar: `codigo.creditos` repete `conjunto_eletivas.creditos_minimos` nos eletivos (manter ou remover a duplicação). Decidir se `ordem` merece um ADR em `docs/adr/` (cumpre os três critérios do `domain-modeling`?).
- [x] Decidir e registrar: quando um optativo muda de período no arquivo, o `id` muda (apaga e recria). Manter, ou casar por código e mudar o período no lugar.
- [x] O teste dos dados reais deixa de comparar com números fixos contados à mão: as contagens esperadas por grade vêm de uma contagem independente feita sobre os JSONs versionados (linhas menos os códigos fora do catálogo, por tipo reconhecido), sem reusar o código da carga.

Coleta e dados versionados:
- [x] `dados/catalogo.json`: os nomes e créditos de `ENG0382` e `ENG0383` foram corrigidos à mão. A carga usa o nome da linha da grade quando o catálogo tem nome vazio (a segunda opção do critério), de modo que nenhuma edição manual seja necessária ao recoletar; `dados/catalogo.json` voltou ao que a coleta gerou.

Vocabulário:
- [x] `GLOSSARY.md`: tirar a colisão de "posição" (hoje define "Período" como "posição numérica" e é usado para o código curricular), dar um termo para a ocorrência de um código no período (`ordem`) e definir "Anomalia" e "Relatório da carga".
- [x] Trocar "slot" por "código curricular" nas specs antigas (`005/spec.md` R6 e D1, `006/spec.md` onde ainda aparece) sem alterar a decisão que elas registram. O `AGENTS.md` (referência ao protótipo) e as migrações já aplicadas ficam como estão.

Fechamento:
- [x] `pytest` passa (inclusive com `TEST_DATABASE_URL`) e `flake8` não aponta erros; nenhuma asserção do ticket 08 foi enfraquecida.

## Comentários

Itens avaliados na revisão do ticket 08 e deixados de fora de propósito: nenhum comportamento muda aqui; a regra "posições e períodos que saíram do arquivo são removidos" e o uso de `ErroDeCarga` com a causa do erro continuam como estão.

- Decisões tomadas: `codigo.creditos` mantido (créditos da posição); o `id` do optativo muda ao mudar de período; ADR 0001 registra a coluna `ordem`. A mensagem de erro passou a trazer a causa sem a senha (ticket 08).
- Mudanças de comportamento aceitas na refatoração (registradas na spec): nome de disciplina vazio no catálogo vale o nome da linha da grade; o catálogo é validado por inteiro (opção de optativa sem `codigo` aborta mesmo fora de qualquer grade); o título da seção de disciplinas sem nome no relatório passou a dizer "no catálogo nem na grade". Cada uma tem teste.
- Pontos da revisão tratados: `tipo_do_codigo` virou `classificar_codigo`, que devolve a classificação uma só vez; anomalias com um tipo comum (`CodigoDoCurso`) e `AnomaliasDaGrade.acrescentar` no lugar da cópia campo a campo; relatório e despacho por tipo num lugar só; `Protocol` para os gravadores; `scrapers/` e `infra/` deixam de se importar (`caminhos.py`).
- Registro das mudanças observáveis da refatoração: o relatório de optativos sem opções passou de `DDD0001` para `curso: DDD0001`; a mensagem de formato de arquivo cita o arquivo e o campo que falta; `ENG0382` e `ENG0383` voltaram a ter `creditos` 0 em `disciplina` (o dado coletado), e os créditos do código optativo (4) continuam vindo da linha da grade, então a grade não muda.
- Composição em vez de herança nas anomalias (`Anomalias.da_montagem`), `Contexto` único na gravação, `Protocol` genérico dos gravadores, `RelatorioDaCarga` e `CursoLido` com nomes distintos de `GradeMontada`.
- O relatório passou a dizer `Códigos do tipo normal|optativo|eletivo: N`, com o rótulo derivado do `TipoDeCodigo`, no lugar de `Códigos normais|optativos|eletivos` (decisão do usuário: eliminar a tabela de rótulos).
