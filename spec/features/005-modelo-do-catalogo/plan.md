# Plano técnico: Modelo do catálogo de disciplinas e da grade curricular

Referência: `spec.md` desta pasta. "(D#)" e "(Q#)" indicam decisões e dúvidas da spec.

## Domain (`domain/`)

Entidades e objetos de valor imutáveis (`@dataclass(frozen=True)`), validados na criação (`__post_init__`). Coleções como `tuple`. Nenhum import de camada externa (teste de pureza já existente).

`domain/codigo_academico.py`:

| Objeto de valor | Atributos | Regras/validações |
|-----------------|-----------|-------------------|
| `CodigoAcademico` (subclasse imutável de `str`) | o texto `AAA9999` | só existe com formato `^[A-Z]{3}[0-9]{4}$`; vale para códigos de disciplina e curriculares (R1, D6; CA2); compara e indexa como texto |

`domain/prerequisito.py` (sem `tipo` nem campo anulável: cada item é o seu próprio tipo):

| Classe | Atributos | Regras/validações |
|--------|-----------|-------------------|
| `ItemDisciplina` | `codigo: CodigoAcademico` | `bloqueia = True` (CA7, R4); código fora do formato é recusado (CA8) |
| `ItemInformativo` | `tipo: TipoItemInformativo` (`CREDITOS_MINIMOS`, `NIVEL`, `TEXTO`), `texto` | `bloqueia = False` (CA7); texto não vazio (CA8). Com `ItemDisciplina` cobre os quatro tipos de item do TO-DO 2.2 |
| `GrupoPrerequisito` | `itens: tuple[ItemPrerequisito, ...]` | ao menos um item (CA8); itens exigidos juntos (E) |

`domain/disciplina.py`:

| Entidade | Atributos | Regras/validações |
|----------|-----------|-------------------|
| `Disciplina` | `codigo: CodigoAcademico`, `nome`, `creditos: int \| None`, `grupos_prerequisito: tuple[GrupoPrerequisito, ...]` (alternativas OU, CA6), `co_requisitos: tuple[CodigoAcademico, ...]` | código válido (CA2); nome não vazio, sem normalizar (CA1, CA3); créditos ≥ 0 ou `None` (CA5); `creditos_contabilizados` = `creditos or 0` (CA4); co-requisitos deduplicados na ordem (CA10); não é pré nem co-requisito de si mesma (CA11); código citado inexistente no catálogo é aceito (CA9) |

`domain/codigo_curricular.py` (objetos de valor; cada tipo só tem os dados e as regras que lhe pertencem, sem marcador de tipo nem campo anulável de outro tipo):

| Classe | Atributos | Regras/validações |
|--------|-----------|-------------------|
| `CodigoCurricular` (base) | `codigo` | formato `AAA9999` (R1, D6) |
| `CodigoNormal` | `codigo_disciplina` | exatamente uma disciplina, com código válido (CA12) |
| `CodigoOptativo` | `opcoes`, `nome`, `creditos` | opções válidas (vazio só até a coleta trazê-las), sem repetição, na ordem informada (CA13); `creditos` ≥ 0 ou ausente; `creditos_contabilizados` = `creditos or 0` |
| `CodigoEletivo` | `tipo_eletiva: TipoEletiva`, `creditos_minimos` | tipo obrigatório (livre ou orientação) e total > 0 (CA14, D8, D9); `creditos_faltantes(disciplinas)` = `max(0, creditos_minimos − Σ creditos_contabilizados)` (CA14b) |
| `TipoEletiva` (Enum) | `LIVRE`, `ORIENTACAO` | lista fechada (D9) |

Violações → CA15. Quem precisa distinguir os tipos (ex.: `infra/` ao gravar) usa o tipo da classe, sem campo `tipo`.

`domain/grade_curricular.py` (agregado; `GradeCurricular` é a raiz e `Periodo` só existe dentro dela):

| Classe | Atributos | Regras/validações |
|--------|-----------|-------------------|
| `Periodo` | `numero`, `codigos: tuple[CodigoCurricular, ...]`, `creditos_maximos = LIMITE_DE_CREDITOS_POR_PERIODO` | `numero ≥ 1`, `creditos_maximos == 30`, ao menos um código, sem código repetido (CA16, CA17; D3, D5) |
| `GradeCurricular` (raiz) | `codigo_curso`, `ano_vigencia`, `periodos: tuple[Periodo, ...]` | ao menos um período; números únicos; ordenados por número; código curricular único na grade inteira (CA18, CA19) |

Erro novo em `domain/erros.py` (módulo único, decisão D1 da feature 001):

- `DadoCurricularInvalido(ErroDeDominio)`: mensagem em português com o código/período envolvido e o motivo (CA2, CA3, CA5, CA8, CA11, CA15, CA17, CA19).

## Use cases (`use_cases/`)

Nenhum (D2). Nenhuma porta nova.

## Infra (`infra/`)

Migração `infra/migracoes/0001_estrutura_curricular.sql`, aplicada por `python -m infra.migrar` (feature 003). Nomes de tabela em minúsculas, como o PostgreSQL os guarda.

| Tabela | Colunas | Restrições |
|--------|---------|-----------|
| `curso` | `id` PK identity, `codigo` text, `nome` text | `codigo` UNIQUE NOT NULL; `nome` NOT NULL |
| `grade_curricular` | `id` PK, `id_curso` FK → curso, `ano_vigencia` smallint | NOT NULL; UNIQUE (`id_curso`, `ano_vigencia`) |
| `periodo` | `id` PK, `id_grade` FK → grade_curricular, `numero` smallint, `creditos_maximos` smallint | `numero >= 1`; `creditos_maximos` NOT NULL DEFAULT 30 CHECK `= 30` (D3, D5); UNIQUE (`id_grade`, `numero`) |
| `disciplina` | `id` PK, `codigo` text, `nome` text, `ementa` text NULL, `creditos` smallint NULL | `codigo` UNIQUE, CHECK `codigo ~ '^[A-Z]{3}[0-9]{4}$'`; `nome` NOT NULL; `creditos >= 0`; `ementa` vazia por ora (D7) |
| `codigo` | `id` PK, `id_periodo` FK → periodo, `codigo` text, `tipo` text, `nome` text NULL, `creditos` smallint NULL | CHECK formato; CHECK `tipo IN ('normal','optativo','eletivo')`; `creditos >= 0`; UNIQUE (`id_periodo`, `codigo`) |
| `normal` | `id_codigo` PK FK → codigo, `id_disciplina` FK → disciplina | NOT NULL |
| `conjunto_optativas` | `id` PK, `id_codigo` FK → codigo | UNIQUE (`id_codigo`) |
| `optativa_disciplina` | `id_conjunto` FK, `id_disciplina` FK, `ordem` smallint | PK (`id_conjunto`, `id_disciplina`); UNIQUE (`id_conjunto`, `ordem`) |
| `conjunto_eletivas` | `id` PK, `id_codigo` FK → codigo, `tipo` text, `creditos_minimos` smallint | UNIQUE (`id_codigo`); `tipo` NOT NULL CHECK `IN ('livre','orientacao')` (D9, ajuste ao SRS); `creditos_minimos` NOT NULL CHECK `> 0` |
| `eletiva_disciplina` | `id_conjunto` FK, `id_disciplina` FK, `orientacao` boolean | NOT NULL DEFAULT false; PK (`id_conjunto`, `id_disciplina`). Criada vazia, como no SRS; o uso (escolhas do aluno ou aprovação do coordenador) fica para a feature de eletivas, que pode ajustá-la (ver "Dúvidas em aberto" da spec) |

- FKs com `ON DELETE CASCADE` da grade para baixo (`grade_curricular` → `periodo` → `codigo` → `normal`/conjuntos → itens); `disciplina` referenciada com `ON DELETE RESTRICT`.
- Coerência entre `codigo.tipo` e a tabela filha (normal/optativo/eletivo) e a unicidade do código na grade inteira são garantidas pelo domínio, que valida antes da carga; o banco não as repete (evita gatilhos).
- `disciplina.id` substituto + `codigo` UNIQUE, para casar com `id_disciplina` das tabelas da TO-DO 2.2.
- O teste existente `test_pasta_de_migracoes_do_projeto_nao_cria_tabela_de_negocio` (feature 003, CA4) deixa de valer e é substituído por teste que confere o conjunto exato de tabelas criadas (CA20).
- Nenhum repositório novo (D2).

## Interface web (`app/`)

Nenhuma rota.

## Interface (`frontend/`)

Nenhuma tela.

## Princípios SOLID aplicados

- S: formato do código (`codigo_academico.py`), pré-requisitos (`prerequisito.py`), catálogo (`disciplina.py`), códigos curriculares (`codigo_curricular.py`) e agregado da grade (`grade_curricular.py`) em módulos separados; cada classe valida só os próprios invariantes.
- O: um novo tipo de código curricular é uma nova subclasse de `CodigoCurricular`, sem alterar as existentes.
- L: qualquer código curricular concreto substitui a base (todos têm `codigo` válido).
- I/D: sem portas nesta feature.

DDD: `CodigoAcademico`, itens de pré-requisito e códigos curriculares são objetos de valor imutáveis que não admitem estado inválido; `Disciplina` é a entidade do catálogo; `GradeCurricular` é a raiz do agregado e guarda os invariantes que cruzam períodos.

## Estratégia de testes

- `tests/domain/test_codigo_academico.py`: CA2 (formato válido e inválidos).
- `tests/domain/test_prerequisito.py`: CA7, CA8 (itens, `bloqueia`, grupo sem itens).
- `tests/domain/test_disciplina.py`: CA1, CA3–CA6, CA9–CA11 (nome, créditos ausentes vs. 0, grupos OU com o exemplo `INF1039`, deduplicação de co-requisitos, autorreferência).
- `tests/domain/test_codigo_curricular.py`: CA12–CA15 e CA14b (grupo de 16 com disciplina de 4 → faltam 12; soma ≥ 16 → 0; créditos ausentes contam 0).
- `tests/domain/test_grade_curricular.py`: CA16–CA19 (limite 30, ordenação, unicidade).
- `tests/infra/test_migracao_estrutura_curricular.py`: sem banco, confere que a pasta de migrações cria exatamente as 10 tabelas (CA20); com `TEST_DATABASE_URL`, aplica as migrações, roda de novo sem efeito (CA20), tenta inserções inválidas e espera recusa (CA21) e lê o padrão 30 (CA22).
- `tests/domain/test_pureza_do_dominio.py` (existente) cobre os módulos novos.
- Desempenho (RNF-01 a RNF-04): não se aplica diretamente; entidades são construídas em memória, O(n) no tamanho da grade (≤ 80 disciplinas).
