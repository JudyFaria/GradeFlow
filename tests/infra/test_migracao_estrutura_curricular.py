"""Migração da estrutura curricular e de DISCIPLINA (spec 005, CA20 a CA22).

Sem banco, confere só o conteúdo dos arquivos; com TEST_DATABASE_URL, usa o
fixture `banco` (schema temporário migrado) e testa as restrições.
"""
import re

import pytest

from infra import migrar
from tests.banco_de_teste import precisa_de_banco

TABELAS_ESPERADAS = {
    "curso", "grade_curricular", "periodo", "disciplina", "codigo",
    "normal", "conjunto_optativas", "optativa_disciplina",
    "conjunto_eletivas", "eletiva_disciplina"}
CRIACAO_DE_TABELA = re.compile(
    r"create\s+table\s+(?:if\s+not\s+exists\s+)?(\w+)", re.IGNORECASE)


def _tabelas_criadas_pelas_migracoes():
    criadas = []
    for arquivo in migrar.listar_migracoes(migrar.PASTA_MIGRACOES):
        criadas += CRIACAO_DE_TABELA.findall(arquivo.read_text("utf-8"))
    return criadas


def test_migracoes_criam_as_tabelas_da_spec_005():
    criadas = _tabelas_criadas_pelas_migracoes()

    assert TABELAS_ESPERADAS <= set(criadas)
    assert len(criadas) == len(set(criadas))


def _tabelas_existentes(conexao):
    linhas = conexao.execute(
        "select table_name from information_schema.tables "
        "where table_schema = current_schema()").fetchall()
    return {linha[0] for linha in linhas}


@precisa_de_banco
def test_banco_vazio_recebe_as_tabelas_da_estrutura_curricular(banco):
    assert TABELAS_ESPERADAS <= _tabelas_existentes(banco)


@precisa_de_banco
def test_rodar_de_novo_nao_reaplica_nada(banco):
    assert migrar.aplicar_pendentes(banco) == []


def _recusa(conexao, sql, params=()):
    import psycopg
    with pytest.raises(psycopg.errors.IntegrityError):
        conexao.execute(sql, params)
    conexao.rollback()


@precisa_de_banco
@pytest.mark.parametrize("codigo", ["inf1039", "INF139", "INF10390", ""])
def test_banco_recusa_disciplina_com_codigo_fora_do_formato(banco, codigo):
    _recusa(banco, "insert into disciplina (codigo, nome) values (%s, 'X')",
            (codigo,))


@precisa_de_banco
def test_banco_recusa_disciplina_com_creditos_negativos(banco):
    _recusa(banco, "insert into disciplina (codigo, nome, creditos) "
                   "values ('INF1039', 'X', -1)")


@precisa_de_banco
def test_banco_aceita_disciplina_sem_creditos(banco):
    banco.execute("insert into disciplina (codigo, nome) "
                  "values ('INF0308', 'Optativa')")
    creditos = banco.execute(
        "select creditos from disciplina").fetchone()[0]

    assert creditos is None


def _grade(conexao):
    id_curso = conexao.execute(
        "insert into curso (codigo, nome) values ('CC', 'Ciência') "
        "returning id").fetchone()[0]
    return conexao.execute(
        "insert into grade_curricular (id_curso, ano_vigencia) "
        "values (%s, 2024) returning id", (id_curso,)).fetchone()[0]


@precisa_de_banco
def test_periodo_sem_limite_informado_fica_com_30(banco):
    id_grade = _grade(banco)
    banco.execute("insert into periodo (id_grade, numero) values (%s, 1)",
                  (id_grade,))

    limite = banco.execute(
        "select creditos_maximos from periodo").fetchone()[0]

    assert limite == 30


@precisa_de_banco
@pytest.mark.parametrize("limite", [0, 29, 31])
def test_banco_recusa_periodo_com_limite_diferente_de_30(banco, limite):
    id_grade = _grade(banco)
    _recusa(banco, "insert into periodo (id_grade, numero, creditos_maximos) "
                   "values (%s, 1, %s)", (id_grade, limite))


@precisa_de_banco
def test_banco_recusa_periodo_com_numero_menor_que_1(banco):
    id_grade = _grade(banco)
    _recusa(banco, "insert into periodo (id_grade, numero) values (%s, 0)",
            (id_grade,))


def _periodo(conexao):
    id_grade = _grade(conexao)
    return conexao.execute(
        "insert into periodo (id_grade, numero) values (%s, 1) returning id",
        (id_grade,)).fetchone()[0]


@precisa_de_banco
def test_banco_recusa_codigo_curricular_com_tipo_desconhecido(banco):
    id_periodo = _periodo(banco)
    _recusa(banco, "insert into codigo (id_periodo, codigo, tipo) "
                   "values (%s, 'INF0308', 'extensao')", (id_periodo,))


@precisa_de_banco
def test_banco_recusa_codigo_curricular_com_formato_invalido(banco):
    id_periodo = _periodo(banco)
    _recusa(banco, "insert into codigo (id_periodo, codigo, tipo) "
                   "values (%s, 'inf0308', 'normal')", (id_periodo,))


@precisa_de_banco
@pytest.mark.parametrize("tipo, creditos", [
    ("extensao", 8), ("livre", 0), ("orientacao", -4), ("livre", None)])
def test_banco_recusa_conjunto_de_eletivas_invalido(banco, tipo, creditos):
    id_periodo = _periodo(banco)
    id_codigo = banco.execute(
        "insert into codigo (id_periodo, codigo, tipo) "
        "values (%s, 'ELE0001', 'eletivo') returning id",
        (id_periodo,)).fetchone()[0]
    _recusa(banco, "insert into conjunto_eletivas "
                   "(id_codigo, tipo, creditos_minimos) values (%s, %s, %s)",
            (id_codigo, tipo, creditos))


@precisa_de_banco
def test_banco_aceita_conjunto_de_eletivas_de_orientacao(banco):
    id_periodo = _periodo(banco)
    id_codigo = banco.execute(
        "insert into codigo (id_periodo, codigo, tipo) "
        "values (%s, 'ELE0001', 'eletivo') returning id",
        (id_periodo,)).fetchone()[0]
    banco.execute("insert into conjunto_eletivas "
                  "(id_codigo, tipo, creditos_minimos) "
                  "values (%s, 'orientacao', 16)", (id_codigo,))

    assert banco.execute(
        "select creditos_minimos from conjunto_eletivas").fetchone()[0] == 16


def _periodo_8(conexao):
    id_grade = _grade(conexao)
    return conexao.execute(
        "insert into periodo (id_grade, numero) values (%s, 8) returning id",
        (id_grade,)).fetchone()[0]


@precisa_de_banco
def test_banco_aceita_o_mesmo_codigo_mais_de_uma_vez_no_periodo_com_ordem_diferente(  # noqa: E501
        banco):
    id_periodo = _periodo_8(banco)
    for ordem in (1, 2):
        banco.execute(
            "insert into codigo (id_periodo, codigo, tipo, ordem) "
            "values (%s, 'ELL0900', 'eletivo', %s)", (id_periodo, ordem))

    assert banco.execute("select count(*) from codigo").fetchone()[0] == 2


@precisa_de_banco
def test_banco_recusa_o_mesmo_codigo_com_a_mesma_ordem_no_periodo_8(banco):
    id_periodo = _periodo_8(banco)
    banco.execute(
        "insert into codigo (id_periodo, codigo, tipo) "
        "values (%s, 'ELL0900', 'eletivo')", (id_periodo,))

    _recusa(banco, "insert into codigo (id_periodo, codigo, tipo) "
                   "values (%s, 'ELL0900', 'eletivo')", (id_periodo,))


@precisa_de_banco
def test_migracao_da_ordem_nao_depende_do_nome_da_restricao_e_preserva_dados(
        schema_vazio, tmp_path):
    """Banco já migrado até a 0005, com a restrição de outro nome."""
    import shutil

    import psycopg
    for arquivo in migrar.listar_migracoes(migrar.PASTA_MIGRACOES):
        if arquivo.name < "0006":
            shutil.copy(arquivo, tmp_path / arquivo.name)
    with psycopg.connect(schema_vazio.url_da_sessao) as conexao:
        migrar.aplicar_pendentes(conexao, tmp_path)
        conexao.execute(
            "alter table codigo rename constraint "
            "codigo_id_periodo_codigo_key to restricao_com_outro_nome")
        id_periodo = _periodo_8(conexao)
        conexao.execute(
            "insert into codigo (id_periodo, codigo, tipo) "
            "values (%s, 'ELL0900', 'eletivo')", (id_periodo,))
        conexao.commit()

        migrar.aplicar_pendentes(conexao)
        conexao.execute(
            "insert into codigo (id_periodo, codigo, tipo, ordem) "
            "values (%s, 'ELL0900', 'eletivo', 2)", (id_periodo,))

        assert conexao.execute(
            "select ordem from codigo order by ordem").fetchall() == [
            (1,), (2,)]


@precisa_de_banco
def test_banco_vazio_so_tem_a_unicidade_por_periodo_codigo_e_ordem(banco):
    restricoes = banco.execute(
        "select c.conname, (select array_agg(a.attname::text "
        "order by a.attname) from pg_attribute a "
        "where a.attrelid = c.conrelid and a.attnum = any (c.conkey)) "
        "from pg_constraint c "
        "where c.conrelid = 'codigo'::regclass and c.contype = 'u'"
    ).fetchall()

    assert restricoes == [
        ("codigo_posicao_unica", ["codigo", "id_periodo", "ordem"])]
