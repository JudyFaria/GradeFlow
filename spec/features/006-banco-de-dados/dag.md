# Dependências da spec 006

As setas vão do ticket que bloqueia para o bloqueado. Os tickets 01 e 06 podem começar já.

```mermaid
flowchart TD
    T01["01 Banco de teste e fixture único"]
    T02["02 Schema de pré e co-requisitos"]
    T03["03 Schema de turmas e STATUS"]
    T04["04 Schema de alunos"]
    T05["05 Schema de planejamentos"]
    T06["06 Coleta do catálogo como job offline"]
    T07["07 Coleta das siglas do SAU"]
    T08["08 Carga do catálogo"]
    T09["09 Carga de pré e co-requisitos"]
    T10["10 Carga de STATUS"]
    T11["11 Fechamento da spec 006"]
    T12["12 Refatoração da carga"]
    T01 --> T02
    T01 --> T03
    T01 --> T04
    T03 --> T04
    T02 --> T05
    T04 --> T05
    T06 --> T07
    T01 --> T08
    T06 --> T08
    T02 --> T09
    T08 --> T12
    T12 --> T09
    T03 --> T10
    T07 --> T10
    T12 --> T10
    T08 --> T10
    T01 --> T11
    T02 --> T11
    T03 --> T11
    T04 --> T11
    T05 --> T11
    T06 --> T11
    T07 --> T11
    T08 --> T11
    T09 --> T11
    T10 --> T11
    T12 --> T11
```
