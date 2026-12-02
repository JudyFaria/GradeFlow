"""Leitura dos pré e co-requisitos do catálogo, sem banco (ticket 09).

RN-03, RN-04, RF-20, RNF-17.
"""
import json

import pytest

from domain.erros import ErroDeDominio
from domain.prerequisito import (
    ItemDisciplina,
    ItemInformativo,
    TipoItemInformativo,
)
from infra import carregar, leitura_do_catalogo
from infra.carregar import ErroDeCarga


def _disc(pre=(), co=(), nome="Disciplina"):
    return {"nome": nome, "ementa": None,
            "pre_requisitos": [list(g) for g in pre],
            "co_requisitos": list(co), "grupo_disciplinas": [],
            "creditos": 4}


def _dados(tmp_path, catalogo, siglas=None):
    (tmp_path / "grades").mkdir()
    (tmp_path / "catalogo.json").write_text(
        json.dumps(catalogo), encoding="utf-8")
    if siglas is not None:
        (tmp_path / "siglas.json").write_text(
            json.dumps(siglas), encoding="utf-8")
    return tmp_path


def _lida(dados, codigo):
    return next(d.disciplina for d in dados.disciplinas
                if d.disciplina.codigo == codigo)


def test_grupos_e_itens_seguem_a_ordem_coletada(tmp_path):
    catalogo = {
        "AAA0001": _disc(), "AAA0002": _disc(),
        "AAA0003": _disc(pre=[["AAA0001"], ["AAA0002", "AAA0001"]])}

    disciplina = _lida(
        leitura_do_catalogo.ler(_dados(tmp_path, catalogo)), "AAA0003")

    assert [[str(i.codigo) for i in g.itens]
            for g in disciplina.grupos_prerequisito] == [
        ["AAA0001"], ["AAA0002", "AAA0001"]]


def test_itens_que_nao_sao_codigo_ganham_tipo_e_vao_para_o_relatorio(
        tmp_path):
    catalogo = {"AAA0001": _disc(), "AAA0002": _disc(pre=[
        ["AAA0001", "118 créditos"], ["CTC (nivel 2)"],
        ["120 créditose PORTUGUÊS (nivel 3)"]])}

    dados = leitura_do_catalogo.ler(_dados(tmp_path, catalogo))

    grupos = _lida(dados, "AAA0002").grupos_prerequisito
    assert grupos[0].itens == (
        ItemDisciplina("AAA0001"),
        ItemInformativo(TipoItemInformativo.CREDITOS_MINIMOS, "118 créditos"))
    assert [(x.tipo, x.texto)
            for x in dados.anomalias.requisitos.itens_nao_disciplina] == [
        ("creditos_minimos", "118 créditos"), ("nivel", "CTC (nivel 2)"),
        ("texto", "120 créditose PORTUGUÊS (nivel 3)")]


def test_prerequisito_ausente_do_catalogo_entra_no_relatorio_uma_vez(
        tmp_path):
    catalogo = {"AAA0001": _disc(pre=[["ZZZ0001"], ["ZZZ0001", "AAA0002"]]),
                "AAA0002": _disc()}

    dados = leitura_do_catalogo.ler(_dados(tmp_path, catalogo))

    assert [(x.disciplina, x.codigo) for x in
            dados.anomalias.requisitos.prerequisitos_fora_do_catalogo] == [
        ("AAA0001", "ZZZ0001")]


def test_corequisito_repetido_e_fora_do_catalogo_entram_no_relatorio(
        tmp_path):
    catalogo = {"AAA0001": _disc(co=["AAA0002", "AAA0002", "ZZZ0001"]),
                "AAA0002": _disc()}

    dados = leitura_do_catalogo.ler(_dados(tmp_path, catalogo))

    r = dados.anomalias.requisitos
    assert [(x.disciplina, x.codigo) for x in r.corequisitos_repetidos] == [
        ("AAA0001", "AAA0002")]
    assert [(x.disciplina, x.codigo)
            for x in r.corequisitos_fora_do_catalogo] == [
        ("AAA0001", "ZZZ0001")]


@pytest.mark.parametrize("campo", ["pre", "co"])
def test_disciplina_que_cita_a_si_mesma_interrompe_a_carga(tmp_path, campo):
    catalogo = {"AAA0001": _disc(**{campo: [["AAA0001"]] if campo == "pre"
                                    else ["AAA0001"]})}

    with pytest.raises(ErroDeDominio, match="AAA0001"):
        leitura_do_catalogo.ler(_dados(tmp_path, catalogo))
    with pytest.raises(ErroDeCarga, match="nada foi gravado"):
        carregar.ler_dados(tmp_path)


def test_so_as_siglas_de_situacao_em_disciplina_da_graduacao(tmp_path):
    siglas = [
        {"nivel": "Graduação", "lista": "Situação em disciplina",
         "sigla": "EA", "descricao": "em andamento"},
        {"nivel": "Pós-graduação", "lista": "Situação em disciplina",
         "sigla": "XX", "descricao": "outra"},
        {"nivel": "Graduação", "lista": "Tipo de matrícula",
         "sigla": "YY", "descricao": "outra"}]

    dados = leitura_do_catalogo.ler(_dados(tmp_path, {}, siglas))

    assert [(s.sigla, s.descricao) for s in dados.siglas] == [
        ("EA", "em andamento")]


def test_sem_arquivo_de_siglas_a_leitura_devolve_none(tmp_path):
    assert leitura_do_catalogo.ler(_dados(tmp_path, {})).siglas is None
