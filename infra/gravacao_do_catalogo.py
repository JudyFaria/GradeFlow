"""Gravação do catálogo no PostgreSQL (spec 006, tickets 08 e 12).

Uma função por agregado (disciplina, curso, grade, período, código) e um
gravador por tipo de código. Idempotente: só escreve o que mudou. Não faz
commit nem rollback: a transação é de quem chama (`infra.carregar`).
"""
from dataclasses import dataclass
from typing import Any, Protocol, TypeVar

from domain.codigo_curricular import (
    CodigoCurricular,
    CodigoEletivo,
    CodigoNormal,
    CodigoOptativo,
    TipoDeCodigo,
)
from domain.prerequisito import ItemDisciplina

C = TypeVar("C", bound=CodigoCurricular, contravariant=True)


@dataclass(frozen=True)
class Contexto:
    """O que toda gravação do catálogo usa: a conexão (e a transação dela) e
    o id de cada disciplina já gravada (código -> id)."""
    conexao: Any
    ids_disciplina: dict[str, int]


class GravadorDeCodigo(Protocol[C]):
    """O que cada tipo de código sabe gravar; tipo novo é gravador novo.

    `colunas` devolve (nome, créditos) da linha de `codigo`; `gravar` escreve
    o que é só do tipo (a tabela filha); `apagar` remove essa parte quando o
    código muda de tipo no lugar.
    """
    tipo: TipoDeCodigo

    def colunas(self, codigo: C) -> tuple[str | None, int | None]: ...

    def gravar(self, contexto: Contexto, id_codigo: int,
               codigo: C) -> None: ...

    def apagar(self, contexto: Contexto, id_codigo: int) -> None: ...


class _GravadorDeNormal:
    tipo = CodigoNormal.tipo

    def colunas(self, codigo: CodigoNormal):
        return None, None

    def gravar(self, contexto, id_codigo, codigo):
        contexto.conexao.execute(
            "insert into normal (id_codigo, id_disciplina) values (%s, %s) "
            "on conflict (id_codigo) do update set "
            "id_disciplina = excluded.id_disciplina "
            "where normal.id_disciplina is distinct from "
            "excluded.id_disciplina",
            (id_codigo,
             contexto.ids_disciplina[str(codigo.codigo_disciplina)]))

    def apagar(self, contexto, id_codigo):
        contexto.conexao.execute(
            "delete from normal where id_codigo = %s", (id_codigo,))


class _GravadorDeOptativo:
    tipo = CodigoOptativo.tipo

    def colunas(self, codigo: CodigoOptativo):
        return codigo.nome, codigo.creditos

    def gravar(self, contexto, id_codigo, codigo):
        conexao = contexto.conexao
        conexao.execute(
            "insert into conjunto_optativas (id_codigo) values (%s) "
            "on conflict (id_codigo) do nothing", (id_codigo,))
        id_conjunto = conexao.execute(
            "select id from conjunto_optativas where id_codigo = %s",
            (id_codigo,)).fetchone()[0]
        desejadas = [contexto.ids_disciplina[str(o)] for o in codigo.opcoes]
        atuais = [linha[0] for linha in conexao.execute(
            "select id_disciplina from optativa_disciplina "
            "where id_conjunto = %s order by ordem",
            (id_conjunto,)).fetchall()]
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

    def apagar(self, contexto, id_codigo):
        contexto.conexao.execute(
            "delete from conjunto_optativas where id_codigo = %s",
            (id_codigo,))


class _GravadorDeEletivo:
    tipo = CodigoEletivo.tipo

    def colunas(self, codigo: CodigoEletivo):
        return None, codigo.creditos_minimos

    def gravar(self, contexto, id_codigo, codigo):
        contexto.conexao.execute(
            "insert into conjunto_eletivas "
            "(id_codigo, tipo, creditos_minimos) values (%s, %s, %s) "
            "on conflict (id_codigo) do update set "
            "tipo = excluded.tipo, "
            "creditos_minimos = excluded.creditos_minimos "
            "where (conjunto_eletivas.tipo, "
            "conjunto_eletivas.creditos_minimos) is distinct from "
            "(excluded.tipo, excluded.creditos_minimos)",
            (id_codigo, codigo.tipo_eletiva.value, codigo.creditos_minimos))

    def apagar(self, contexto, id_codigo):
        contexto.conexao.execute(
            "delete from conjunto_eletivas where id_codigo = %s",
            (id_codigo,))


GRAVADORES: dict[TipoDeCodigo, GravadorDeCodigo[Any]] = {
    g.tipo: g for g in (
        _GravadorDeNormal(), _GravadorDeOptativo(),
        _GravadorDeEletivo())}


def gravar_disciplinas(conexao, lidas) -> dict[str, int]:
    """Grava as disciplinas e devolve código -> id."""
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


def gravar_curso(conexao, codigo: str, nome: str) -> int:
    conexao.execute(
        "insert into curso (codigo, nome) values (%s, %s) "
        "on conflict (codigo) do update set nome = excluded.nome "
        "where curso.nome is distinct from excluded.nome", (codigo, nome))
    return conexao.execute(
        "select id from curso where codigo = %s", (codigo,)).fetchone()[0]


def gravar_grade(conexao, id_curso: int, ano: int) -> int:
    conexao.execute(
        "insert into grade_curricular (id_curso, ano_vigencia) "
        "values (%s, %s) on conflict (id_curso, ano_vigencia) do nothing",
        (id_curso, ano))
    return conexao.execute(
        "select id from grade_curricular "
        "where id_curso = %s and ano_vigencia = %s",
        (id_curso, ano)).fetchone()[0]


def gravar_periodos(contexto: Contexto, id_grade: int, grade) -> None:
    conexao = contexto.conexao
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
        for (_, ordem), codigo in posicoes.items():
            id_codigo = _gravar_linha_do_codigo(
                conexao, id_periodo, ordem, codigo, contexto)
            GRAVADORES[codigo.tipo].gravar(contexto, id_codigo, codigo)


def _posicoes(periodo) -> dict:
    """(código, ordem) -> código curricular; ordem numera as repetições."""
    vistos: dict[str, int] = {}
    posicoes = {}
    for codigo in periodo.codigos:
        chave = str(codigo.codigo)
        vistos[chave] = vistos.get(chave, 0) + 1
        posicoes[(chave, vistos[chave])] = codigo
    return posicoes


def _apagar_posicoes_que_sairam(conexao, id_periodo, posicoes) -> None:
    for id_codigo, codigo, ordem in conexao.execute(
            "select id, codigo, ordem from codigo where id_periodo = %s",
            (id_periodo,)).fetchall():
        if (codigo, ordem) not in posicoes:
            conexao.execute("delete from codigo where id = %s", (id_codigo,))


def _gravar_linha_do_codigo(conexao, id_periodo, ordem, codigo,
                            contexto) -> int:
    """Insere ou atualiza a linha de `codigo` e devolve o id da posição.

    Se o tipo mudou, a linha muda no lugar (o id fica) e o que era só do
    tipo antigo é apagado.
    """
    nome, creditos = GRAVADORES[codigo.tipo].colunas(codigo)
    tipo = codigo.tipo.value
    existente = conexao.execute(
        "select id, tipo from codigo "
        "where id_periodo = %s and codigo = %s and ordem = %s",
        (id_periodo, str(codigo.codigo), ordem)).fetchone()
    if existente is None:
        return conexao.execute(
            "insert into codigo "
            "(id_periodo, codigo, ordem, tipo, nome, creditos) "
            "values (%s, %s, %s, %s, %s, %s) returning id",
            (id_periodo, str(codigo.codigo), ordem, tipo, nome, creditos)
        ).fetchone()[0]
    id_codigo, tipo_antigo = existente
    if tipo_antigo != tipo:
        GRAVADORES[TipoDeCodigo(tipo_antigo)].apagar(contexto, id_codigo)
    conexao.execute(
        "update codigo set tipo = %s, nome = %s, creditos = %s "
        "where id = %s and (tipo, nome, creditos) is distinct from "
        "(%s, %s, %s)",
        (tipo, nome, creditos, id_codigo, tipo, nome, creditos))
    return id_codigo


def gravar_requisitos(contexto: Contexto, lidas) -> tuple[int, int]:
    """Grava pré-requisitos (grupos e itens) e co-requisitos (pares).

    Devolve (grupos, pares de co-requisito) gravados. O grupo mantém o id
    enquanto o conteúdo (itens, ordem e referências) não muda; só o grupo
    alterado é recriado.
    """
    conexao = contexto.conexao
    ids = contexto.ids_disciplina
    grupos = 0
    pares: set[tuple[int, int]] = set()
    for lida in lidas:
        disciplina = lida.disciplina
        id_disciplina = ids[str(disciplina.codigo)]
        desejados = [
            [_item_a_gravar(item, ids) for item in grupo.itens]
            for grupo in disciplina.grupos_prerequisito]
        _gravar_grupos(conexao, id_disciplina, desejados)
        grupos += len(desejados)
        for citado in disciplina.co_requisitos:
            if str(citado) in ids:
                pares.add(tuple(sorted((id_disciplina, ids[str(citado)]))))
    _gravar_corequisitos(conexao, pares)
    return grupos, len(pares)


def _item_a_gravar(item, ids) -> tuple:
    """(tipo, código, id da disciplina, texto) como fica na linha."""
    if isinstance(item, ItemDisciplina):
        return ("disciplina", str(item.codigo),
                ids.get(str(item.codigo)), None)
    return (item.tipo.value, None, None, item.texto)


def _gravar_grupos(conexao, id_disciplina: int, desejados: list) -> None:
    mantidos = set()
    for id_grupo, ordem in conexao.execute(
            "select id, ordem from grupo_prerequisito "
            "where id_disciplina = %s", (id_disciplina,)).fetchall():
        if ordem <= len(desejados) and _itens_do_grupo(
                conexao, id_grupo) == desejados[ordem - 1]:
            mantidos.add(ordem)
        else:
            conexao.execute(
                "delete from grupo_prerequisito where id = %s", (id_grupo,))
    for ordem, itens in enumerate(desejados, start=1):
        if ordem in mantidos:
            continue
        id_grupo = conexao.execute(
            "insert into grupo_prerequisito (id_disciplina, ordem) "
            "values (%s, %s) returning id",
            (id_disciplina, ordem)).fetchone()[0]
        for posicao, item in enumerate(itens, start=1):
            conexao.execute(
                "insert into grupo_prerequisito_item (id_grupo, ordem, tipo, "
                "codigo, id_disciplina, texto) values "
                "(%s, %s, %s, %s, %s, %s)", (id_grupo, posicao, *item))


def _itens_do_grupo(conexao, id_grupo: int) -> list:
    return [tuple(linha) for linha in conexao.execute(
        "select tipo, codigo, id_disciplina, texto "
        "from grupo_prerequisito_item where id_grupo = %s order by ordem",
        (id_grupo,)).fetchall()]


def _gravar_corequisitos(conexao, pares: set) -> None:
    atuais = {tuple(linha) for linha in conexao.execute(
        "select id_disciplina_menor, id_disciplina_maior "
        "from disciplina_corequisito").fetchall()}
    for menor, maior in atuais - pares:
        conexao.execute(
            "delete from disciplina_corequisito "
            "where id_disciplina_menor = %s and id_disciplina_maior = %s",
            (menor, maior))
    for menor, maior in sorted(pares - atuais):
        conexao.execute(
            "insert into disciplina_corequisito "
            "(id_disciplina_menor, id_disciplina_maior) values (%s, %s)",
            (menor, maior))


def gravar_status(conexao, siglas) -> int:
    """Grava as siglas de situação; devolve quantas foram gravadas ou
    tiveram a descrição atualizada (as iguais não são tocadas)."""
    alteradas = 0
    for item in siglas:
        alteradas += conexao.execute(
            "insert into status (sigla, descricao) values (%s, %s) "
            "on conflict (sigla) do update set descricao = excluded.descricao "
            "where status.descricao is distinct from excluded.descricao",
            (item.sigla, item.descricao)).rowcount
    return alteradas
