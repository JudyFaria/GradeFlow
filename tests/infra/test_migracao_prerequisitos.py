"""Schema de pré e co-requisitos (spec 006, ticket 02; RN-03, RN-04)."""
import psycopg
import pytest

from tests.banco_de_teste import precisa_de_banco


def _recusa(conexao, sql, params=()):
    with pytest.raises(psycopg.errors.IntegrityError):
        conexao.execute(sql, params)
    conexao.rollback()


def _disciplina(conexao, codigo):
    return conexao.execute(
        "insert into disciplina (codigo, nome) values (%s, 'X') "
        "returning id", (codigo,)).fetchone()[0]


def _grupo(conexao, id_disciplina, ordem=1):
    return conexao.execute(
        "insert into grupo_prerequisito (id_disciplina, ordem) "
        "values (%s, %s) returning id", (id_disciplina, ordem)).fetchone()[0]


def _item(conexao, id_grupo, ordem, tipo, codigo=None, id_disc=None,
          texto=None):
    conexao.execute(
        "insert into grupo_prerequisito_item "
        "(id_grupo, ordem, tipo, codigo, id_disciplina, texto) "
        "values (%s, %s, %s, %s, %s, %s)",
        (id_grupo, ordem, tipo, codigo, id_disc, texto))


@pytest.fixture
def grupo(banco):
    dona = _disciplina(banco, "INF1039")
    return banco, dona, _grupo(banco, dona)


@precisa_de_banco
def test_banco_aceita_grupos_alternativos_com_itens_de_todos_os_tipos(grupo):
    banco, dona, id_grupo = grupo
    outra = _disciplina(banco, "INF1025")
    _item(banco, id_grupo, 1, "disciplina", "INF1025", outra)
    _item(banco, id_grupo, 2, "creditos_minimos", texto="118 créditos")
    _item(banco, id_grupo, 3, "nivel", texto="PORTUGUÊS (nivel 3)")
    _item(banco, id_grupo, 4, "texto", texto="Autorização")
    _grupo(banco, dona, 2)

    assert banco.execute(
        "select count(*) from grupo_prerequisito_item").fetchone()[0] == 4


@precisa_de_banco
def test_item_de_disciplina_pode_ficar_sem_referencia(grupo):
    banco, _, id_grupo = grupo
    _item(banco, id_grupo, 1, "disciplina", "CTC4002")

    assert banco.execute(
        "select id_disciplina from grupo_prerequisito_item"
    ).fetchone()[0] is None


@precisa_de_banco
def test_banco_recusa_ordem_de_grupo_repetida_na_disciplina(grupo):
    banco, dona, _ = grupo
    _recusa(banco, "insert into grupo_prerequisito (id_disciplina, ordem) "
                   "values (%s, 1)", (dona,))


@precisa_de_banco
def test_mesma_ordem_de_grupo_vale_em_outra_disciplina(grupo):
    banco, _, _ = grupo
    _grupo(banco, _disciplina(banco, "INF1040"), 1)


@precisa_de_banco
def test_banco_recusa_ordem_de_item_repetida_no_grupo(grupo):
    banco, _, id_grupo = grupo
    _item(banco, id_grupo, 1, "texto", texto="a")
    with pytest.raises(psycopg.errors.IntegrityError):
        _item(banco, id_grupo, 1, "texto", texto="b")


@precisa_de_banco
def test_banco_recusa_item_de_disciplina_sem_codigo(grupo):
    banco, _, id_grupo = grupo
    with pytest.raises(psycopg.errors.IntegrityError):
        _item(banco, id_grupo, 1, "disciplina")


@precisa_de_banco
@pytest.mark.parametrize("codigo", ["inf1025", "INF125", "INF10250", ""])
def test_banco_recusa_item_de_disciplina_com_codigo_fora_do_formato(
        grupo, codigo):
    banco, _, id_grupo = grupo
    with pytest.raises(psycopg.errors.IntegrityError):
        _item(banco, id_grupo, 1, "disciplina", codigo)


@precisa_de_banco
@pytest.mark.parametrize("tipo", ["creditos_minimos", "nivel", "texto"])
@pytest.mark.parametrize("texto", [None, ""])
def test_banco_recusa_item_informativo_sem_texto(grupo, tipo, texto):
    banco, _, id_grupo = grupo
    with pytest.raises(psycopg.errors.IntegrityError):
        _item(banco, id_grupo, 1, tipo, texto=texto)


@precisa_de_banco
def test_banco_recusa_item_informativo_com_codigo(grupo):
    banco, _, id_grupo = grupo
    with pytest.raises(psycopg.errors.IntegrityError):
        _item(banco, id_grupo, 1, "nivel", "INF1025", texto="nivel 3")


@precisa_de_banco
def test_banco_recusa_item_informativo_com_referencia(grupo):
    banco, dona, id_grupo = grupo
    with pytest.raises(psycopg.errors.IntegrityError):
        _item(banco, id_grupo, 1, "texto", id_disc=dona, texto="a")


@precisa_de_banco
def test_banco_recusa_tipo_de_item_desconhecido(grupo):
    banco, _, id_grupo = grupo
    with pytest.raises(psycopg.errors.IntegrityError):
        _item(banco, id_grupo, 1, "outro", texto="a")


@precisa_de_banco
def test_banco_recusa_ordem_menor_que_1(grupo):
    banco, dona, id_grupo = grupo
    _recusa(banco, "insert into grupo_prerequisito (id_disciplina, ordem) "
                   "values (%s, 0)", (dona,))
    with pytest.raises(psycopg.errors.IntegrityError):
        _item(banco, id_grupo, 0, "texto", texto="a")


@precisa_de_banco
def test_apagar_a_dona_apaga_grupos_e_itens(grupo):
    banco, dona, id_grupo = grupo
    _item(banco, id_grupo, 1, "texto", texto="a")
    banco.execute("delete from disciplina where id = %s", (dona,))

    assert banco.execute(
        "select count(*) from grupo_prerequisito").fetchone()[0] == 0
    assert banco.execute(
        "select count(*) from grupo_prerequisito_item").fetchone()[0] == 0


@precisa_de_banco
def test_banco_recusa_apagar_disciplina_citada_por_item(grupo):
    banco, _, id_grupo = grupo
    citada = _disciplina(banco, "INF1025")
    _item(banco, id_grupo, 1, "disciplina", "INF1025", citada)
    _recusa(banco, "delete from disciplina where id = %s", (citada,))


@precisa_de_banco
def test_corequisito_e_gravado_com_o_menor_id_primeiro(banco):
    a = _disciplina(banco, "INF1001")
    b = _disciplina(banco, "INF1002")
    banco.execute("insert into disciplina_corequisito values (%s, %s)",
                  (min(a, b), max(a, b)))

    assert banco.execute(
        "select count(*) from disciplina_corequisito").fetchone()[0] == 1


@precisa_de_banco
def test_banco_recusa_corequisito_invertido(banco):
    a = _disciplina(banco, "INF1001")
    b = _disciplina(banco, "INF1002")
    _recusa(banco, "insert into disciplina_corequisito values (%s, %s)",
            (max(a, b), min(a, b)))


@precisa_de_banco
def test_banco_recusa_corequisito_repetido(banco):
    a = _disciplina(banco, "INF1001")
    b = _disciplina(banco, "INF1002")
    banco.execute("insert into disciplina_corequisito values (%s, %s)",
                  (a, b))
    _recusa(banco, "insert into disciplina_corequisito values (%s, %s)",
            (a, b))


@precisa_de_banco
def test_banco_recusa_corequisito_de_disciplina_consigo_mesma(banco):
    a = _disciplina(banco, "INF1001")
    _recusa(banco, "insert into disciplina_corequisito values (%s, %s)",
            (a, a))


@precisa_de_banco
@pytest.mark.parametrize("lado", ["menor", "maior"])
def test_banco_recusa_apagar_disciplina_com_corequisito(banco, lado):
    a = _disciplina(banco, "INF1001")
    b = _disciplina(banco, "INF1002")
    banco.execute("insert into disciplina_corequisito values (%s, %s)",
                  (a, b))
    _recusa(banco, "delete from disciplina where id = %s",
            (a if lado == "menor" else b,))
