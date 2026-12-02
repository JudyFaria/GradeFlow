"""Grade curricular: agregado com seus períodos (spec 005, RN-02, RN-06).

`GradeCurricular` é a raiz do agregado; `Periodo` só existe dentro dela. As
regras que cruzam períodos (número e código únicos) são da raiz.
"""
from dataclasses import dataclass

from domain.codigo_curricular import CodigoCurricular, CodigoNormal
from domain.erros import DadoCurricularInvalido

LIMITE_DE_CREDITOS_POR_PERIODO = 30


@dataclass(frozen=True)
class Periodo:
    numero: int
    codigos: tuple[CodigoCurricular, ...]
    creditos_maximos: int = LIMITE_DE_CREDITOS_POR_PERIODO

    def __post_init__(self):
        if self.numero < 1:
            raise DadoCurricularInvalido(
                f"Período {self.numero}: o número deve ser 1 ou maior.")
        if self.creditos_maximos != LIMITE_DE_CREDITOS_POR_PERIODO:
            raise DadoCurricularInvalido(
                f"Período {self.numero}: o limite de créditos é "
                f"{LIMITE_DE_CREDITOS_POR_PERIODO} para todos os alunos "
                f"(recebido {self.creditos_maximos}).")
        codigos = tuple(self.codigos)
        if not codigos:
            raise DadoCurricularInvalido(
                f"Período {self.numero}: precisa de ao menos um código "
                f"curricular.")
        # Optativo e eletivo são posições e podem se repetir no período.
        _recusar_repetidos(
            [c.codigo for c in codigos if isinstance(c, CodigoNormal)],
            f"Período {self.numero}")
        object.__setattr__(self, "codigos", codigos)


@dataclass(frozen=True)
class GradeCurricular:
    codigo_curso: str
    ano_vigencia: int
    periodos: tuple[Periodo, ...]

    def __post_init__(self):
        periodos = tuple(sorted(self.periodos, key=lambda p: p.numero))
        if not periodos:
            raise DadoCurricularInvalido(
                f"Grade do curso {self.codigo_curso} ({self.ano_vigencia}): "
                f"precisa de ao menos um período.")
        numeros = [p.numero for p in periodos]
        for numero in numeros:
            if numeros.count(numero) > 1:
                raise DadoCurricularInvalido(
                    f"Grade do curso {self.codigo_curso}: período {numero} "
                    f"repetido.")
        # Optativo e eletivo são posições da grade e podem se repetir
        # entre períodos (ex.: ELO0900 nos períodos 6 e 8); o normal, não.
        _recusar_repetidos(
            [c.codigo for p in periodos for c in p.codigos
             if isinstance(c, CodigoNormal)],
            f"Grade do curso {self.codigo_curso}")
        object.__setattr__(self, "periodos", periodos)


def _recusar_repetidos(codigos: list[str], contexto: str) -> None:
    for codigo in codigos:
        if codigos.count(codigo) > 1:
            raise DadoCurricularInvalido(
                f"{contexto}: o código curricular {codigo} aparece mais de "
                f"uma vez.")
