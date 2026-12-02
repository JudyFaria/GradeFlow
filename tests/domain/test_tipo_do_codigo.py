"""Tipo do código curricular a partir do código e do nome (spec 006, 08).

RN-05, RN-15: normal, optativo ou eletivo; a eletiva é livre ou de
orientação.
"""
import pytest

from domain.codigo_curricular import TipoEletiva
from domain.erros import DadoCurricularInvalido
from domain.tipo_do_codigo import TipoDeCodigo, tipo_de_eletiva, tipo_do_codigo


@pytest.mark.parametrize("codigo, esperado", [
    ("ELO0900", TipoEletiva.ORIENTACAO),
    ("ELL0900", TipoEletiva.LIVRE),
    ("ELD0900", TipoEletiva.LIVRE),
    ("INF1007", None),
    ("ELX0900", None)])
def test_tipo_de_eletiva_pelo_prefixo_do_codigo(codigo, esperado):
    assert tipo_de_eletiva(codigo) is esperado


def test_tipo_de_eletiva_recusa_codigo_fora_do_formato():
    with pytest.raises(DadoCurricularInvalido, match="'abc'"):
        tipo_de_eletiva("abc")


@pytest.mark.parametrize("codigo", ["ELO0900", "ELL0900", "ELD0900"])
def test_codigo_el_e_eletivo_mesmo_com_conjunto_ou_nome_de_optativa(codigo):
    assert tipo_do_codigo(codigo, "Optativas de X", True) is (
        TipoDeCodigo.ELETIVO)


def test_codigo_com_conjunto_de_opcoes_e_optativo():
    assert tipo_do_codigo("CRE0712", "Cristianismo", True) is (
        TipoDeCodigo.OPTATIVO)


@pytest.mark.parametrize("nome", [
    "Optativas de Programação Modular", "OPTATIVA DE FILOSOFIA",
    "Optativa de Probabilidade Estatística"])
def test_nome_que_comeca_com_optativ_e_optativo_mesmo_sem_conjunto(nome):
    assert tipo_do_codigo("ENG0382", nome, False) is TipoDeCodigo.OPTATIVO


@pytest.mark.parametrize("nome", ["Cálculo 1", "", None])
def test_sem_conjunto_nem_nome_de_optativa_e_normal(nome):
    assert tipo_do_codigo("MAT1200", nome, False) is TipoDeCodigo.NORMAL
