"""Schema de alunos (spec 006, ticket 04; RN-01, RNF-08, RNF-12, RF-45)."""
import psycopg
import pytest

from tests.banco_de_teste import precisa_de_banco


def _recusa(conexao, sql, params=(), erro=psycopg.errors.IntegrityError):
    with pytest.raises(erro):
        conexao.execute(sql, params)
    conexao.rollback()


def _um(conexao, sql, params=()):
    return conexao.execute(sql + " returning id", params).fetchone()[0]


def _aluno(conexao, email="a@x.com", usuario="ana", matricula=None):
    return _um(conexao,
               "insert into aluno (email, usuario, senha_hash, "
               "numero_matricula) values (%s, %s, 'h', %s)",
               (email, usuario, matricula))


def _curso(conexao, codigo="CC"):
    curso = _um(conexao, "insert into curso (codigo, nome) values (%s, 'X')",
                (codigo,))
    grade = _um(conexao, "insert into grade_curricular (id_curso, "
                "ano_vigencia) values (%s, 2024)", (curso,))
    return curso, grade


def _vinculo(conexao, aluno, curso, grade):
    conexao.execute("insert into aluno_curso values (%s, %s, %s)",
                    (aluno, curso, grade))


def _turma(conexao):
    disciplina = _um(conexao, "insert into disciplina (codigo, nome) "
                     "values ('INF1039', 'X')")
    return _um(conexao, "insert into turma (id_disciplina, codigo, ano, "
               "semestre, capacidade) values (%s, '3WA', 2026, 2, 40)",
               (disciplina,))


def _matricula(conexao, aluno, turma):
    conexao.execute("insert into aluno_turma (id_aluno, id_turma, "
                    "sigla_status) values (%s, %s, 'EA')", (aluno, turma))


def _falta(conexao, aluno, curso, codigo="INF1039", periodo=None):
    conexao.execute("insert into falta_cursar values (%s, %s, %s, %s)",
                    (aluno, curso, codigo, periodo))


@pytest.fixture
def cenario(banco):
    banco.execute("insert into status values ('EA', 'Em andamento')")
    aluno = _aluno(banco)
    curso, grade = _curso(banco)
    _vinculo(banco, aluno, curso, grade)
    return banco, aluno, curso, grade


@precisa_de_banco
def test_aluno_novo_nasce_com_campos_opcionais_nulos(banco):
    _aluno(banco)

    linha = banco.execute(
        "select numero_matricula, cr, firebase_uid, senha_hash_legado, "
        "senha_salt_legado, criado_em from aluno").fetchone()
    assert linha[:5] == (None,) * 5
    assert linha[5] is not None


@precisa_de_banco
def test_aluno_nao_tem_coluna_de_senha_em_texto_claro(banco):
    colunas = {linha[0] for linha in banco.execute(
        "select column_name from information_schema.columns "
        "where table_name = 'aluno' and table_schema = current_schema()"
    ).fetchall()}

    assert {c for c in colunas if "senha" in c} == {
        "senha_hash", "senha_hash_legado", "senha_salt_legado"}


@precisa_de_banco
def test_banco_recusa_aluno_sem_hash_novo_e_sem_hash_legado(banco):
    _recusa(banco, "insert into aluno (email, usuario) "
                   "values ('a@x.com', 'ana')")


@precisa_de_banco
def test_aluno_migrado_so_com_hash_legado_e_aceito(banco):
    banco.execute("insert into aluno (email, usuario, senha_hash_legado, "
                  "senha_salt_legado, firebase_uid) "
                  "values ('a@x.com', 'ana', 'h', 's', 'uid')")


@precisa_de_banco
@pytest.mark.parametrize("email,usuario", [
    ("a@x.com", "outra"), ("A@X.COM", "outra"),
    ("b@x.com", "ana"), ("b@x.com", "ANA")])
def test_banco_recusa_email_ou_usuario_repetido_inclusive_pela_caixa(
        banco, email, usuario):
    _aluno(banco)
    _recusa(banco, "insert into aluno (email, usuario, senha_hash) "
                   "values (%s, %s, 'h')", (email, usuario))


@precisa_de_banco
def test_banco_recusa_matricula_e_firebase_uid_repetidos(banco):
    _aluno(banco, matricula="2211234")
    _recusa(banco, "insert into aluno (email, usuario, senha_hash, "
                   "numero_matricula) values ('b@x.com', 'b', 'h', "
                   "'2211234')")
    banco.execute("insert into aluno (email, usuario, senha_hash, "
                  "firebase_uid) values ('c@x.com', 'c', 'h', 'u')")
    _recusa(banco, "insert into aluno (email, usuario, senha_hash, "
                   "firebase_uid) values ('d@x.com', 'd', 'h', 'u')")


@precisa_de_banco
def test_varios_alunos_podem_ficar_sem_matricula(banco):
    _aluno(banco, "a@x.com", "a")
    _aluno(banco, "b@x.com", "b")


@precisa_de_banco
def test_banco_recusa_email_ou_usuario_vazio(banco):
    _recusa(banco, "insert into aluno (email, usuario, senha_hash) "
                   "values ('', 'a', 'h')")
    _recusa(banco, "insert into aluno (email, usuario, senha_hash) "
                   "values ('a@x.com', '', 'h')")


@precisa_de_banco
def test_aluno_pode_ter_varios_cursos(cenario):
    banco, aluno, _, _ = cenario
    curso2, grade2 = _curso(banco, "EC")
    _vinculo(banco, aluno, curso2, grade2)

    assert banco.execute(
        "select count(*) from aluno_curso").fetchone()[0] == 2


@precisa_de_banco
def test_banco_recusa_vinculo_repetido_de_aluno_e_curso(cenario):
    banco, aluno, curso, grade = cenario
    _recusa(banco, "insert into aluno_curso values (%s, %s, %s)",
            (aluno, curso, grade))


@precisa_de_banco
def test_banco_recusa_grade_de_outro_curso(cenario):
    banco, aluno, _, _ = cenario
    curso2, _ = _curso(banco, "EC")
    _, grade_cc = _curso(banco, "EE")
    _recusa(banco, "insert into aluno_curso values (%s, %s, %s)",
            (aluno, curso2, grade_cc))


@precisa_de_banco
def test_matricula_guarda_data_e_situacao(cenario):
    banco, aluno, _, _ = cenario
    _matricula(banco, aluno, _turma(banco))

    assert banco.execute(
        "select sigla_status, registrada_em is not null from aluno_turma"
    ).fetchone() == ("EA", True)


@precisa_de_banco
def test_banco_recusa_matricula_repetida_e_situacao_inexistente(cenario):
    banco, aluno, _, _ = cenario
    turma = _turma(banco)
    _matricula(banco, aluno, turma)
    _recusa(banco, "insert into aluno_turma (id_aluno, id_turma, "
                   "sigla_status) values (%s, %s, 'EA')", (aluno, turma))
    outro = _aluno(banco, "b@x.com", "b")
    _recusa(banco, "insert into aluno_turma (id_aluno, id_turma, "
                   "sigla_status) values (%s, %s, 'XX')", (outro, turma),
            psycopg.errors.ForeignKeyViolation)


@precisa_de_banco
def test_quantidade_de_alunos_da_turma_sobe_ao_matricular_e_desce_ao_cancelar(
        cenario):
    banco, aluno, _, _ = cenario
    outro = _aluno(banco, "b@x.com", "b")
    turma = _turma(banco)
    contar = ("select count(*) from aluno_turma where id_turma = %s")

    assert banco.execute(contar, (turma,)).fetchone()[0] == 0
    _matricula(banco, aluno, turma)
    _matricula(banco, outro, turma)
    assert banco.execute(contar, (turma,)).fetchone()[0] == 2
    banco.execute("delete from aluno_turma where id_aluno = %s "
                  "and id_turma = %s", (aluno, turma))
    assert banco.execute(contar, (turma,)).fetchone()[0] == 1


@precisa_de_banco
def test_falta_cursar_aceita_periodo_nulo_e_uma_linha_por_codigo(cenario):
    banco, aluno, curso, _ = cenario
    _falta(banco, aluno, curso, "INF1039", None)
    _falta(banco, aluno, curso, "INF1025", 3)

    _recusa(banco, "insert into falta_cursar values (%s, %s, 'INF1039', 4)",
            (aluno, curso))


@precisa_de_banco
def test_banco_recusa_falta_cursar_de_curso_nao_vinculado(cenario):
    banco, aluno, _, _ = cenario
    curso2, _ = _curso(banco, "EC")
    _recusa(banco, "insert into falta_cursar values (%s, %s, 'INF1039', 1)",
            (aluno, curso2), psycopg.errors.ForeignKeyViolation)


@precisa_de_banco
def test_apagar_aluno_apaga_vinculos_falta_cursar_e_matriculas(cenario):
    banco, aluno, curso, _ = cenario
    _falta(banco, aluno, curso)
    _matricula(banco, aluno, _turma(banco))
    banco.execute("delete from aluno where id = %s", (aluno,))

    for tabela in ("aluno_curso", "falta_cursar", "aluno_turma"):
        assert banco.execute(
            f"select count(*) from {tabela}").fetchone()[0] == 0


@precisa_de_banco
@pytest.mark.parametrize("tabela", ["curso", "grade_curricular"])
def test_banco_recusa_apagar_curso_ou_grade_com_aluno(cenario, tabela):
    banco, _, curso, grade = cenario
    chave = {"curso": curso, "grade_curricular": grade}[tabela]
    _recusa(banco, f"delete from {tabela} where id = %s", (chave,),
            psycopg.errors.ForeignKeyViolation)


@precisa_de_banco
@pytest.mark.parametrize("sql", [
    "delete from turma", "delete from disciplina"])
def test_banco_recusa_apagar_turma_ou_disciplina_com_matricula(cenario, sql):
    banco, aluno, _, _ = cenario
    _matricula(banco, aluno, _turma(banco))

    _recusa(banco, sql, (), psycopg.errors.ForeignKeyViolation)


@precisa_de_banco
@pytest.mark.parametrize("cr", [-0.1, 10.1])
def test_banco_recusa_cr_fora_de_0_a_10(banco, cr):
    _recusa(banco, "insert into aluno (email, usuario, senha_hash, cr) "
                   "values ('a@x.com', 'ana', 'h', %s)", (cr,))


@precisa_de_banco
@pytest.mark.parametrize("codigo,periodo", [
    ("inf1039", 1), ("INF103", 1), ("INF10399", 1), ("INF1039", -1)])
def test_banco_recusa_falta_cursar_com_codigo_ou_periodo_invalido(
        cenario, codigo, periodo):
    banco, aluno, curso, _ = cenario
    _recusa(banco, "insert into falta_cursar values (%s, %s, %s, %s)",
            (aluno, curso, codigo, periodo))


@precisa_de_banco
def test_banco_recusa_apagar_status_em_uso(cenario):
    banco, aluno, _, _ = cenario
    _matricula(banco, aluno, _turma(banco))

    _recusa(banco, "delete from status where sigla = 'EA'", (),
            psycopg.errors.ForeignKeyViolation)
