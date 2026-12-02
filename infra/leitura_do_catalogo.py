"""Leitura do diretório de dados: JSON -> entidades do domínio.

Lê `catalogo.json`, `cursos.json` (opcional) e `grades/*.json`, converte em
dados simples e entrega à montagem do domínio (`domain.montagem_da_grade`),
antes de qualquer gravação (spec 006, tickets 08 e 12). Dado recusado pelo
domínio sobe como `ErroDeDominio`; arquivo ilegível, como `DadosIlegiveis`.
"""
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from domain.disciplina import Disciplina
from domain.grade_curricular import GradeCurricular
from domain.linha_da_grade import EntradaDoCatalogo, LinhaDaGrade
from domain.montagem_da_grade import AnomaliasDaGrade, montar_grade
from domain.prerequisito import (
    GrupoPrerequisito,
    ItemInformativo,
    classificar_item,
)

NOME_CATALOGO = "catalogo.json"
NOME_CURSOS = "cursos.json"
NOME_SIGLAS = "siglas.json"
NIVEL_DAS_SIGLAS = "Graduação"
LISTA_DAS_SIGLAS = "Situação em disciplina"
PASTA_GRADES = "grades"


class DadosIlegiveis(Exception):
    """Arquivo ausente, que não é JSON válido ou fora do formato."""


@dataclass(frozen=True)
class RequisitoDaDisciplina:
    """Um requisito citado por uma disciplina (pré ou co-requisito)."""
    disciplina: str
    codigo: str


@dataclass(frozen=True)
class ItemNaoDisciplina:
    """Item de pré-requisito que não é código, com o tipo atribuído."""
    disciplina: str
    tipo: str
    texto: str


@dataclass
class AnomaliasDeRequisitos:
    """Dados de pré e co-requisitos que a carga tratou (ticket 09)."""
    prerequisitos_fora_do_catalogo: list[RequisitoDaDisciplina] = field(
        default_factory=list)
    itens_nao_disciplina: list[ItemNaoDisciplina] = field(
        default_factory=list)
    corequisitos_repetidos: list[RequisitoDaDisciplina] = field(
        default_factory=list)
    corequisitos_fora_do_catalogo: list[RequisitoDaDisciplina] = field(
        default_factory=list)


@dataclass
class Anomalias:
    """As da montagem das grades mais as da leitura dos arquivos."""
    da_montagem: AnomaliasDaGrade = field(default_factory=AnomaliasDaGrade)
    requisitos: AnomaliasDeRequisitos = field(
        default_factory=AnomaliasDeRequisitos)
    cursos_sem_nome: list[str] = field(default_factory=list)
    disciplinas_sem_nome: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class SiglaDeStatus:
    """Situação do aluno em disciplina (AP, EA, RF...), como no SAU."""
    sigla: str
    descricao: str


@dataclass(frozen=True)
class DisciplinaLida:
    disciplina: Disciplina
    ementa: str | None


@dataclass(frozen=True)
class CursoLido:
    curso: str
    nome_do_curso: str
    grade: GradeCurricular


@dataclass(frozen=True)
class DadosLidos:
    disciplinas: tuple[DisciplinaLida, ...]
    grades: tuple[CursoLido, ...]
    anomalias: Anomalias
    siglas: tuple[SiglaDeStatus, ...] | None = None  # None: sem arquivo


@dataclass(frozen=True)
class _GradeBruta:
    curso: str
    vigencia: int
    linhas: tuple[LinhaDaGrade, ...]


def nome_legivel(identificador: str) -> str:
    """`eng_quimica` vira "Eng Quimica" (como no protótipo)."""
    return " ".join(identificador.split("_")).title()


def ler(diretorio: Path) -> DadosLidos:
    diretorio = Path(diretorio)
    dados_do_catalogo = _ler_json(diretorio / NOME_CATALOGO, obrigatorio=True)
    nomes_de_cursos = _ler_json(diretorio / NOME_CURSOS, obrigatorio=False)
    # Catálogo inteiro validado de uma vez: opção de optativa sem código é
    # erro de coleta e aparece mesmo que nenhuma grade a use.
    catalogo = _com_formato(
        NOME_CATALOGO, lambda: _entradas(dados_do_catalogo))
    brutas = [_ler_grade_do_arquivo(arquivo) for arquivo in sorted(
        (diretorio / PASTA_GRADES).glob("*.json"))]
    requisitos = AnomaliasDeRequisitos()
    disciplinas, disciplinas_sem_nome = _montar_disciplinas(
        dados_do_catalogo, _nomes_nas_grades(brutas), requisitos)
    cursos, da_montagem, cursos_sem_nome = _montar_cursos(
        brutas, catalogo, nomes_de_cursos)
    return DadosLidos(
        disciplinas, cursos,
        Anomalias(da_montagem, requisitos, cursos_sem_nome,
                  disciplinas_sem_nome),
        _ler_siglas(diretorio / NOME_SIGLAS))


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


def _com_formato(nome_do_arquivo: str, converter):
    try:
        return converter()
    except KeyError as erro:
        raise DadosIlegiveis(
            f"{nome_do_arquivo} tem formato inesperado: falta o campo "
            f"{erro} (grade: 'vigencia' e 'periodos' ou 'linhas'; "
            f"catálogo: 'codigo' em cada opção de optativa).") from None
    except (TypeError, AttributeError):
        raise DadosIlegiveis(
            f"{nome_do_arquivo} tem formato inesperado: confira os campos "
            f"e seus tipos.") from None


def _entradas(dados_do_catalogo: dict) -> dict[str, EntradaDoCatalogo]:
    return {
        codigo: EntradaDoCatalogo(
            dados.get("nome"), dados.get("creditos"),
            tuple(o["codigo"] for o in dados.get("grupo_disciplinas") or []))
        for codigo, dados in dados_do_catalogo.items()}


def _ler_grade_do_arquivo(arquivo: Path) -> _GradeBruta:
    return _com_formato(arquivo.name, lambda: _ler_grade(arquivo))


def _ler_grade(arquivo: Path) -> _GradeBruta:
    dados = _ler_json(arquivo, obrigatorio=True)
    if "linhas" in dados:
        linhas = tuple(
            LinhaDaGrade(linha["periodo"], linha["codigo"], linha.get("nome"),
                         linha.get("creditos")) for linha in dados["linhas"])
    else:  # grade coletada antes das linhas: só código -> período
        linhas = tuple(
            LinhaDaGrade(periodo, codigo)
            for codigo, periodo in dados["periodos"].items())
    return _GradeBruta(arquivo.stem, dados["vigencia"], linhas)


def _nomes_nas_grades(brutas) -> dict[str, str]:
    nomes: dict[str, str] = {}
    for bruta in brutas:
        for linha in bruta.linhas:
            if linha.nome and linha.nome.strip():
                nomes.setdefault(str(linha.codigo), linha.nome)
    return nomes


def _ler_siglas(caminho: Path) -> tuple[SiglaDeStatus, ...] | None:
    """Só a lista "situação em disciplina" da Graduação; None sem arquivo."""
    if not caminho.exists():
        return None
    dados = _ler_json(caminho, obrigatorio=True)
    return _com_formato(NOME_SIGLAS, lambda: tuple(
        SiglaDeStatus(item["sigla"], item["descricao"]) for item in dados
        if item["nivel"] == NIVEL_DAS_SIGLAS
        and item["lista"] == LISTA_DAS_SIGLAS))


def _montar_requisitos(codigo, dados, catalogo, anomalias):
    """Grupos de pré-requisito e co-requisitos da disciplina, tipados.

    Cada anomalia vai para `anomalias`; o domínio recusa o requisito que a
    disciplina faz a si mesma.
    """
    grupos = []
    for grupo in dados.get("pre_requisitos") or []:
        itens = tuple(classificar_item(texto) for texto in grupo)
        for item in itens:
            if isinstance(item, ItemInformativo):
                anomalias.itens_nao_disciplina.append(ItemNaoDisciplina(
                    codigo, item.tipo.value, item.texto))
            elif item.codigo not in catalogo and item.codigo != codigo:
                ausente = RequisitoDaDisciplina(codigo, str(item.codigo))
                if ausente not in anomalias.prerequisitos_fora_do_catalogo:
                    anomalias.prerequisitos_fora_do_catalogo.append(ausente)
        if itens:
            grupos.append(GrupoPrerequisito(itens))
    coletados = list(dados.get("co_requisitos") or [])
    for repetido, vezes in Counter(coletados).items():
        if vezes > 1:
            anomalias.corequisitos_repetidos.append(
                RequisitoDaDisciplina(codigo, repetido))
    for citado in dict.fromkeys(coletados):
        if citado not in catalogo:
            anomalias.corequisitos_fora_do_catalogo.append(
                RequisitoDaDisciplina(codigo, citado))
    return tuple(grupos), tuple(coletados)


def _montar_disciplinas(dados_do_catalogo, nomes_nas_grades, anomalias):
    """Disciplinas do catálogo e os códigos que ficaram sem nome nenhum."""
    disciplinas, sem_nome = [], []
    for codigo, dados in sorted(dados_do_catalogo.items()):
        nome = dados.get("nome")
        if not isinstance(nome, str) or not nome.strip():
            # O catálogo traz alguns nomes vazios: vale o nome da grade; sem
            # ele, o código identifica a disciplina até a coleta trazê-lo.
            nome = nomes_nas_grades.get(codigo)
            if nome is None:
                sem_nome.append(codigo)
                nome = codigo
        grupos, co_requisitos = _montar_requisitos(
            codigo, dados, dados_do_catalogo, anomalias)
        disciplinas.append(DisciplinaLida(
            Disciplina(codigo, nome, dados.get("creditos"), grupos,
                       co_requisitos),
            dados.get("ementa")))
    return tuple(disciplinas), sem_nome


def _montar_cursos(brutas, catalogo, nomes_de_cursos):
    """Cursos com a grade montada, as anomalias das grades e os cursos sem
    nome conhecido."""
    cursos, sem_nome = [], []
    anomalias = AnomaliasDaGrade()
    for bruta in brutas:
        montada = montar_grade(
            bruta.curso, bruta.vigencia, bruta.linhas, catalogo)
        anomalias = anomalias.acrescentar(montada.anomalias)
        nome = nomes_de_cursos.get(bruta.curso)
        if not nome:
            sem_nome.append(bruta.curso)
            nome = nome_legivel(bruta.curso)
        cursos.append(CursoLido(bruta.curso, nome, montada.grade))
    return tuple(cursos), anomalias, sem_nome
