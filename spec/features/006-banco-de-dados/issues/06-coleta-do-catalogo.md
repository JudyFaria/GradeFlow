# 06: Coleta do catálogo como job offline

Status: done
Blocked by: Nenhum

Requisitos: RN-02, RF-06, RNF-17, RNF-16; TO-DO 2.3; §3.4.
Spec: `spec.md` desta pasta.

## O que construir

Quem mantém os dados roda a coleta de um curso pelo identificador dele e obtém, num diretório de dados versionado do projeto, o catálogo, a grade mais atual com a vigência do currículo e a lista de códigos, sem depender do diretório de execução. Os dados atuais do repositório base já estão versionados.

## Critérios de aceitação

- [x] A extração de código → período, do rótulo do currículo e de cada disciplina (nome, ementa, pré-requisitos, co-requisitos, grupo de disciplinas e créditos) é feita por funções puras HTML → dados.
- [x] As funções de extração são testadas com páginas HTML salvas como fixtures, sem rede.
- [x] O arquivo de grade de cada curso registra os períodos, o rótulo do currículo, o ano de vigência (primeiro ano de quatro dígitos do rótulo; sem ele, o ano da coleta) e a data da coleta.
- [x] A coleta grava sempre no diretório de dados do projeto, não importa de onde o comando foi executado.
- [x] Opções de grupos de disciplinas são enfileiradas e coletadas; a fila de pedidos do protótipo é lida se existir.
- [x] Exceção: falha de rede ou página fora do formato esperado gera mensagem em português e não corrompe os arquivos existentes.
- [x] As dependências da coleta ficam em arquivo de requisitos próprio, fora do `requirements.txt` da aplicação.
- [x] O diretório de dados contém os JSONs atuais do repositório base (461 disciplinas e as grades de `ciencia_computacao`, `direito`, `economia` e `eng_computacao`) com vigência registrada.
- [x] Nada na aplicação importa os scrapers (o teste de pureza das camadas continua passando).

## Comentários


- 01/12/2026: implementado em `scrapers/` (`grade_curso`, `info_disciplina`, `dados`, `rede`, `erros`), com testes em `tests/scrapers/` e dados em `dados/` (`catalogo.json`, `codigos.json`, `grades/<curso>.json`). Dependências em `scrapers/requirements.txt`. `pytest` e `flake8` passam.
- As quatro grades do repositório base não trazem o rótulo do currículo: ficaram com `curriculo: null`, `vigencia: 2026` (ano da coleta, conforme o critério) e `coletado_em: 2026-11-12`. A próxima coleta de cada curso registra a vigência real.
- Os testes da coleta usam `pytest.importorskip("bs4")`: sem as dependências de `scrapers/requirements.txt` eles são ignorados.
