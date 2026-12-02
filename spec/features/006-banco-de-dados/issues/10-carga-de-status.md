# 10: Carga de STATUS

Status: done
Blocked by: 03, 07, 08, 12

Requisitos: RF-44, RF-47, RNF-17; spec 006 (STATUS).
Spec: `spec.md` desta pasta.

## O que construir

A carga grava as siglas de situação do aluno em disciplina, para que a matrícula nasça "em andamento" (`EA`) e o histórico use a mesma terminologia do SAU.

## Critérios de aceitação

- [x] A carga lê o arquivo de siglas e grava em `STATUS` só a lista "situação em disciplina" da Graduação (18 siglas).
- [x] Idempotente: repetir não altera nada; sigla com descrição nova atualiza a descrição.
- [x] Sem o arquivo de siglas, a carga segue sem tocar em `STATUS` e avisa no relatório.
- [x] Depois da carga, uma matrícula de teste com a situação `EA` é aceita, e uma com sigla inexistente é recusada.
- [x] O relatório informa quantas siglas foram gravadas ou atualizadas.

## Comentários

