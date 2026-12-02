"""Tipo do código curricular de uma grade (spec 006, ticket 08; RN-05, RN-15).

A PUC não informa o tipo: ele se reconhece pelo código e pelo nome que a
grade dá a ele.
- eletivo: código `ELO` (orientação), `ELL` (livre) ou `ELD` (departamento,
  tratado como livre);
- optativo: tem conjunto de opções coletado, ou o nome começa com "Optativ"
  (conjunto ainda não coletado);
- normal: os demais.
"""
from enum import Enum

from domain.codigo_academico import CodigoAcademico
from domain.codigo_curricular import TipoEletiva

_ELETIVAS_PELO_PREFIXO = {
    "ELO": TipoEletiva.ORIENTACAO,
    "ELL": TipoEletiva.LIVRE,
    "ELD": TipoEletiva.LIVRE}
_PREFIXO_DE_NOME_OPTATIVO = "OPTATIV"


class TipoDeCodigo(Enum):
    NORMAL = "normal"
    OPTATIVO = "optativo"
    ELETIVO = "eletivo"


def tipo_de_eletiva(codigo: str) -> TipoEletiva | None:
    """Livre ou de orientação, se o código é de eletiva; senão `None`."""
    return _ELETIVAS_PELO_PREFIXO.get(
        CodigoAcademico(codigo, "Código curricular")[:3])


def tipo_do_codigo(codigo: str, nome: str | None,
                   tem_opcoes: bool) -> TipoDeCodigo:
    if tipo_de_eletiva(codigo) is not None:
        return TipoDeCodigo.ELETIVO
    if tem_opcoes or _nome_de_optativo(nome):
        return TipoDeCodigo.OPTATIVO
    return TipoDeCodigo.NORMAL


def _nome_de_optativo(nome: str | None) -> bool:
    return bool(nome) and nome.upper().startswith(_PREFIXO_DE_NOME_OPTATIVO)
