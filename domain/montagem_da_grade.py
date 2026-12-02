"""Montagem da grade curricular a partir das linhas e do catálogo.

Spec 006, tickets 08 e 12 (RN-02, RN-05, RN-15). Cada linha da grade vira um
código curricular (uma posição da grade):
- código sem dados no catálogo fica fora da grade e é reportado; o eletivo
  não precisa do catálogo;
- eletivo sem créditos na linha fica fora e é reportado (os créditos a
  completar são os do currículo, não os da ementa);
- disciplina normal repetida vale o menor período; optativo e eletivo se
  repetem, cada linha é uma posição;
- optativo: nome do catálogo (na falta, o da linha) e créditos da linha (na
  falta, os do catálogo); opção fora do catálogo fica fora do conjunto e é
  reportada; conjunto vazio é aceito e reportado.
"""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, fields
from typing import NamedTuple

from domain.codigo_curricular import (
    CodigoCurricular,
    CodigoEletivo,
    CodigoNormal,
    CodigoOptativo,
    TipoDeCodigo,
    TipoEletiva,
)
from domain.grade_curricular import GradeCurricular, Periodo
from domain.linha_da_grade import EntradaDoCatalogo, LinhaDaGrade
from domain.tipo_do_codigo import Classificacao, classificar_codigo


class CodigoDoCurso(NamedTuple):
    curso: str
    codigo: str


class OpcaoForaDoCatalogo(NamedTuple):
    codigo: str
    opcao: str


@dataclass
class AnomaliasDaGrade:
    """O que a montagem deixou de fora ou aceitou com ressalva."""
    codigos_fora_do_catalogo: list[CodigoDoCurso] = field(
        default_factory=list)
    opcoes_fora_do_catalogo: list[OpcaoForaDoCatalogo] = field(
        default_factory=list)
    optativos_sem_opcoes: list[CodigoDoCurso] = field(default_factory=list)
    eletivos_sem_creditos: list[CodigoDoCurso] = field(default_factory=list)

    def acrescentar(self, outras: "AnomaliasDaGrade") -> "AnomaliasDaGrade":
        """Anomalias de duas grades juntas; não altera nenhuma das duas."""
        return AnomaliasDaGrade(**{
            campo.name: getattr(self, campo.name) + getattr(outras, campo.name)
            for campo in fields(AnomaliasDaGrade)})


@dataclass(frozen=True)
class GradeMontada:
    grade: GradeCurricular
    anomalias: AnomaliasDaGrade


def montar_grade(codigo_curso: str, ano_vigencia: int,
                 linhas: Iterable[LinhaDaGrade],
                 catalogo: Mapping[str, EntradaDoCatalogo]) -> GradeMontada:
    montagem = _Montagem(codigo_curso, catalogo)
    for linha in sorted(linhas, key=lambda x: x.periodo):
        montagem.acrescentar(linha)
    return montagem.concluir(ano_vigencia)


class _Montagem:
    """Acumula os códigos de uma grade, linha a linha, em ordem de período."""

    def __init__(self, codigo_curso: str,
                 catalogo: Mapping[str, EntradaDoCatalogo]):
        self.codigo_curso = codigo_curso
        self.catalogo = catalogo
        self.anomalias = AnomaliasDaGrade()
        self.por_periodo: dict[int, list[CodigoCurricular]] = {}
        self.normais_vistos: set[str] = set()

    def acrescentar(self, linha: LinhaDaGrade) -> None:
        entrada = self.catalogo.get(linha.codigo)
        classificacao = classificar_codigo(linha, entrada)
        codigo = self._montar(linha, entrada, classificacao)
        if codigo is not None:
            self.por_periodo.setdefault(linha.periodo, []).append(codigo)

    def _montar(self, linha: LinhaDaGrade, entrada: EntradaDoCatalogo | None,
                classificacao: Classificacao) -> CodigoCurricular | None:
        if classificacao.tipo is TipoDeCodigo.ELETIVO:
            return self._eletivo(linha, classificacao.tipo_eletiva)
        if entrada is None:
            self.anomalias.codigos_fora_do_catalogo.append(
                CodigoDoCurso(self.codigo_curso, linha.codigo))
            return None
        if classificacao.tipo is TipoDeCodigo.OPTATIVO:
            return self._optativo(linha, entrada, classificacao.nome)
        if classificacao.tipo is TipoDeCodigo.NORMAL:
            return self._normal(linha)
        raise NotImplementedError(
            f"A montagem da grade não conhece o tipo {classificacao.tipo}.")

    def _eletivo(self, linha: LinhaDaGrade,
                 tipo_eletiva: TipoEletiva) -> CodigoEletivo | None:
        if not (linha.creditos or 0) > 0:
            self.anomalias.eletivos_sem_creditos.append(
                CodigoDoCurso(self.codigo_curso, linha.codigo))
            return None
        return CodigoEletivo(linha.codigo, tipo_eletiva, linha.creditos)

    def _optativo(self, linha: LinhaDaGrade, entrada: EntradaDoCatalogo,
                  nome: str | None) -> CodigoOptativo:
        opcoes = []
        for opcao in entrada.opcoes:
            if opcao in self.catalogo:
                opcoes.append(opcao)
            else:
                self.anomalias.opcoes_fora_do_catalogo.append(
                    OpcaoForaDoCatalogo(linha.codigo, opcao))
        if not opcoes:
            self.anomalias.optativos_sem_opcoes.append(
                CodigoDoCurso(self.codigo_curso, linha.codigo))
        creditos = linha.creditos
        if creditos is None:
            creditos = entrada.creditos
        return CodigoOptativo(linha.codigo, tuple(opcoes), nome, creditos)

    def _normal(self, linha: LinhaDaGrade) -> CodigoNormal | None:
        if linha.codigo in self.normais_vistos:
            return None  # repetido: vale o menor período
        self.normais_vistos.add(linha.codigo)
        # No código normal, o código curricular é o da própria disciplina.
        return CodigoNormal(linha.codigo, linha.codigo)

    def concluir(self, ano_vigencia: int) -> GradeMontada:
        periodos = tuple(Periodo(numero, tuple(codigos))
                         for numero, codigos in self.por_periodo.items())
        grade = GradeCurricular(self.codigo_curso, ano_vigencia, periodos)
        return GradeMontada(grade, self.anomalias)
