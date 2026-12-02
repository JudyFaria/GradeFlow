"""Coleta das siglas do SAU (página "Siglas e Códigos") a partir de um HTML.

A página só abre com sessão de aluno logado, então este scraper NÃO acessa a
rede: lê um HTML que você salvou à mão (fica fora do git, pois traz o token
de sessão) e grava `dados/siglas.json`. Nada da sessão é lido nem gravado.

Uso: python -m scrapers.siglas_sau <caminho do HTML salvo>
"""
import argparse
import re
from pathlib import Path

from bs4 import BeautifulSoup

from scrapers import dados
from scrapers.erros import ErroDeColeta

SITUACAO_EM_DISCIPLINA = "Situação em disciplina"
TIPO_DE_DISCIPLINA = "Tipo de disciplina"
SITUACAO_DO_ALUNO_EM_PERIODO = "Situação do aluno em período"
TIPO_DE_MATRICULA = "Tipo de matrícula"

LISTAS_ESPERADAS = (SITUACAO_EM_DISCIPLINA, TIPO_DE_DISCIPLINA,
                    SITUACAO_DO_ALUNO_EM_PERIODO, TIPO_DE_MATRICULA)
NIVEIS = {"graduação": "Graduação", "pós-graduação": "Pós-graduação"}
PADRAO_ITEM = re.compile(r"^([A-Z0-9]{1,4})\s+-\s+(.+)$", re.DOTALL)


def _normalizar(texto):
    return " ".join(texto.split())


def _lista_conhecida(titulo):
    chave = titulo.casefold()
    for lista in LISTAS_ESPERADAS:
        if lista.casefold() == chave:
            return lista
    return None


def extrair_siglas(html):
    """HTML -> lista de {nivel, lista, sigla, descricao}.

    Siglas iguais em listas diferentes (ex.: CJ) ficam como itens separados.
    Levanta ErroDeColeta se faltar algum nível ou alguma das quatro listas.
    """
    sopa = BeautifulSoup(html, "html.parser")
    itens = []
    encontradas = set()
    for tabela in sopa.find_all("table"):
        cabecalho = tabela.find("th")
        nivel = NIVEIS.get(
            _normalizar(cabecalho.get_text()).casefold()) if cabecalho \
            else None
        if nivel is None:
            continue
        lista = None
        for linha in tabela.find_all("tr"):
            titulo = linha.find("th")
            if titulo is not None:
                texto = _normalizar(titulo.get_text())
                if texto.casefold() == nivel.casefold():
                    continue
                lista = _lista_conhecida(texto)
                if lista is not None:
                    encontradas.add((nivel, lista))
                continue
            celula = linha.find("td")
            if celula is None or lista is None:
                continue
            casou = PADRAO_ITEM.match(_normalizar(celula.get_text()))
            if casou:
                itens.append({"nivel": nivel, "lista": lista,
                              "sigla": casou.group(1),
                              "descricao": casou.group(2)})
    esperadas = {(n, lista) for n in NIVEIS.values()
                 for lista in LISTAS_ESPERADAS}
    com_itens = {(i["nivel"], i["lista"]) for i in itens}
    faltando = sorted(esperadas - (encontradas & com_itens))
    if faltando:
        nomes = ", ".join(f"{n} / {lista}" for n, lista in faltando)
        raise ErroDeColeta(
            "A página não tem o formato esperado de 'Siglas e códigos': "
            f"faltam as listas {nomes}. Salve de novo a página completa "
            "e tente outra vez.")
    return itens


def coletar_siglas(caminho_html, diretorio=dados.DIRETORIO_DADOS):
    """Lê o HTML salvo, valida e só então grava o arquivo de siglas."""
    caminho_html = Path(caminho_html)
    try:
        html = caminho_html.read_bytes()
    except OSError as erro:
        raise ErroDeColeta(
            f"Não foi possível ler o arquivo '{caminho_html.name}': "
            f"{erro.strerror or erro}. Confira o caminho e as permissões."
        ) from erro
    itens = extrair_siglas(html)
    dados.gravar_json(dados.caminho_das_siglas(diretorio), itens)
    return itens


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Extrai as siglas do SAU de um HTML salvo à mão e "
                    "grava em dados/siglas.json (sem acessar a rede).")
    parser.add_argument("html", help="Caminho do HTML salvo da página "
                                     "'Siglas e Códigos'")
    args = parser.parse_args(argv)
    try:
        itens = coletar_siglas(args.html)
    except ErroDeColeta as erro:
        print(f"Erro: {erro}")
        return 1
    situacoes = sum(1 for i in itens if i["nivel"] == "Graduação"
                    and i["lista"] == SITUACAO_EM_DISCIPLINA)
    print(f"{len(itens)} siglas gravadas em dados/{dados.NOME_SIGLAS} "
          f"({situacoes} em situação de disciplina da Graduação).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
