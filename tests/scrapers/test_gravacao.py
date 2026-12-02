"""RNF-16: a coleta grava no diretório de dados do projeto e não corrompe."""
import json
import os
from pathlib import Path

import pytest

from scrapers import dados
from scrapers.erros import ErroDeColeta

RAIZ = Path(__file__).resolve().parents[2]


def test_diretorio_de_dados_nao_depende_do_diretorio_de_execucao(
        tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    assert dados.DIRETORIO_DADOS == RAIZ / "dados"
    assert dados.DIRETORIO_DADOS.is_absolute()


def test_grava_json_e_cria_pastas(tmp_path):
    destino = tmp_path / "grades" / "x.json"

    dados.gravar_json(destino, {"a": "ç"})

    assert json.loads(destino.read_text(encoding="utf-8")) == {"a": "ç"}


def test_falha_na_gravacao_preserva_arquivo_existente(tmp_path):
    destino = tmp_path / "x.json"
    dados.gravar_json(destino, {"ok": 1})

    with pytest.raises(ErroDeColeta, match="gravar"):
        dados.gravar_json(destino, {"invalido": object()})

    assert json.loads(destino.read_text(encoding="utf-8")) == {"ok": 1}
    assert os.listdir(tmp_path) == ["x.json"]


def test_le_fila_de_pedidos_se_existir(tmp_path):
    assert dados.ler_fila_de_pedidos(tmp_path) == []

    dados.gravar_json(tmp_path / "fila_scraping.json", ["INF9999"])

    assert dados.ler_fila_de_pedidos(tmp_path) == ["INF9999"]


def test_dados_versionados_do_repositorio_base():
    catalogo = json.loads(
        (dados.DIRETORIO_DADOS / "catalogo.json").read_text("utf-8"))
    contagens = {}
    for curso in ("ciencia_computacao", "direito", "economia",
                  "eng_computacao"):
        grade = json.loads(
            (dados.DIRETORIO_DADOS / "grades" / f"{curso}.json")
            .read_text("utf-8"))
        assert isinstance(grade["vigencia"], int)
        assert grade["coletado_em"]
        contagens[curso] = len(grade["periodos"])

    assert len(catalogo) == 461
    assert contagens == {"ciencia_computacao": 49, "direito": 77,
                         "economia": 41, "eng_computacao": 67}
    codigos = json.loads(
        (dados.DIRETORIO_DADOS / "codigos.json").read_text("utf-8"))
    assert codigos == sorted(codigos)


def test_scrapers_nao_sao_importados_pela_aplicacao():
    for camada in ("app", "domain", "use_cases", "infra"):
        for arquivo in (RAIZ / camada).rglob("*.py"):
            texto = arquivo.read_text(encoding="utf-8")
            assert "scrapers" not in texto, arquivo


def test_coleta_com_falha_de_rede_nao_altera_o_catalogo(tmp_path):
    from scrapers.info_disciplina import coletar_catalogo
    dados.gravar_json(tmp_path / "catalogo.json", {"INF1005": {"nome": "A"}})
    dados.gravar_json(tmp_path / "codigos.json", ["INF1005", "INF1007"])
    html = (Path(__file__).parent / "fixtures" / "ementa.html").read_bytes()

    def buscar(codigo):
        if codigo == "INF1007":
            raise ErroDeColeta("Não foi possível acessar a ementa")
        return html

    with pytest.raises(ErroDeColeta):
        coletar_catalogo(tmp_path, buscar=buscar, pausa=0,
                         avisar=lambda _: None)

    assert json.loads((tmp_path / "catalogo.json").read_text("utf-8")) == {
        "INF1005": {"nome": "A"}}


def test_coleta_enfileira_opcoes_de_grupo_e_le_fila(tmp_path):
    from scrapers.info_disciplina import coletar_catalogo
    pasta = Path(__file__).parent / "fixtures"
    dados.gravar_json(tmp_path / "codigos.json", ["INF0308"])
    dados.gravar_json(tmp_path / "fila_scraping.json", ["MAT1200"])
    paginas = {"INF0308": "ementa_grupo.html", "MAT1200": "ementa.html",
               "INF1416": "ementa.html", "INF1032": "ementa.html"}

    coletados = coletar_catalogo(
        tmp_path, buscar=lambda c: (pasta / paginas[c]).read_bytes(),
        pausa=0, avisar=lambda _: None)

    assert sorted(coletados) == ["INF0308", "INF1032", "INF1416", "MAT1200"]
    assert sorted(json.loads(
        (tmp_path / "catalogo.json").read_text("utf-8"))) == sorted(coletados)


def test_grade_fora_do_formato_nao_cria_arquivos(tmp_path):
    from scrapers.grade_curso import coletar_grade
    html = (Path(__file__).parent / "fixtures"
            / "pagina_estranha.html").read_bytes()

    with pytest.raises(ErroDeColeta):
        coletar_grade("x", tmp_path, buscar=lambda _: html)

    assert list(tmp_path.iterdir()) == []
