"""Relatório impresso ao fim da carga: contagens e anomalias (spec 006, 08).

Só apresentação: não conhece SQL nem o comando.
"""
from collections import Counter
from dataclasses import dataclass, field

from domain.codigo_curricular import TipoDeCodigo
from infra.leitura_do_catalogo import Anomalias


@dataclass
class RelatorioDaCarga:
    anomalias: Anomalias
    cursos: int = 0
    grades: int = 0
    disciplinas: int = 0
    codigos_por_tipo: Counter = field(default_factory=Counter)

    def texto(self) -> str:
        a = self.anomalias
        m = a.da_montagem
        linhas = [
            "Carga do catálogo concluída.",
            f"Cursos: {self.cursos}",
            f"Grades: {self.grades}",
            f"Disciplinas: {self.disciplinas}"]
        linhas += [f"Códigos do tipo {tipo.value}: "
                   f"{self.codigos_por_tipo[tipo]}" for tipo in TipoDeCodigo]
        linhas += _secao(
            "Cursos sem nome conhecido (usado o identificador formatado)",
            a.cursos_sem_nome)
        linhas += _secao(
            "Disciplinas sem nome no catálogo nem na grade (usado o código)",
            a.disciplinas_sem_nome)
        linhas += _secao(
            "Códigos da grade sem dados no catálogo (ficaram fora da grade)",
            [f"{x.curso}: {x.codigo}" for x in m.codigos_fora_do_catalogo])
        linhas += _secao(
            "Opções de optativa sem dados no catálogo (ficaram fora)",
            [f"{x.codigo}: {x.opcao}" for x in m.opcoes_fora_do_catalogo])
        linhas += _secao(
            "Optativos sem opções coletadas (gravados com o conjunto vazio)",
            [f"{x.curso}: {x.codigo}" for x in m.optativos_sem_opcoes])
        linhas += _secao(
            "Eletivos sem créditos na grade (ficaram fora; recolete a grade "
            "do curso e carregue de novo)",
            [f"{x.curso}: {x.codigo}" for x in m.eletivos_sem_creditos])
        return "\n".join(linhas)


def _secao(titulo: str, itens: list[str]) -> list[str]:
    if not itens:
        return []
    return [f"{titulo}:"] + [f"  - {item}" for item in itens]
