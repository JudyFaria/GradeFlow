# 01: Objeto de valor `Semestre`

Status: ready-for-agent
Blocked by: Nenhum

Requisitos: RF-15, RNF-16; TO-DO 3; §4.1.
Spec: `spec.md` desta pasta ("Semestre").

## O que construir

O objeto de valor `Semestre(ano, periodo)` em `domain/`, ordenável, com construção a partir de uma data, avanço, rótulo `AA.S` e rótulo relativo a um semestre de referência.

## Critérios de aceitação

- [ ] `Semestre(2026, 2)` é imutável, tem hash, e a ordem segue `ano * 2 + periodo` (`26.2 < 27.1 < 27.2`).
- [ ] `de_data`: 01/01 a 30/06 dá período 1; 01/07 a 31/12 dá período 2.
- [ ] `avancar(1)` de `26.2` dá `27.1`; `avancar(3)` de `26.1` dá `27.2`; `avancar(0)` e `avancar(-2)` devolvem o mesmo semestre.
- [ ] Rótulo `AA.S`: `2026.2 → "26.2"`, `2030.1 → "30.1"`.
- [ ] Rótulo relativo à referência `26.2`: `26.2 → "Período atual"`, `27.1 → "+1"`, `28.2 → "+4"`, `26.1 → "−1"`; rótulo de coluna `Período atual · 26.2`, `+1 · 27.1`.
- [ ] Exceção: período fora de {1, 2} ou ano sem quatro dígitos levanta erro de domínio com mensagem em português que diz o valor recebido e o esperado.
- [ ] O teste de pureza do domínio continua verde; `pytest` e `flake8` passam.

## Comentários
