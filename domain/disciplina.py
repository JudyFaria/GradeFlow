"""Disciplina do catálogo (spec 005)."""
from dataclasses import dataclass

from domain.codigo_academico import CodigoAcademico
from domain.erros import DadoCurricularInvalido
from domain.prerequisito import GrupoPrerequisito, ItemDisciplina


@dataclass(frozen=True)
class Disciplina:
    codigo: CodigoAcademico
    nome: str
    creditos: int | None
    grupos_prerequisito: tuple[GrupoPrerequisito, ...] = ()
    co_requisitos: tuple[CodigoAcademico, ...] = ()

    def __post_init__(self):
        codigo = CodigoAcademico(self.codigo, "Disciplina")
        if not isinstance(self.nome, str) or not self.nome.strip():
            raise DadoCurricularInvalido(
                f"Disciplina {codigo}: o nome não pode ser vazio.")
        if self.creditos is not None and self.creditos < 0:
            raise DadoCurricularInvalido(
                f"Disciplina {codigo}: os créditos não podem ser "
                f"negativos (recebido {self.creditos}).")
        grupos = tuple(self.grupos_prerequisito)
        co_requisitos = tuple(dict.fromkeys(
            CodigoAcademico(c, f"Disciplina {codigo}, co-requisito")
            for c in self.co_requisitos))
        if _exige_a_si_mesma(codigo, grupos):
            raise DadoCurricularInvalido(
                f"Disciplina {codigo}: não pode ser pré-requisito de si "
                f"mesma.")
        if codigo in co_requisitos:
            raise DadoCurricularInvalido(
                f"Disciplina {codigo}: não pode ser co-requisito de si "
                f"mesma.")
        object.__setattr__(self, "codigo", codigo)
        object.__setattr__(self, "grupos_prerequisito", grupos)
        object.__setattr__(self, "co_requisitos", co_requisitos)

    @property
    def creditos_contabilizados(self) -> int:
        """Créditos que contam no limite do período (ausentes valem 0)."""
        return self.creditos or 0


def _exige_a_si_mesma(codigo, grupos: tuple[GrupoPrerequisito, ...]) -> bool:
    return any(isinstance(item, ItemDisciplina) and item.codigo == codigo
               for grupo in grupos for item in grupo.itens)
