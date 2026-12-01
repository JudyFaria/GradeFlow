"""`python -m infra.migrar` de ponta a ponta, como processo (spec 006, 01).

Roda o comando real contra um schema vazio do banco de teste, do jeito que
ele roda em produção (Neon), só trocando a `DATABASE_URL`.
"""
import os
import subprocess
import sys
from pathlib import Path

from infra import migrar
from infra.erros import ErroDeMigracao
from tests.banco_de_teste import precisa_de_banco

RAIZ = Path(__file__).resolve().parents[2]
TABELAS_DA_SPEC_005 = {
    "curso", "grade_curricular", "periodo", "disciplina", "codigo",
    "normal", "conjunto_optativas", "optativa_disciplina",
    "conjunto_eletivas", "eletiva_disciplina"}
TABELAS_DA_SPEC_006_02 = {
    "grupo_prerequisito", "grupo_prerequisito_item",
    "disciplina_corequisito"}
TABELAS_DA_SPEC_006_03 = {"status", "turma", "turma_horario"}
TABELAS_DA_SPEC_006_04 = {
    "aluno", "aluno_curso", "aluno_turma", "falta_cursar"}
TABELAS_DA_SPEC_006_05 = {
    "planejamento", "planejamento_disciplina", "planejamento_coluna_extra"}
TABELAS_ESPERADAS = (
    TABELAS_DA_SPEC_005 | TABELAS_DA_SPEC_006_02 | TABELAS_DA_SPEC_006_03
    | TABELAS_DA_SPEC_006_04 | TABELAS_DA_SPEC_006_05
    | {"migracoes_aplicadas"})


def _rodar(url: str) -> subprocess.CompletedProcess:
    ambiente = {**os.environ, "DATABASE_URL": url}
    return subprocess.run(
        [sys.executable, "-m", "infra.migrar"], cwd=RAIZ, env=ambiente,
        capture_output=True, text=True, encoding="utf-8")


def _tabelas(schema) -> set[str]:
    import psycopg
    with psycopg.connect(schema.url_da_sessao) as conexao:
        return {linha[0] for linha in conexao.execute(
            "select table_name from information_schema.tables "
            "where table_schema = current_schema()").fetchall()}


def _registradas(schema) -> list[tuple]:
    import psycopg
    with psycopg.connect(schema.url_da_sessao) as conexao:
        return conexao.execute(
            "select nome, aplicada_em from migracoes_aplicadas "
            "order by nome").fetchall()


@precisa_de_banco
def test_comando_cria_as_tabelas_e_repetir_nao_altera_nada(schema_vazio):
    primeira = _rodar(schema_vazio.url_da_sessao)

    assert primeira.returncode == 0, primeira.stderr
    assert "Migrações aplicadas" in primeira.stdout
    assert _tabelas(schema_vazio) == TABELAS_ESPERADAS

    registradas = _registradas(schema_vazio)
    segunda = _rodar(schema_vazio.url_da_sessao)

    assert segunda.returncode == 0, segunda.stderr
    assert "Nenhuma migração pendente." in segunda.stdout
    assert _tabelas(schema_vazio) == TABELAS_ESPERADAS
    assert _registradas(schema_vazio) == registradas


def test_comando_sai_com_erro_e_sem_a_url_quando_nao_conecta():
    url = "postgresql://u:segredo-xyz@127.0.0.1:1/nada"

    resultado = _rodar(url)

    assert resultado.returncode != 0
    assert "Não foi possível conectar" in resultado.stderr
    assert "segredo-xyz" not in resultado.stderr + resultado.stdout


def test_comando_sai_com_erro_quando_uma_migracao_falha(monkeypatch, capsys):
    class _Conexao:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    def falha(_conexao):
        raise ErroDeMigracao("A migração 0002_x.sql falhou e foi desfeita.")

    monkeypatch.setattr(migrar, "abrir_conexao", _Conexao)
    monkeypatch.setattr(migrar, "aplicar_pendentes", falha)

    assert migrar.main() == 1
    assert "0002_x.sql" in capsys.readouterr().err
