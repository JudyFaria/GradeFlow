# 08: Carga do catálogo

Status: ready-for-agent
Blocked by: 01, 06

Requisitos: RN-01, RN-02, RN-05, RF-03, RF-04, RF-06, RF-14, RNF-17, RNF-16; TO-DO 2.3.
Spec: `spec.md` desta pasta.

## O que construir

Quem mantém os dados popula o banco, por comando, a partir do seu terminal, contra o banco de teste, um banco local ou o Neon (o banco global de produção), com um comando que grava cursos, grades por vigência, disciplinas e códigos curriculares normais, optativos e eletivos, e imprime um relatório.

## Critérios de aceitação

- [x] Um comando em `infra`, ao lado do de migração, lê o diretório de dados (ou outro por argumento) e a `DATABASE_URL`; nunca roda na subida da aplicação.
- [x] Grava cursos com o identificador do arquivo e o nome legível do arquivo de cursos; curso sem nome conhecido recebe o identificador formatado (`eng_quimica` vira "Eng Quimica").
- [x] Grava uma grade por curso e ano de vigência; uma vigência nova cria grade nova e mantém as antigas.
- [x] Grava disciplinas com nome como veio, ementa quando existir e créditos ausentes como ausentes.
- [x] Código da grade com grupo de disciplinas, ou cujo nome começa com "Optativ" (conjunto ainda não coletado, como `ENG0382`), vira optativo, com as opções na ordem coletada (vazio quando não coletadas, e o relatório avisa). Código `ELO` vira eletivo de orientação; `ELL` e `ELD`, eletivo livre, com créditos mínimos da linha da grade (página do curso), não da ementa; eletivo sem créditos fica fora e entra no relatório. Os demais viram normais.
- [x] Optativo e eletivo podem se repetir na grade, também no mesmo período (cada ocorrência é uma posição, `codigo.ordem`); disciplina normal repetida fica no menor período. Mudar o tipo de um código não muda o `id` da posição.
- [x] Código da grade sem dados no catálogo fica fora da grade e entra no relatório (hoje `INF0308` e `HIS1641`).
- [x] A carga monta as entidades do domínio da spec 005 antes de gravar; dado recusado pelo domínio interrompe a carga com a mensagem do domínio.
- [x] Idempotência: a segunda execução com os mesmos dados não altera nenhuma linha (teste compara o conteúdo das tabelas).
- [x] Exceção: qualquer erro desfaz a carga inteira, o banco fica como antes, a mensagem é em português, traz a causa e não contém a URL do banco; o comando sai com código diferente de zero.
- [x] Com os dados reais versionados, as contagens de cursos, disciplinas e códigos por grade batem com os arquivos.
- [x] `AGENTS.md`, seção "Comandos": como popular o banco local e o Neon.

## Comentários

