# 01: Banco de teste e fixture único

Status: done
Blocked by: Nenhum

Requisitos: RNF-16; spec 005 (CA20 a CA22); TO-DO 1.2.
Spec: `spec.md` desta pasta.

## O que construir

Quem desenvolve sobe um PostgreSQL de teste com um comando e roda os testes de banco, que hoje são sempre ignorados. Cada teste começa de um schema vazio e não deixa resíduos. O comando de migração é provado de ponta a ponta num banco vazio.

## Critérios de aceitação

- [x] Um comando do Docker Compose sobe o PostgreSQL de teste (dados em memória, porta diferente da padrão, mesma versão principal do Neon).
- [x] Com `TEST_DATABASE_URL` definida, os testes de banco rodam; sem ela, são ignorados com o motivo, e `pytest` e `flake8` passam sem Docker.
- [x] Um único fixture compartilhado cria um schema temporário por teste, aplica as migrações e o apaga no fim; os testes de banco existentes passam a usá-lo.
- [x] Exceção: se `TEST_DATABASE_URL` for igual a `DATABASE_URL`, os testes de banco falham com mensagem em português, sem rodar nada.
- [x] O comando `infra.migrar`, executado como processo num schema vazio, cria as 10 tabelas da spec 005 e devolve código de saída 0; a segunda execução responde "Nenhuma migração pendente." e não altera nada.
- [x] Exceção: migração que falha é desfeita por completo e o comando sai com código diferente de zero.
- [x] CA20, CA21 e CA22 da spec 005 rodam contra o PostgreSQL e passam; a spec 005 é atualizada.
- [x] `AGENTS.md`, seção "Comandos": como subir o banco de teste e definir `TEST_DATABASE_URL`.

## Comentários

