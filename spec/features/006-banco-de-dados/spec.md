# Spec 006: Banco de dados (banco de teste, schema completo, coleta e carga)

Status: ready-for-agent

Requisitos: RN-01, RN-02, RN-03, RN-05, RN-07, RN-08, RN-12, RN-13, RN-14, RF-04, RF-06, RF-14, RF-45, RF-54, RNF-08, RNF-12, RNF-16, RNF-17 (SRS); Apêndice B (modelo relacional).
TO-DO: 1.2 (banco de teste), 2.2 (pré e co-requisitos), 2.3 (carga), e as tabelas das seções 6, 8, 12 e 13 que dependem do schema.
Documento ponte: §3 (catálogo e coleta), §5.13 (estado persistido), §7.1, §7.6, §10 (só como referência; vale o SRS), §11.3.
Herda da spec 005 os critérios CA20 a CA22, que ficaram sem execução por falta de banco de teste.

## Problema

O GradeFlow tem o modelo do catálogo e da grade no domínio e as 10 tabelas da estrutura curricular numa migração, mas:

- Não existe banco de teste. Os testes de banco (CA20 a CA22 da spec 005 e os de `infra.migrar`) são sempre ignorados, então nada garante que as migrações rodam num PostgreSQL real nem que as restrições funcionam.
- Faltam no banco as tabelas de pré-requisito (grupos "OU" de itens "E"), de co-requisito e todas as de turmas, alunos, Falta Cursar e planejamentos. Sem elas, nenhuma feature de aluno ou de coordenação consegue persistir dados.
- O banco está vazio. As grades e disciplinas existem só nos JSONs do protótipo, e o RNF-17 exige que fiquem no banco.
- Os scrapers foram trazidos do protótipo para `scrapers/`, mas gravam em caminhos relativos ao diretório de execução, não têm testes e não registram a vigência do currículo. Os dados coletados no repositório base (4 cursos, 461 disciplinas, 22 códigos optativos) não estão no GradeFlow.

## Solução

Uma feature de infraestrutura de dados, sem tela nem rota, que entrega:

1. **Banco de teste**: um PostgreSQL descartável no Docker Compose, usado pelo `pytest` por meio de `TEST_DATABASE_URL`, com isolamento entre testes. Os testes de banco que hoje são ignorados passam a rodar.
2. **Schema completo**: novas migrações com as tabelas que faltam do Apêndice B, mais os ajustes já decididos (grupos de pré-requisito, sala no horário da turma, campos legados de senha, status de disciplina no planejamento).
3. **Coleta**: os scrapers viram um job offline, testável e com saída num diretório de dados versionado. Esse diretório é preenchido inicialmente com os JSONs do repositório base.
4. **Carga**: um comando idempotente que lê o diretório de dados e popula catálogo, cursos e grades no banco, tratando a qualidade dos dados e emitindo um relatório de anomalias. Roda localmente, no banco de teste e no Neon, sempre por comando, nunca na subida da aplicação.

Os beneficiados são o Aluno, que terá a grade mais atual do curso carregada no cadastro (RF-06), e a Coordenação, que terá onde cadastrar turmas. As telas e os casos de uso ficam nas features seguintes.

## Histórias de usuário

### Banco de teste

1. Como pessoa que desenvolve o GradeFlow, quero subir um PostgreSQL de teste com um único comando do Docker Compose, para rodar os testes de banco sem instalar PostgreSQL na máquina.
2. Como pessoa que desenvolve, quero que o `pytest` rode os testes de banco quando `TEST_DATABASE_URL` estiver definida e os ignore, com o motivo, quando não estiver, para manter o `pytest` verde em máquinas sem Docker (RNF-16).
3. Como pessoa que desenvolve, quero que cada teste de banco comece de um schema vazio e não deixe resíduos, para que a ordem dos testes nunca mude o resultado.
4. Como pessoa que desenvolve, quero testar o comando de migração de ponta a ponta num banco vazio, para ter certeza de que `python -m infra.migrar` funciona igual em produção (Neon).
5. Como pessoa que desenvolve, quero que os CA20 a CA22 da spec 005 rodem de fato contra o PostgreSQL, para fechar o que ficou pendente naquela spec.
6. Como pessoa que desenvolve, quero que o banco de teste nunca aponte para o banco de produção, para não apagar dados reais ao rodar os testes.

### Pré e co-requisitos

7. Como Aluno, quero que os pré-requisitos alternativos de uma disciplina (ex.: `INF1039` exige `CTC4002` OU `INF1025`) fiquem guardados como grupos, para que o grafo valide a movimentação com a mesma regra do protótipo (RN-03, RN-04).
8. Como Aluno, quero que o grupo de pré-requisito que escolhi continue o mesmo depois de uma nova carga do catálogo, para que minha escolha não troque de grupo em silêncio (§7.6).
9. Como Aluno, quero ver os pré-requisitos que não são disciplina ("118 créditos", "PORTUGUÊS (nivel 3)") como foram escritos pela universidade, para saber deles, sem que bloqueiem a movimentação.
10. Como Aluno, quero que um co-requisito valha nos dois sentidos, para que as duas disciplinas fiquem alinhadas no mesmo período, não importa de qual delas o dado veio.
11. Como pessoa que mantém os dados, quero que um pré-requisito que cita disciplina fora do catálogo fique registrado com o código citado, para que, quando a disciplina for coletada, a próxima carga a ligue sem perder nada.

### Turmas, alunos, Falta Cursar e planejamentos

12. Como Coordenação, quero guardar turmas com disciplina, código, período letivo e capacidade de vagas, para definir a oferta (RN-07).
13. Como Coordenação, quero que o banco recuse turma com capacidade menor ou igual a zero, para que nenhuma turma inválida seja ofertada (RN-08, RF-51).
14. Como Coordenação, quero guardar um ou mais horários por turma, com dia da semana, hora de início, hora de fim e sala, para montar o micro-horário e a agenda (TO-DO 0.1, sala).
15. Como Aluno, quero que a quantidade de alunos de uma turma venha das matrículas registradas, para que as vagas disponíveis nunca fiquem desatualizadas ao matricular ou cancelar (RN-14, RF-45).
16. Como Aluno, quero ter conta com e-mail, usuário e senha guardada só como hash, para que minha senha nunca fique em texto claro (RNF-08).
17. Como Aluno, quero que e-mail e usuário sejam únicos, sem diferença entre maiúsculas e minúsculas no usuário, para que ninguém crie uma conta com o meu apelido (RF-02, §7.18).
18. Como Aluno migrado do protótipo, quero entrar com a senha antiga, para não ter de redefini-la na virada; para isso o banco guarda o hash e o salt legados até o primeiro login (TO-DO 13, §11.3).
19. Como Aluno, quero vincular mais de um curso, cada um com a sua grade, para planejar graduação e pós-graduação separadamente (RN-01, RF-07).
20. Como Aluno, quero que meu número de matrícula fique guardado depois da importação do Falta Cursar, para ser identificado só por ele nos dados agregados da Coordenação (RN-13, RF-54).
21. Como Aluno, quero que o Falta Cursar importado fique guardado por curso, com o período de cada disciplina na planilha, para que o plano possa ser refeito a partir dele (RF-10 a RF-14).
22. Como Aluno, quero que o meu plano atual fique guardado com o status de cada disciplina (planejada, concluída ou sem período fixo), para que "Sem período fixo" não suma ao recarregar (§7.1).
23. Como Aluno, quero que o plano atual guarde as escolhas de optativa, as escolhas de grupo de pré-requisito e as colunas extras, para reabrir o grafo exatamente como deixei (§5.13).
24. Como Aluno, quero salvar vários planejamentos com nome e data, para comparar alternativas e restaurar uma delas (RF-34 a RF-37).
25. Como Aluno, quero que cada planejamento pertença só a mim, para que ninguém mais o veja (RN-12, RF-39).
26. Como Aluno, quero ter no máximo um plano atual por curso, para que o grafo de cada curso tenha uma única versão em uso.
27. Como Aluno, quero que minhas matrículas em turmas fiquem registradas com a data e com a minha situação na turma (ex.: em andamento, aprovado), para consultar a agenda e cancelar quando precisar (RF-44, RF-47).
27b. Como Aluno, quero que a situação na turma tenha a mesma sigla e descrição do meu espelho do histórico no SAU, para entender o status sem tradução.
28. Como Aluno, quero que apagar minha conta apague também meus cursos vinculados, Falta Cursar, planejamentos e matrículas, para atender à LGPD (RNF-12).

### Coleta

29. Como pessoa que mantém os dados, quero rodar a coleta de um curso pelo identificador dele (ex.: `ciencia_computacao`), para obter a grade mais atual do site da PUC-Rio sem baixar nada manualmente.
30. Como pessoa que mantém os dados, quero que a coleta grave sempre no diretório de dados do projeto, não importa de onde o comando foi executado, para não espalhar arquivos (§3.4).
31. Como pessoa que mantém os dados, quero que a coleta registre o rótulo e o ano de vigência do currículo de cada curso, para que a carga saiba qual grade é a mais atual (RN-02, RF-06).
32. Como pessoa que mantém os dados, quero que a coleta da ementa traga nome, ementa, pré-requisitos, co-requisitos, grupo de disciplinas e créditos, e enfileire as opções dos grupos, para que o catálogo fique completo.
33. Como pessoa que mantém os dados, quero que a extração do HTML seja testada com páginas salvas, sem acessar a rede, para que uma mudança no site da PUC seja percebida pelos testes, não em produção.
34. Como pessoa que mantém os dados, quero que a coleta nunca rode dentro da aplicação, para que o deploy na Vercel (somente leitura) não dependa do site da PUC (§3.4).
34b. Como pessoa que mantém os dados, quero coletar as siglas e descrições de situação do SAU a partir de um HTML da página "Siglas e Códigos" salvo por mim, para popular `STATUS` sem colocar sessão ou senha de aluno no repositório.

### Carga

35. Como pessoa que mantém os dados, quero popular o banco com um comando, para que grades, disciplinas e cursos fiquem no banco e não no código (RNF-17).
36. Como pessoa que mantém os dados, quero rodar a carga de novo com os mesmos dados sem que nada mude, para poder repeti-la com segurança em qualquer ambiente.
37. Como pessoa que mantém os dados, quero que uma carga com falha não grave nada, para que o banco nunca fique com metade do catálogo.
38. Como pessoa que mantém os dados, quero um relatório ao fim da carga, com os códigos de pré-requisito ausentes do catálogo, os itens que não são disciplina e o tipo atribuído a cada um, os co-requisitos repetidos e os códigos da grade sem dados no catálogo, para corrigir a coleta.
39. Como Aluno, quero que os nomes das disciplinas apareçam como a universidade escreve, sem normalizar caixa nem acento (§3.3 item 4).
40. Como Aluno, quero que disciplina com créditos ausentes conte 0 no limite do período até eu escolher a opção, como no protótipo (§3.3 item 5).
41. Como Aluno, quero escolher meu curso numa lista com nomes legíveis ("Ciência da Computação", não `ciencia_computacao`) (RF-03).
42. Como Aluno, quero que o cadastro carregue a grade de maior ano de vigência do meu curso, para começar pela grade sugerida mais atual (RF-04, RF-06, RF-14).
43. Como Aluno já cadastrado, quero que uma nova grade do meu curso não troque a minha grade sem eu pedir, para não perder o plano; a carga cria a grade nova e mantém a antiga.
44. Como pessoa que mantém os dados, quero rodar a carga no Neon pelo meu terminal, como as migrações, para que a URL de produção nunca entre no repositório.

## Decisões de implementação

### Banco de teste

- Um serviço PostgreSQL no Docker Compose, só para teste, com dados em memória (tmpfs) e porta diferente da padrão, para não colidir com um PostgreSQL local. Usa a mesma versão principal do Neon.
- A URL de teste vem só de `TEST_DATABASE_URL`. Se ela for igual a `DATABASE_URL`, os testes de banco falham com mensagem clara em vez de rodar (proteção contra apagar produção).
- Um único fixture compartilhado de banco cria um schema temporário por teste, aponta o `search_path` para ele, aplica as migrações e apaga o schema no fim. Esse é o único seam de banco: os testes de migração, de restrições e de carga usam o mesmo fixture. Os testes atuais que apagam tabela por tabela passam a usá-lo.
- O teste de ponta a ponta do comando de migração roda `python -m infra.migrar` como processo, apontando para um schema vazio, e confere a saída, o código de saída e as tabelas criadas. Rodar de novo responde "Nenhuma migração pendente.".
- O comando para subir o banco e a forma de definir `TEST_DATABASE_URL` entram na seção "Comandos" do `AGENTS.md`.

### Schema (novas migrações; a 0001 não é editada)

As restrições abaixo valem no banco além do domínio: o banco é a última linha de defesa e o domínio continua sendo onde a regra é verificada e explicada (RNF-16).

**Pré e co-requisitos** (TO-DO 2.2; substitui o tipo `PRE` de `DISCIPLINA_REQUISITO`):

- `GRUPO_PREREQUISITO`: id estável, disciplina dona, ordem do grupo; ordem única por disciplina. Cada grupo é uma alternativa (OU).
- `GRUPO_PREREQUISITO_ITEM`: grupo, ordem do item (única no grupo), tipo ∈ {`disciplina`, `creditos_minimos`, `nivel`, `texto`}. Os itens de um grupo são exigidos juntos (E).
  - Tipo `disciplina`: guarda sempre o código citado (formato `^[A-Z]{3}\d{4}$`) e a referência à disciplina quando ela existe no catálogo. Sem referência, o código fica registrado como ausente, e a próxima carga liga a referência se a disciplina tiver sido coletada.
  - Demais tipos: guardam o texto exatamente como veio, não vazio, sem código nem referência.
- O id do grupo é estável entre cargas: a carga casa o grupo pelo par (disciplina, ordem) e só o recria se o conteúdo mudar. O plano guarda a escolha pelo id do grupo, nunca pelo índice (corrige §7.6).
- `DISCIPLINA_COREQUISITO`: par de disciplinas guardado uma vez, com o menor id primeiro (restrição `a < b`), então é simétrico por construção e sem repetição. Uma disciplina não é co-requisito de si mesma. Co-requisito citado que não está no catálogo vai para o relatório e não é gravado.

**Turmas** (Apêndice B; TO-DO 0.1, sala; RN-07, RN-08):

- `STATUS`: sigla (chave) e descrição. É a **situação do aluno em relação à turma** (e, por consequência, à disciplina), não um estado da oferta (decisão do usuário; difere do SRS, que a liga a `TURMA`). A migração cria só a tabela; as linhas vêm da coleta das siglas do SAU e da carga (AP, CP, CL, EA, LT, RF, RM e as demais que a página trouxer).
- `TURMA`: disciplina, código da turma, período letivo (ano e semestre 1 ou 2), capacidade de vagas > 0. Sem coluna de status. Código único por disciplina e período letivo.
- A quantidade de alunos **não é coluna**: é a contagem de `ALUNO_TURMA` da turma (decisão do `AGENTS.md`, "vem das matrículas"; TBD-19 do SRS). Assim, matricular ou cancelar atualiza as vagas sem passo extra (RF-45).
- `TURMA_HORARIO`: turma, dia da semana (segunda = 1 a sexta = 5; a agenda é de segunda a sexta, TO-DO 0.1), hora de início < hora de fim, sala (texto não vazio). Uma turma não repete o mesmo dia e hora de início. O choque de horário entre turmas é regra de domínio, não restrição do banco.

**Alunos** (Apêndice B; RNF-08; TO-DO 8 e 13):

- `ALUNO`: e-mail (único, sem diferença de caixa), usuário/apelido (único por `lower()`, §7.18), hash da senha, número de matrícula (único, nulo até a primeira importação), CR (nulo), data de criação. Para a migração do protótipo: `firebase_uid` (único, nulo), `senha_hash_legado` e `senha_salt_legado` (nulos). Restrição: tem hash novo ou hash legado, nunca nenhum. Senha em texto claro não tem coluna.
- `ALUNO_CURSO`: aluno, curso, grade em uso; um vínculo por aluno e curso (RN-01). A grade em uso é a mais atual na hora do cadastro e só muda por ação do aluno (história 43).
- `ALUNO_TURMA`: aluno, turma, data do registro, situação (referência a `STATUS`; uma matrícula nova nasce com a sigla de "em andamento", que a carga das siglas deve fornecer); um registro por aluno e turma. Cancelar apaga a linha (RF-47). Vagas e choque de horário são verificados no domínio (RN-10).
- `FALTA_CURSAR`: aluno, curso, disciplina ou código curricular optativo, período informado na planilha (nulo quando ausente; maior que 10 é "sem período fixo", regra da feature de importação). Uma linha por aluno, curso e código.
- Apagar o aluno apaga em cascata vínculos, Falta Cursar, planejamentos e matrículas (RNF-12). Apagar curso, grade, disciplina ou turma com dados de aluno é recusado (restrição de referência).

**Planejamentos** (Apêndice B; §5.13; repositório base: o plano atual e os "momentos" têm a mesma forma):

- `PLANEJAMENTO`: aluno, curso, nome, indicador de plano atual, data de criação e de atualização. Há **no máximo um plano atual por aluno e curso** (índice único parcial). O plano atual não tem nome; o salvo exige nome não vazio. Restaurar como atual é copiar as linhas filhas do salvo para o atual (feature de planejamentos salvos).
- `PLANEJAMENTO_DISCIPLINA`: planejamento, disciplina **ou** código curricular optativo (exatamente um dos dois, para o cartão do código optativo manter o código curricular, §5.5), status ∈ {`planejada`, `concluida`, `sem_periodo`}, ano e semestre (preenchidos se e só se `planejada`), opção escolhida da optativa (nula ou uma disciplina do conjunto), grupo de pré-requisito escolhido (nulo ou um grupo da disciplina efetiva). Um item por código no planejamento.
- `PLANEJAMENTO_COLUNA_EXTRA`: planejamento, ano, semestre; única por planejamento. É uma tabela a mais em relação às 20 do Apêndice B, como as de grupo de pré-requisito, porque o protótipo persiste as colunas extras (§5.13).
- As disciplinas que o aluno adiciona a um código eletivo ficam fora desta spec (ver "Fora do escopo").

### Coleta (job offline, no diretório `scrapers/`)

- **Siglas do SAU** (novo scraper): extrai da página "Siglas e Códigos" do espelho do histórico pares sigla → descrição e grava um arquivo no diretório de dados. A página só abre com sessão de aluno logado, então o scraper **lê um HTML salvo à mão** (caminho por argumento), como o protótipo fazia com a grade de CC. A URL com o parâmetro `sessao`, o token e qualquer credencial **nunca** entram no repositório, na spec, nos testes nem em log. A extração é uma função pura HTML → pares, testada com uma página de exemplo sem dados de aluno. A página (conferida num HTML salvo) tem duas tabelas, Graduação e Pós-graduação, cada uma com quatro listas: situação em disciplina, tipo de disciplina, situação do aluno em período e tipo de matrícula. As siglas se repetem com significados diferentes entre listas (ex.: `CJ`, `NC`, `AC`, `CC`), então o scraper guarda nível, lista e sigla, e a carga grava em `STATUS` só a lista "situação em disciplina" da Graduação (18 siglas, entre elas AP, CP, CL, EA, LT, RF, RM). A Pós-graduação e as demais listas ficam no arquivo de dados, sem uso por ora. O HTML salvo traz o token de sessão e o `__VIEWSTATE`: fica fora do git (entrada ignorada) e só uma cópia sanitizada vira fixture de teste.
- Os dois scrapers de catálogo seguem como scripts de linha de comando, separados em funções de extração puras (HTML → dados), testadas com páginas salvas, e funções de rede e de gravação.
- A saída vai para um diretório de dados versionado, resolvido a partir do próprio projeto e não do diretório de execução: um catálogo único de disciplinas, um arquivo de grade por curso e a lista de códigos.
- O arquivo de grade passa a registrar, além de `código → período`, o rótulo do currículo, o ano de vigência extraído dele (o primeiro ano de quatro dígitos; sem ano, o ano da coleta) e a data da coleta.
- A fila de pedidos de disciplina do protótipo (`fila_scraping.json`) continua sendo lida se existir, mas a geração dela fica fora desta spec.
- Dependências da coleta (`requests`, `beautifulsoup4`) ficam num arquivo de requisitos próprio dos scrapers, **fora** do `requirements.txt` da aplicação, para não entrarem no deploy. *A confirmar com o usuário antes da implementação (regra de dependências do `AGENTS.md`).*
- Os testes da coleta não acessam a rede.
- Carga inicial do diretório de dados: os JSONs atuais do repositório base `grafo_disciplinas` (`GradeFlow/assets/`), com 461 disciplinas e as grades de `ciencia_computacao` (49), `direito` (77), `economia` (41) e `eng_computacao` (67). As estatísticas do §3.2 do documento ponte estão desatualizadas e não valem como referência.

### Carga (comando `python -m infra.carregar`, ou nome equivalente ao de `infra.migrar`)

- Lê o diretório de dados (ou outro passado por argumento) e a `DATABASE_URL`. Roda inteira numa transação: qualquer erro desfaz tudo e o comando sai com código diferente de zero e mensagem em português, sem a URL.
- Idempotente: disciplina casada pelo código, curso pelo identificador, grade por curso e ano de vigência, grupo por disciplina e ordem. A segunda execução com os mesmos dados não altera nenhuma linha.
- **Cursos**: identificador = nome do arquivo de grade (ex.: `ciencia_computacao`). O nome legível vem de um arquivo de cursos no diretório de dados (os nomes conhecidos do protótipo); curso sem entrada recebe o identificador formatado (`eng_quimica` → "Eng Quimica"), como no protótipo.
- **Grades**: uma grade por curso e ano de vigência. Uma vigência nova cria grade nova e mantém as antigas, que podem estar em uso por alunos. A grade mais atual é a de maior ano de vigência.
- **Códigos curriculares** (termos em `GLOSSARY.md`): código da grade que tem `grupo_disciplinas` não vazio, ou nome começando com "Optativ" → optativo, com as opções na ordem coletada (conjunto vazio enquanto a coleta não as trouxe, como `ENG0382`, `ENG0383`; o relatório avisa). Prefixo `ELO` → eletivo de orientação; `ELL` e `ELD` → eletivo livre. Os demais → normal.
  - A regra que reconhece o tipo (pelo código e pelo nome) é do domínio (`classificar_codigo`, em `domain/tipo_do_codigo.py`); a carga só a chama.
  - **Linhas da grade**: o arquivo de grade guarda, em `linhas`, cada linha da tabela de periodização da página do curso (período, código, nome, créditos), além do mapa `periodos` (código → menor período). Cada linha vira uma posição da grade (código curricular).
  - **Créditos**: o eletivo usa como `creditos_minimos` os créditos da linha (a ementa traz 0); o optativo usa os créditos da linha e, na falta, os do catálogo. O nome do optativo vem do catálogo e, na falta, da linha. Eletivo sem créditos na linha (inclusive grade coletada antes de existirem as linhas) não é carregado: fica fora e entra no relatório, com a orientação de recoletar a grade do curso.
  - **Repetições**: optativo e eletivo podem se repetir no mesmo período ou em períodos diferentes (como nos protótipos); cada ocorrência é uma posição, numerada por `codigo.ordem` (migração 0006). A disciplina normal é única na grade e fica no menor período.
  - **Decisões da refatoração (ticket 12)**: `codigo.creditos` é mantido nos três tipos como os créditos da posição (no eletivo repete `conjunto_eletivas.creditos_minimos`, que é o valor da regra); a posição é identificada por (período, código, ordem), então um optativo que muda de período no arquivo é apagado e recriado, com novo `id` (ver `docs/adr/0001-posicoes-repetidas-na-grade.md`). Nome de disciplina vazio no catálogo vale o nome da linha da grade; sem ele, o código. Assim a coleta não precisa de edição manual do catálogo.
  - **Validação do catálogo inteiro**: o catálogo é lido e validado por inteiro antes das grades; uma opção de optativa sem `codigo` aborta a carga mesmo que nenhuma grade use aquela disciplina, porque é erro de coleta e não deve passar em silêncio.
  - **Módulos**: regras de montagem e de tipo em `domain/` (`linha_da_grade`, `montagem_da_grade`, `tipo_do_codigo`); em `infra/`, leitura (`leitura_do_catalogo`), gravação por agregado e gravador por tipo (`gravacao_do_catalogo`), relatório (`relatorio_da_carga`) e comando e transação (`carregar`). O caminho do diretório de dados fica em `caminhos.py`, que `scrapers/` e `infra/` importam sem se importarem.
  - **Atualização na mesma vigência**: a posição é casada por (período, código, ordem); se o tipo muda, a linha muda no lugar e o `id` se mantém. Posições e períodos que saíram do arquivo são removidos; quando tabelas de aluno passarem a referenciar `codigo`, devem usar `on delete restrict`, para a carga falhar com mensagem em vez de apagar dado de aluno.
- **Qualidade dos dados** (§3.3):
  - Nomes como vieram.
  - `creditos = null` vira créditos ausentes, que contam 0.
  - Co-requisitos deduplicados.
  - Itens de pré-requisito que não são código viram itens tipados, com o texto original. A regra de classificação: "N créditos" → `creditos_minimos`; "(nivel N)" → `nivel`; o resto (inclusive combinações como "120 créditose PORTUGUÊS (nivel 3)") → `texto`. Esses itens nunca bloqueiam.
  - Códigos de pré-requisito fora do catálogo ficam como item `disciplina` sem referência.
  - Código da grade sem dados no catálogo (hoje `INF0308` em `ciencia_computacao` e `HIS1641` em `economia`) fica fora da grade e entra no relatório.
- **Status**: a carga grava `STATUS` a partir do arquivo de siglas, idempotente pela sigla; sigla com descrição nova atualiza a descrição. Sem o arquivo de siglas, a carga segue sem tocar em `STATUS` e avisa no relatório.
- **Ementa**: gravada quando a coleta a trouxer; ausente fica nula.
- **Relatório** impresso no fim: contagens (cursos, grades, disciplinas, códigos normais e optativos, grupos, co-requisitos) e as anomalias listadas acima, cada uma com o código envolvido.
- A carga lê os dados e monta as entidades do domínio da spec 005 antes de gravar, então as validações de formato e de grade valem também na carga. Dado que o domínio recusa interrompe a carga com a mensagem do domínio.
- A carga fica em `infra/`, como a migração: é um comando de operação, não um caso de uso de ator.

## Decisões de teste

- Um bom teste verifica comportamento observável: o que o banco aceita ou recusa, o que fica gravado depois de um comando, o que o relatório diz. Não verifica SQL gerado, nomes de funções internas nem a ordem das chamadas.
- **Seams** (do mais alto para o mais baixo, cada um usado só onde o de cima não alcança):
  1. Os comandos `infra.migrar` e de carga, chamados como processo ou pela função pública de entrada, contra o banco de teste.
  2. Inserções SQL diretas contra o schema migrado, só para provar as restrições do banco (CA20 a CA22 da spec 005 e equivalentes das tabelas novas).
  3. Funções de extração da coleta, com páginas HTML salvas como fixtures e sem rede.
- **Carga**: com um diretório de dados pequeno de fixture que cobre cada anomalia (código ausente, item de texto, co-requisito repetido, créditos nulos, código da grade fora do catálogo, curso sem nome conhecido, duas vigências do mesmo curso) e um teste com os dados reais versionados, que confere as contagens de cursos, disciplinas e códigos por grade.
- **Idempotência**: rodar a carga duas vezes e comparar o conteúdo das tabelas; rodar com um dado inválido e conferir que o banco ficou como antes.
- **Siglas**: a extração é testada com uma página HTML de fixture (3 ou 4 siglas); a carga é testada gravando, atualizando e repetindo as siglas; e um teste confere que o repositório não contém o parâmetro `sessao=` do SAU (prior art: `tests/test_segredos_fora_do_repositorio.py`).
- Todo teste de banco usa o fixture único e é ignorado, com motivo, sem `TEST_DATABASE_URL`. `pytest` e `flake8` passam sem Docker.
- Cada fluxo de exceção (restrição violada, carga com erro, URL de teste igual à de produção) tem pelo menos um teste (RNF-16).
- Prior art: `tests/infra/test_migrar.py` e `tests/infra/test_migracao_estrutura_curricular.py` (marcação `precisa_de_banco`), e `tests/test_segredos_fora_do_repositorio.py` para checagens sobre o repositório.

## Fora do escopo

- Repositórios PostgreSQL e portas de leitura e escrita (catálogo, aluno, plano, turma): entram com o primeiro caso de uso que os consumir (spec 005, D2).
- Casos de uso, rotas, telas e regras de domínio de matrícula, turma, planejamento, importação e autenticação. Aqui só as tabelas e as restrições que o banco consegue garantir.
- Hash de senha (argon2/bcrypt) e verificador do scrypt do Firebase (TO-DO 8 e 13).
- Migração dos dados do Firestore (TO-DO 13); esta spec só cria as colunas legadas de `ALUNO`.
- Perfil e conta de Coordenação (RF-48, RNF-09): o Apêndice B não tem tabela para isso; a feature de autenticação decide.
- Disciplinas adicionadas pelo aluno a um código eletivo e o uso de `ELETIVA_DISCIPLINA` (feature de eletivas; dúvida em aberto da spec 005).
- Pedidos de disciplina do protótipo (`pedidos_disciplina` no Firestore, que alimentam `fila_scraping.json`).
- Coleta automática agendada; a coleta roda à mão.
- Rodar carga ou migração na subida da aplicação (proibido pelo `AGENTS.md`).

## Observações

- **Eletivas na grade**: carregadas pelo prefixo do código (`ELO`, `ELL`, `ELD`), com os créditos mínimos da linha da página do curso. Falta decidir, na feature de eletivas, se `ELD` (eletivas do departamento) tem regra própria; hoje conta como livre. As posições `codigo`/`conjunto_eletivas` não guardam o nome da eletiva.
- **`STATUS`**: decidido que é a situação do aluno na turma, e não da oferta, e que as descrições vêm da página de siglas do SAU (HTML salvo à mão). Isso diverge do SRS (Apêndice B, `TURMA` possui `STATUS`), como já acontece em outras decisões do TO-DO; registrar em 0.1 do `TO-DO.md` ao implementar. A sigla de "em andamento" é `EA` (conferida na página do SAU); a matrícula nova nasce com ela. A lista "tipo de disciplina" do SAU traz `EL` (eletiva livre) e `EO` (eletiva de orientação), que podem servir à feature de eletivas. Um status de oferta (turma aberta, cancelada), se for preciso, é outra feature.
- **Sessão do SAU**: o link de siglas que o usuário passou traz um token de sessão de aluno. Ele não foi usado nem gravado. Convém não compartilhá-lo e fazer logout no SAU.
- **Identificador de CC**: os usuários do protótipo têm curso `cc`, e a coleta atual usa `ciencia_computacao`. A migração do Firestore (TO-DO 13) precisa mapear um no outro.
- Atualizar o `AGENTS.md` ao concluir: "Comandos" (subir o banco de teste, popular o banco local e o Neon) e "Modelo de dados" (tabelas a mais: `PLANEJAMENTO_COLUNA_EXTRA`, `DISCIPLINA_COREQUISITO` no lugar do tipo `CO` de `DISCIPLINA_REQUISITO`, e a qtd. de alunos derivada).
- Ao concluir, marcar no `TO-DO.md` os itens 1.2, 2.2 e 2.3, e na spec 005 os CA20 a CA22.
