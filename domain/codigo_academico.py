"""Código acadêmico: objeto de valor `AAA9999` (spec 005, R1, D6).

Vale para códigos de disciplina e para códigos curriculares. É uma `str`
imutável que só existe se o formato estiver certo; por isso compara e
indexa como texto.
"""
import re

from domain.erros import DadoCurricularInvalido

FORMATO_DO_CODIGO = "AAA9999"
_PADRAO = re.compile(r"[A-Z]{3}[0-9]{4}")


class CodigoAcademico(str):
    __slots__ = ()

    def __new__(cls, valor, contexto: str = "Código"):
        if not isinstance(valor, str) or not _PADRAO.fullmatch(valor):
            raise DadoCurricularInvalido(
                f"{contexto}: código {valor!r} inválido; o formato "
                f"esperado é {FORMATO_DO_CODIGO} (três letras maiúsculas e "
                f"quatro dígitos).")
        return super().__new__(cls, valor)
