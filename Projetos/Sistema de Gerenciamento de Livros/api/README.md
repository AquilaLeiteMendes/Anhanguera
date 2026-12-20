# API do acervo (FastAPI + SQLite)

Base do CRUD de livros para evoluir o Philos. No MVP, os dados ficam em SQLite, e a tabela `livro` segue os mesmos campos do `livraria.json`, com o acréscimo de `id` e de `livro_id`.

## Como rodar

```bash
cd api
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app.seed ../livraria.json
uvicorn app.main:app --reload
```

A documentação interativa fica em `http://127.0.0.1:8000/docs`.

## Testes

```bash
pytest
```

## Endpoints

| Método | Caminho | Ação |
|---|---|---|
| GET | `/livros?q=...&campo=titulo` | Lista os livros. Com `q`, filtra por `titulo`, `autor` ou `genero`, sem diferenciar acentos nem maiúsculas. |
| GET | `/livros/{id}` | Obtém um livro. |
| POST | `/livros` | Cadastra um livro. Retorna 201, ou 409 se o `livro_id` já existir. |
| PATCH | `/livros/{id}` | Altera campos. Retorna 404 se o livro não existir. |
| DELETE | `/livros/{id}` | Exclui um livro. Retorna 204. |

## Notas

- `{id}` é o identificador interno da tabela SQLite. `livro_id` é o ID do banco original, e é opcional.
- A carga com `python -m app.seed` é idempotente para livros com `livro_id`. Livros sem `livro_id` são sempre inseridos.
- O arquivo do banco é `api/livraria.db`, ou o caminho indicado pela variável `LIVRARIA_DB`. Ele não é versionado.
- A API não tem autenticação. É um protótipo para uso local.
- A busca é feita em memória. Serve ao acervo atual, mas não escala para grandes volumes.
- O significado de `quantidade` ainda não está definido. Ver o README do projeto.
- Carregue apenas arquivos sem dados pessoais. A API não deve receber o `philos_biblioteca_escolar.html` nem qualquer arquivo com dados de clientes.
