"""Coleta da grade do currículo atual de um curso: código -> período e as
linhas da grade (período, código, nome, créditos), como a página do curso
as traz.

Uso: python -m scrapers.grade_curso <curso>   (ex.: ciencia_computacao)
"""
import argparse
import datetime
import re

from bs4 import BeautifulSoup

from scrapers import dados
from scrapers import rede
from scrapers.erros import ErroDeColeta

PADRAO_CODIGO = re.compile(r'^[A-Z]{3}\d{4}$')
PADRAO_PERIODO = re.compile(r'(\d+)[ºo°]?\s*PER[IÍ]ODO', re.IGNORECASE)
PADRAO_ANO = re.compile(r'(?<!\d)\d{4}(?!\d)')


def buscar_html_do_curso(curso):
    """Baixa a página de periodização; `curso` é a parte do link após /ccg/."""
    url = f"https://www.puc-rio.br/ensinopesq/ccg/{curso}.html"
    return rede.baixar(
        url, f"a página do curso '{curso}'",
        "Confira o identificador e a conexão e tente de novo.")


def _tabela_curriculo_atual(tabelas):
    """A tabela cujo rótulo não diz "anterior a XXXX" (a ordem varia)."""
    for tabela in tabelas:
        rotulo_el = tabela.find_previous(
            ['h1', 'h2', 'h3', 'h4', 'strong', 'b'])
        rotulo = rotulo_el.get_text(strip=True) if rotulo_el else ''
        if 'anterior' not in rotulo.lower():
            return tabela, rotulo or None
    return tabelas[0], None


def extrair_linhas(html):
    """HTML -> (linhas do currículo atual, rótulo do currículo).

    Uma entrada por linha da tabela, na ordem da página: período, código, nome
    e créditos como a grade os traz. O mesmo código pode aparecer em vários
    períodos com créditos diferentes (ex.: eletivas); cada linha vira uma
    posição da grade.
    Créditos ilegíveis ficam nulos.
    """
    soup = BeautifulSoup(html, 'html.parser')
    tabelas = soup.find_all('table', class_='ccg_tabela_periodizacao')
    if not tabelas:
        raise ErroDeColeta(
            "A página está fora do formato esperado: não encontrei a tabela "
            "de periodização do curso.")
    tabela, rotulo = _tabela_curriculo_atual(tabelas)

    periodo_atual = None
    linhas = []
    for linha in tabela.find_all('tr'):
        colunas = linha.find_all('td')
        if not colunas:
            continue
        if len(colunas) == 1:
            texto = colunas[0].get_text().replace('\xa0', '').strip()
            correspondencia = PADRAO_PERIODO.search(texto)
            if correspondencia:
                periodo_atual = int(correspondencia.group(1))
            continue
        codigo = colunas[0].get_text().replace('\xa0', '').strip()
        if PADRAO_CODIGO.match(codigo) and periodo_atual is not None:
            linhas.append({
                "periodo": periodo_atual,
                "codigo": codigo,
                "nome": _texto_da_coluna(colunas, 1),
                "creditos": _creditos_da_coluna(colunas, 2)})
    if not linhas:
        raise ErroDeColeta(
            "A página está fora do formato esperado: a tabela de "
            "periodização não trouxe nenhuma disciplina.")
    return linhas, rotulo


def _texto_da_coluna(colunas, indice):
    if len(colunas) <= indice:
        return ''
    return ' '.join(colunas[indice].get_text().replace('\xa0', ' ').split())


def _creditos_da_coluna(colunas, indice):
    texto = _texto_da_coluna(colunas, indice)
    return int(texto) if texto.isdigit() else None


def extrair_grade(html):
    """HTML -> (código -> período, rótulo do currículo atual).

    Código em mais de um período fica com o menor.
    """
    linhas, rotulo = extrair_linhas(html)
    mapeamento = {}
    for linha in linhas:
        codigo, periodo = linha["codigo"], linha["periodo"]
        if codigo not in mapeamento or periodo < mapeamento[codigo]:
            mapeamento[codigo] = periodo
    return dict(sorted(mapeamento.items())), rotulo


def ano_de_vigencia(rotulo, data_coleta):
    """Primeiro ano de quatro dígitos do rótulo; sem ele, o ano da coleta."""
    correspondencia = PADRAO_ANO.search(rotulo or '')
    if correspondencia:
        return int(correspondencia.group(0))
    return data_coleta.year


def montar_arquivo_de_grade(periodos, rotulo, data_coleta, linhas=None):
    arquivo = {
        "curriculo": rotulo,
        "vigencia": ano_de_vigencia(rotulo, data_coleta),
        "coletado_em": data_coleta.isoformat(),
        "periodos": periodos,
    }
    if linhas is not None:
        arquivo["linhas"] = linhas
    return arquivo


def coletar_grade(curso, diretorio=dados.DIRETORIO_DADOS, buscar=None,
                  hoje=None):
    """Baixa, valida e só então grava a grade e a lista de códigos."""
    html = (buscar or buscar_html_do_curso)(curso)
    periodos, rotulo = extrair_grade(html)
    linhas, _ = extrair_linhas(html)
    arquivo = montar_arquivo_de_grade(
        periodos, rotulo, hoje or datetime.date.today(), linhas)

    caminho_codigos = dados.caminho_dos_codigos(diretorio)
    existentes = set(dados.ler_json(caminho_codigos, padrao=[]))
    novos = set(periodos) - existentes

    dados.gravar_json(dados.caminho_da_grade(curso, diretorio), arquivo)
    dados.gravar_json(caminho_codigos, sorted(existentes | set(periodos)))
    return arquivo, len(novos)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Coleta código -> período do currículo atual de um curso "
                    "da PUC-Rio e grava em dados/.")
    parser.add_argument(
        "curso", help="Identificador do curso, como no link "
                      "(ex.: eng_computacao, ciencia_computacao)")
    args = parser.parse_args(argv)
    print(f"Buscando periodização de '{args.curso}'...")
    try:
        arquivo, novos = coletar_grade(args.curso)
    except ErroDeColeta as erro:
        print(f"Erro: {erro}")
        return 1
    print(f"Currículo usado: '{arquivo['curriculo']}' "
          f"(vigência {arquivo['vigencia']}).")
    print(f"{len(arquivo['periodos'])} disciplinas com período gravadas; "
          f"{novos} código(s) novo(s) na lista de códigos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
