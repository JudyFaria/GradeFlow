"""Códigos curriculares (spec 005, CA12 a CA15, CA14b)."""
import dataclasses

import pytest

from domain.codigo_curricular import (
    CodigoCurricular,
    CodigoEletivo,
    CodigoNormal,
    CodigoOptativo,
    TipoEletiva,
)
from domain.disciplina import Disciplina
from domain.erros import DadoCurricularInvalido


def test_codigo_normal_corresponde_a_uma_disciplina():
    codigo = CodigoNormal("INF1007", "INF1007")

    assert isinstance(codigo, CodigoCurricular)
    assert codigo.codigo_disciplina == "INF1007"


@pytest.mark.parametrize("codigo_disciplina", [None, "", "inf1007"])
def test_recusa_codigo_normal_sem_disciplina_valida(codigo_disciplina):
    with pytest.raises(DadoCurricularInvalido, match="INF1007"):
        CodigoNormal("INF1007", codigo_disciplina)


def test_recusa_codigo_com_formato_invalido_em_qualquer_tipo():
    with pytest.raises(DadoCurricularInvalido, match="inf0308"):
        CodigoOptativo("inf0308", ["INF1416"])
    with pytest.raises(DadoCurricularInvalido, match="ELE1"):
        CodigoEletivo("ELE1", TipoEletiva.LIVRE, 8)


def test_codigo_optativo_guarda_opcoes_na_ordem_informada():
    codigo = CodigoOptativo(
        "INF0308", ["INF1416", "INF1032", "INF1771"],
        nome="Optativa de computação")

    assert isinstance(codigo, CodigoCurricular)
    assert codigo.opcoes == ("INF1416", "INF1032", "INF1771")
    assert codigo.nome == "Optativa de computação"


def test_codigo_optativo_sem_creditos_conta_zero():
    sem = CodigoOptativo("INF0308", ["INF1416"])
    com = CodigoOptativo("INF0309", ["INF1416"], creditos=4)

    assert sem.creditos_contabilizados == 0
    assert com.creditos_contabilizados == 4


def test_aceita_optativo_cujas_opcoes_ainda_nao_foram_coletadas():
    codigo = CodigoOptativo("ENG0382", [], creditos=4)

    assert codigo.opcoes == ()
    assert codigo.creditos_contabilizados == 4


def test_recusa_optativo_com_opcao_repetida():
    with pytest.raises(DadoCurricularInvalido, match="INF1416"):
        CodigoOptativo("INF0308", ["INF1416", "INF1416"])


def test_recusa_optativo_com_opcao_fora_do_formato():
    with pytest.raises(DadoCurricularInvalido, match="xx"):
        CodigoOptativo("INF0308", ["INF1416", "xx"])


def test_codigo_eletivo_guarda_tipo_e_total_de_creditos():
    codigo = CodigoEletivo("ELE0001", TipoEletiva.ORIENTACAO, 16)

    assert isinstance(codigo, CodigoCurricular)
    assert codigo.tipo_eletiva is TipoEletiva.ORIENTACAO
    assert codigo.creditos_minimos == 16


@pytest.mark.parametrize("creditos", [None, 0, -4])
def test_recusa_eletivo_sem_total_de_creditos_positivo(creditos):
    with pytest.raises(DadoCurricularInvalido, match="ELE0001"):
        CodigoEletivo("ELE0001", TipoEletiva.LIVRE, creditos)


def test_recusa_eletivo_sem_tipo_de_eletiva():
    with pytest.raises(DadoCurricularInvalido, match="ELE0001"):
        CodigoEletivo("ELE0001", None, 8)


def test_so_existem_eletivas_livre_e_orientacao():
    assert {t.name for t in TipoEletiva} == {"LIVRE", "ORIENTACAO"}


def test_faltam_12_apos_adicionar_4_creditos_a_grupo_de_16():
    grupo = CodigoEletivo("ELE0001", TipoEletiva.ORIENTACAO, 16)

    faltam = grupo.creditos_faltantes([Disciplina("INF1039", "X", 4)])

    assert faltam == 12


def test_nao_faltam_creditos_quando_a_soma_atinge_ou_passa_o_total():
    grupo = CodigoEletivo("ELE0001", TipoEletiva.ORIENTACAO, 16)
    quatro = [Disciplina(f"INF10{n}0", "X", 4) for n in range(4)]

    assert grupo.creditos_faltantes(quatro) == 0
    assert grupo.creditos_faltantes(
        quatro + [Disciplina("INF1099", "Y", 4)]) == 0


def test_creditos_ausentes_contam_zero_nos_creditos_faltantes():
    grupo = CodigoEletivo("ELE0001", TipoEletiva.LIVRE, 8)

    assert grupo.creditos_faltantes(
        [Disciplina("INF0308", "X", None)]) == 8
    assert grupo.creditos_faltantes([]) == 8


def test_codigo_curricular_e_imutavel():
    codigo = CodigoNormal("INF1007", "INF1007")

    with pytest.raises(dataclasses.FrozenInstanceError):
        codigo.codigo = "INF9999"


def test_tipos_de_codigo_nao_carregam_dados_de_outro_tipo():
    campos = {t: {f.name for f in dataclasses.fields(t)}
              for t in (CodigoNormal, CodigoOptativo, CodigoEletivo)}

    assert "tipo_eletiva" not in campos[CodigoNormal] | campos[CodigoOptativo]
    assert "opcoes" not in campos[CodigoNormal] | campos[CodigoEletivo]
    assert "codigo_disciplina" not in (
        campos[CodigoOptativo] | campos[CodigoEletivo])


def test_so_o_codigo_normal_nao_pode_se_repetir_na_grade():
    assert CodigoNormal.pode_repetir is False
    assert CodigoOptativo.pode_repetir is True
    assert CodigoEletivo.pode_repetir is True


def test_cada_tipo_de_codigo_informa_o_seu_tipo():
    from domain.codigo_curricular import TipoDeCodigo
    assert CodigoNormal.tipo is TipoDeCodigo.NORMAL
    assert CodigoOptativo.tipo is TipoDeCodigo.OPTATIVO
    assert CodigoEletivo.tipo is TipoDeCodigo.ELETIVO
