# 11: Restauração validada do estado

Status: ready-for-agent
Blocked by: 02, 07, 08, 09, 10

Requisitos: RN-12, RF-36, RNF-16, RNF-17; TO-DO 4 (restauração validada, status persistido); §5.3, §5.13, §7.1, §7.2, §7.10, §7.11.
Spec: `spec.md` desta pasta ("Estado e restauração").

## O que construir

A construção do `Planejamento` a partir de um estado exportado, validado contra a grade e o catálogo atuais, com um relatório do que foi descartado ou acrescentado.

## Critérios de aceitação

- [ ] Exportar e restaurar dá o mesmo estado e as mesmas visões, inclusive cartões em "Sem período fixo", opções e grupos escolhidos, cartões eletivos e colunas extras, e as abas de eletiva saem iguais (T12, corrige §7.1).
- [ ] As dependências e o grupo ativo depois da restauração são os mesmos de antes de exportar, com ou sem escolhas salvas (T12, corrige §7.10).
- [ ] Cartão do estado que não existe mais na grade nem no catálogo é descartado e reportado com a identidade.
- [ ] Opção salva fora do conjunto ou fora do catálogo é descartada (o cartão volta a "sem escolha") e reportada (corrige §7.11).
- [ ] Grupo salvo cujo id não é mais grupo válido é descartado (volta ao automático) e reportado.
- [ ] Posição nova da grade que não está no estado entra como na construção sem Falta Cursar e é reportada.
- [ ] A restauração não recusa estado com coluna acima de 30 ou requisito violado; a visão sinaliza a coluna.
- [ ] `pytest` e `flake8` passam.

## Comentários
