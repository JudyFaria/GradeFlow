"""Texto do relatório da carga (spec 006, ticket 08): sem banco."""
from collections import Counter

import pytest

from domain.codigo_curricular import TipoDeCodigo
from domain.montagem_da_grade import (
    AnomaliasDaGrade,
    CodigoDoCurso,
    OpcaoForaDoCatalogo,
)
from infra.gravacao_do_catalogo import GRAVADORES
from infra.leitura_do_catalogo import Anomalias
from infra.relatorio_da_carga import RelatorioDaCarga


def test_relatorio_sem_anomalias_traz_so_as_contagens():
    relatorio = RelatorioDaCarga(
        Anomalias(), cursos=2, grades=3, disciplinas=10,
        codigos_por_tipo=Counter({TipoDeCodigo.NORMAL: 7,
                                  TipoDeCodigo.ELETIVO: 2}))

    assert relatorio.texto().splitlines() == [
        "Carga do catálogo concluída.", "Cursos: 2", "Grades: 3",
        "Disciplinas: 10", "Códigos do tipo normal: 7",
        "Códigos do tipo optativo: 0", "Códigos do tipo eletivo: 2"]


def test_o_relatorio_conta_todo_tipo_de_codigo_sem_tabela_propria():
    """O rótulo vem do próprio tipo: tipo novo aparece sem mexer aqui."""
    linhas = RelatorioDaCarga(Anomalias()).texto().splitlines()

    for tipo in TipoDeCodigo:
        assert f"Códigos do tipo {tipo.value}: 0" in linhas


def test_todo_tipo_de_codigo_tem_gravador():
    """Tipo novo sem gravador falha aqui, não no meio de uma carga."""
    assert set(GRAVADORES) == set(TipoDeCodigo)


ANOMALIAS = Anomalias(
    da_montagem=AnomaliasDaGrade(
        codigos_fora_do_catalogo=[CodigoDoCurso("cc", "INF0308")],
        opcoes_fora_do_catalogo=[OpcaoForaDoCatalogo("EXT0100", "ARQ1505")],
        optativos_sem_opcoes=[CodigoDoCurso("eng", "ENG0382")],
        eletivos_sem_creditos=[CodigoDoCurso("eco", "ELL0900")]),
    cursos_sem_nome=["eng_quimica"],
    disciplinas_sem_nome=["ENG0999"])


@pytest.mark.parametrize("linha", [
    "Cursos sem nome conhecido (usado o identificador formatado):",
    "  - eng_quimica",
    "Disciplinas sem nome no catálogo nem na grade (usado o código):",
    "  - ENG0999",
    "Códigos da grade sem dados no catálogo (ficaram fora da grade):",
    "  - cc: INF0308",
    "Opções de optativa sem dados no catálogo (ficaram fora):",
    "  - EXT0100: ARQ1505",
    "Optativos sem opções coletadas (gravados com o conjunto vazio):",
    "  - eng: ENG0382",
    "Eletivos sem créditos na grade (ficaram fora; recolete a grade do "
    "curso e carregue de novo):",
    "  - eco: ELL0900"])
def test_relatorio_lista_cada_anomalia_com_o_codigo_envolvido(linha):
    assert linha in RelatorioDaCarga(ANOMALIAS).texto().splitlines()
