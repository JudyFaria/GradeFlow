# Domain docs

Como as skills devem consultar a documentação de domínio deste repositório (single-context).

## Antes de explorar, leia

- `GLOSSARY.md` na raiz. Ele parte do §2 (Glossário) do `DOCUMENTO_PONTE.md`.
- `TO-DO.md`, seção 0 (Decisões): são as decisões em vigor e valem como ADRs.
- `docs/adr/`: só decisões novas, tomadas depois da seção 0. Leia as que tocam a área da tarefa.

Se algum desses arquivos não existir, siga sem comentar. Quem cria o glossário e os ADRs, quando
necessário, é a `/domain-modeling` (chamada pela `/grill-with-docs`).

## Prevalência

`AGENTS.md`, `spec/constitution.md` e a seção 0 do `TO-DO.md` vencem o `DOCUMENTO_PONTE.md`.
Onde divergirem do SRS, as decisões do TO-DO prevalecem, e o SRS não é alterado.

## Use o vocabulário do glossário

Em títulos de ticket, nomes de teste e propostas, use os termos do `GLOSSARY.md` e a terminologia da
universidade (Falta Cursar, período, turma, grade curricular, micro-horário). Termo ausente do
glossário é sinal de que você está inventando linguagem ou de uma lacuna real; anote-o para a `/domain-modeling`.

## Conflitos

Se a sua saída contradiz uma decisão da seção 0 do TO-DO ou um ADR, diga isso explicitamente em vez
de sobrescrever em silêncio.
