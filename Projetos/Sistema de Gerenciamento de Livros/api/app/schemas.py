"""Modelos de entrada e saída da API."""

from typing import Optional

from pydantic import BaseModel, Field, field_validator


def _sem_vazio(valor: str) -> str:
    limpo = valor.strip()
    if not limpo:
        raise ValueError("não pode ser vazio")
    return limpo


class LivroCriar(BaseModel):
    livro_id: Optional[int] = Field(
        default=None,
        gt=0,
        description="ID do livro na tabela livro do banco original. Opcional.",
    )
    titulo: str = Field(min_length=1, max_length=300)
    autor: str = Field(min_length=1, max_length=200)
    genero: str = Field(min_length=1, max_length=100)
    quantidade: int = Field(ge=0)

    @field_validator("titulo", "autor", "genero")
    @classmethod
    def validar_texto(cls, valor: str) -> str:
        return _sem_vazio(valor)


class LivroAtualizar(BaseModel):
    livro_id: Optional[int] = Field(default=None, gt=0)
    titulo: Optional[str] = Field(default=None, min_length=1, max_length=300)
    autor: Optional[str] = Field(default=None, min_length=1, max_length=200)
    genero: Optional[str] = Field(default=None, min_length=1, max_length=100)
    quantidade: Optional[int] = Field(default=None, ge=0)

    @field_validator("titulo", "autor", "genero")
    @classmethod
    def validar_texto(cls, valor: Optional[str]) -> Optional[str]:
        if valor is None:
            return None
        return _sem_vazio(valor)


class LivroSaida(LivroCriar):
    id: int
