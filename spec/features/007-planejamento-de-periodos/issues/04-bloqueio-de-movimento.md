# 04: Bloqueio de movimento (`motivo_bloqueio`)

Status: ready-for-agent
Blocked by: 03

Requisitos: RN-04, RN-06, RF-20, RF-21, RNF-15, RNF-16; TO-DO 4 (bloqueio de movimento); §5.7, §7.12; decisão 0.1 (limite de 30).
Spec: `spec.md` desta pasta ("Bloqueio de movimento").

## O que construir

A consulta `motivo_bloqueio(cartão, destino)` que diz se o cartão pode ir para o semestre de destino e, se não puder, por quê, avaliando só o cartão movido: pré-requisitos do grupo ativo e limite de 30 créditos.

## Critérios de aceitação

- [ ] Pré-requisito planejado no mesmo semestre do destino bloqueia com `Precisa vir depois de {código} ({rótulo da coluna})`, ex.: `Precisa vir depois de INF1010 (+1 · 27.1)`; no semestre anterior, não bloqueia.
- [ ] Pré-requisito concluído, em "Sem período fixo" ou fora do planejamento não bloqueia.
- [ ] Destino que levaria o período a 31 créditos bloqueia com `Passaria de 30 créditos nesse período (31)`; a exatamente 30, não. O cartão movido não é contado duas vezes quando o destino é o próprio semestre.
- [ ] Com mais de uma violação, a mensagem é a do primeiro pré-requisito na ordem do grupo; pré-requisito vem antes de créditos.
- [ ] Mover para semestre anterior ao atual não é bloqueado só por isso.
- [ ] O limite vem de `LIMITE_DE_CREDITOS_POR_PERIODO` (`domain/grade_curricular.py`), sem constante duplicada.
- [ ] A consulta não altera o estado exportado.
- [ ] `pytest` e `flake8` passam.

## Comentários
