"""Diretório de dados versionado e gravação segura dos arquivos da coleta."""
import json
import os
import tempfile
from pathlib import Path

from scrapers.erros import ErroDeColeta

DIRETORIO_DADOS = Path(__file__).resolve().parents[1] / "dados"

NOME_FILA = "fila_scraping.json"
NOME_CATALOGO = "catalogo.json"
NOME_CODIGOS = "codigos.json"
NOME_SIGLAS = "siglas.json"


def caminho_do_catalogo(diretorio=DIRETORIO_DADOS):
    return Path(diretorio) / NOME_CATALOGO


def caminho_dos_codigos(diretorio=DIRETORIO_DADOS):
    return Path(diretorio) / NOME_CODIGOS


def caminho_das_siglas(diretorio=DIRETORIO_DADOS):
    return Path(diretorio) / NOME_SIGLAS


def caminho_da_grade(curso, diretorio=DIRETORIO_DADOS):
    return Path(diretorio) / "grades" / f"{curso}.json"


def ler_json(caminho, padrao=None):
    caminho = Path(caminho)
    if not caminho.exists():
        return padrao
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError) as erro:
        raise ErroDeColeta(
            f"Não foi possível ler '{caminho.name}': {erro}") from erro


def gravar_json(caminho, conteudo):
    """Grava de uma vez só: se algo falhar, o arquivo antigo fica intacto."""
    caminho = Path(caminho)
    try:
        texto = json.dumps(conteudo, ensure_ascii=False, indent=4)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        descritor, temporario = tempfile.mkstemp(
            dir=caminho.parent, suffix=".tmp")
    except (TypeError, ValueError, OSError) as erro:
        raise ErroDeColeta(
            f"Não foi possível gravar '{caminho.name}': {erro}") from erro
    try:
        with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
            arquivo.write(texto)
        os.replace(temporario, caminho)
    except OSError as erro:
        Path(temporario).unlink(missing_ok=True)
        raise ErroDeColeta(
            f"Não foi possível gravar '{caminho.name}': {erro}") from erro


def ler_fila_de_pedidos(diretorio=DIRETORIO_DADOS):
    """Códigos pedidos por alunos no protótipo; vazio se não houver fila."""
    return ler_json(Path(diretorio) / NOME_FILA, padrao=[])
