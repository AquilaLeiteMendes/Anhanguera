"""Carrega um JSON de livros no banco.

A carga é idempotente: livros cujo livro_id já existe são ignorados.
Livros sem livro_id são sempre inseridos.

Uso: python -m app.seed [caminho/para/livraria.json]
"""

import json
import sys
from contextlib import closing
from pathlib import Path

from pydantic import ValidationError

from .database import conectar, iniciar_banco
from .schemas import LivroCriar

ARQUIVO_PADRAO = Path(__file__).resolve().parents[2] / "livraria.json"


def importar_json(caminho: Path) -> dict[str, int]:
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    if not isinstance(dados, list):
        raise ValueError("O arquivo precisa conter uma lista de livros.")

    livros = []
    for posicao, item in enumerate(dados, start=1):
        try:
            livros.append(LivroCriar(**item))
        except (ValidationError, TypeError) as erro:
            raise ValueError(f"Item {posicao} inválido: {erro}") from erro

    iniciar_banco()
    inseridos = ignorados = 0
    with closing(conectar()) as con:
        for livro in livros:
            if livro.livro_id is not None:
                existe = con.execute(
                    "SELECT 1 FROM livro WHERE livro_id = ?", (livro.livro_id,)
                ).fetchone()
                if existe:
                    ignorados += 1
                    continue
            con.execute(
                "INSERT INTO livro (livro_id, titulo, autor, genero, quantidade) "
                "VALUES (?, ?, ?, ?, ?)",
                (livro.livro_id, livro.titulo, livro.autor, livro.genero, livro.quantidade),
            )
            inseridos += 1
        con.commit()
    return {"inseridos": inseridos, "ignorados": ignorados}


if __name__ == "__main__":
    caminho = Path(sys.argv[1]) if len(sys.argv) > 1 else ARQUIVO_PADRAO
    resultado = importar_json(caminho)
    print(
        f"Inseridos: {resultado['inseridos']}. "
        f"Ignorados (já existiam): {resultado['ignorados']}."
    )
