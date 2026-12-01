"""Schema de planejamentos (spec 006, ticket 05; RN-12, RF-34, RNF-12)."""
import psycopg
import pytest

from tests.banco_de_teste import precisa_de_banco


def _recusa(conexao, sql, params=(), erro=psycopg.errors.IntegrityError):
    with pytest.raises(erro):
        conexao.execute(sql, params)
    conexao.rollback()


def _um(conexao, sql, params=()):
    return conexao.execute(sql + " returning id", params).fetchone()[0]


def _disciplina(conexao, codigo):
    return _um(conexao, "insert into disciplina (codigo, nome) "
               "values (%s, 'X')", (codigo,))


def _plano(conexao, aluno, curso, atual=False, nome="Meu plano"):
    return _um(conexao, "insert into planejamento (id_aluno, id_curso, "
               "atual, nome) values (%s, %s, %s, %s)",
               (aluno, curso, atual, None if atual else nome))


def _item(conexao, plano, disciplina=None, optativo=None,
          status="concluida", ano=None, semestre=None, opcao=None,
          grupo=None):
    conexao.execute(
        "insert into planejamento_disciplina (id_planejamento, "
        "id_disciplina, codigo_optativo, status, ano, semestre, "
        "id_opcao_optativa, id_grupo_prerequisito) "
        "values (%s, %s, %s, %s, %s, %s, %s, %s)",
        (plano, disciplina, optativo, status, ano, semestre, opcao, grupo))


@pytest.fixture
def cenario(banco):
    aluno = _um(banco, "insert into aluno (email, usuario, senha_hash) "
                "values ('a@x.com', 'ana', 'h')")
    curso = _um(banco, "insert into curso (codigo, nome) values ('CC', 'X')")
    grade = _um(banco, "insert into grade_curricular (id_curso, "
                "ano_vigencia) values (%s, 2024)", (curso,))
    banco.execute("insert into aluno_curso values (%s, %s, %s)",
                  (aluno, curso, grade))
    return banco, aluno, curso


@pytest.fixture
def plano(cenario):
    banco, aluno, curso = cenario
    return banco, _plano(banco, aluno, curso, atual=True), aluno, curso


@precisa_de_banco
def test_planejamento_guarda_aluno_curso_atual_nome_e_datas(cenario):
    banco, aluno, curso = cenario
    _plano(banco, aluno, curso, atual=True)
    _plano(banco, aluno, curso, nome="Plano B")

    linhas = banco.execute(
        "select atual, nome, criado_em is not null, "
        "atualizado_em is not null from planejamento order by id"
    ).fetchall()
    assert linhas == [(True, None, True, True), (False, "Plano B", True, True)]


@precisa_de_banco
def test_banco_recusa_segundo_plano_atual_do_mesmo_aluno_e_curso(plano):
    banco, _, aluno, curso = plano
    _recusa(banco, "insert into planejamento (id_aluno, id_curso, atual) "
                   "values (%s, %s, true)", (aluno, curso))


@precisa_de_banco
def test_outro_aluno_ou_curso_pode_ter_o_seu_plano_atual(plano):
    banco, _, aluno, _ = plano
    curso2 = _um(banco, "insert into curso (codigo, nome) values ('EC', 'X')")
    grade2 = _um(banco, "insert into grade_curricular (id_curso, "
                 "ano_vigencia) values (%s, 2024)", (curso2,))
    banco.execute("insert into aluno_curso values (%s, %s, %s)",
                  (aluno, curso2, grade2))
    _plano(banco, aluno, curso2, atual=True)


@precisa_de_banco
def test_banco_recusa_plano_atual_com_nome(cenario):
    banco, aluno, curso = cenario
    _recusa(banco, "insert into planejamento (id_aluno, id_curso, atual, "
                   "nome) values (%s, %s, true, 'x')", (aluno, curso))


@precisa_de_banco
@pytest.mark.parametrize("nome", [None, ""])
def test_banco_recusa_planejamento_salvo_sem_nome(cenario, nome):
    banco, aluno, curso = cenario
    _recusa(banco, "insert into planejamento (id_aluno, id_curso, atual, "
                   "nome) values (%s, %s, false, %s)", (aluno, curso, nome))


@precisa_de_banco
def test_banco_recusa_planejamento_de_curso_nao_vinculado(cenario):
    banco, aluno, _ = cenario
    curso2 = _um(banco, "insert into curso (codigo, nome) values ('EC', 'X')")
    _recusa(banco, "insert into planejamento (id_aluno, id_curso, atual) "
                   "values (%s, %s, true)", (aluno, curso2),
            psycopg.errors.ForeignKeyViolation)


@precisa_de_banco
def test_item_aceita_disciplina_ou_codigo_optativo_em_cada_status(plano):
    banco, id_plano, _, _ = plano
    _item(banco, id_plano, _disciplina(banco, "INF1039"), status="planejada",
          ano=2027, semestre=1)
    _item(banco, id_plano, _disciplina(banco, "INF1025"))
    _item(banco, id_plano, optativo="OPT0001", status="sem_periodo")

    assert banco.execute(
        "select count(*) from planejamento_disciplina").fetchone()[0] == 3


@precisa_de_banco
def test_banco_recusa_status_desconhecido(plano):
    banco, id_plano, _, _ = plano
    _recusa(banco, "insert into planejamento_disciplina (id_planejamento, "
                   "id_disciplina, status) values (%s, %s, 'x')",
            (id_plano, _disciplina(banco, "INF1039")))


@precisa_de_banco
@pytest.mark.parametrize("ano,semestre", [
    (None, None), (2027, None), (None, 1)])
def test_banco_recusa_planejada_sem_ano_ou_semestre(plano, ano, semestre):
    banco, id_plano, _, _ = plano
    _recusa(banco, "insert into planejamento_disciplina (id_planejamento, "
                   "id_disciplina, status, ano, semestre) "
                   "values (%s, %s, 'planejada', %s, %s)",
            (id_plano, _disciplina(banco, "INF1039"), ano, semestre))


@precisa_de_banco
@pytest.mark.parametrize("status", ["concluida", "sem_periodo"])
@pytest.mark.parametrize("ano,semestre", [
    (2027, 1), (2027, None), (None, 1)])
def test_banco_recusa_ano_ou_semestre_fora_de_planejada(
        plano, status, ano, semestre):
    banco, id_plano, _, _ = plano
    _recusa(banco, "insert into planejamento_disciplina (id_planejamento, "
                   "id_disciplina, status, ano, semestre) "
                   "values (%s, %s, %s, %s, %s)",
            (id_plano, _disciplina(banco, "INF1039"), status, ano, semestre))


@precisa_de_banco
def test_banco_recusa_semestre_fora_de_1_e_2(plano):
    banco, id_plano, _, _ = plano
    _recusa(banco, "insert into planejamento_disciplina (id_planejamento, "
                   "id_disciplina, status, ano, semestre) "
                   "values (%s, %s, 'planejada', 2027, 3)",
            (id_plano, _disciplina(banco, "INF1039")))


@precisa_de_banco
def test_banco_recusa_os_dois_codigos_juntos_ou_nenhum(plano):
    banco, id_plano, _, _ = plano
    disciplina = _disciplina(banco, "INF1039")
    _recusa(banco, "insert into planejamento_disciplina (id_planejamento, "
                   "id_disciplina, codigo_optativo, status) "
                   "values (%s, %s, 'OPT0001', 'concluida')",
            (id_plano, disciplina))
    _recusa(banco, "insert into planejamento_disciplina (id_planejamento, "
                   "status) values (%s, 'concluida')", (id_plano,))


@precisa_de_banco
@pytest.mark.parametrize("coluna,valor", [
    ("id_disciplina", None), ("codigo_optativo", "OPT0001")])
def test_banco_recusa_item_repetido_no_planejamento(plano, coluna, valor):
    banco, id_plano, _, _ = plano
    if valor is None:
        valor = _disciplina(banco, "INF1039")
    _item(banco, id_plano, **{
        "disciplina" if coluna == "id_disciplina" else "optativo": valor})
    _recusa(banco, f"insert into planejamento_disciplina "
                   f"(id_planejamento, {coluna}, status) "
                   f"values (%s, %s, 'concluida')", (id_plano, valor))


@precisa_de_banco
def test_mesmo_item_vale_em_outro_planejamento(plano):
    banco, id_plano, aluno, curso = plano
    disciplina = _disciplina(banco, "INF1039")
    _item(banco, id_plano, disciplina)
    _item(banco, _plano(banco, aluno, curso), disciplina)


@precisa_de_banco
def test_opcao_de_optativa_e_grupo_sao_nulos_ou_referencias_validas(plano):
    banco, id_plano, _, _ = plano
    dona = _disciplina(banco, "INF1039")
    opcao = _disciplina(banco, "INF1025")
    grupo = _um(banco, "insert into grupo_prerequisito (id_disciplina, "
                "ordem) values (%s, 1)", (dona,))
    _item(banco, id_plano, dona, opcao=opcao, grupo=grupo)
    _recusa(banco, "insert into planejamento_disciplina (id_planejamento, "
                   "codigo_optativo, status, id_opcao_optativa) "
                   "values (%s, 'OPT0001', 'concluida', 999999)",
            (id_plano,), psycopg.errors.ForeignKeyViolation)


@precisa_de_banco
def test_banco_recusa_grupo_inexistente(plano):
    banco, id_plano, _, _ = plano
    _recusa(banco, "insert into planejamento_disciplina (id_planejamento, "
                   "id_disciplina, status, id_grupo_prerequisito) "
                   "values (%s, %s, 'concluida', 999999)",
            (id_plano, _disciplina(banco, "INF1039")),
            psycopg.errors.ForeignKeyViolation)


@precisa_de_banco
def test_recriar_grupo_escolhido_zera_a_escolha_sem_apagar_o_item(plano):
    banco, id_plano, _, _ = plano
    dona = _disciplina(banco, "INF1039")
    grupo = _um(banco, "insert into grupo_prerequisito (id_disciplina, "
                "ordem) values (%s, 1)", (dona,))
    _item(banco, id_plano, dona, grupo=grupo)
    banco.execute("delete from grupo_prerequisito where id = %s", (grupo,))

    assert banco.execute(
        "select id_grupo_prerequisito from planejamento_disciplina"
    ).fetchone() == (None,)


@precisa_de_banco
def test_coluna_extra_e_unica_por_planejamento_ano_e_semestre(plano):
    banco, id_plano, _, _ = plano
    banco.execute("insert into planejamento_coluna_extra values (%s, 2028, 1)",
                  (id_plano,))
    banco.execute("insert into planejamento_coluna_extra values (%s, 2028, 2)",
                  (id_plano,))
    _recusa(banco, "insert into planejamento_coluna_extra "
                   "values (%s, 2028, 1)", (id_plano,))


@precisa_de_banco
def test_banco_recusa_semestre_invalido_na_coluna_extra(plano):
    banco, id_plano, _, _ = plano
    _recusa(banco, "insert into planejamento_coluna_extra "
                   "values (%s, 2028, 3)", (id_plano,))


@precisa_de_banco
def test_apagar_planejamento_apaga_as_linhas_filhas(plano):
    banco, id_plano, _, _ = plano
    _item(banco, id_plano, _disciplina(banco, "INF1039"))
    banco.execute("insert into planejamento_coluna_extra values (%s, 2028, 1)",
                  (id_plano,))
    banco.execute("delete from planejamento where id = %s", (id_plano,))

    for tabela in ("planejamento_disciplina", "planejamento_coluna_extra"):
        assert banco.execute(
            f"select count(*) from {tabela}").fetchone()[0] == 0


@precisa_de_banco
def test_apagar_aluno_apaga_planejamentos_e_filhas(plano):
    banco, id_plano, aluno, _ = plano
    _item(banco, id_plano, _disciplina(banco, "INF1039"))
    banco.execute("delete from aluno where id = %s", (aluno,))

    for tabela in ("planejamento", "planejamento_disciplina"):
        assert banco.execute(
            f"select count(*) from {tabela}").fetchone()[0] == 0


@precisa_de_banco
def test_banco_recusa_apagar_disciplina_usada_em_planejamento(plano):
    banco, id_plano, _, _ = plano
    disciplina = _disciplina(banco, "INF1039")
    _item(banco, id_plano, disciplina)
    _recusa(banco, "delete from disciplina where id = %s", (disciplina,),
            psycopg.errors.ForeignKeyViolation)


@precisa_de_banco
@pytest.mark.parametrize("codigo", ["opt0001", "OPT001", "OPT00011"])
def test_banco_recusa_codigo_optativo_em_formato_invalido(plano, codigo):
    banco, id_plano, _, _ = plano
    _recusa(banco, "insert into planejamento_disciplina (id_planejamento, "
                   "codigo_optativo, status) values (%s, %s, 'concluida')",
            (id_plano, codigo))
