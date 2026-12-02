# Optativo e eletivo se repetem na grade, cada ocorrência é uma posição

A página de periodização da PUC repete o mesmo código de optativo ou de eletivo em vários períodos, e às vezes no mesmo, com créditos diferentes (ex.: `ELO0900` com 4, 8 e 4 créditos em três períodos). Decidimos tratar cada linha como uma posição própria, como nos protótipos, identificada por (período, código, `ordem`), em vez de manter o código único por período e somar os créditos. Só a disciplina normal continua única na grade.

A alternativa de somar os créditos num só código perdia a distribuição por período, e o grafo mostraria os créditos no lugar errado. O custo é a coluna `codigo.ordem` (migração 0006) e a regra `pode_repetir` nos códigos curriculares; mudar de ideia depois exige migrar os dados de grade e qualquer planejamento que referencie `codigo`.

A migração 0006 foi reescrita depois de escrita, para achar a restrição antiga pelas colunas e não pelo nome. As duas versões terminam no mesmo estado (coluna `ordem` e a restrição `codigo_posicao_unica`), então um banco que já aplicou a primeira versão não precisa de ajuste.
