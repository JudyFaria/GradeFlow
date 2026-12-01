# 08: Carga do catálogo

Status: ready-for-agent
Blocked by: 01, 06

Requisitos: RN-01, RN-02, RN-05, RF-03, RF-04, RF-06, RF-14, RNF-17, RNF-16; TO-DO 2.3.
Spec: `spec.md` desta pasta.

## O que construir

Quem mantém os dados popula o banco, localmente, no banco de teste ou no Neon, com um comando que grava cursos, grades por vigência, disciplinas e códigos curriculares normais e optativos, e imprime um relatório.

## Critérios de aceitação

- [ ] Um comando em `infra`, ao lado do de migração, lê o diretório de dados (ou outro por argumento) e a `DATABASE_URL`; nunca roda na subida da aplicação.
- [ ] Grava cursos com o identificador do arquivo e o nome legível do arquivo de cursos; curso sem nome conhecido recebe o identificador formatado (`eng_quimica` vira "Eng Quimica").
- [ ] Grava uma grade por curso e ano de vigência; uma vigência nova cria grade nova e mantém as antigas.
- [ ] Grava disciplinas com nome como veio, ementa quando existir e créditos ausentes como ausentes.
- [ ] Código da grade com grupo de disciplinas vira optativo, com as opções na ordem coletada; os demais viram normais; nenhum vira eletivo.
- [ ] Código da grade sem dados no catálogo fica fora da grade e entra no relatório (hoje `INF0308` e `HIS1641`).
- [ ] A carga monta as entidades do domínio da spec 005 antes de gravar; dado recusado pelo domínio interrompe a carga com a mensagem do domínio.
- [ ] Idempotência: a segunda execução com os mesmos dados não altera nenhuma linha (teste compara o conteúdo das tabelas).
- [ ] Exceção: qualquer erro desfaz a carga inteira, o banco fica como antes, a mensagem é em português e não contém a URL do banco; o comando sai com código diferente de zero.
- [ ] Com os dados reais versionados, as contagens de cursos, disciplinas e códigos por grade batem com os arquivos.
- [ ] `AGENTS.md`, seção "Comandos": como popular o banco local e o Neon.

## Comentários

