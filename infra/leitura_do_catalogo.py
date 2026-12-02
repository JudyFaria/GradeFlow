"""Leitura do diretório de dados e montagem das entidades do domínio.

Lê `catalogo.json`, `cursos.json` (opcional) e `grades/*.json` e monta as
entidades da spec 005 antes de qualquer gravação (spec 006, ticket 08), de
modo que as validações do domínio valem também na carga. Dado recusado pelo
domínio sobe como `DadoCurricularInvalido`.
"""
import json
from dataclasses import dataclass, field
from pathlib import Path

from domain.codigo_curricular import (
    CodigoEletivo,
    CodigoNormal,
    CodigoOptativo,
)
from domain.disciplina import Disciplina
from domain.grade_curricular import GradeCurricular, Periodo
from domain.tipo_do_codigo import TipoDeCodigo, tipo_de_eletiva, tipo_do_codigo

NOME_CATALOGO = "catalogo.json"
NOME_CURSOS = "cursos.json"
PASTA_GRADES = "grades"


class DadosIlegiveis(Exception):
    """Arquivo ausente ou que não é JSON válido."""


@dataclass
class Anomalias:
    cursos_sem_nome: list[str] = field(default_factory=list)
    disciplinas_sem_nome: list[str] = field(default_factory=list)
    codigos_da_grade_fora_do_catalogo: list[tuple[str, str]] = field(
        default_factory=list)
    opcoes_fora_do_catalogo: list[tuple[str, str]] = field(
        default_factory=list)
    optativos_sem_opcoes: list[str] = field(default_factory=list)
    eletivos_sem_creditos: list[tuple[str, str]] = field(
        default_factory=list)


@dataclass(frozen=True)
class DisciplinaLida:
    disciplina: Disciplina
    ementa: str | None


@dataclass(frozen=True)
class GradeLida:
    curso: str
    nome_do_curso: str
    grade: GradeCurricular


@dataclass(frozen=True)
class DadosLidos:
    disciplinas: tuple[DisciplinaLida, ...]
    grades: tuple[GradeLida, ...]
    anomalias: Anomalias


def nome_legivel(identificador: str) -> str:
    """`eng_quimica` vira "Eng Quimica" (como no protótipo)."""
    return " ".join(identificador.split("_")).title()


def ler(diretorio: Path) -> DadosLidos:
    diretorio = Path(diretorio)
    anomalias = Anomalias()
    catalogo = _ler_json(diretorio / NOME_CATALOGO, obrigatorio=True)
    nomes_de_cursos = _ler_json(diretorio / NOME_CURSOS, obrigatorio=False)
    disciplinas = tuple(
        _montar_disciplina(codigo, dados, anomalias)
        for codigo, dados in sorted(catalogo.items()))
    grades = tuple(
        _montar_grade_do_arquivo(arquivo, catalogo, nomes_de_cursos,
                                 anomalias)
        for arquivo in sorted((diretorio / PASTA_GRADES).glob("*.json")))
    return DadosLidos(disciplinas, grades, anomalias)


def _ler_json(caminho: Path, obrigatorio: bool):
    if not caminho.exists():
        if obrigatorio:
            raise DadosIlegiveis(
                f"Não encontrei {caminho.name} em {caminho.parent}. "
                f"Informe o diretório de dados correto.")
        return {}
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise DadosIlegiveis(
            f"Não foi possível ler {caminho.name}: o arquivo não é um "
            f"JSON válido.") from None


def _montar_disciplina(codigo, dados, anomalias) -> DisciplinaLida:
    nome = dados.get("nome")
    if not isinstance(nome, str) or not nome.strip():
        # O catálogo traz alguns nomes vazios; o código identifica a
        # disciplina até a coleta trazer o nome.
        anomalias.disciplinas_sem_nome.append(codigo)
        nome = codigo
    disciplina = Disciplina(codigo, nome, dados.get("creditos"))
    return DisciplinaLida(disciplina, dados.get("ementa"))


def _montar_grade_do_arquivo(arquivo, catalogo, nomes_de_cursos, anomalias):
    try:
        return _montar_grade(arquivo, catalogo, nomes_de_cursos, anomalias)
    except KeyError as erro:
        raise DadosIlegiveis(
            f"{arquivo.name} tem formato inesperado: falta o campo "
            f"{erro} (esperado: 'vigencia' e 'periodos' ou 'linhas', e "
            f"'codigo' em cada opção de optativa do catálogo)."
        ) from None
    except (TypeError, AttributeError):
        raise DadosIlegiveis(
            f"{arquivo.name} tem formato inesperado: esperado 'vigencia' "
            f"e 'periodos' (código → número do período) ou 'linhas'."
        ) from None


def _montar_grade(arquivo, catalogo, nomes_de_cursos, anomalias) -> GradeLida:
    curso = arquivo.stem
    dados = _ler_json(arquivo, obrigatorio=True)
    nome = nomes_de_cursos.get(curso)
    if not nome:
        anomalias.cursos_sem_nome.append(curso)
        nome = nome_legivel(curso)
    por_periodo: dict[int, list] = {}
    normais_vistos: set[str] = set()
    for linha in sorted(_linhas(dados), key=lambda x: x["periodo"]):
        codigo = linha["codigo"]
        eletiva = tipo_de_eletiva(codigo)
        if eletiva is None and codigo not in catalogo:
            anomalias.codigos_da_grade_fora_do_catalogo.append(
                (curso, codigo))
            continue
        if eletiva is not None and not (linha.get("creditos") or 0) > 0:
            # Sem os créditos do currículo não há o que completar: o código
            # não é carregado (grade coletada antes das linhas, ou página
            # sem créditos).
            anomalias.eletivos_sem_creditos.append((curso, codigo))
            continue
        montado = _montar_codigo(
            linha, eletiva, catalogo.get(codigo, {}), catalogo, anomalias)
        if isinstance(montado, CodigoNormal):
            if codigo in normais_vistos:
                continue  # disciplina normal repetida: vale o menor período
            normais_vistos.add(codigo)
        por_periodo.setdefault(linha["periodo"], []).append(montado)
    periodos = tuple(Periodo(numero, tuple(codigos))
                     for numero, codigos in por_periodo.items())
    return GradeLida(
        curso, nome, GradeCurricular(curso, dados["vigencia"], periodos))


def _linhas(dados) -> list[dict]:
    """Linhas da grade; arquivos antigos só têm código -> período."""
    if "linhas" in dados:
        return dados["linhas"]
    return [{"periodo": numero, "codigo": codigo, "nome": None,
             "creditos": None}
            for codigo, numero in dados["periodos"].items()]


def _montar_codigo(linha, eletiva, no_catalogo, catalogo, anomalias):
    codigo = linha["codigo"]
    creditos_da_linha = linha.get("creditos")
    if eletiva is not None:
        # Os créditos a completar são os do currículo, não os da ementa.
        return CodigoEletivo(codigo, eletiva, creditos_da_linha)
    grupo = no_catalogo.get("grupo_disciplinas") or []
    nome = no_catalogo.get("nome") or linha.get("nome")
    nome = nome if isinstance(nome, str) and nome.strip() else None
    if tipo_do_codigo(codigo, nome, bool(grupo)) is TipoDeCodigo.NORMAL:
        return CodigoNormal(codigo, codigo)
    opcoes = []
    for opcao in grupo:
        if opcao["codigo"] in catalogo:
            opcoes.append(opcao["codigo"])
        else:
            anomalias.opcoes_fora_do_catalogo.append((codigo, opcao["codigo"]))
    if not opcoes:
        anomalias.optativos_sem_opcoes.append(codigo)
    creditos = creditos_da_linha
    if creditos is None:
        creditos = no_catalogo.get("creditos")
    return CodigoOptativo(codigo, tuple(opcoes), nome, creditos)
