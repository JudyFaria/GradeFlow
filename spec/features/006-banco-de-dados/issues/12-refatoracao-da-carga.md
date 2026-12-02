# 12: Refatoração da carga do catálogo

Status: ready-for-agent
Blocked by: 08

Requisitos: RNF-16, RNF-17; AGENTS.md ("Arquitetura": regras puras em `domain/`; "Testes"); spec 005; `GLOSSARY.md`.
Spec: `spec.md` desta pasta.

## O que construir

Mover as regras de montagem da grade para o domínio, tirar as duplicações e as ramificações por tipo da carga e alinhar o vocabulário ao `GLOSSARY.md`, **sem mudar o comportamento**: todos os testes do ticket 08 continuam passando, sem alteração de asserção. Origem: a revisão do ticket 08 (padrões e spec). Os tickets 09 e 10 acrescentam código nos mesmos módulos, por isso este vem antes deles.

## Critérios de aceitação

Regras para o domínio:
- [ ] As regras de montagem que hoje estão em `infra/leitura_do_catalogo.py` passam para `domain/` e ganham testes de domínio isolados (sem banco, sem arquivos): "eletivo sem créditos na grade fica fora e é reportado", "disciplina normal repetida vale o menor período", "créditos do optativo: os da linha, senão os do catálogo; nome: o do catálogo, senão o da linha". A leitura em `infra/` só converte JSON em dados simples e chama o domínio.
- [ ] A checagem de créditos do eletivo deixa de ser duplicada: `CodigoEletivo` continua recusando créditos ≤ 0 e a montagem decide antes, em um só lugar, quando o código fica fora.
- [ ] `tipo_do_codigo` e `tipo_de_eletiva` deixam de receber três primitivos soltos (código, nome, tem opções): recebem um valor do domínio (por exemplo, a linha da grade) e a leitura faz uma só chamada.
- [ ] `Periodo` e `GradeCurricular` deixam de usar `isinstance(c, CodigoNormal)` para decidir o que pode repetir: o próprio código curricular informa (ex.: `pode_repetir`), com teste.

Duplicações e ramificações em `infra/`:
- [ ] `carregar._TIPO_DO_CODIGO` e `_contar_codigos` somem: o tipo vem do domínio (`TipoDeCodigo`), numa só definição. Um tipo novo de código exige mudar o domínio e um gravador, não vários `if`.
- [ ] `_gravar_codigo` deixa de ramificar por tipo em três lugares: um gravador por tipo (normal, optativo, eletivo) atrás de uma interface pequena, com a troca de tipo no lugar (o `id` se mantém) preservada.
- [ ] `infra/carregar.py` é dividido por motivo de mudança: comando e transação, gravação (SQL por agregado: disciplina, curso, grade, período, código) e o `Relatorio`. A formatação em português do relatório fica fora do módulo de SQL.
- [ ] `DIRETORIO_DADOS` deixa de existir em dois lugares (`infra/carregar.py` e `scrapers/dados.py`), sem `infra/` importar `scrapers/`.
- [ ] As anomalias deixam de ser tuplas anônimas `(curso, código)` e `(código, opção)`: viram tipos pequenos com nome, e o relatório os usa.

Banco e dados:
- [ ] A migração 0006 não depende do nome gerado da restrição (`codigo_id_periodo_codigo_key`): descobre-a pelo catálogo do PostgreSQL ou passa a nomear a restrição na origem, com teste de migração num banco vazio e num banco já migrado até a 0005.
- [ ] Decidir e registrar: `codigo.creditos` repete `conjunto_eletivas.creditos_minimos` nos eletivos (manter ou remover a duplicação). Decidir se `ordem` merece um ADR em `docs/adr/` (cumpre os três critérios do `domain-modeling`?).
- [ ] Decidir e registrar: quando um optativo muda de período no arquivo, o `id` muda (apaga e recria). Manter, ou casar por código e mudar o período no lugar.
- [ ] O teste dos dados reais deixa de comparar com números fixos contados à mão: as contagens esperadas por grade vêm de uma contagem independente feita sobre os JSONs versionados (linhas menos os códigos fora do catálogo, por tipo reconhecido), sem reusar o código da carga.

Coleta e dados versionados:
- [ ] `dados/catalogo.json`: os nomes e créditos de `ENG0382` e `ENG0383` foram corrigidos à mão. A coleta passa a trazer nome e créditos de cada código da página do curso para o catálogo (ou a carga os usa direto das linhas da grade), de modo que nenhuma edição manual seja necessária ao recoletar.

Vocabulário:
- [ ] `GLOSSARY.md`: tirar a colisão de "posição" (hoje define "Período" como "posição numérica" e é usado para o código curricular), dar um termo para a ocorrência de um código no período (`ordem`) e definir "Anomalia" e "Relatório da carga".
- [ ] Trocar "slot" por "código curricular" nas specs antigas (`005/spec.md` R6 e D1, `006/spec.md` onde ainda aparece) sem alterar a decisão que elas registram. O `AGENTS.md` (referência ao protótipo) e as migrações já aplicadas ficam como estão.

Fechamento:
- [ ] `pytest` passa (inclusive com `TEST_DATABASE_URL`) e `flake8` não aponta erros; nenhuma asserção do ticket 08 foi enfraquecida.

## Comentários

Itens avaliados na revisão do ticket 08 e deixados de fora de propósito: nenhum comportamento muda aqui; a regra "posições e períodos que saíram do arquivo são removidos" e o uso de `ErroDeCarga` com a causa do erro continuam como estão.
