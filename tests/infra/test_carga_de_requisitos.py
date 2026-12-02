"""Carga de pré e co-requisitos e de STATUS, com banco (tickets 09 e 10).

RN-03, RN-04, RF-20, RF-44, RF-47, RNF-16, RNF-17.
"""
import json

import psycopg
import pytest

from infra import carregar, gravacao_do_catalogo
from infra.carregar import ErroDeCarga
from tests.banco_de_teste import precisa_de_banco

TABELAS = ("grupo_prerequisito", "grupo_prerequisito_item",
           "disciplina_corequisito", "status")


def _disc(pre=(), co=()):
    return {"nome": "Disciplina", "ementa": None,
            "pre_requisitos": [list(g) for g in pre],
            "co_requisitos": list(co), "grupo_disciplinas": [],
            "creditos": 4}


def _escrever(diretorio, catalogo, siglas=None):
    (diretorio / "grades").mkdir(parents=True, exist_ok=True)
    (diretorio / "catalogo.json").write_text(
        json.dumps(catalogo), encoding="utf-8")
    (diretorio / "grades" / "cc.json").write_text(json.dumps({
        "vigencia": 2026, "periodos": {"AAA0001": 1}}), encoding="utf-8")
    if siglas is not None:
        (diretorio / "siglas.json").write_text(
            json.dumps(siglas), encoding="utf-8")
    return diretorio


def _catalogo(**extra):
    base = {"AAA0001": _disc(), "AAA0002": _disc(), "AAA0003": _disc()}
    base.update(extra)
    return base


def _consulta(conexao, sql):
    return conexao.execute(sql).fetchall()


def _foto(conexao):
    return {t: sorted(r[0] for r in conexao.execute(
        f"select to_jsonb(t)::text from {t} t").fetchall()) for t in TABELAS}


def _grupos(conexao, codigo):
    return conexao.execute(
        "select g.id, g.ordem, i.ordem, i.tipo, i.codigo, i.texto, "
        "i.id_disciplina is not null from grupo_prerequisito g "
        "join disciplina d on d.id = g.id_disciplina "
        "join grupo_prerequisito_item i on i.id_grupo = g.id "
        "where d.codigo = %s order by g.ordem, i.ordem",
        (codigo,)).fetchall()


@precisa_de_banco
def test_grupos_e_itens_gravados_na_ordem_coletada(banco, tmp_path):
    catalogo = _catalogo(AAA0004=_disc(pre=[["AAA0001"], ["AAA0002"]]))
    carregar.carregar(banco, _escrever(tmp_path, catalogo))

    linhas = _grupos(banco, "AAA0004")

    assert [(g, i, c) for _, g, i, _, c, _, _ in linhas] == [
        (1, 1, "AAA0001"), (2, 1, "AAA0002")]


@precisa_de_banco
def test_itens_que_nao_sao_codigo_guardam_tipo_e_texto_original(
        banco, tmp_path):
    catalogo = _catalogo(AAA0004=_disc(pre=[
        ["AAA0001", "118 créditos"], ["MATEMÁTICA (nivel 2)"],
        ["120 créditose PORTUGUÊS (nivel 3)"]]))
    carregar.carregar(banco, _escrever(tmp_path, catalogo))

    assert [(t, c, x, ref) for _, _, _, t, c, x, ref
            in _grupos(banco, "AAA0004")] == [
        ("disciplina", "AAA0001", None, True),
        ("creditos_minimos", None, "118 créditos", False),
        ("nivel", None, "MATEMÁTICA (nivel 2)", False),
        ("texto", None, "120 créditose PORTUGUÊS (nivel 3)", False)]


@precisa_de_banco
def test_item_cujo_codigo_nao_existe_fica_sem_referencia_e_entra_no_relatorio(
        banco, tmp_path):
    catalogo = _catalogo(AAA0004=_disc(pre=[["ZZZ0001"]]))

    relatorio = carregar.carregar(banco, _escrever(tmp_path, catalogo))

    assert [(t, c, ref) for _, _, _, t, c, _, ref
            in _grupos(banco, "AAA0004")] == [("disciplina", "ZZZ0001", False)]
    assert "AAA0004: ZZZ0001" in relatorio.texto()


@precisa_de_banco
def test_corequisito_e_simetrico_gravado_uma_vez_e_fora_do_catalogo_nao_grava(
        banco, tmp_path):
    catalogo = _catalogo(
        AAA0004=_disc(co=["AAA0001", "AAA0001", "ZZZ0001"]),
        AAA0001=_disc(co=["AAA0004"]))

    relatorio = carregar.carregar(banco, _escrever(tmp_path, catalogo))

    assert _consulta(
        banco, "select a.codigo, b.codigo from disciplina_corequisito c "
               "join disciplina a on a.id = c.id_disciplina_menor "
               "join disciplina b on b.id = c.id_disciplina_maior") == [
        ("AAA0001", "AAA0004")]
    assert relatorio.pares_de_corequisito == 1
    texto = relatorio.texto()
    assert "AAA0004: ZZZ0001" in texto and "AAA0004: AAA0001" in texto


@precisa_de_banco
def test_id_do_grupo_so_muda_quando_o_conteudo_do_grupo_muda(banco, tmp_path):
    catalogo = _catalogo(AAA0004=_disc(pre=[["AAA0001"], ["AAA0002"]]))
    carregar.carregar(banco, _escrever(tmp_path, catalogo))
    antes = {g: i for i, g, *_ in _grupos(banco, "AAA0004")}

    catalogo["AAA0004"] = _disc(pre=[["AAA0001"], ["AAA0003"]])
    carregar.carregar(banco, _escrever(tmp_path, catalogo))
    depois = {g: i for i, g, *_ in _grupos(banco, "AAA0004")}

    assert depois[1] == antes[1]
    assert depois[2] != antes[2]
    assert [c for *_, c, _, _ in _grupos(banco, "AAA0004")] == [
        "AAA0001", "AAA0003"]


@precisa_de_banco
def test_grupo_que_saiu_do_arquivo_e_apagado(banco, tmp_path):
    catalogo = _catalogo(AAA0004=_disc(pre=[["AAA0001"], ["AAA0002"]]))
    carregar.carregar(banco, _escrever(tmp_path, catalogo))

    catalogo["AAA0004"] = _disc(pre=[["AAA0001"]])
    carregar.carregar(banco, _escrever(tmp_path, catalogo))

    assert len(_grupos(banco, "AAA0004")) == 1


@precisa_de_banco
def test_disciplina_coletada_depois_passa_a_ser_referenciada(banco, tmp_path):
    catalogo = _catalogo(AAA0004=_disc(pre=[["QQQ0001"]]))
    carregar.carregar(banco, _escrever(tmp_path, catalogo))
    antes = _grupos(banco, "AAA0004")
    assert antes[0][6] is False

    catalogo["QQQ0001"] = _disc()
    carregar.carregar(banco, _escrever(tmp_path, catalogo))

    depois = _grupos(banco, "AAA0004")
    assert depois[0][6] is True and depois[0][4] == "QQQ0001"
    assert _consulta(
        banco, "select d.codigo from grupo_prerequisito_item i "
               "join disciplina d on d.id = i.id_disciplina") == [
        ("QQQ0001",)]


@precisa_de_banco
def test_repetir_a_carga_nao_altera_nenhuma_linha(banco, tmp_path):
    catalogo = _catalogo(
        AAA0004=_disc(pre=[["AAA0001", "118 créditos"], ["ZZZ0001"]],
                      co=["AAA0002"]))
    diretorio = _escrever(tmp_path, catalogo, siglas=[
        {"nivel": "Graduação", "lista": "Situação em disciplina",
         "sigla": "EA", "descricao": "em andamento"}])
    carregar.carregar(banco, diretorio)
    foto = _foto(banco)

    relatorio = carregar.carregar(banco, diretorio)

    assert _foto(banco) == foto
    assert relatorio.siglas_gravadas == 0


@precisa_de_banco
def test_erro_depois_dos_requisitos_desfaz_a_carga_inteira(
        banco, tmp_path, monkeypatch):
    catalogo = _catalogo(AAA0004=_disc(pre=[["AAA0001"]], co=["AAA0002"]))
    dados = carregar.ler_dados(_escrever(tmp_path, catalogo, siglas=[]))

    def falha(*_):
        raise RuntimeError("falha no meio")
    monkeypatch.setattr(gravacao_do_catalogo, "gravar_status", falha)

    with pytest.raises(ErroDeCarga):
        carregar.gravar_carga(banco, dados)

    assert _consulta(banco, "select count(*) from disciplina") == [(0,)]
    assert _foto(banco) == {t: [] for t in TABELAS}


def test_disciplina_que_cita_a_si_mesma_nao_chega_ao_banco(tmp_path):
    catalogo = _catalogo(AAA0004=_disc(pre=[["AAA0004"]]))

    with pytest.raises(ErroDeCarga, match="AAA0004"):
        carregar.ler_dados(_escrever(tmp_path, catalogo))


# STATUS (ticket 10; RF-44, RF-47)
SIGLAS = [
    {"nivel": "Graduação", "lista": "Situação em disciplina",
     "sigla": "EA", "descricao": "em andamento"},
    {"nivel": "Graduação", "lista": "Situação em disciplina",
     "sigla": "AP", "descricao": "aprovado"},
    {"nivel": "Graduação", "lista": "Tipo de matrícula",
     "sigla": "ZZ", "descricao": "não é situação"}]


@precisa_de_banco
def test_grava_so_a_situacao_em_disciplina_da_graduacao(banco, tmp_path):
    relatorio = carregar.carregar(
        banco, _escrever(tmp_path, _catalogo(), siglas=SIGLAS))

    assert _consulta(banco, "select sigla, descricao from status "
                            "order by 1") == [
        ("AP", "aprovado"), ("EA", "em andamento")]
    assert relatorio.siglas_gravadas == 2
    assert "Siglas de status gravadas ou atualizadas: 2" in relatorio.texto()


@precisa_de_banco
def test_sigla_com_descricao_nova_atualiza_e_conta_so_a_alterada(
        banco, tmp_path):
    carregar.carregar(banco, _escrever(tmp_path, _catalogo(), siglas=SIGLAS))
    novas = [dict(SIGLAS[0], descricao="cursando"), SIGLAS[1], SIGLAS[2]]

    relatorio = carregar.carregar(
        banco, _escrever(tmp_path, _catalogo(), siglas=novas))

    assert _consulta(banco, "select descricao from status "
                            "where sigla = 'EA'") == [("cursando",)]
    assert relatorio.siglas_gravadas == 1


@precisa_de_banco
def test_sem_arquivo_de_siglas_nao_toca_em_status_e_avisa(banco, tmp_path):
    banco.execute("insert into status values ('XX', 'antiga')")

    relatorio = carregar.carregar(banco, _escrever(tmp_path, _catalogo()))

    assert _consulta(banco, "select sigla from status") == [("XX",)]
    assert "Arquivo de siglas ausente" in relatorio.texto()


def _matricular(conexao, sigla):
    aluno = conexao.execute(
        "insert into aluno (email, usuario, senha_hash) "
        "values (%s, %s, 'h') returning id",
        (f"{sigla}@x.com", sigla)).fetchone()[0]
    disciplina = conexao.execute(
        "select id from disciplina where codigo = 'AAA0001'").fetchone()[0]
    turma = conexao.execute(
        "insert into turma (id_disciplina, codigo, ano, semestre, "
        "capacidade) values (%s, %s, 2026, 2, 40) returning id",
        (disciplina, f"T{sigla}"[:3])).fetchone()[0]
    conexao.execute(
        "insert into aluno_turma (id_aluno, id_turma, sigla_status) "
        "values (%s, %s, %s)", (aluno, turma, sigla))


@precisa_de_banco
def test_depois_da_carga_matricula_ea_e_aceita_e_sigla_inexistente_recusada(
        banco, tmp_path):
    carregar.carregar(banco, _escrever(tmp_path, _catalogo(), siglas=SIGLAS))

    _matricular(banco, "EA")
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        _matricular(banco, "INEXISTENTE")


@precisa_de_banco
def test_dados_reais_gravam_as_18_siglas_e_os_requisitos_de_inf1039(banco):
    relatorio = carregar.carregar(banco, carregar.DIRETORIO_DADOS)

    assert relatorio.siglas_gravadas == 18
    assert _consulta(banco, "select count(*) from status") == [(18,)]
    assert [(g, c) for _, g, _, _, c, _, _ in _grupos(banco, "INF1039")] == [
        (1, "CTC4002"), (2, "INF1025")]
