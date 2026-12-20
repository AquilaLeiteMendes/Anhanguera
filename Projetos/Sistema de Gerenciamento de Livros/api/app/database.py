"""Conexão e esquema do banco SQLite usado pela API."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path

CAMINHO_PADRAO = Path(__file__).resolve().parent.parent / "livraria.db"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS livro (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    livro_id INTEGER UNIQUE,
    titulo TEXT NOT NULL CHECK (length(trim(titulo)) > 0),
    autor TEXT NOT NULL CHECK (length(trim(autor)) > 0),
    genero TEXT NOT NULL CHECK (length(trim(genero)) > 0),
    quantidade INTEGER NOT NULL CHECK (quantidade >= 0)
);
"""


def caminho_banco() -> str:
    """Caminho do arquivo SQLite. Pode ser trocado pela variável LIVRARIA_DB."""
    return os.environ.get("LIVRARIA_DB", str(CAMINHO_PADRAO))


def conectar() -> sqlite3.Connection:
    con = sqlite3.connect(caminho_banco())
    con.row_factory = sqlite3.Row
    return con


def iniciar_banco() -> None:
    """Cria a tabela livro, se ainda não existir."""
    with closing(conectar()) as con:
        con.executescript(ESQUEMA)
