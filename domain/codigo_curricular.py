"""Códigos curriculares: objetos de valor de uma grade (spec 005, RN-05).

Cada tipo de código carrega só os dados e as regras que lhe pertencem:
- `CodigoNormal`: corresponde a uma disciplina;
- `CodigoOptativo`: o aluno escolhe uma disciplina de um conjunto;
- `CodigoEletivo`: total de créditos a completar com disciplinas que o aluno
  adiciona.
"""
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from domain.codigo_academico import CodigoAcademico
from domain.disciplina import Disciplina
from domain.erros import DadoCurricularInvalido


class TipoEletiva(Enum):
    LIVRE = "livre"
    ORIENTACAO = "orientacao"


@dataclass(frozen=True)
class CodigoCurricular:
    """Base dos códigos curriculares; use um dos tipos concretos."""
    codigo: CodigoAcademico

    def __post_init__(self):
        object.__setattr__(
            self, "codigo", CodigoAcademico(self.codigo, "Código curricular"))


@dataclass(frozen=True)
class CodigoNormal(CodigoCurricular):
    codigo_disciplina: CodigoAcademico

    def __post_init__(self):
        super().__post_init__()
        object.__setattr__(
            self, "codigo_disciplina",
            CodigoAcademico(self.codigo_disciplina,
                            f"Código normal {self.codigo}, disciplina"))


@dataclass(frozen=True)
class CodigoOptativo(CodigoCurricular):
    opcoes: tuple[CodigoAcademico, ...]
    nome: str | None = None
    creditos: int | None = None

    def __post_init__(self):
        super().__post_init__()
        opcoes = tuple(
            CodigoAcademico(o, f"Código optativo {self.codigo}, opção")
            for o in self.opcoes)
        if not opcoes:
            raise DadoCurricularInvalido(
                f"Código optativo {self.codigo}: precisa de ao menos uma "
                f"disciplina no conjunto.")
        repetidas = sorted({o for o in opcoes if opcoes.count(o) > 1})
        if repetidas:
            raise DadoCurricularInvalido(
                f"Código optativo {self.codigo}: disciplina repetida no "
                f"conjunto ({', '.join(repetidas)}).")
        if self.creditos is not None and self.creditos < 0:
            raise DadoCurricularInvalido(
                f"Código optativo {self.codigo}: os créditos não podem ser "
                f"negativos (recebido {self.creditos}).")
        object.__setattr__(self, "opcoes", opcoes)

    @property
    def creditos_contabilizados(self) -> int:
        """Créditos enquanto não há escolha (ausentes valem 0)."""
        return self.creditos or 0


@dataclass(frozen=True)
class CodigoEletivo(CodigoCurricular):
    tipo_eletiva: TipoEletiva
    creditos_minimos: int

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.tipo_eletiva, TipoEletiva):
            raise DadoCurricularInvalido(
                f"Código eletivo {self.codigo}: informe o tipo de eletiva "
                f"(livre ou orientação).")
        if self.creditos_minimos is None or self.creditos_minimos <= 0:
            raise DadoCurricularInvalido(
                f"Código eletivo {self.codigo}: o total de créditos a "
                f"completar deve ser maior que zero (recebido "
                f"{self.creditos_minimos}).")

    def creditos_faltantes(self, disciplinas: Iterable[Disciplina]) -> int:
        """Créditos que faltam para completar o grupo.

        O excedente não é contabilizado (RN-15): nunca devolve negativo.
        """
        cursados = sum(d.creditos_contabilizados for d in disciplinas)
        return max(0, self.creditos_minimos - cursados)
