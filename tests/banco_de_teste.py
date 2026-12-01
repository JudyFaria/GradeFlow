"""Apoio aos testes que usam PostgreSQL real (spec 006, ticket 01).

Os testes de banco só rodam com `TEST_DATABASE_URL`. A URL de teste nunca
pode ser a de `DATABASE_URL`, para os testes não tocarem o banco de produção.
"""
import os
import uuid

import pytest
from psycopg.conninfo import make_conninfo

from infra import migrar


class BancoDeTesteInseguro(Exception):
    """A URL de teste aponta para o mesmo banco da aplicação."""


def url_de_teste() -> str | None:
    url = os.environ.get("TEST_DATABASE_URL")
    if url and url == os.environ.get("DATABASE_URL"):
        raise BancoDeTesteInseguro(
            "TEST_DATABASE_URL é igual a DATABASE_URL. Os testes de banco "
            "apagam e recriam tabelas, então não rodaram. Aponte "
            "TEST_DATABASE_URL para o banco descartável "
            "(docker compose up -d --wait).")
    return url


precisa_de_banco = pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL não definida")


def url_com_schema(url: str, schema: str) -> str:
    """Conninfo que faz toda sessão trabalhar só no schema indicado."""
    return make_conninfo(url, options=f"-csearch_path={schema}")


class SchemaTemporario:
    """Schema novo e vazio, apagado ao sair, para isolar cada teste."""

    def __init__(self, url: str):
        self.url = url
        self.nome = f"teste_{uuid.uuid4().hex[:12]}"

    def __enter__(self) -> "SchemaTemporario":
        import psycopg
        with psycopg.connect(self.url, autocommit=True) as conexao:
            conexao.execute(f"create schema {self.nome}")
        return self

    def __exit__(self, *_):
        import psycopg
        with psycopg.connect(self.url, autocommit=True) as conexao:
            conexao.execute(f"drop schema {self.nome} cascade")

    @property
    def url_da_sessao(self) -> str:
        return url_com_schema(self.url, self.nome)


def conexao_migrada(schema: SchemaTemporario):
    """Conexão aberta ao schema, já com as migrações aplicadas."""
    import psycopg
    conexao = psycopg.connect(schema.url_da_sessao)
    try:
        migrar.aplicar_pendentes(conexao)
    except Exception:
        conexao.close()
        raise
    return conexao
