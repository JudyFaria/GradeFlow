"""Montagem da grade a partir das linhas e do catálogo (spec 006, 08 e 12).

RN-02, RN-05, RN-15: o que fica dentro e fora da grade, e com que dados.
"""
import pytest

from domain.codigo_curricular import (
    CodigoEletivo,
    CodigoNormal,
    CodigoOptativo,
    TipoEletiva,
)
from domain.erros import DadoCurricularInvalido
from domain.linha_da_grade import EntradaDoCatalogo, LinhaDaGrade
from domain.montagem_da_grade import (
    CodigoDoCurso,
    OpcaoForaDoCatalogo,
    montar_grade,
)


def _catalogo(**entradas):
    return dict(entradas)


def _montar(linhas, catalogo):
    return montar_grade("cc", 2023, linhas, catalogo)


def _codigos(montada, periodo):
    return [c for p in montada.grade.periodos if p.numero == periodo
            for c in p.codigos]


def test_codigo_sem_dados_no_catalogo_fica_fora_e_e_reportado():
    catalogo = _catalogo(INF1005=EntradaDoCatalogo("P1", 4, ()))
    linhas = [LinhaDaGrade(1, "INF1005", "P1", 4),
              LinhaDaGrade(1, "INF0308", "Optativa", 4)]

    montada = _montar(linhas, catalogo)

    assert [c.codigo for c in _codigos(montada, 1)] == ["INF1005"]
    assert montada.anomalias.codigos_fora_do_catalogo == [
        CodigoDoCurso("cc", "INF0308")]


def test_eletivo_nao_precisa_do_catalogo_e_usa_os_creditos_da_linha():
    montada = _montar([LinhaDaGrade(6, "ELO0900", "Eletivas", 8),
                       LinhaDaGrade(6, "INF1005", "P1", 4)],
                      _catalogo(INF1005=EntradaDoCatalogo("P1", 4, ())))

    eletivo = [c for c in _codigos(montada, 6)
               if isinstance(c, CodigoEletivo)][0]

    assert eletivo.tipo_eletiva is TipoEletiva.ORIENTACAO
    assert eletivo.creditos_minimos == 8


@pytest.mark.parametrize("creditos", [None, 0])
def test_eletivo_sem_creditos_na_linha_fica_fora_e_e_reportado(creditos):
    catalogo = _catalogo(INF1005=EntradaDoCatalogo("P1", 4, ()))
    linhas = [LinhaDaGrade(1, "INF1005", "P1", 4),
              LinhaDaGrade(3, "ELL0900", "Elet Livres", creditos)]

    montada = _montar(linhas, catalogo)

    assert [p.numero for p in montada.grade.periodos] == [1]
    assert montada.anomalias.eletivos_sem_creditos == [
        CodigoDoCurso("cc", "ELL0900")]


def test_normal_repetido_vale_o_menor_periodo():
    catalogo = _catalogo(INF1005=EntradaDoCatalogo("P1", 4, ()),
                         MAT1200=EntradaDoCatalogo("Cálculo", 4, ()))
    linhas = [LinhaDaGrade(3, "INF1005", "P1", 4),
              LinhaDaGrade(1, "INF1005", "P1", 4),
              LinhaDaGrade(3, "MAT1200", "Cálculo", 4)]

    montada = _montar(linhas, catalogo)

    assert [c.codigo for c in _codigos(montada, 1)] == ["INF1005"]
    assert [c.codigo for c in _codigos(montada, 3)] == ["MAT1200"]


def test_optativo_e_eletivo_repetidos_viram_uma_posicao_por_linha():
    catalogo = _catalogo(EXT0100=EntradaDoCatalogo(
        "Extensão", None, ("EXT1100",)), EXT1100=EntradaDoCatalogo(
        "Ext", 2, ()))
    linhas = [LinhaDaGrade(7, "EXT0100", "Ext", 4),
              LinhaDaGrade(8, "EXT0100", "Ext", 8),
              LinhaDaGrade(8, "ELL0900", "Elet", 4),
              LinhaDaGrade(8, "ELL0900", "Elet", 2)]

    montada = _montar(linhas, catalogo)

    assert [c.creditos for c in _codigos(montada, 8)
            if isinstance(c, CodigoOptativo)] == [8]
    assert len(_codigos(montada, 8)) == 3
    assert len(_codigos(montada, 7)) == 1


def test_optativo_usa_creditos_da_linha_e_na_falta_os_do_catalogo():
    catalogo = _catalogo(
        OPT0001=EntradaDoCatalogo("Optativas A", 6, ("BBB0001",)),
        BBB0001=EntradaDoCatalogo("B", 2, ()))

    com_linha = _montar([LinhaDaGrade(1, "OPT0001", "A", 4)], catalogo)
    sem_linha = _montar([LinhaDaGrade(1, "OPT0001", "A", None)], catalogo)

    assert _codigos(com_linha, 1)[0].creditos == 4
    assert _codigos(sem_linha, 1)[0].creditos == 6


def test_optativo_usa_o_nome_do_catalogo_e_na_falta_o_da_linha():
    catalogo = _catalogo(
        OPT0001=EntradaDoCatalogo("Do catálogo", None, ("BBB0001",)),
        OPT0002=EntradaDoCatalogo("", None, ("BBB0001",)),
        BBB0001=EntradaDoCatalogo("B", 2, ()))

    montada = _montar([LinhaDaGrade(1, "OPT0001", "Da linha", 4),
                       LinhaDaGrade(1, "OPT0002", "Da linha", 4)], catalogo)

    assert [c.nome for c in _codigos(montada, 1)] == [
        "Do catálogo", "Da linha"]


def test_opcao_fora_do_catalogo_fica_fora_do_conjunto_e_e_reportada():
    catalogo = _catalogo(
        EXT0100=EntradaDoCatalogo("Ext", None, ("EXT1100", "ARQ1505")),
        EXT1100=EntradaDoCatalogo("E", 2, ()))

    montada = _montar([LinhaDaGrade(7, "EXT0100", "Ext", 4)], catalogo)

    assert _codigos(montada, 7)[0].opcoes == ("EXT1100",)
    assert montada.anomalias.opcoes_fora_do_catalogo == [
        OpcaoForaDoCatalogo("EXT0100", "ARQ1505")]


def test_optativo_sem_opcoes_coletadas_e_aceito_e_reportado():
    catalogo = _catalogo(ENG0382=EntradaDoCatalogo(
        "Optativas de Programação Modular", None, ()))

    montada = _montar([LinhaDaGrade(5, "ENG0382", None, 4)], catalogo)

    assert isinstance(_codigos(montada, 5)[0], CodigoOptativo)
    assert montada.anomalias.optativos_sem_opcoes == [
        CodigoDoCurso("cc", "ENG0382")]


def test_codigo_normal_vira_codigo_normal_da_propria_disciplina():
    catalogo = _catalogo(INF1005=EntradaDoCatalogo("P1", 4, ()))

    montada = _montar([LinhaDaGrade(1, "INF1005", "P1", 4)], catalogo)

    assert isinstance(_codigos(montada, 1)[0], CodigoNormal)
    assert _codigos(montada, 1)[0].codigo_disciplina == "INF1005"


def test_dado_recusado_pelo_dominio_sobe_com_a_mensagem_dele():
    with pytest.raises(DadoCurricularInvalido, match="'abc'"):
        _montar([LinhaDaGrade(1, "abc", "X", 4)], {})


def test_nome_do_catalogo_so_com_espacos_vale_o_nome_da_linha():
    catalogo = _catalogo(
        OPT0001=EntradaDoCatalogo("   ", None, ("BBB0001",)),
        BBB0001=EntradaDoCatalogo("B", 2, ()))

    montada = _montar([LinhaDaGrade(1, "OPT0001", "Da linha", 4)], catalogo)

    assert _codigos(montada, 1)[0].nome == "Da linha"


def test_anomalias_de_varias_grades_se_acumulam():
    catalogo = _catalogo(INF1005=EntradaDoCatalogo("P1", 4, ()))
    primeira = montar_grade(
        "cc", 2023, [LinhaDaGrade(1, "INF1005", "P1", 4),
                     LinhaDaGrade(1, "XXX0001", "?", 4)], catalogo)
    segunda = montar_grade(
        "eco", 2023, [LinhaDaGrade(1, "INF1005", "P1", 4),
                      LinhaDaGrade(1, "YYY0001", "?", 4)], catalogo)

    total = primeira.anomalias.acrescentar(segunda.anomalias)

    assert total.codigos_fora_do_catalogo == [
        CodigoDoCurso("cc", "XXX0001"), CodigoDoCurso("eco", "YYY0001")]


def test_acrescentar_nao_altera_as_anomalias_originais():
    catalogo = _catalogo(INF1005=EntradaDoCatalogo("P1", 4, ()))
    primeira = montar_grade("cc", 2023, [
        LinhaDaGrade(1, "INF1005", "P1", 4),
        LinhaDaGrade(1, "XXX0001", "?", 4)], catalogo).anomalias
    segunda = montar_grade("eco", 2023, [
        LinhaDaGrade(1, "INF1005", "P1", 4),
        LinhaDaGrade(1, "YYY0001", "?", 4)], catalogo).anomalias

    primeira.acrescentar(segunda)

    assert primeira.codigos_fora_do_catalogo == [
        CodigoDoCurso("cc", "XXX0001")]
    assert segunda.codigos_fora_do_catalogo == [
        CodigoDoCurso("eco", "YYY0001")]
