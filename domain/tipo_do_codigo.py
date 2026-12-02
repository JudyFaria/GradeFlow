"""Classificação do código curricular de uma grade (spec 006, 08 e 12).

A PUC não informa o tipo: ele se reconhece pelo código e pelo nome que a
grade ou o catálogo dão a ele (RN-05, RN-15).
- eletivo: código `ELO` (orientação), `ELL` (livre) ou `ELD` (departamento,
  tratado como livre);
- optativo: tem conjunto de opções coletado, ou o nome começa com "Optativ"
  (conjunto ainda não coletado);
- normal: os demais.
"""
from dataclasses import dataclass

from domain.codigo_curricular import TipoDeCodigo, TipoEletiva
from domain.linha_da_grade import (
    EntradaDoCatalogo,
    LinhaDaGrade,
    nome_do_codigo,
)

_ELETIVAS_PELO_PREFIXO = {
    "ELO": TipoEletiva.ORIENTACAO,
    "ELL": TipoEletiva.LIVRE,
    "ELD": TipoEletiva.LIVRE}
_PREFIXO_DE_NOME_OPTATIVO = "OPTATIV"


@dataclass(frozen=True)
class Classificacao:
    """Tipo do código, tipo de eletiva (só no eletivo) e o nome que vale."""
    tipo: TipoDeCodigo
    tipo_eletiva: TipoEletiva | None = None
    nome: str | None = None


def classificar_codigo(linha: LinhaDaGrade,
                       entrada: EntradaDoCatalogo | None) -> Classificacao:
    nome = nome_do_codigo(linha, entrada)
    eletiva = _ELETIVAS_PELO_PREFIXO.get(linha.codigo[:3])
    if eletiva is not None:
        return Classificacao(TipoDeCodigo.ELETIVO, eletiva, nome)
    if (entrada and entrada.opcoes) or (
            nome and nome.upper().startswith(_PREFIXO_DE_NOME_OPTATIVO)):
        return Classificacao(TipoDeCodigo.OPTATIVO, None, nome)
    return Classificacao(TipoDeCodigo.NORMAL, None, nome)
