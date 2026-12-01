"""Acesso à rede compartilhado pelos scrapers."""
import requests

from scrapers.erros import ErroDeColeta

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
}
TEMPO_LIMITE_S = 15


def baixar(url, descricao, dica):
    """Devolve os bytes da página ou levanta ErroDeColeta em português."""
    try:
        resposta = requests.get(url, headers=HEADERS, timeout=TEMPO_LIMITE_S)
        resposta.raise_for_status()
    except requests.RequestException as erro:
        raise ErroDeColeta(
            f"Não foi possível acessar {descricao}: {erro}. {dica}") from erro
    return resposta.content
