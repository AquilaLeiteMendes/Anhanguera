"""API do acervo: CRUD de livros sobre SQLite."""

import sqlite3
import unicodedata
from contextlib import asynccontextmanager, closing
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query, Response, status

from .database import conectar, iniciar_banco
from .schemas import LivroAtualizar, LivroCriar, LivroSaida

CAMPOS_OBRIGATORIOS = ("titulo", "autor", "genero", "quantidade")
MENSAGEM_LIVRO_ID_REPETIDO = "Já existe um livro com este livro_id."


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    iniciar_banco()
    yield


app = FastAPI(
    title="Philos — API do acervo",
    version="0.1.0",
    lifespan=ciclo_de_vida,
)


def normalizar(texto: str) -> str:
    """Remove acentos e diferenças de maiúsculas para comparar textos."""
    decomposto = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in decomposto if not unicodedata.combining(c))
    return sem_acento.casefold().strip()


def _saida(linha: sqlite3.Row) -> LivroSaida:
    return LivroSaida(**dict(linha))


def _buscar_ou_404(con: sqlite3.Connection, id_interno: int) -> sqlite3.Row:
    linha = con.execute("SELECT * FROM livro WHERE id = ?", (id_interno,)).fetchone()
    if linha is None:
        raise HTTPException(status_code=404, detail="Livro não encontrado.")
    return linha


@app.get("/livros", response_model=list[LivroSaida])
def listar(
    q: Optional[str] = Query(
        default=None,
        description="Texto a buscar, sem diferenciar acentos nem maiúsculas.",
    ),
    campo: Literal["titulo", "autor", "genero"] = "titulo",
):
    with closing(conectar()) as con:
        linhas = con.execute("SELECT * FROM livro ORDER BY titulo, id").fetchall()
    livros = [_saida(linha) for linha in linhas]
    if q and q.strip():
        termo = normalizar(q)
        livros = [livro for livro in livros if termo in normalizar(getattr(livro, campo))]
    return livros


@app.get("/livros/{id}", response_model=LivroSaida)
def obter(id: int):
    with closing(conectar()) as con:
        return _saida(_buscar_ou_404(con, id))


@app.post("/livros", response_model=LivroSaida, status_code=status.HTTP_201_CREATED)
def criar(dados: LivroCriar):
    with closing(conectar()) as con:
        try:
            cursor = con.execute(
                "INSERT INTO livro (livro_id, titulo, autor, genero, quantidade) "
                "VALUES (?, ?, ?, ?, ?)",
                (dados.livro_id, dados.titulo, dados.autor, dados.genero, dados.quantidade),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail=MENSAGEM_LIVRO_ID_REPETIDO)
        con.commit()
        return _saida(_buscar_ou_404(con, cursor.lastrowid))


@app.patch("/livros/{id}", response_model=LivroSaida)
def atualizar(id: int, dados: LivroAtualizar):
    alteracoes = dados.model_dump(exclude_unset=True)
    if any(campo in alteracoes and alteracoes[campo] is None for campo in CAMPOS_OBRIGATORIOS):
        raise HTTPException(
            status_code=422,
            detail="Titulo, autor, genero e quantidade não podem ser nulos.",
        )
    with closing(conectar()) as con:
        _buscar_ou_404(con, id)
        if alteracoes:
            # As colunas vêm dos campos do modelo, nunca da entrada do usuário.
            colunas = ", ".join(f"{campo} = ?" for campo in alteracoes)
            try:
                con.execute(
                    f"UPDATE livro SET {colunas} WHERE id = ?",
                    (*alteracoes.values(), id),
                )
            except sqlite3.IntegrityError:
                raise HTTPException(status_code=409, detail=MENSAGEM_LIVRO_ID_REPETIDO)
            con.commit()
        return _saida(_buscar_ou_404(con, id))


@app.delete("/livros/{id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(id: int):
    with closing(conectar()) as con:
        _buscar_ou_404(con, id)
        con.execute("DELETE FROM livro WHERE id = ?", (id,))
        con.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
