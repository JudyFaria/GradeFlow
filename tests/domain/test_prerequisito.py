"""Pré-requisitos: itens e grupos (spec 005, CA6 a CA8)."""
import dataclasses

import pytest

from domain.erros import DadoCurricularInvalido
from domain.prerequisito import (
    GrupoPrerequisito,
    ItemDisciplina,
    ItemInformativo,
    TipoItemInformativo,
)


def test_item_de_disciplina_bloqueia():
    assert ItemDisciplina("INF1007").bloqueia is True


@pytest.mark.parametrize("tipo, texto", [
    (TipoItemInformativo.CREDITOS_MINIMOS, "118 créditos"),
    (TipoItemInformativo.NIVEL, "PORTUGUÊS (nivel 3)"),
    (TipoItemInformativo.TEXTO, "autorização do coordenador")])
def test_item_informativo_so_e_exibido_e_nunca_bloqueia(tipo, texto):
    item = ItemInformativo(tipo, texto)

    assert item.bloqueia is False
    assert item.texto == texto


def test_recusa_item_de_disciplina_com_codigo_fora_do_formato():
    with pytest.raises(DadoCurricularInvalido, match="118 créditos"):
        ItemDisciplina("118 créditos")


@pytest.mark.parametrize("texto", [None, "", "  "])
def test_recusa_item_informativo_sem_texto(texto):
    with pytest.raises(DadoCurricularInvalido, match="nivel"):
        ItemInformativo(TipoItemInformativo.NIVEL, texto)


def test_recusa_item_informativo_sem_tipo_valido():
    with pytest.raises(DadoCurricularInvalido):
        ItemInformativo("nivel", "PORTUGUÊS (nivel 3)")


def test_itens_de_um_grupo_sao_exigidos_juntos_e_mantem_a_ordem():
    grupo = GrupoPrerequisito([ItemDisciplina("INF1007"),
                               ItemDisciplina("MAT1200")])

    assert [i.codigo for i in grupo.itens] == ["INF1007", "MAT1200"]


def test_recusa_grupo_sem_itens():
    with pytest.raises(DadoCurricularInvalido, match="sem itens"):
        GrupoPrerequisito(())


def test_itens_sao_imutaveis():
    item = ItemDisciplina("INF1007")

    with pytest.raises(dataclasses.FrozenInstanceError):
        item.codigo = "INF1008"
