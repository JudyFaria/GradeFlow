"""RN-02, RNF-16: extração da ementa de uma disciplina (HTML -> dados)."""
from pathlib import Path

import pytest

pytest.importorskip("bs4", reason="dependências da coleta não instaladas")

from scrapers.erros import ErroDeColeta  # noqa: E402
from scrapers.info_disciplina import extrair_disciplina  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def ler(nome):
    return (FIXTURES / nome).read_bytes()


def test_extrai_nome_ementa_creditos_e_requisitos():
    d = extrair_disciplina(ler("ementa.html"))

    assert d["nome"] == "PROJETOS: APLICA INTERATIVAS"
    assert d["ementa"] == "Projeto de aplicações interativas."
    assert d["creditos"] == 4
    assert d["pre_requisitos"] == [
        ["CTC4002"], ["INF1025", "MAT1200"], ["118 créditos"]]
    assert d["co_requisitos"] == ["INF1007", "INF1403", "INF1403"]
    assert d["grupo_disciplinas"] == []


def test_extrai_grupo_de_disciplinas():
    # Como no protótipo (§3.1), o nome da opção costuma ser o próprio código.
    d = extrair_disciplina(ler("ementa_grupo.html"))

    assert d["grupo_disciplinas"] == [
        {"codigo": "INF1416", "nome": "INF1416"},
        {"codigo": "INF1032", "nome": "INF1032"}]
    assert d["creditos"] is None
    assert d["ementa"] is None


def test_pagina_sem_titulo_levanta_erro_em_portugues():
    with pytest.raises(ErroDeColeta, match="fora do formato"):
        extrair_disciplina(ler("pagina_estranha.html"))
