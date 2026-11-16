# Tarefas: Modelo do catálogo de disciplinas e da grade curricular

Referências: `spec.md` e `plan.md` desta pasta.
Marque `[x]` ao concluir. Escreva os testes antes da implementação.
Só iniciar após a spec ser aprovada.

## Domain: disciplina

- [x] T1: Acrescentar `DadoCurricularInvalido(ErroDeDominio)` a `domain/erros.py`, com teste em `tests/domain/test_erros.py`
- [x] T2: Escrever `tests/domain/test_codigo_academico.py` (CA2), `tests/domain/test_prerequisito.py` (CA7, CA8) e `tests/domain/test_disciplina.py` (CA1, CA3–CA6, CA9–CA11)
- [x] T3: Implementar `domain/codigo_academico.py`, `domain/prerequisito.py` (`ItemDisciplina`, `ItemInformativo`, `GrupoPrerequisito`) e `domain/disciplina.py`

## Domain: grade curricular

- [x] T4: Escrever `tests/domain/test_codigo_curricular.py` (CA12–CA15, CA14b) e `tests/domain/test_grade_curricular.py` (CA16–CA19)
- [x] T5: Implementar `domain/codigo_curricular.py` (`CodigoCurricular`, `CodigoNormal`, `CodigoOptativo`, `CodigoEletivo`, `TipoEletiva`) e `domain/grade_curricular.py` (`Periodo` com `LIMITE_DE_CREDITOS_POR_PERIODO = 30`, `GradeCurricular`)

## Infra: migração

- [x] T6: Substituir `test_pasta_de_migracoes_do_projeto_nao_cria_tabela_de_negocio` em `tests/infra/test_migrar.py` por teste que confere o conjunto exato de tabelas criadas pelas migrações (CA20)
- [x] T7: Escrever `tests/infra/test_migracao_estrutura_curricular.py` com os testes de banco (marcados para `TEST_DATABASE_URL`): idempotência (CA20), recusas por restrição (CA21), padrão 30 (CA22)
- [x] T8: Criar `infra/migracoes/0001_estrutura_curricular.sql` com as 10 tabelas do plano

## Documentação

- [x] T9: Marcar os dois itens da seção 2.1 do `TO-DO.md`
- [x] T10: Atualizar o status da spec para `Implementada`

## Validação

- [x] T11: `pytest` passando sem banco (os testes de banco foram transferidos para a spec 006)
- [x] T12: `flake8` sem erros
- [x] T13: Critérios CA1–CA19 e CA23 conferidos; CA20–CA22 transferidos para a spec 006
