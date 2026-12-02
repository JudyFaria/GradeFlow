"""Classificação do código curricular a partir da linha da grade e do
catálogo (spec 006, tickets 08 e 12; RN-05, RN-15).

A PUC não informa o tipo: ele se reconhece pelo código e pelo nome.
"""
import pytest

from domain.codigo_curricular import TipoDeCodigo, TipoEletiva
from domain.erros import DadoCurricularInvalido
from domain.linha_da_grade import EntradaDoCatalogo, LinhaDaGrade
from domain.tipo_do_codigo import classificar_codigo


def _linha(codigo, nome=None):
    return LinhaDaGrade(1, codigo, nome, 4)


def _entrada(nome=None, opcoes=()):
    return EntradaDoCatalogo(nome, None, tuple(opcoes))


@pytest.mark.parametrize("codigo, esperado", [
    ("ELO0900", TipoEletiva.ORIENTACAO),
    ("ELL0900", TipoEletiva.LIVRE),
    ("ELD0900", TipoEletiva.LIVRE)])
def test_prefixo_do_codigo_define_a_eletiva_e_o_tipo_de_eletiva(
        codigo, esperado):
    classificacao = classificar_codigo(_linha(codigo), None)

    assert classificacao.tipo is TipoDeCodigo.ELETIVO
    assert classificacao.tipo_eletiva is esperado


@pytest.mark.parametrize("codigo", ["INF1007", "ELX0900"])
def test_outros_prefixos_nao_sao_eletivos(codigo):
    classificacao = classificar_codigo(_linha(codigo, "Cálculo"), None)

    assert classificacao.tipo is not TipoDeCodigo.ELETIVO
    assert classificacao.tipo_eletiva is None


def test_linha_com_codigo_fora_do_formato_e_recusada_antes_de_classificar():
    with pytest.raises(DadoCurricularInvalido, match="'abc'"):
        _linha("abc")


@pytest.mark.parametrize("codigo", ["ELO0900", "ELL0900", "ELD0900"])
def test_codigo_el_e_eletivo_mesmo_com_conjunto_ou_nome_de_optativa(codigo):
    entrada = _entrada("Optativas de X", ["BBB0001"])

    assert classificar_codigo(_linha(codigo), entrada).tipo is (
        TipoDeCodigo.ELETIVO)


def test_codigo_com_conjunto_de_opcoes_e_optativo():
    entrada = _entrada("Cristianismo", ["CRE1212"])

    assert classificar_codigo(_linha("CRE0712"), entrada).tipo is (
        TipoDeCodigo.OPTATIVO)


@pytest.mark.parametrize("nome", [
    "Optativas de Programação Modular", "OPTATIVA DE FILOSOFIA",
    "Optativa de Probabilidade Estatística"])
def test_nome_que_comeca_com_optativ_e_optativo_mesmo_sem_conjunto(nome):
    assert classificar_codigo(_linha("ENG0382"), _entrada(nome)).tipo is (
        TipoDeCodigo.OPTATIVO)


def test_o_nome_da_linha_vale_quando_o_catalogo_nao_tem_nome():
    linha = _linha("ENG0382", "Optativas de Programação Modular")

    assert classificar_codigo(linha, _entrada("")).tipo is (
        TipoDeCodigo.OPTATIVO)
    assert classificar_codigo(linha, None).tipo is TipoDeCodigo.OPTATIVO


@pytest.mark.parametrize("nome", ["Cálculo 1", "", None])
def test_sem_conjunto_nem_nome_de_optativa_e_normal(nome):
    classificacao = classificar_codigo(_linha("MAT1200", nome), _entrada(nome))

    assert classificacao.tipo is TipoDeCodigo.NORMAL


def test_a_classificacao_traz_o_nome_que_vale():
    com_catalogo = classificar_codigo(
        _linha("ENG0382", "da linha"), _entrada("do catálogo"))
    so_da_linha = classificar_codigo(_linha("ENG0382", "da linha"), None)

    assert com_catalogo.nome == "do catálogo"
    assert so_da_linha.nome == "da linha"
