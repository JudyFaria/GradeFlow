# 07: Coleta das siglas do SAU

Status: done
Blocked by: 06

Requisitos: RNF-08, RNF-12; spec 006 (STATUS); TO-DO 0.1.
Spec: `spec.md` desta pasta.

## O que construir

Quem mantém os dados transforma o HTML salvo da página "Siglas e Códigos" do SAU em um arquivo de siglas no diretório de dados, sem que token de sessão algum entre no repositório.

## Critérios de aceitação

- [x] A função de extração é pura (HTML → pares) e devolve nível (Graduação ou Pós-graduação), lista, sigla e descrição, sem juntar siglas iguais de listas diferentes (ex.: `CJ`).
- [x] O scraper lê o HTML a partir de um caminho passado por argumento e grava o arquivo de siglas no diretório de dados; não acessa a rede.
- [x] A lista "situação em disciplina" da Graduação tem 18 siglas, entre elas AP, CP, CL, EA, LT, RF e RM, com a descrição como na página, sem espaços sobrando.
- [x] Existe uma fixture de teste sanitizada: sem o parâmetro `sessao`, sem `__VIEWSTATE` e sem comentário com a URL original.
- [x] Exceção: arquivo inexistente, ilegível ou sem as listas esperadas gera mensagem em português e não grava nada.
- [x] Um teste falha se qualquer arquivo versionado contiver o parâmetro `sessao=` do SAU.
- [x] Páginas salvas do SAU (`scrapers/*.html`) ficam fora do git.

## Comentários


- 02/12/2026: implementado em `scrapers/siglas_sau.py` (`extrair_siglas`, `coletar_siglas`), com testes em `tests/scrapers/test_siglas_sau.py`, fixture sanitizada `tests/scrapers/fixtures/siglas_sau.html` e dados em `dados/siglas.json` (107 siglas; 18 de situação em disciplina da Graduação), gerado do HTML salvo localmente. Uso: `python -m scrapers.siglas_sau <html>`. O teste do token confere os arquivos versionados e os ainda não versionados (exceto os ignorados). `pytest` e `flake8` passam.
