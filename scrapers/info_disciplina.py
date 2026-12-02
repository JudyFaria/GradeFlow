"""Coleta do catálogo: nome, ementa, requisitos, grupo e créditos.

Uso: python -m scrapers.info_disciplina [--curso <curso>]

Lê a lista de códigos (ou só a grade do curso, com --curso), soma a fila de
pedidos do protótipo se existir, enfileira as opções dos grupos de
disciplinas e grava o catálogo único em dados/.
"""
import argparse
import re
import time

from bs4 import BeautifulSoup

from scrapers import dados, rede
from scrapers.erros import ErroDeColeta

PAUSA_ENTRE_REQUISICOES = 2


def buscar_html_da_disciplina(codigo):
    url = f"https://www.puc-rio.br/ferramentas/ementas/ementa.aspx?cd={codigo}"
    return rede.baixar(
        url, f"a ementa de {codigo}", "Tente de novo mais tarde.")


def _texto(elemento):
    return " ".join(elemento.get_text(separator=" ").split())


def _pre_requisitos(soup):
    grupos = []
    fieldset = soup.find('fieldset', id="prerequisito")
    if not fieldset:
        return grupos
    # Cada <span class="links"> é uma alternativa "OU"; links são itens "E".
    for bloco in fieldset.find_all('span', class_='links'):
        links = bloco.find_all('a')
        if links:
            itens = [link.text.strip() for link in links]
        else:
            texto = bloco.text.strip()
            itens = [texto] if texto else []
        if itens:
            grupos.append(itens)
    return grupos


def _grupo_de_disciplinas(soup):
    cabecalho = soup.find(
        lambda tag: tag.name in ('legend', 'h2', 'h3', 'b', 'strong')
        and 'grupo de disciplinas' in tag.get_text(strip=True).lower())
    if not cabecalho:
        return []
    container = cabecalho.find_parent('fieldset') or cabecalho.find_parent()
    opcoes = []
    for link in container.find_all('a'):
        codigo = link.get_text(strip=True)
        if not codigo:
            continue
        nome = link.find_next(string=True)
        opcoes.append({'codigo': codigo.upper(),
                       'nome': nome.strip() if nome else ''})
    return opcoes


def extrair_disciplina(html):
    """HTML da ementa -> registro da disciplina (função pura)."""
    soup = BeautifulSoup(html, 'html.parser')
    titulo = soup.find('span', id='hTitulo')
    if not titulo or not titulo.text.strip():
        raise ErroDeColeta(
            "A página da ementa está fora do formato esperado: "
            "não encontrei o nome da disciplina.")

    ementa = soup.find('span', id='pEmenta')
    fieldset_coreq = soup.find('fieldset', id="corequisito")
    correspondencia = re.search(r'(\d+)\s*cr[ée]dito', soup.get_text())
    return {
        "nome": titulo.text.strip(),
        "ementa": _texto(ementa) if ementa else None,
        "pre_requisitos": _pre_requisitos(soup),
        "co_requisitos": [link.text.strip() for link in
                          fieldset_coreq.find_all('a')]
        if fieldset_coreq else [],
        "grupo_disciplinas": _grupo_de_disciplinas(soup),
        "creditos": int(correspondencia.group(1)) if correspondencia else None,
    }


def codigos_a_coletar(diretorio, curso=None):
    if curso:
        grade = dados.ler_json(dados.caminho_da_grade(curso, diretorio))
        if grade is None:
            raise ErroDeColeta(
                f"A grade de '{curso}' ainda não foi coletada: rode antes "
                f"'python -m scrapers.grade_curso {curso}'.")
        codigos = list(grade["periodos"])
    else:
        codigos = list(dados.ler_json(
            dados.caminho_dos_codigos(diretorio), padrao=[]))
    for codigo in dados.ler_fila_de_pedidos(diretorio):
        if codigo not in codigos:
            codigos.append(codigo)
    return codigos


def coletar_catalogo(diretorio=dados.DIRETORIO_DADOS, curso=None,
                     buscar=None, pausa=PAUSA_ENTRE_REQUISICOES,
                     avisar=print):
    """Coleta as disciplinas e mescla no catálogo existente.

    Uma falha de rede ou de formato interrompe a coleta sem gravar nada:
    o catálogo anterior continua como estava.
    """
    buscar = buscar or buscar_html_da_disciplina
    pendentes = codigos_a_coletar(diretorio, curso)
    processados = set()
    coletados = {}
    while pendentes:
        codigo = pendentes.pop(0)
        if codigo in processados:
            continue
        processados.add(codigo)
        avisar(f"Buscando: {codigo}")
        registro = extrair_disciplina(buscar(codigo))
        coletados[codigo] = registro
        for opcao in registro["grupo_disciplinas"]:
            codigo_opcao = opcao["codigo"].strip().upper()
            if codigo_opcao and codigo_opcao not in processados:
                pendentes.append(codigo_opcao)
        if pendentes and pausa:
            time.sleep(pausa)

    caminho = dados.caminho_do_catalogo(diretorio)
    catalogo = dados.ler_json(caminho, padrao={})
    catalogo.update(coletados)
    dados.gravar_json(caminho, dict(sorted(catalogo.items())))
    return coletados


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Coleta o catálogo de disciplinas e grava em dados/.")
    parser.add_argument(
        "--curso", help="Coleta só as disciplinas da grade deste curso "
                        "(além da fila de pedidos e das opções de grupos).")
    args = parser.parse_args(argv)
    try:
        coletados = coletar_catalogo(curso=args.curso)
    except ErroDeColeta as erro:
        print(f"Erro: {erro} Nada foi alterado em '{dados.NOME_CATALOGO}'.")
        return 1
    print(f"Coleta concluída: {len(coletados)} disciplina(s) atualizada(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
