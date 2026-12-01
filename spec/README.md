# Spec-Driven Development (SDD)

Esta pasta guarda as especificações que guiam o desenvolvimento. A regra é
simples: **nenhum código é escrito sem uma especificação aprovada antes**.
As specs também servem de contexto para o uso de IA no projeto, deixando registrado o que foi pedido e por quê.

## Estrutura

```
spec/
├── README.md            # Este arquivo: como usar o SDD no projeto
├── constitution.md      # Princípios inegociáveis do projeto
├── templates/           # Modelos do fluxo antigo (features 001 a 005)
└── features/            # Uma pasta por feature
    ├── 001-.../ a 005-.../   # fluxo antigo: spec.md, plan.md, tasks.md
    └── 006-nome-da-feature/  # fluxo atual
        ├── spec.md
        ├── dag.md            # dependências entre os tickets (Mermaid)
        └── issues/
            ├── 01-slug.md
            └── 02-slug.md
```

## Fluxo de trabalho (a partir da feature 006)

Usa as skills do Matt Pocock em `.claude/skills/`. As convenções de pastas,
status e tickets estão em `docs/agents/issue-tracker.md`.

1. **Interrogar**: `/grill-with-docs <item do TO-DO>`. Resolve ambiguidades
   lendo SRS, `TO-DO.md`, `DOCUMENTO_PONTE.md` e a `constitution.md`, e
   atualiza o `GLOSSARY.md` e os ADRs quando necessário.
2. **Especificar**: `/to-spec`, na mesma conversa. Grava
   `features/NNN-nome/spec.md`, citando RF, RN e RNF.
3. **Quebrar em tickets**: `/to-tickets`. Grava `issues/NN-slug.md` (fatias
   verticais, com `Status:` e `Blocked by:`) e o `dag.md`.
4. **Implementar**: `/implement` em uma conversa nova, um ticket por vez, com
   TDD. Ticket pronto só quando `pytest` passa e `flake8` não aponta erros. O
   commit é feito só quando pedido.
5. **Revisar**: `/code-review` contra o padrão do repositório e a spec.

## Fluxo antigo (features 001 a 005)

Spec, plano e tarefas em três arquivos, copiados de `templates/`
(`spec-template.md`, `plan-template.md`, `tasks-template.md`). Não converta
essas features para o fluxo atual.

Numere as features em sequência (`001`, `002`, ...). O trabalho exige
**pelo menos 4 histórias de usuário** e **pelo menos 2 entidades**.
