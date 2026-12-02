"""Disciplina do catálogo (spec 005, CA1 a CA11)."""
import dataclasses

import pytest

from domain.codigo_academico import CodigoAcademico
from domain.disciplina import Disciplina
from domain.erros import DadoCurricularInvalido
from domain.prerequisito import GrupoPrerequisito, ItemDisciplina


def _grupo(*codigos):
    return GrupoPrerequisito(tuple(ItemDisciplina(c) for c in codigos))


def test_guarda_os_dados_como_informados_sem_normalizar_o_nome():
    disciplina = Disciplina("INF1039", "PROJETOS: aplica INTERATIVAS", 4)

    assert disciplina.codigo == "INF1039"
    assert isinstance(disciplina.codigo, CodigoAcademico)
    assert disciplina.nome == "PROJETOS: aplica INTERATIVAS"
    assert disciplina.creditos == 4


@pytest.mark.parametrize("codigo", ["inf1039", "INF139", "INF10390", ""])
def test_recusa_codigo_fora_do_formato_mostrando_o_recebido(codigo):
    with pytest.raises(DadoCurricularInvalido) as erro:
        Disciplina(codigo, "Nome", 4)

    assert repr(codigo) in str(erro.value)
    assert "AAA9999" in str(erro.value)


@pytest.mark.parametrize("nome", ["", "   "])
def test_recusa_nome_vazio_indicando_o_codigo(nome):
    with pytest.raises(DadoCurricularInvalido, match="INF1039"):
        Disciplina("INF1039", nome, 4)


def test_creditos_ausentes_contam_zero_mas_continuam_distinguiveis():
    sem_creditos = Disciplina("INF0308", "Optativa", None)
    zero_creditos = Disciplina("INF0309", "Zero", 0)

    assert sem_creditos.creditos is None
    assert sem_creditos.creditos_contabilizados == 0
    assert zero_creditos.creditos == 0
    assert zero_creditos.creditos_contabilizados == 0


def test_recusa_creditos_negativos():
    with pytest.raises(DadoCurricularInvalido, match="INF1039"):
        Disciplina("INF1039", "Nome", -1)


def test_grupos_de_prerequisito_mantem_a_ordem_e_sao_alternativas():
    disciplina = Disciplina(
        "INF1039", "PROJETOS", 4,
        grupos_prerequisito=[_grupo("CTC4002"), _grupo("INF1025")])

    codigos = [[i.codigo for i in g.itens]
               for g in disciplina.grupos_prerequisito]
    assert codigos == [["CTC4002"], ["INF1025"]]


def test_aceita_prerequisito_de_disciplina_inexistente_no_catalogo():
    disciplina = Disciplina("INF1039", "Nome", 4,
                            grupos_prerequisito=[_grupo("ZZZ9999")])

    assert disciplina.grupos_prerequisito[0].itens[0].codigo == "ZZZ9999"


def test_corequisitos_repetidos_aparecem_uma_vez_na_ordem_da_primeira():
    disciplina = Disciplina(
        "INF1039", "Nome", 4,
        co_requisitos=["INF1007", "INF1403", "INF1037", "INF1403"])

    assert disciplina.co_requisitos == ("INF1007", "INF1403", "INF1037")


def test_recusa_disciplina_como_o_proprio_prerequisito():
    with pytest.raises(DadoCurricularInvalido, match="INF1039"):
        Disciplina("INF1039", "Nome", 4,
                   grupos_prerequisito=[_grupo("INF1007", "INF1039")])


def test_recusa_disciplina_como_o_proprio_corequisito():
    with pytest.raises(DadoCurricularInvalido, match="INF1039"):
        Disciplina("INF1039", "Nome", 4, co_requisitos=["INF1039"])


def test_recusa_corequisito_fora_do_formato():
    with pytest.raises(DadoCurricularInvalido, match="inf1403"):
        Disciplina("INF1039", "Nome", 4, co_requisitos=["inf1403"])


def test_disciplina_e_imutavel():
    disciplina = Disciplina("INF1039", "Nome", 4)

    with pytest.raises(dataclasses.FrozenInstanceError):
        disciplina.creditos = 6
