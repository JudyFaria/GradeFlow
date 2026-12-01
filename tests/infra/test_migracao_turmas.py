"""Schema de turmas e STATUS (spec 006, ticket 03; RN-07, RN-08, RF-50)."""
import psycopg
import pytest

from tests.banco_de_teste import precisa_de_banco


def _recusa(conexao, sql, params=()):
    with pytest.raises(psycopg.errors.IntegrityError):
        conexao.execute(sql, params)
    conexao.rollback()


def _disciplina(conexao, codigo="INF1039"):
    return conexao.execute(
        "insert into disciplina (codigo, nome) values (%s, 'X') "
        "returning id", (codigo,)).fetchone()[0]


def _turma(conexao, id_disciplina, codigo="3WA", ano=2026, semestre=2,
           capacidade=40):
    return conexao.execute(
        "insert into turma (id_disciplina, codigo, ano, semestre, "
        "capacidade) values (%s, %s, %s, %s, %s) returning id",
        (id_disciplina, codigo, ano, semestre, capacidade)).fetchone()[0]


def _horario(conexao, id_turma, dia=1, inicio="09:00", fim="11:00",
             sala="L100"):
    conexao.execute(
        "insert into turma_horario (id_turma, dia_semana, hora_inicio, "
        "hora_fim, sala) values (%s, %s, %s, %s, %s)",
        (id_turma, dia, inicio, fim, sala))


@pytest.fixture
def turma(banco):
    disciplina = _disciplina(banco)
    return banco, disciplina, _turma(banco, disciplina)


@precisa_de_banco
def test_status_guarda_sigla_e_descricao(banco):
    banco.execute("insert into status values ('EA', 'Em andamento')")

    assert banco.execute(
        "select descricao from status where sigla = 'EA'"
    ).fetchone()[0] == "Em andamento"


@precisa_de_banco
@pytest.mark.parametrize("sigla,descricao", [
    ("AP", ""), ("", "Aprovado"), ("AP", None)])
def test_banco_recusa_status_vazio_ou_nulo(banco, sigla, descricao):
    _recusa(banco, "insert into status values (%s, %s)", (sigla, descricao))


@precisa_de_banco
def test_banco_recusa_sigla_de_status_repetida(banco):
    banco.execute("insert into status values ('AP', 'Aprovado')")
    _recusa(banco, "insert into status values ('AP', 'Outro')")


@precisa_de_banco
def test_turma_nao_tem_colunas_de_status_nem_de_quantidade(banco):
    colunas = {linha[0] for linha in banco.execute(
        "select column_name from information_schema.columns "
        "where table_name = 'turma' and table_schema = current_schema()"
    ).fetchall()}

    assert colunas == {"id", "id_disciplina", "codigo", "ano", "semestre",
                       "capacidade"}


@precisa_de_banco
@pytest.mark.parametrize("capacidade", [0, -1])
def test_banco_recusa_capacidade_nao_positiva(banco, capacidade):
    _recusa(banco, "insert into turma (id_disciplina, codigo, ano, "
                   "semestre, capacidade) values (%s, '3WA', 2026, 1, %s)",
            (_disciplina(banco), capacidade))


@precisa_de_banco
@pytest.mark.parametrize("semestre", [0, 3])
def test_banco_recusa_semestre_fora_de_1_e_2(banco, semestre):
    _recusa(banco, "insert into turma (id_disciplina, codigo, ano, "
                   "semestre, capacidade) values (%s, '3WA', 2026, %s, 10)",
            (_disciplina(banco), semestre))


@precisa_de_banco
def test_banco_recusa_codigo_repetido_na_disciplina_e_periodo(turma):
    banco, disciplina, _ = turma
    _recusa(banco, "insert into turma (id_disciplina, codigo, ano, "
                   "semestre, capacidade) values (%s, '3WA', 2026, 2, 10)",
            (disciplina,))


@precisa_de_banco
def test_mesmo_codigo_vale_em_outro_periodo_ou_disciplina(turma):
    banco, disciplina, _ = turma
    _turma(banco, disciplina, ano=2027)
    _turma(banco, disciplina, semestre=1)
    _turma(banco, _disciplina(banco, "INF1040"))


@precisa_de_banco
def test_turma_aceita_varios_horarios(turma):
    banco, _, id_turma = turma
    _horario(banco, id_turma, dia=1)
    _horario(banco, id_turma, dia=3, inicio="13:00", fim="15:00")

    assert banco.execute(
        "select count(*) from turma_horario").fetchone()[0] == 2


@precisa_de_banco
@pytest.mark.parametrize("dia", [0, 6])
def test_banco_recusa_dia_fora_de_segunda_a_sexta(turma, dia):
    banco, _, id_turma = turma
    _recusa(banco, "insert into turma_horario (id_turma, dia_semana, "
                   "hora_inicio, hora_fim, sala) "
                   "values (%s, %s, '09:00', '11:00', 'L1')",
            (id_turma, dia))


@precisa_de_banco
@pytest.mark.parametrize("inicio,fim", [("11:00", "09:00"),
                                        ("09:00", "09:00")])
def test_banco_recusa_inicio_nao_menor_que_fim(turma, inicio, fim):
    banco, _, id_turma = turma
    _recusa(banco, "insert into turma_horario (id_turma, dia_semana, "
                   "hora_inicio, hora_fim, sala) "
                   "values (%s, 1, %s, %s, 'L1')", (id_turma, inicio, fim))


@precisa_de_banco
def test_banco_recusa_sala_vazia(turma):
    banco, _, id_turma = turma
    _recusa(banco, "insert into turma_horario (id_turma, dia_semana, "
                   "hora_inicio, hora_fim, sala) "
                   "values (%s, 1, '09:00', '11:00', '')", (id_turma,))


@precisa_de_banco
def test_banco_recusa_mesmo_dia_e_inicio_na_turma(turma):
    banco, _, id_turma = turma
    _horario(banco, id_turma)
    _recusa(banco, "insert into turma_horario (id_turma, dia_semana, "
                   "hora_inicio, hora_fim, sala) "
                   "values (%s, 1, '09:00', '10:00', 'L2')", (id_turma,))


@precisa_de_banco
def test_apagar_turma_apaga_os_horarios(turma):
    banco, _, id_turma = turma
    _horario(banco, id_turma)
    banco.execute("delete from turma where id = %s", (id_turma,))

    assert banco.execute(
        "select count(*) from turma_horario").fetchone()[0] == 0


@precisa_de_banco
def test_banco_recusa_apagar_disciplina_com_turma(turma):
    banco, disciplina, _ = turma
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        banco.execute("delete from disciplina where id = %s", (disciplina,))
    banco.rollback()
