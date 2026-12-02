"""Carga do catálogo, de ponta a ponta (spec 006, ticket 08).

Seams: `carregar.carregar` (função pública de entrada) e o comando
`python -m infra.carregar` como processo, contra o banco de teste.
RN-01, RN-02, RN-05, RF-03, RF-04, RF-06, RF-14, RNF-16, RNF-17.
"""
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from infra import carregar
from domain.codigo_curricular import TipoDeCodigo
from domain.disciplina import Disciplina
from infra.carregar import ErroDeCarga
from infra.leitura_do_catalogo import Anomalias, DadosLidos, DisciplinaLida
from tests.banco_de_teste import precisa_de_banco

RAIZ = Path(__file__).resolve().parents[2]
TABELAS_DO_CATALOGO = (
    "curso", "grade_curricular", "periodo", "disciplina", "codigo",
    "normal", "conjunto_optativas", "optativa_disciplina",
    "conjunto_eletivas", "eletiva_disciplina")


def _disc(nome, creditos=4, ementa=None, grupo=()):
    return {"nome": nome, "ementa": ementa, "pre_requisitos": [],
            "co_requisitos": [],
            "grupo_disciplinas": [{"codigo": c, "nome": c} for c in grupo],
            "creditos": creditos}


def _escrever(diretorio, catalogo, grades, cursos=None):
    diretorio = Path(diretorio)
    (diretorio / "grades").mkdir(parents=True, exist_ok=True)
    (diretorio / "catalogo.json").write_text(
        json.dumps(catalogo), encoding="utf-8")
    for curso, (vigencia, periodos) in grades.items():
        (diretorio / "grades" / f"{curso}.json").write_text(
            json.dumps({"curriculo": None, "vigencia": vigencia,
                        "coletado_em": "2026-11-12", "periodos": periodos}),
            encoding="utf-8")
    if cursos is not None:
        (diretorio / "cursos.json").write_text(
            json.dumps(cursos), encoding="utf-8")
    return diretorio


def _so_a_grade_de_cc(diretorio):
    (Path(diretorio) / "grades" / "eng_quimica.json").unlink()


def _com_linhas(diretorio, curso, linhas, vigencia=2026):
    """Reescreve a grade do curso com o formato de linhas da grade."""
    caminho = Path(diretorio) / "grades" / f"{curso}.json"
    arquivo = json.loads(caminho.read_text("utf-8"))
    arquivo["vigencia"] = vigencia
    arquivo["linhas"] = [
        {"periodo": p, "codigo": c, "nome": n, "creditos": cr}
        for p, c, n, cr in linhas]
    caminho.write_text(json.dumps(arquivo), encoding="utf-8")


@pytest.fixture
def dados(tmp_path):
    catalogo = {
        "AAA0001": _disc("Cálculo 1", 6, "Limites e derivadas."),
        "AAA0002": _disc("Cálculo 2", None),
        "AAA0003": _disc("Optativas de Humanas", None,
                         grupo=["BBB0002", "BBB0001"]),
        "BBB0001": _disc("Filosofia", 2),
        "BBB0002": _disc("História", 2),
        "CCC0001": _disc("Sem uso na grade", 3),
    }
    grades = {
        "ciencia_computacao": (2026, {
            "AAA0001": 1, "AAA0002": 2, "AAA0003": 2, "ZZZ9999": 3}),
        "eng_quimica": (2026, {"AAA0001": 1}),
    }
    cursos = {"ciencia_computacao": "Ciência da Computação"}
    return _escrever(tmp_path / "dados", catalogo, grades, cursos)


def _linhas(conexao, tabela):
    return sorted(
        linha[0] for linha in conexao.execute(
            f"select to_jsonb(t)::text from {tabela} t").fetchall())


def _foto(conexao):
    return {t: _linhas(conexao, t) for t in TABELAS_DO_CATALOGO}


def _consulta(conexao, sql):
    return conexao.execute(sql).fetchall()


@precisa_de_banco
def test_grava_cursos_com_nome_do_arquivo_ou_identificador_formatado(
        banco, dados):
    carregar.carregar(banco, dados)

    assert _consulta(banco, "select codigo, nome from curso order by 1") == [
        ("ciencia_computacao", "Ciência da Computação"),
        ("eng_quimica", "Eng Quimica")]


@precisa_de_banco
def test_grava_disciplinas_como_vieram_e_creditos_ausentes_como_nulos(
        banco, dados):
    carregar.carregar(banco, dados)

    assert _consulta(
        banco, "select codigo, nome, ementa, creditos from disciplina "
               "where codigo in ('AAA0001', 'AAA0002') order by 1") == [
        ("AAA0001", "Cálculo 1", "Limites e derivadas.", 6),
        ("AAA0002", "Cálculo 2", None, None)]
    assert _consulta(banco, "select count(*) from disciplina") == [(6,)]


@precisa_de_banco
def test_grava_uma_grade_por_vigencia_e_mantem_as_antigas(banco, dados):
    carregar.carregar(banco, dados)
    _escrever(dados, json.loads((dados / "catalogo.json").read_text("utf-8")),
              {"ciencia_computacao": (2027, {"AAA0001": 1})})

    carregar.carregar(banco, dados)

    assert _consulta(
        banco, "select c.codigo, g.ano_vigencia from grade_curricular g "
               "join curso c on c.id = g.id_curso order by 1, 2") == [
        ("ciencia_computacao", 2026), ("ciencia_computacao", 2027),
        ("eng_quimica", 2026)]


@precisa_de_banco
def test_grava_codigos_normais_e_optativos_sem_nenhum_eletivo(banco, dados):
    carregar.carregar(banco, dados)

    assert _consulta(
        banco, "select p.numero, k.codigo, k.tipo, k.nome, k.creditos "
               "from codigo k join periodo p on p.id = k.id_periodo "
               "join grade_curricular g on g.id = p.id_grade "
               "join curso c on c.id = g.id_curso "
               "where c.codigo = 'ciencia_computacao' order by 1, 2") == [
        (1, "AAA0001", "normal", None, None),
        (2, "AAA0002", "normal", None, None),
        (2, "AAA0003", "optativo", "Optativas de Humanas", None)]
    assert _consulta(
        banco, "select d.codigo from optativa_disciplina o "
               "join disciplina d on d.id = o.id_disciplina "
               "order by o.ordem") == [("BBB0002",), ("BBB0001",)]
    assert _consulta(banco, "select count(*) from conjunto_eletivas") == [
        (0,)]


@precisa_de_banco
def test_normal_aponta_para_a_disciplina_de_mesmo_codigo(banco, dados):
    carregar.carregar(banco, dados)

    assert _consulta(
        banco, "select count(*) from normal n "
               "join codigo k on k.id = n.id_codigo "
               "join disciplina d on d.id = n.id_disciplina "
               "where k.codigo <> d.codigo") == [(0,)]


@precisa_de_banco
def test_codigo_da_grade_sem_dados_no_catalogo_fica_fora_e_entra_no_relatorio(
        banco, dados):
    relatorio = carregar.carregar(banco, dados)

    assert _consulta(banco, "select count(*) from codigo "
                            "where codigo = 'ZZZ9999'") == [(0,)]
    assert ("ciencia_computacao", "ZZZ9999") in (
        relatorio.anomalias.da_montagem.codigos_fora_do_catalogo)
    assert "ZZZ9999" in relatorio.texto()


@precisa_de_banco
def test_opcao_de_optativa_fora_do_catalogo_fica_fora_e_entra_no_relatorio(
        banco, dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["AAA0003"] = _disc("Optativas", None,
                                grupo=["BBB0001", "QQQ0001"])
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {"AAA0003": 1})})

    relatorio = carregar.carregar(banco, dados)

    assert _consulta(banco, "select count(*) from optativa_disciplina") == [
        (1,)]
    anomalias = relatorio.anomalias.da_montagem
    assert ("AAA0003", "QQQ0001") in anomalias.opcoes_fora_do_catalogo


@precisa_de_banco
def test_nome_vazio_no_catalogo_usa_o_codigo_e_entra_no_relatorio(
        banco, dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["CCC0001"]["nome"] = ""
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {"AAA0001": 1})})

    relatorio = carregar.carregar(banco, dados)

    assert _consulta(banco, "select nome from disciplina "
                            "where codigo = 'CCC0001'") == [("CCC0001",)]
    assert "CCC0001" in relatorio.anomalias.disciplinas_sem_nome


@precisa_de_banco
def test_codigo_de_nome_optativas_sem_grupo_coletado_vira_optativo_sem_opcoes(
        banco, dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["DDD0001"] = _disc("Optativas de Programação Modular", 4)
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {"DDD0001": 5})})

    relatorio = carregar.carregar(banco, dados)

    assert _consulta(
        banco, "select k.tipo, k.nome, k.creditos, "
               "(select count(*) from optativa_disciplina) "
               "from codigo k where k.codigo = 'DDD0001'") == [
        ("optativo", "Optativas de Programação Modular", 4, 0)]
    assert ("ciencia_computacao", "DDD0001") in (
        relatorio.anomalias.da_montagem.optativos_sem_opcoes)
    assert "DDD0001" in relatorio.texto()


@precisa_de_banco
def test_disciplina_sem_nome_no_catalogo_usa_o_nome_da_linha_da_grade(
        banco, dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["CCC0001"]["nome"] = ""
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {
        "AAA0001": 1, "CCC0001": 2})})
    _so_a_grade_de_cc(dados)
    _com_linhas(dados, "ciencia_computacao", [
        (1, "AAA0001", "Cálculo 1", 6), (2, "CCC0001", "Nome da grade", 3)])

    relatorio = carregar.carregar(banco, dados)

    assert _consulta(banco, "select nome from disciplina "
                            "where codigo = 'CCC0001'") == [
        ("Nome da grade",)]
    assert relatorio.anomalias.disciplinas_sem_nome == []


@precisa_de_banco
def test_relatorio_traz_as_contagens(banco, dados):
    relatorio = carregar.carregar(banco, dados)

    texto = relatorio.texto()
    assert (relatorio.cursos, relatorio.grades,
            relatorio.disciplinas) == (2, 2, 6)
    assert [relatorio.codigos_por_tipo[t] for t in TipoDeCodigo] == [3, 1, 0]
    assert "Cursos: 2" in texto and "Disciplinas: 6" in texto


@precisa_de_banco
def test_dado_recusado_pelo_dominio_interrompe_a_carga_com_a_mensagem_dele(
        banco, dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["abc"] = _disc("Código inválido")
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {"AAA0001": 1})})
    antes = _foto(banco)

    with pytest.raises(ErroDeCarga) as erro:
        carregar.carregar(banco, dados)

    assert "'abc'" in str(erro.value) and "AAA9999" in str(erro.value)
    assert _foto(banco) == antes


@precisa_de_banco
def test_segunda_execucao_com_os_mesmos_dados_nao_altera_nenhuma_linha(
        banco, dados):
    carregar.carregar(banco, dados)
    depois_da_primeira = _foto(banco)

    carregar.carregar(banco, dados)

    assert _foto(banco) == depois_da_primeira
    assert depois_da_primeira["codigo"]


@precisa_de_banco
def test_nova_execucao_reflete_mudancas_nos_dados_da_mesma_vigencia(
        banco, dados):
    carregar.carregar(banco, dados)
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["AAA0001"]["nome"] = "Cálculo I"
    catalogo["AAA0003"]["grupo_disciplinas"] = [
        {"codigo": "BBB0001", "nome": "BBB0001"}]
    _escrever(dados, catalogo,
              {"ciencia_computacao": (2026, {"AAA0001": 1, "AAA0003": 2})})

    carregar.carregar(banco, dados)

    assert _consulta(banco, "select nome from disciplina "
                            "where codigo = 'AAA0001'") == [("Cálculo I",)]
    assert _consulta(banco, "select count(*) from codigo") == [(3,)]
    assert _consulta(banco, "select count(*) from optativa_disciplina") == [
        (1,)]


@precisa_de_banco
def test_erro_no_meio_da_gravacao_desfaz_a_carga_inteira(banco, dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["CCC0001"]["ementa"] = "texto com NUL \u0000 que o banco recusa"
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {"AAA0001": 1})})
    antes = _foto(banco)

    with pytest.raises(ErroDeCarga) as erro:
        carregar.carregar(banco, dados)

    assert "desfeita" in str(erro.value)
    assert "NUL" in str(erro.value)  # a causa aparece, a URL não
    assert _foto(banco) == antes


@precisa_de_banco
def test_comando_grava_imprime_relatorio_e_sai_com_zero(schema_vazio, banco,
                                                        dados):
    banco.close()

    resultado = _rodar(schema_vazio.url_da_sessao, dados)

    assert resultado.returncode == 0, resultado.stderr
    assert "Cursos: 2" in resultado.stdout


@precisa_de_banco
def test_comando_com_erro_sai_diferente_de_zero_sem_vazar_a_url(
        schema_vazio, banco, dados):
    banco.close()
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["abc"] = _disc("Código inválido")
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {"AAA0001": 1})})

    resultado = _rodar(schema_vazio.url_da_sessao, dados)

    assert resultado.returncode != 0
    assert "inválido" in resultado.stderr
    assert schema_vazio.url_da_sessao not in resultado.stderr
    assert schema_vazio.url not in resultado.stderr


def test_comando_sem_database_url_explica_e_sai_com_erro(dados):
    ambiente = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}

    resultado = subprocess.run(
        [sys.executable, "-m", "infra.carregar", str(dados)], cwd=RAIZ,
        env=ambiente, capture_output=True, text=True, encoding="utf-8")

    assert resultado.returncode != 0
    assert "DATABASE_URL" in resultado.stderr


def test_comando_com_diretorio_inexistente_explica_e_sai_com_erro(tmp_path):
    resultado = subprocess.run(
        [sys.executable, "-m", "infra.carregar", str(tmp_path / "nada")],
        cwd=RAIZ, env={**os.environ, "DATABASE_URL": "postgresql://x/y"},
        capture_output=True, text=True, encoding="utf-8")

    assert resultado.returncode != 0
    assert "catalogo.json" in resultado.stderr


def test_grade_com_formato_inesperado_vira_erro_de_carga_em_portugues(
        dados):
    (dados / "grades" / "eng_quimica.json").write_text(
        json.dumps({"vigencia": 2026}), encoding="utf-8")

    with pytest.raises(ErroDeCarga) as erro:
        carregar.ler_dados(dados)

    assert "formato" in str(erro.value)
    assert "eng_quimica.json" in str(erro.value)
    assert "periodos" in str(erro.value)  # diz qual campo falta


def test_opcao_de_optativa_sem_codigo_aponta_o_campo_e_o_catalogo(dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["AAA0003"]["grupo_disciplinas"] = [{"nome": "sem código"}]
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {"AAA0003": 1})})

    with pytest.raises(ErroDeCarga) as erro:
        carregar.ler_dados(dados)

    assert "'codigo'" in str(erro.value)


def test_opcao_sem_codigo_no_catalogo_aborta_mesmo_fora_de_qualquer_grade(
        dados):
    """O catálogo é validado inteiro: erro de coleta não passa em silêncio."""
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["CCC0001"] = _disc("Fora da grade", 3, grupo=["BBB0001"])
    catalogo["CCC0001"]["grupo_disciplinas"] = [{"nome": "sem código"}]
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {"AAA0001": 1})})

    with pytest.raises(ErroDeCarga) as erro:
        carregar.ler_dados(dados)

    assert "catalogo.json" in str(erro.value) and "'codigo'" in str(erro.value)


def test_erro_de_gravacao_traz_a_causa_sem_senha_nem_orientacao_enganosa():
    """O erro do driver pode citar a senha; a mensagem não pode."""
    class Falso:
        info = SimpleNamespace(password="s3nha-do-banco")

        def execute(self, *_):
            raise RuntimeError(
                "falha com password=s3nha-do-banco\nDETAIL: linha secreta")

        def rollback(self):
            self.desfeito = True

        def commit(self):
            raise AssertionError("não deveria gravar")

    dados = DadosLidos(
        (DisciplinaLida(Disciplina("AAA0001", "X", 1), None),), (),
        Anomalias())
    conexao = Falso()

    with pytest.raises(ErroDeCarga) as erro:
        carregar.gravar_carga(conexao, dados)

    mensagem = str(erro.value)
    assert conexao.desfeito
    assert "RuntimeError" in mensagem and "password=***" in mensagem
    assert "s3nha-do-banco" not in mensagem
    assert "secreta" not in mensagem
    assert "diretório" not in mensagem


@precisa_de_banco
def test_codigos_el_viram_eletivos_com_creditos_da_linha_e_tipo_pelo_codigo(
        banco, dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    for el in ("ELL0900", "ELO0900", "ELD0900"):
        catalogo[el] = _disc("ELETIVAS", 0)
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {
        "AAA0001": 1, "ELL0900": 3, "ELO0900": 6, "ELD0900": 8})})
    _so_a_grade_de_cc(dados)
    _com_linhas(dados, "ciencia_computacao", [
        (1, "AAA0001", "Cálculo 1", 6), (3, "ELL0900", "Elet Livres", 4),
        (6, "ELO0900", "Eletivas de Orientação", 4),
        (7, "ELO0900", "Eletiva de Orientação", 8),
        (8, "ELD0900", "Eletivas do Departamento", 8)])

    relatorio = carregar.carregar(banco, dados)

    assert _consulta(
        banco, "select p.numero, k.codigo, k.tipo, e.tipo, "
               "e.creditos_minimos from codigo k "
               "join periodo p on p.id = k.id_periodo "
               "join conjunto_eletivas e on e.id_codigo = k.id "
               "order by 1, 2") == [
        (3, "ELL0900", "eletivo", "livre", 4),
        (6, "ELO0900", "eletivo", "orientacao", 4),
        (7, "ELO0900", "eletivo", "orientacao", 8),
        (8, "ELD0900", "eletivo", "livre", 8)]
    assert _consulta(banco, "select count(*) from normal") == [(1,)]
    assert relatorio.codigos_por_tipo[TipoDeCodigo.ELETIVO] == 4


@precisa_de_banco
def test_optativo_que_vira_normal_mantem_o_id_e_apaga_o_conjunto(
        banco, dados):
    carregar.carregar(banco, dados)
    id_antes = _consulta(
        banco, "select id from codigo where codigo = 'AAA0003'")[0][0]
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["AAA0003"] = _disc("Estudos Gerais", 2)
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {
        "AAA0001": 1, "AAA0002": 2, "AAA0003": 2})})

    carregar.carregar(banco, dados)

    assert _consulta(
        banco, "select id, tipo, nome from codigo "
               "where codigo = 'AAA0003'") == [(id_antes, "normal", None)]
    assert _consulta(banco, "select count(*) from conjunto_optativas") == [
        (0,)]
    assert _consulta(banco, "select count(*) from optativa_disciplina") == [
        (0,)]


@precisa_de_banco
def test_eletivo_sem_creditos_na_grade_fica_fora_e_entra_no_relatorio(
        banco, dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["ELL0900"] = _disc("ELETIVAS", 0)
    _escrever(dados, catalogo,
              {"ciencia_computacao": (2026, {"AAA0001": 1, "ELL0900": 3})})
    _so_a_grade_de_cc(dados)
    _com_linhas(dados, "ciencia_computacao", [
        (1, "AAA0001", "Cálculo 1", 6), (3, "ELL0900", "Elet Livres", None)])

    relatorio = carregar.carregar(banco, dados)

    assert _consulta(banco, "select codigo from codigo order by 1") == [
        ("AAA0001",)]
    assert ("ciencia_computacao", "ELL0900") in (
        relatorio.anomalias.da_montagem.eletivos_sem_creditos)
    assert "ELL0900" in relatorio.texto()


@precisa_de_banco
def test_grade_antiga_sem_linhas_so_carrega_eletivo_se_houver_creditos(
        banco, dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["ELO0900"] = _disc("ELETIVAS DE ORIENTACAO", 0)
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {
        "AAA0001": 1, "ELO0900": 6})})

    relatorio = carregar.carregar(banco, dados)

    assert _consulta(banco, "select count(*) from conjunto_eletivas") == [
        (0,)]
    assert ("ciencia_computacao", "ELO0900") in (
        relatorio.anomalias.da_montagem.eletivos_sem_creditos)


@precisa_de_banco
def test_mesmo_codigo_eletivo_ou_optativo_duas_vezes_no_periodo_vira_duas_posicoes(  # noqa: E501
        banco, dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["ELL0900"] = _disc("ELETIVAS", 0)
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {
        "AAA0003": 8, "ELL0900": 8})})
    _so_a_grade_de_cc(dados)
    _com_linhas(dados, "ciencia_computacao", [
        (8, "ELL0900", "Elet Livres", 4), (8, "ELL0900", "Elet Livres", 2),
        (8, "AAA0003", "Optativas de Humanas", 4),
        (8, "AAA0003", "Optativas de Humanas", 4)])
    carregar.carregar(banco, dados)
    antes = _foto(banco)

    carregar.carregar(banco, dados)

    assert _consulta(
        banco, "select k.codigo, k.ordem, k.creditos from codigo k "
               "order by 1, 2") == [
        ("AAA0003", 1, 4), ("AAA0003", 2, 4),
        ("ELL0900", 1, 4), ("ELL0900", 2, 2)]
    assert _foto(banco) == antes


@precisa_de_banco
def test_codigo_que_muda_de_tipo_mantem_o_mesmo_id(banco, dados):
    carregar.carregar(banco, dados)
    id_antes = _consulta(
        banco, "select k.id from codigo k join periodo p "
               "on p.id = k.id_periodo where k.codigo = 'AAA0002'")
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["AAA0002"] = _disc("Optativas de Cálculo", None,
                                grupo=["BBB0001"])
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {
        "AAA0001": 1, "AAA0002": 2, "AAA0003": 2})})

    carregar.carregar(banco, dados)

    assert _consulta(
        banco, "select k.id, k.tipo from codigo k "
               "where k.codigo = 'AAA0002' and k.id = %s" % id_antes[0][0]
    ) == [(id_antes[0][0], "optativo")]
    assert _consulta(
        banco, "select count(*) from normal n join codigo k "
               "on k.id = n.id_codigo where k.codigo = 'AAA0002'") == [(0,)]


@precisa_de_banco
def test_optativo_repetido_em_periodos_diferentes_vira_uma_posicao_por_periodo(
        banco, dados):
    _escrever(
        dados, json.loads((dados / "catalogo.json").read_text("utf-8")),
        {"ciencia_computacao": (2026, {"AAA0003": 2})})
    _so_a_grade_de_cc(dados)
    _com_linhas(dados, "ciencia_computacao", [
        (2, "AAA0003", "Optativas de Humanas", 4),
        (3, "AAA0003", "Optativas de Humanas", 8)])

    carregar.carregar(banco, dados)

    assert _consulta(
        banco, "select p.numero, k.tipo, k.creditos from codigo k "
               "join periodo p on p.id = k.id_periodo order by 1") == [
        (2, "optativo", 4), (3, "optativo", 8)]
    assert _consulta(banco, "select count(*) from optativa_disciplina") == [
        (4,)]


@precisa_de_banco
def test_normal_repetido_na_grade_fica_so_no_menor_periodo(banco, dados):
    _escrever(
        dados, json.loads((dados / "catalogo.json").read_text("utf-8")),
        {"ciencia_computacao": (2026, {"AAA0001": 1})})
    _so_a_grade_de_cc(dados)
    _com_linhas(dados, "ciencia_computacao", [
        (3, "AAA0001", "Cálculo 1", 6), (1, "AAA0001", "Cálculo 1", 6)])

    carregar.carregar(banco, dados)

    assert _consulta(
        banco, "select p.numero from codigo k "
               "join periodo p on p.id = k.id_periodo") == [(1,)]


@precisa_de_banco
def test_idempotencia_com_eletivos_e_linhas(banco, dados):
    catalogo = json.loads((dados / "catalogo.json").read_text("utf-8"))
    catalogo["ELO0900"] = _disc("ELETIVAS DE ORIENTACAO", 0)
    _escrever(dados, catalogo, {"ciencia_computacao": (2026, {
        "AAA0001": 1, "ELO0900": 6})})
    _so_a_grade_de_cc(dados)
    _com_linhas(dados, "ciencia_computacao", [
        (1, "AAA0001", "Cálculo 1", 6), (6, "ELO0900", "Eletivas", 4),
        (7, "ELO0900", "Eletivas", 8)])
    carregar.carregar(banco, dados)
    antes = _foto(banco)

    carregar.carregar(banco, dados)

    assert _foto(banco) == antes
    assert antes["conjunto_eletivas"]


def _rodar(url, diretorio):
    return subprocess.run(
        [sys.executable, "-m", "infra.carregar", str(diretorio)], cwd=RAIZ,
        env={**os.environ, "DATABASE_URL": url},
        capture_output=True, text=True, encoding="utf-8")


def _contagem_independente_dos_arquivos():
    """(normais, optativos, eletivos) por curso, contados nos JSONs.

    Regras reescritas aqui de propósito, sem usar o código da carga: código
    `EL?` é eletivo (se tiver créditos na linha); código fora do catálogo
    sai; optativo tem conjunto no catálogo ou nome "Optativ…"; normal
    repetido conta uma vez.
    """
    raiz = carregar.DIRETORIO_DADOS
    catalogo = json.loads((raiz / "catalogo.json").read_text("utf-8"))
    contagens = {}
    for arquivo in sorted((raiz / "grades").glob("*.json")):
        grade = json.loads(arquivo.read_text("utf-8"))
        normais, optativos, eletivos = set(), 0, 0
        for linha in grade["linhas"]:  # as grades versionadas têm linhas
            codigo = linha["codigo"]
            if codigo.startswith("EL"):
                eletivos += 1 if (linha["creditos"] or 0) > 0 else 0
            elif codigo not in catalogo:
                continue
            else:
                nome = (catalogo[codigo]["nome"].strip()
                        or linha["nome"] or "")
                if (catalogo[codigo]["grupo_disciplinas"]
                        or nome.upper().startswith("OPTATIV")):
                    optativos += 1
                else:
                    normais.add(codigo)
        contagens[arquivo.stem] = (len(normais), optativos, eletivos)
    return contagens


@precisa_de_banco
def test_dados_reais_versionados_batem_com_os_arquivos(banco):
    relatorio = carregar.carregar(banco, carregar.DIRETORIO_DADOS)

    assert _consulta(banco, "select count(*) from curso") == [(4,)]
    assert _consulta(banco, "select count(*) from disciplina") == [(461,)]
    por_grade = _consulta(
        banco,
        "select c.codigo, count(*) filter (where k.tipo = 'normal'), "
        "count(*) filter (where k.tipo = 'optativo'), "
        "count(*) filter (where k.tipo = 'eletivo') "
        "from codigo k join periodo p on p.id = k.id_periodo "
        "join grade_curricular g on g.id = p.id_grade "
        "join curso c on c.id = g.id_curso group by 1 order by 1")
    assert {curso: (n, o, e) for curso, n, o, e in por_grade} == (
        _contagem_independente_dos_arquivos())
    assert _consulta(
        banco, "select c.codigo, p.numero, k.codigo, e.tipo, "
               "e.creditos_minimos from conjunto_eletivas e "
               "join codigo k on k.id = e.id_codigo "
               "join periodo p on p.id = k.id_periodo "
               "join grade_curricular g on g.id = p.id_grade "
               "join curso c on c.id = g.id_curso "
               "where c.codigo = 'ciencia_computacao' order by 2, 3") == [
        ("ciencia_computacao", 3, "ELL0900", "livre", 4),
        ("ciencia_computacao", 6, "ELO0900", "orientacao", 4),
        ("ciencia_computacao", 7, "ELO0900", "orientacao", 8),
        ("ciencia_computacao", 8, "ELL0900", "livre", 4),
        ("ciencia_computacao", 8, "ELO0900", "orientacao", 4)]
    anomalias = relatorio.anomalias.da_montagem
    assert sorted(anomalias.codigos_fora_do_catalogo) == [
        ("ciencia_computacao", "INF0308"), ("economia", "HIS1641")]
    assert _consulta(
        banco, "select p.numero, k.tipo from codigo k "
               "join periodo p on p.id = k.id_periodo "
               "join grade_curricular g on g.id = p.id_grade "
               "join curso c on c.id = g.id_curso "
               "where c.codigo = 'ciencia_computacao' "
               "and k.codigo = 'EXT0100' order by 1") == [
        (7, "optativo"), (8, "optativo")]
    assert _consulta(banco, "select count(*) from conjunto_eletivas") == [
        (12,)]
