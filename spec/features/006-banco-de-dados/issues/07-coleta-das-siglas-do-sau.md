# 07: Coleta das siglas do SAU

Status: ready-for-agent
Blocked by: 06

Requisitos: RNF-08, RNF-12; spec 006 (STATUS); TO-DO 0.1.
Spec: `spec.md` desta pasta.

## O que construir

Quem mantém os dados transforma o HTML salvo da página "Siglas e Códigos" do SAU em um arquivo de siglas no diretório de dados, sem que token de sessão algum entre no repositório.

## Critérios de aceitação

- [ ] A função de extração é pura (HTML → pares) e devolve nível (Graduação ou Pós-graduação), lista, sigla e descrição, sem juntar siglas iguais de listas diferentes (ex.: `CJ`).
- [ ] O scraper lê o HTML a partir de um caminho passado por argumento e grava o arquivo de siglas no diretório de dados; não acessa a rede.
- [ ] A lista "situação em disciplina" da Graduação tem 18 siglas, entre elas AP, CP, CL, EA, LT, RF e RM, com a descrição como na página, sem espaços sobrando.
- [ ] Existe uma fixture de teste sanitizada: sem o parâmetro `sessao`, sem `__VIEWSTATE` e sem comentário com a URL original.
- [ ] Exceção: arquivo inexistente, ilegível ou sem as listas esperadas gera mensagem em português e não grava nada.
- [ ] Um teste falha se qualquer arquivo versionado contiver o parâmetro `sessao=` do SAU.
- [ ] Páginas salvas do SAU (`scrapers/*.html`) ficam fora do git.

## Comentários

