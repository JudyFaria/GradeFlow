# Issue tracker: markdown local em spec/features/

Specs e tickets deste repositório são arquivos markdown em `spec/features/`. Não use GitHub Issues.

## Convenções

- Uma feature por pasta: `spec/features/NNN-slug/`, com NNN = próximo número livre (001 a 006 já existem; 006 é a primeira no fluxo atual).
- A spec fica em `spec/features/NNN-slug/spec.md` e segue o modelo da skill `/to-spec`, não o
  `spec/templates/spec-template.md` (esse fica só para as features 001 a 005). Escreva em português,
  com as seções traduzidas: Problema, Solução, Histórias de usuário, Decisões de implementação,
  Decisões de teste, Fora do escopo, Observações.
- A spec cita os requisitos do SRS (RF-nn, RN-nn, RNF-nn) nas histórias e decisões a que se referem.
- Não há `plan.md` nem `tasks.md`: o plano fica em "Decisões de implementação" e as tarefas são os tickets.
- No topo da spec: `Status:` (`ready-for-agent` ao criar; `done` quando todos os tickets estiverem `done`).
- Tickets: um arquivo por ticket em `spec/features/NNN-slug/issues/NN-slug.md`, numerados a partir de `01`
  em ordem de dependência. Nunca um arquivo único com todos.
- No topo de cada ticket: `Status:` (`ready-for-agent` → `in-progress` → `done`) e
  `Blocked by:` (números dos tickets, ou "Nenhum").
- Cada ticket cita os RF/RN/RNF que atende e tem critérios de aceitação testáveis.
- O grafo de dependências fica em `spec/features/NNN-slug/dag.md`, em Mermaid.
- Comentários e histórico vão no fim do arquivo, sob `## Comentários`.

## Fechar um ticket

Marque os critérios com `[x]` e mude para `Status: done`. Antes disso, `pytest` precisa passar e
`flake8` não pode apontar erros. Não faça commit: peça para mim.

## Quando uma skill disser "publicar no issue tracker"

Crie o arquivo em `spec/features/NNN-slug/`, criando a pasta se ela não existir.

## Quando uma skill disser "buscar o ticket"

Leia o arquivo no caminho indicado. Normalmente eu passo o caminho ou o número.

## Specs antigas

As features 001 a 005 usam `plan.md` e `tasks.md` no lugar de `issues/`. Não as converta.
