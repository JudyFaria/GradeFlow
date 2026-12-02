"""Caminhos do projeto compartilhados entre ferramentas que não se importam
(a coleta em `scrapers/` e a carga em `infra/`)."""
from pathlib import Path

# Diretório de dados versionado, resolvido a partir do próprio projeto e não
# do diretório de execução.
DIRETORIO_DADOS = Path(__file__).resolve().parent / "dados"
