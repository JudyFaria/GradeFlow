class ErroDeColeta(Exception):
    """Falha esperada da coleta (rede, página fora do formato, gravação).

    A mensagem é em português e diz o que aconteceu; nenhum arquivo
    existente é alterado quando ela é levantada.
    """
