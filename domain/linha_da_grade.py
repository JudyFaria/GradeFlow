"""Linha da grade e entrada do catálogo (spec 006, tickets 08 e 12).

`LinhaDaGrade` é o que a página do curso traz para um código: período,
código, nome e créditos. `EntradaDoCatalogo` é o que o catálogo sabe sobre
o mesmo código. A montagem da grade cruza os dois (ver `GLOSSARY.md`).
"""
from dataclasses import dataclass

from domain.codigo_academico import CodigoAcademico


@dataclass(frozen=True)
class LinhaDaGrade:
    periodo: int
    codigo: CodigoAcademico
    nome: str | None = None
    creditos: int | None = None

    def __post_init__(self):
        object.__setattr__(
            self, "codigo", CodigoAcademico(self.codigo, "Linha da grade"))


@dataclass(frozen=True)
class EntradaDoCatalogo:
    nome: str | None
    creditos: int | None
    opcoes: tuple[str, ...]


def nome_do_codigo(linha: LinhaDaGrade,
                   entrada: EntradaDoCatalogo | None) -> str | None:
    """O nome do catálogo vale; na falta dele, o da linha da grade."""
    for nome in (entrada.nome if entrada else None, linha.nome):
        if isinstance(nome, str) and nome.strip():
            return nome
    return None
