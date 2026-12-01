import pytest

from tests import banco_de_teste


@pytest.fixture
def schema_vazio():
    """Schema temporário vazio; devolve o objeto com a URL da sessão."""
    url = banco_de_teste.url_de_teste()
    if not url:
        pytest.skip("TEST_DATABASE_URL não definida")
    with banco_de_teste.SchemaTemporario(url) as schema:
        yield schema


@pytest.fixture
def banco(schema_vazio):
    """Conexão a um schema temporário já migrado, isolado por teste."""
    conexao = banco_de_teste.conexao_migrada(schema_vazio)
    try:
        yield conexao
    finally:
        conexao.close()
