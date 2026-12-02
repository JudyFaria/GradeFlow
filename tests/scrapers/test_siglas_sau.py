"""Spec 006, ticket 07 (RNF-08, RNF-12): coleta das siglas do SAU."""
import json
import re
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("bs4", reason="dependências da coleta não instaladas")

from scrapers.dados import caminho_das_siglas  # noqa: E402
from scrapers.erros import ErroDeColeta  # noqa: E402
from scrapers.siglas_sau import (  # noqa: E402
    coletar_siglas, extrair_siglas, main)

RAIZ = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).parent / "fixtures" / "siglas_sau.html"
# Montado em partes para este arquivo não casar com o próprio teste.
SESSAO_DO_SAU = re.compile("sessao" + "=[A-Za-z0-9%_-]{8,}")


def itens():
    return extrair_siglas(FIXTURE.read_bytes())


def test_extrai_nivel_lista_sigla_e_descricao():
    ap = [i for i in itens() if i["nivel"] == "Graduação"
          and i["lista"] == "Situação em disciplina"
          and i["sigla"] == "AP"]

    assert ap == [{"nivel": "Graduação", "lista": "Situação em disciplina",
                   "sigla": "AP", "descricao": "aprovado"}]


def test_nao_junta_siglas_iguais_de_listas_diferentes():
    cj = [(i["lista"], i["descricao"]) for i in itens()
          if i["nivel"] == "Graduação" and i["sigla"] == "CJ"]

    assert cj == [
        ("Situação em disciplina",
         "cancelada no DE-PARA (2ª fase de matrícula)"),
        ("Situação do aluno em período", "matrícula cancelada judicialmente")]


def test_separa_graduacao_de_pos_graduacao():
    assert {i["nivel"] for i in itens()} == {"Graduação", "Pós-graduação"}


def test_descricao_sem_espacos_sobrando_nem_quebra_de_linha():
    dr = [i["descricao"] for i in itens() if i["sigla"] == "DR"]

    assert dr == ["desligado da instituição pelo reitor"]


def test_coleta_grava_arquivo_no_diretorio_de_dados(tmp_path):
    coletar_siglas(FIXTURE, diretorio=tmp_path)

    gravado = json.loads((tmp_path / "siglas.json").read_text("utf-8"))
    assert gravado == itens()


@pytest.mark.parametrize("conteudo", [
    "<html><body><p>Entre com sua senha</p></body></html>",
    "<table><tr><th>Graduação</th></tr><tr><td>AP - aprovado</td></tr>"
    "</table>"])
def test_pagina_sem_as_listas_esperadas_nao_grava(tmp_path, conteudo):
    html = tmp_path / "pagina.html"
    html.write_text(conteudo, encoding="utf-8")
    destino = tmp_path / "dados"

    with pytest.raises(ErroDeColeta, match="não tem o formato esperado"):
        coletar_siglas(html, diretorio=destino)

    assert not destino.exists()


def test_arquivo_inexistente_gera_erro_em_portugues_e_nao_grava(tmp_path):
    with pytest.raises(ErroDeColeta, match="Não foi possível ler"):
        coletar_siglas(tmp_path / "nao-existe.html", diretorio=tmp_path)

    assert not (tmp_path / "siglas.json").exists()


def test_arquivo_ilegivel_gera_erro_em_portugues(tmp_path):
    with pytest.raises(ErroDeColeta, match="Não foi possível ler"):
        coletar_siglas(tmp_path, diretorio=tmp_path)  # diretório, não arquivo


def test_comando_mostra_erro_e_devolve_1(tmp_path, capsys):
    assert main([str(tmp_path / "nao-existe.html")]) == 1
    assert "Erro: Não foi possível ler" in capsys.readouterr().out


def test_dados_versionados_tem_18_siglas_de_situacao_em_disciplina():
    siglas = json.loads(caminho_das_siglas().read_text("utf-8"))
    situacao = {i["sigla"]: i["descricao"] for i in siglas
                if i["nivel"] == "Graduação"
                and i["lista"] == "Situação em disciplina"}

    assert len(situacao) == 18
    assert {"AP", "CP", "CL", "EA", "LT", "RF", "RM"} <= set(situacao)
    assert situacao["EA"] == "em andamento"
    assert all(d == d.strip() and "  " not in d for d in situacao.values())


def _arquivos_do_projeto():
    saida = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=RAIZ, capture_output=True, text=True)
    if saida.returncode != 0:
        pytest.skip("git indisponível ou fora de um repositório")
    return [RAIZ / nome for nome in saida.stdout.splitlines()]


def test_fixture_esta_sanitizada():
    texto = FIXTURE.read_text("utf-8")

    assert not SESSAO_DO_SAU.search(texto)
    assert "__VIEWSTATE" not in texto
    assert "saved from url" not in texto.casefold()
    assert "http" not in texto.casefold()


def test_nenhum_arquivo_versionado_tem_token_de_sessao_do_sau():
    violacoes = [
        arquivo.relative_to(RAIZ).as_posix()
        for arquivo in _arquivos_do_projeto()
        if arquivo.is_file() and arquivo.suffix != ".pdf"
        and SESSAO_DO_SAU.search(
            arquivo.read_text(encoding="utf-8", errors="ignore"))]

    assert violacoes == []


def test_paginas_salvas_do_sau_ficam_fora_do_git():
    resultado = subprocess.run(
        ["git", "check-ignore", "-q", "scrapers/PUC-Rio - SAU_siglas.html",
         "scrapers/PUC-Rio - SAU_siglas_files/js"],
        cwd=RAIZ)
    if resultado.returncode == 128:
        pytest.skip("git indisponível ou fora de um repositório")

    assert resultado.returncode == 0
