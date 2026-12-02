"""Código acadêmico `AAA9999` (spec 005, CA2, R1)."""
import pytest

from domain.codigo_academico import CodigoAcademico
from domain.erros import DadoCurricularInvalido


def test_aceita_tres_letras_maiusculas_e_quatro_digitos():
    assert CodigoAcademico("INF1039") == "INF1039"


@pytest.mark.parametrize("valor", [
    "inf1039", "INF139", "INF10390", "", "IN1039", "INF103A",
    "INF1039\n", "INF١٠٣٩", None, 1039])
def test_recusa_formato_invalido_mostrando_o_recebido_e_o_esperado(valor):
    with pytest.raises(DadoCurricularInvalido) as erro:
        CodigoAcademico(valor)

    assert repr(valor) in str(erro.value)
    assert "AAA9999" in str(erro.value)


def test_mensagem_traz_o_contexto_informado():
    with pytest.raises(DadoCurricularInvalido, match="Disciplina INF1039"):
        CodigoAcademico("x", "Disciplina INF1039")


def test_compara_e_indexa_como_texto():
    assert {CodigoAcademico("INF1039"): 1}["INF1039"] == 1
    assert CodigoAcademico("INF1039") == CodigoAcademico("INF1039")
