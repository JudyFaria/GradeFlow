"""Carga do catálogo: `python -m infra.carregar [diretório de dados]`.

Popula cursos, grades por vigência, disciplinas, códigos curriculares
(normais, optativos e eletivos), pré e co-requisitos e as siglas de STATUS
a partir do diretório de dados versionado (spec 006, tickets 08 a 12;
RNF-17). Roda por comando, contra a
`DATABASE_URL` (banco de teste, banco local ou Neon), nunca na subida da
aplicação. Tudo numa única transação: qualquer erro desfaz a carga inteira.
Idempotente: só grava o que mudou.

Este módulo é só o comando e a transação; a leitura está em
`leitura_do_catalogo`, a gravação em `gravacao_do_catalogo` e o relatório em
`relatorio_da_carga`.
"""
import sys
from pathlib import Path

from caminhos import DIRETORIO_DADOS
from domain.erros import ErroDeDominio
from infra import gravacao_do_catalogo as gravacao
from infra import leitura_do_catalogo
from infra.banco import abrir_conexao
from infra.erros import ErroDeConfiguracao, ErroDeInfraestrutura
from infra.relatorio_da_carga import RelatorioDaCarga


class ErroDeCarga(Exception):
    """A carga falhou e nada foi gravado."""


def carregar(conexao, diretorio=DIRETORIO_DADOS) -> RelatorioDaCarga:
    """Lê o diretório, grava o catálogo e devolve o relatório."""
    return gravar_carga(conexao, ler_dados(diretorio))


def ler_dados(diretorio=DIRETORIO_DADOS):
    """Lê e valida os dados no domínio, sem tocar no banco."""
    try:
        return leitura_do_catalogo.ler(Path(diretorio))
    except leitura_do_catalogo.DadosIlegiveis as erro:
        raise ErroDeCarga(str(erro)) from None
    except ErroDeDominio as erro:
        raise ErroDeCarga(
            f"Carga interrompida, nada foi gravado: {erro}") from None


def gravar_carga(conexao, dados) -> RelatorioDaCarga:
    """Grava numa transação só; em qualquer erro desfaz tudo."""
    try:
        relatorio = _gravar(conexao, dados)
        conexao.commit()
    except Exception as erro:
        conexao.rollback()
        raise ErroDeCarga(
            f"A carga falhou e foi desfeita; nada foi gravado. Causa: "
            f"{_causa(erro, conexao)}.") from None
    return relatorio


def _causa(erro: Exception, conexao) -> str:
    """Tipo e primeira linha da mensagem, sem a senha do banco."""
    texto = str(erro).strip().splitlines()[0] if str(erro).strip() else ""
    senha = getattr(getattr(conexao, "info", None), "password", None)
    if senha:
        texto = "***".join(texto.split(senha))
    return f"{type(erro).__name__}: {texto}" if texto else type(erro).__name__


def _gravar(conexao, dados) -> RelatorioDaCarga:
    relatorio = RelatorioDaCarga(dados.anomalias)
    contexto = gravacao.Contexto(
        conexao, gravacao.gravar_disciplinas(conexao, dados.disciplinas))
    relatorio.disciplinas = len(contexto.ids_disciplina)
    relatorio.grupos_de_prerequisito, relatorio.pares_de_corequisito = (
        gravacao.gravar_requisitos(contexto, dados.disciplinas))
    if dados.siglas is not None:
        relatorio.siglas_gravadas = gravacao.gravar_status(
            conexao, dados.siglas)
    for curso in dados.grades:
        id_curso = gravacao.gravar_curso(
            conexao, curso.curso, curso.nome_do_curso)
        id_grade = gravacao.gravar_grade(
            conexao, id_curso, curso.grade.ano_vigencia)
        gravacao.gravar_periodos(contexto, id_grade, curso.grade)
        relatorio.grades += 1
        for periodo in curso.grade.periodos:
            relatorio.codigos_por_tipo.update(c.tipo for c in periodo.codigos)
    relatorio.cursos = len({curso.curso for curso in dados.grades})
    return relatorio


def main(argv: list[str] | None = None) -> int:
    argumentos = sys.argv[1:] if argv is None else argv
    diretorio = Path(argumentos[0]) if argumentos else DIRETORIO_DADOS
    try:
        dados = ler_dados(diretorio)
        with abrir_conexao() as conexao:
            relatorio = gravar_carga(conexao, dados)
    except (ErroDeConfiguracao, ErroDeInfraestrutura, ErroDeCarga) as erro:
        print(erro, file=sys.stderr)
        return 1
    print(relatorio.texto())
    return 0


if __name__ == "__main__":
    sys.exit(main())
