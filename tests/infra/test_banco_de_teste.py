"""Banco de teste (spec 006, ticket 01; RNF-16).

Garante a proteção contra apontar os testes para o banco de produção e que
o fixture `banco` entrega um schema isolado e vazio a cada teste.
"""
import pytest

from tests import banco_de_teste
from tests.banco_de_teste import precisa_de_banco


def test_sem_url_de_teste_nao_ha_banco(monkeypatch):
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)

    assert banco_de_teste.url_de_teste() is None


def test_recusa_url_de_teste_igual_a_de_producao(monkeypatch):
    url = "postgresql://u:x@producao.exemplo/db"
    monkeypatch.setenv("TEST_DATABASE_URL", url)
    monkeypatch.setenv("DATABASE_URL", url)

    with pytest.raises(banco_de_teste.BancoDeTesteInseguro) as erro:
        banco_de_teste.url_de_teste()

    assert "TEST_DATABASE_URL" in str(erro.value)
    assert "DATABASE_URL" in str(erro.value)
    assert "producao.exemplo" not in str(erro.value)


def test_aceita_url_de_teste_diferente_da_de_producao(monkeypatch):
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql://u:x@teste/db")
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:x@producao/db")

    assert banco_de_teste.url_de_teste() == "postgresql://u:x@teste/db"


@precisa_de_banco
def test_banco_comeca_com_as_tabelas_das_migracoes(banco):
    tabelas = {linha[0] for linha in banco.execute(
        "select table_name from information_schema.tables "
        "where table_schema = current_schema()").fetchall()}

    assert {"disciplina", "curso", "migracoes_aplicadas"} <= tabelas


@precisa_de_banco
def test_schema_novo_nao_ve_o_que_foi_gravado_e_confirmado_no_anterior():
    url = banco_de_teste.url_de_teste()
    with banco_de_teste.SchemaTemporario(url) as primeiro:
        with banco_de_teste.conexao_migrada(primeiro) as conexao:
            conexao.execute(
                "insert into curso (codigo, nome) values ('CC', 'Ciência')")
            conexao.commit()
            assert conexao.execute(
                "select count(*) from curso").fetchone()[0] == 1

    with banco_de_teste.SchemaTemporario(url) as segundo:
        with banco_de_teste.conexao_migrada(segundo) as conexao:
            assert conexao.execute(
                "select count(*) from curso").fetchone()[0] == 0
