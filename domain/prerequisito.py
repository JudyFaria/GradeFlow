"""Pré-requisitos: grupos alternativos (OU) de itens exigidos juntos (E).

Só o item de disciplina bloqueia a movimentação; os informativos (ex.:
"118 créditos", "PORTUGUÊS (nivel 3)") são apenas exibidos (spec 005, R4).
"""
import re
from dataclasses import dataclass
from enum import Enum

from domain.codigo_academico import CodigoAcademico
from domain.erros import DadoCurricularInvalido


class TipoItemInformativo(Enum):
    CREDITOS_MINIMOS = "creditos_minimos"
    NIVEL = "nivel"
    TEXTO = "texto"


@dataclass(frozen=True)
class ItemDisciplina:
    codigo: CodigoAcademico
    bloqueia = True

    def __post_init__(self):
        object.__setattr__(
            self, "codigo",
            CodigoAcademico(self.codigo, "Item de pré-requisito"))


@dataclass(frozen=True)
class ItemInformativo:
    tipo: TipoItemInformativo
    texto: str
    bloqueia = False

    def __post_init__(self):
        if not isinstance(self.tipo, TipoItemInformativo):
            raise DadoCurricularInvalido(
                "Item de pré-requisito: informe o tipo do item "
                "(créditos mínimos, nível ou texto).")
        if not isinstance(self.texto, str) or not self.texto.strip():
            raise DadoCurricularInvalido(
                f"Item de pré-requisito do tipo {self.tipo.value!r}: o "
                f"texto não pode ser vazio.")


ItemPrerequisito = ItemDisciplina | ItemInformativo


@dataclass(frozen=True)
class GrupoPrerequisito:
    itens: tuple[ItemPrerequisito, ...]

    def __post_init__(self):
        itens = tuple(self.itens)
        if not itens:
            raise DadoCurricularInvalido(
                "Grupo de pré-requisito sem itens.")
        object.__setattr__(self, "itens", itens)


_CREDITOS = re.compile(r"\d+ créditos")
_NIVEL = re.compile(r"[^()\d]+ \(nivel \d+\)")


def classificar_item(texto: str) -> ItemPrerequisito:
    """Item como coletado -> item tipado; o texto original fica guardado.

    Código `AAA9999` é disciplina; "N créditos", créditos mínimos;
    "NOME (nivel N)", nível; o resto (inclusive texto colado, como
    "120 créditose PORTUGUÊS (nivel 3)") é texto. Só disciplina bloqueia.
    """
    if _e_codigo(texto):
        return ItemDisciplina(texto)
    if isinstance(texto, str) and _CREDITOS.fullmatch(texto):
        return ItemInformativo(TipoItemInformativo.CREDITOS_MINIMOS, texto)
    if isinstance(texto, str) and _NIVEL.fullmatch(texto):
        return ItemInformativo(TipoItemInformativo.NIVEL, texto)
    return ItemInformativo(TipoItemInformativo.TEXTO, texto)


def _e_codigo(texto) -> bool:
    try:
        CodigoAcademico(texto)
    except DadoCurricularInvalido:
        return False
    return True
