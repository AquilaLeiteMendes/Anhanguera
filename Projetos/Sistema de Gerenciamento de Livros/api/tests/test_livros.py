from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.seed import importar_json

LIVRARIA = Path(__file__).resolve().parents[2] / "livraria.json"


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("LIVRARIA_DB", str(tmp_path / "teste.db"))
    with TestClient(app) as c:
        yield c


def novo_livro(**campos):
    base = {
        "titulo": "Duna",
        "autor": "Frank Herbert",
        "genero": "Ficção Científica",
        "quantidade": 2,
    }
    base.update(campos)
    return base


def test_carga_inicial_e_idempotente(tmp_path, monkeypatch):
    monkeypatch.setenv("LIVRARIA_DB", str(tmp_path / "carga.db"))
    assert importar_json(LIVRARIA) == {"inseridos": 22, "ignorados": 0}
    assert importar_json(LIVRARIA) == {"inseridos": 0, "ignorados": 22}


def test_crud_completo(cliente):
    resposta = cliente.post("/livros", json=novo_livro())
    assert resposta.status_code == 201
    id_ = resposta.json()["id"]

    assert cliente.get(f"/livros/{id_}").json()["titulo"] == "Duna"

    atualizado = cliente.patch(f"/livros/{id_}", json={"quantidade": 5})
    assert atualizado.status_code == 200
    assert atualizado.json()["quantidade"] == 5

    assert cliente.delete(f"/livros/{id_}").status_code == 204
    assert cliente.get(f"/livros/{id_}").status_code == 404


def test_validacoes_de_entrada(cliente):
    assert cliente.post("/livros", json=novo_livro(quantidade=-1)).status_code == 422
    assert cliente.post("/livros", json=novo_livro(titulo="   ")).status_code == 422
    assert cliente.post("/livros", json=novo_livro(autor="")).status_code == 422


def test_livro_id_repetido_gera_conflito(cliente):
    assert cliente.post("/livros", json=novo_livro(livro_id=7)).status_code == 201
    repetido = cliente.post("/livros", json=novo_livro(titulo="Outro", livro_id=7))
    assert repetido.status_code == 409


def test_patch_nulo_em_campo_obrigatorio(cliente):
    id_ = cliente.post("/livros", json=novo_livro()).json()["id"]
    assert cliente.patch(f"/livros/{id_}", json={"quantidade": None}).status_code == 422


def test_livro_inexistente(cliente):
    assert cliente.get("/livros/999").status_code == 404
    assert cliente.patch("/livros/999", json={"quantidade": 1}).status_code == 404
    assert cliente.delete("/livros/999").status_code == 404


def test_busca_ignora_acento_e_caixa(cliente):
    importar_json(LIVRARIA)
    assert len(cliente.get("/livros").json()) == 22

    titulos = [l["titulo"] for l in cliente.get("/livros", params={"q": "ACO"}).json()]
    assert "O Homem de Aço" in titulos

    autores = cliente.get("/livros", params={"q": "tolkien", "campo": "autor"}).json()
    assert len(autores) == 3
