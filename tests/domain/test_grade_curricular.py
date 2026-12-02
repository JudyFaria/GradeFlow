"""Grade curricular: períodos e agregado (spec 005, CA16 a CA19)."""
import pytest

from domain.codigo_curricular import (
    CodigoEletivo,
    CodigoNormal,
    CodigoOptativo,
    TipoEletiva,
)
from domain.erros import DadoCurricularInvalido
from domain.grade_curricular import (
    LIMITE_DE_CREDITOS_POR_PERIODO,
    GradeCurricular,
    Periodo,
)


def _normal(codigo="INF1007"):
    return CodigoNormal(codigo, codigo)


def test_periodo_sem_limite_informado_usa_30():
    periodo = Periodo(1, [_normal()])

    assert LIMITE_DE_CREDITOS_POR_PERIODO == 30
    assert periodo.creditos_maximos == 30


@pytest.mark.parametrize("numero", [0, -1])
def test_recusa_periodo_com_numero_menor_que_1(numero):
    with pytest.raises(DadoCurricularInvalido):
        Periodo(numero, [_normal()])


@pytest.mark.parametrize("limite", [0, 29, 31, -30])
def test_recusa_periodo_com_limite_diferente_de_30(limite):
    with pytest.raises(DadoCurricularInvalido, match="30"):
        Periodo(1, [_normal()], creditos_maximos=limite)


def test_recusa_periodo_sem_codigos():
    with pytest.raises(DadoCurricularInvalido, match="1"):
        Periodo(1, [])


def test_recusa_periodo_com_codigo_repetido():
    with pytest.raises(DadoCurricularInvalido, match="INF1007"):
        Periodo(1, [_normal(), _normal()])


def test_grade_guarda_os_periodos_em_ordem_de_numero():
    grade = GradeCurricular("CC", 2024, [
        Periodo(2, [_normal("INF1008")]),
        Periodo(1, [_normal("INF1007")])])

    assert [p.numero for p in grade.periodos] == [1, 2]
    assert grade.codigo_curso == "CC"
    assert grade.ano_vigencia == 2024


def test_recusa_grade_sem_periodos():
    with pytest.raises(DadoCurricularInvalido):
        GradeCurricular("CC", 2024, [])


def test_recusa_grade_com_numero_de_periodo_repetido():
    with pytest.raises(DadoCurricularInvalido, match="período 1"):
        GradeCurricular("CC", 2024, [
            Periodo(1, [_normal("INF1007")]),
            Periodo(1, [_normal("INF1008")])])


def test_recusa_codigo_normal_em_mais_de_um_periodo():
    with pytest.raises(DadoCurricularInvalido, match="INF1007"):
        GradeCurricular("CC", 2024, [
            Periodo(1, [_normal("INF1007")]),
            Periodo(2, [_normal("INF1007")])])


def test_aceita_optativo_e_eletivo_repetidos_em_periodos_diferentes():
    """Cada ocorrência é uma posição (ex.: ELO0900 nos períodos 6 e 8)."""
    eletivo = CodigoEletivo("ELO0900", TipoEletiva.ORIENTACAO, 4)
    optativo = CodigoOptativo("EXT0100", ["EXT1100"], creditos=4)

    grade = GradeCurricular("CC", 2024, [
        Periodo(6, [eletivo, optativo]), Periodo(8, [eletivo, optativo])])

    assert [len(p.codigos) for p in grade.periodos] == [2, 2]


def test_aceita_optativo_e_eletivo_repetidos_no_mesmo_periodo():
    eletivo = CodigoEletivo("ELL0900", TipoEletiva.LIVRE, 4)
    optativo = CodigoOptativo("EXT0100", ["EXT1100"], creditos=4)

    periodo = Periodo(8, [eletivo, eletivo, optativo, optativo])

    assert len(periodo.codigos) == 4


class _NormalRepetivel(CodigoNormal):
    pode_repetir = True


def test_periodo_e_grade_perguntam_ao_codigo_se_ele_pode_se_repetir():
    """A regra de repetição é do código, não de quem o contém."""
    repetivel = _NormalRepetivel("INF1007", "INF1007")

    periodo = Periodo(1, [repetivel, repetivel])
    grade = GradeCurricular("CC", 2024, [
        Periodo(1, [repetivel]), Periodo(2, [repetivel])])

    assert len(periodo.codigos) == 2
    assert len(grade.periodos) == 2
