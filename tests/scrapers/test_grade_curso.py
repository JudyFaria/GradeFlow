"""RN-02, RF-06, RNF-16: extração da grade e da vigência (HTML -> dados)."""
import datetime
from pathlib import Path

import pytest

pytest.importorskip("bs4", reason="dependências da coleta não instaladas")

from scrapers.erros import ErroDeColeta  # noqa: E402
from scrapers.grade_curso import (  # noqa: E402
    ano_de_vigencia, extrair_grade, montar_arquivo_de_grade)

FIXTURES = Path(__file__).parent / "fixtures"


def ler(nome):
    return (FIXTURES / nome).read_bytes()


def test_extrai_periodos_so_do_curriculo_atual():
    periodos, rotulo = extrair_grade(ler("grade_curso.html"))

    assert periodos == {
        "INF0308": 2, "INF1005": 1, "INF1007": 2, "MAT1200": 3}
    assert rotulo == "Currículo 2019.2"


def test_codigo_repetido_fica_no_menor_periodo():
    periodos, _ = extrair_grade(ler("grade_curso.html"))

    assert periodos["INF1005"] == 1


def test_pagina_sem_rotulo_devolve_rotulo_nulo():
    periodos, rotulo = extrair_grade(ler("grade_sem_rotulo.html"))

    assert periodos == {"INF1005": 1}
    assert rotulo is None


def test_pagina_fora_do_formato_levanta_erro_em_portugues():
    with pytest.raises(ErroDeColeta, match="periodização"):
        extrair_grade(ler("pagina_estranha.html"))


def test_ano_de_vigencia_e_o_primeiro_ano_de_quatro_digitos():
    coleta = datetime.date(2026, 12, 1)

    assert ano_de_vigencia("Currículo 2019.2 (de 2018 a 2020)", coleta) == 2019


def test_sem_ano_no_rotulo_vale_o_ano_da_coleta():
    coleta = datetime.date(2026, 12, 1)

    assert ano_de_vigencia("Currículo 1", coleta) == 2026
    assert ano_de_vigencia(None, coleta) == 2026


def test_arquivo_de_grade_registra_vigencia_e_data_da_coleta():
    arquivo = montar_arquivo_de_grade(
        {"INF1005": 1}, "Currículo 2019.2", datetime.date(2026, 12, 1))

    assert arquivo == {
        "curriculo": "Currículo 2019.2",
        "vigencia": 2019,
        "coletado_em": "2026-12-01",
        "periodos": {"INF1005": 1},
    }
