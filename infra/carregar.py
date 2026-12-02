"""Carga do catálogo: `python -m infra.carregar [diretório de dados]`.

Popula cursos, grades por vigência, disciplinas e códigos curriculares
normais e optativos a partir do diretório de dados versionado (spec 006,
ticket 08; RNF-17). Roda por comando, contra a `DATABASE_URL` (banco de
teste, banco local ou Neon), nunca na subida da aplicação. Tudo numa única
transação: qualquer erro desfaz a carga inteira. Idempotente: só grava o que
mudou.
"""
import sys
from dataclasses import dataclass
from pathlib import Path

from domain.codigo_curricular import (
    CodigoEletivo,
    CodigoNormal,
    CodigoOptativo,
)
from domain.erros import ErroDeDominio
from infra import leitura_do_catalogo
from infra.leitura_do_catalogo import Anomalias
from infra.banco import abrir_conexao
from infra.erros import ErroDeConfiguracao, ErroDeInfraestrutura

_TIPO_DO_CODIGO = {
    CodigoNormal: "normal", CodigoOptativo: "optativo",
    CodigoEletivo: "eletivo"}

DIRETORIO_DADOS = Path(__file__).resolve().parents[1] / "dados"


class ErroDeCarga(Exception):
    """A carga falhou e nada foi gravado."""


@dataclass
class Relatorio:
    anomalias: Anomalias
    cursos: int = 0
    grades: int = 0
    disciplinas: int = 0
    codigos_normais: int = 0
    codigos_optativos: int = 0
    codigos_eletivos: int = 0

    def texto(self) -> str:
        a = self.anomalias
        linhas = [
            "Carga do catálogo concluída.",
            f"Cursos: {self.cursos}",
            f"Grades: {self.grades}",
            f"Disciplinas: {self.disciplinas}",
            f"Códigos normais: {self.codigos_normais}",
            f"Códigos optativos: {self.codigos_optativos}",
            f"Códigos eletivos: {self.codigos_eletivos}"]
        linhas += _secao(
            "Cursos sem nome conhecido (usado o identificador formatado)",
            a.cursos_sem_nome)
        linhas += _secao(
            "Disciplinas sem nome no catálogo (usado o código)",
            a.disciplinas_sem_nome)
        linhas += _secao(
            "Códigos da grade sem dados no catálogo (ficaram fora da grade)",
            [f"{curso}: {codigo}"
             for curso, codigo in a.codigos_da_grade_fora_do_catalogo])
        linhas += _secao(
            "Opções de optativa sem dados no catálogo (ficaram fora)",
            [f"{codigo}: {opcao}"
             for codigo, opcao in a.opcoes_fora_do_catalogo])
        linhas += _secao(
            "Optativos sem opções coletadas (gravados com o conjunto vazio)",
            a.optativos_sem_opcoes)
        linhas += _secao(
            "Eletivos sem créditos na grade (ficaram fora; recolete a grade "
            "do curso e carregue de novo)",
            [f"{curso}: {codigo}"
             for curso, codigo in a.eletivos_sem_creditos])
        return "\n".join(linhas)


def _secao(titulo: str, itens: list[str]) -> list[str]:
    if not itens:
        return []
    return [f"{titulo}:"] + [f"  - {item}" for item in itens]


def carregar(conexao, diretorio=DIRETORIO_DADOS) -> Relatorio:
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


def gravar_carga(conexao, dados) -> Relatorio:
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


def _gravar(conexao, dados) -> Relatorio:
    relatorio = Relatorio(dados.anomalias)
    ids_disciplina = _gravar_disciplinas(conexao, dados.disciplinas)
    relatorio.disciplinas = len(ids_disciplina)
    for lida in dados.grades:
        id_curso = _gravar_curso(conexao, lida.curso, lida.nome_do_curso)
        id_grade = _gravar_grade(conexao, id_curso, lida.grade.ano_vigencia)
        relatorio.grades += 1
        _gravar_periodos(conexao, id_grade, lida.grade, ids_disciplina)
        _contar_codigos(relatorio, lida.grade)
    relatorio.cursos = len({lida.curso for lida in dados.grades})
    return relatorio


def _contar_codigos(relatorio, grade):
    for periodo in grade.periodos:
        for codigo in periodo.codigos:
            if isinstance(codigo, CodigoNormal):
                relatorio.codigos_normais += 1
            elif isinstance(codigo, CodigoEletivo):
                relatorio.codigos_eletivos += 1
            else:
                relatorio.codigos_optativos += 1


def _gravar_disciplinas(conexao, lidas) -> dict[str, int]:
    for lida in lidas:
        d = lida.disciplina
        conexao.execute(
            "insert into disciplina (codigo, nome, ementa, creditos) "
            "values (%s, %s, %s, %s) on conflict (codigo) do update set "
            "nome = excluded.nome, ementa = excluded.ementa, "
            "creditos = excluded.creditos "
            "where (disciplina.nome, disciplina.ementa, "
            "disciplina.creditos) is distinct from "
            "(excluded.nome, excluded.ementa, excluded.creditos)",
            (str(d.codigo), d.nome, lida.ementa, d.creditos))
    return {codigo: id_ for codigo, id_ in conexao.execute(
        "select codigo, id from disciplina").fetchall()}


def _gravar_curso(conexao, codigo: str, nome: str) -> int:
    conexao.execute(
        "insert into curso (codigo, nome) values (%s, %s) "
        "on conflict (codigo) do update set nome = excluded.nome "
        "where curso.nome is distinct from excluded.nome", (codigo, nome))
    return conexao.execute(
        "select id from curso where codigo = %s", (codigo,)).fetchone()[0]


def _gravar_grade(conexao, id_curso: int, ano: int) -> int:
    conexao.execute(
        "insert into grade_curricular (id_curso, ano_vigencia) "
        "values (%s, %s) on conflict (id_curso, ano_vigencia) do nothing",
        (id_curso, ano))
    return conexao.execute(
        "select id from grade_curricular "
        "where id_curso = %s and ano_vigencia = %s",
        (id_curso, ano)).fetchone()[0]


def _gravar_periodos(conexao, id_grade, grade, ids_disciplina):
    numeros = [p.numero for p in grade.periodos]
    conexao.execute(
        "delete from periodo where id_grade = %s and numero <> all(%s)",
        (id_grade, numeros))
    for periodo in grade.periodos:
        conexao.execute(
            "insert into periodo (id_grade, numero) values (%s, %s) "
            "on conflict (id_grade, numero) do nothing",
            (id_grade, periodo.numero))
        id_periodo = conexao.execute(
            "select id from periodo where id_grade = %s and numero = %s",
            (id_grade, periodo.numero)).fetchone()[0]
        posicoes = _posicoes(periodo)
        _apagar_posicoes_que_sairam(conexao, id_periodo, posicoes)
        for (codigo, ordem), item in posicoes.items():
            _gravar_codigo(conexao, id_periodo, item, ordem, ids_disciplina)


def _posicoes(periodo) -> dict:
    """(código, ordem) -> código curricular; ordem numera as repetições."""
    vistos: dict[str, int] = {}
    posicoes = {}
    for item in periodo.codigos:
        codigo = str(item.codigo)
        vistos[codigo] = vistos.get(codigo, 0) + 1
        posicoes[(codigo, vistos[codigo])] = item
    return posicoes


def _apagar_posicoes_que_sairam(conexao, id_periodo, posicoes):
    for id_codigo, codigo, ordem in conexao.execute(
            "select id, codigo, ordem from codigo where id_periodo = %s",
            (id_periodo,)).fetchall():
        if (codigo, ordem) not in posicoes:
            conexao.execute("delete from codigo where id = %s", (id_codigo,))


def _gravar_codigo(conexao, id_periodo, codigo, ordem, ids_disciplina):
    tipo = _TIPO_DO_CODIGO[type(codigo)]
    nome = creditos = None
    if isinstance(codigo, CodigoOptativo):
        nome, creditos = codigo.nome, codigo.creditos
    elif isinstance(codigo, CodigoEletivo):
        creditos = codigo.creditos_minimos
    existente = conexao.execute(
        "select id, tipo from codigo "
        "where id_periodo = %s and codigo = %s and ordem = %s",
        (id_periodo, str(codigo.codigo), ordem)).fetchone()
    if existente:
        id_codigo = existente[0]
        if existente[1] != tipo:
            # Muda de tipo no lugar: o id fica, o que o tipo antigo tinha sai.
            conexao.execute("delete from normal where id_codigo = %s",
                            (id_codigo,))
            conexao.execute("delete from conjunto_optativas "
                            "where id_codigo = %s", (id_codigo,))
            conexao.execute("delete from conjunto_eletivas "
                            "where id_codigo = %s", (id_codigo,))
        conexao.execute(
            "update codigo set tipo = %s, nome = %s, creditos = %s "
            "where id = %s and (tipo, nome, creditos) is distinct from "
            "(%s, %s, %s)",
            (tipo, nome, creditos, id_codigo, tipo, nome, creditos))
    else:
        id_codigo = conexao.execute(
            "insert into codigo "
            "(id_periodo, codigo, ordem, tipo, nome, creditos) "
            "values (%s, %s, %s, %s, %s, %s) returning id",
            (id_periodo, str(codigo.codigo), ordem, tipo, nome, creditos)
        ).fetchone()[0]
    if tipo == "eletivo":
        _gravar_eletiva(conexao, id_codigo, codigo)
    elif tipo == "normal":
        conexao.execute(
            "insert into normal (id_codigo, id_disciplina) values (%s, %s) "
            "on conflict (id_codigo) do update set "
            "id_disciplina = excluded.id_disciplina "
            "where normal.id_disciplina is distinct from "
            "excluded.id_disciplina",
            (id_codigo, ids_disciplina[str(codigo.codigo_disciplina)]))
    else:
        _gravar_opcoes(conexao, id_codigo, codigo, ids_disciplina)


def _gravar_eletiva(conexao, id_codigo, codigo):
    conexao.execute(
        "insert into conjunto_eletivas (id_codigo, tipo, creditos_minimos) "
        "values (%s, %s, %s) on conflict (id_codigo) do update set "
        "tipo = excluded.tipo, creditos_minimos = excluded.creditos_minimos "
        "where (conjunto_eletivas.tipo, conjunto_eletivas.creditos_minimos) "
        "is distinct from (excluded.tipo, excluded.creditos_minimos)",
        (id_codigo, codigo.tipo_eletiva.value, codigo.creditos_minimos))


def _gravar_opcoes(conexao, id_codigo, codigo, ids_disciplina):
    conexao.execute(
        "insert into conjunto_optativas (id_codigo) values (%s) "
        "on conflict (id_codigo) do nothing", (id_codigo,))
    id_conjunto = conexao.execute(
        "select id from conjunto_optativas where id_codigo = %s",
        (id_codigo,)).fetchone()[0]
    desejadas = [ids_disciplina[str(o)] for o in codigo.opcoes]
    atuais = [linha[0] for linha in conexao.execute(
        "select id_disciplina from optativa_disciplina "
        "where id_conjunto = %s order by ordem", (id_conjunto,)).fetchall()]
    if atuais == desejadas:
        return
    conexao.execute(
        "delete from optativa_disciplina where id_conjunto = %s",
        (id_conjunto,))
    for ordem, id_disciplina in enumerate(desejadas, start=1):
        conexao.execute(
            "insert into optativa_disciplina "
            "(id_conjunto, id_disciplina, ordem) values (%s, %s, %s)",
            (id_conjunto, id_disciplina, ordem))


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
