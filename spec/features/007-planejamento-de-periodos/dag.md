# Dependências da spec 007

As setas vão do ticket que bloqueia para o bloqueado. O ticket 01 pode começar já. Depois do 02, os tickets 03, 09 e 10 podem andar em paralelo; depois do 05, o 06 e o 07.

```mermaid
flowchart TD
    T01["01 Semestre"]
    T02["02 Construção do planejamento e estado"]
    T03["03 Grupo ativo, co-requisitos e arestas"]
    T04["04 Bloqueio de movimento"]
    T05["05 Mover com cascata, validação e ciclo"]
    T06["06 Concluir, desfazer conclusão e Sem período fixo"]
    T07["07 Optativos e reencaixe"]
    T08["08 Escolher grupo de pré-requisito"]
    T09["09 Colunas"]
    T10["10 Preenchimento dos cartões eletivos e abas"]
    T11["11 Restauração validada"]
    T12["12 Fechamento"]
    T01 --> T02
    T02 --> T03
    T03 --> T04
    T04 --> T05
    T05 --> T06
    T05 --> T07
    T07 --> T08
    T02 --> T09
    T02 --> T10
    T02 --> T11
    T07 --> T11
    T08 --> T11
    T09 --> T11
    T10 --> T11
    T06 --> T12
    T11 --> T12
```
