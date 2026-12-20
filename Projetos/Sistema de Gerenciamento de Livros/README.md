**Sistema de Gerenciamento de Livros**

Arquivos desta pasta:

- `biblioteca.html` (interface web para cadastrar livros, buscar no acervo por título, autor ou gênero e ver a quantidade de exemplares por gênero; lê e grava o mesmo formato do `livraria.json`);
- `api/` (protótipo da API do acervo em FastAPI com SQLite; ver `api/README.md`);
- `livraria.json` (acervo de 22 títulos, com a quantidade registrada de cada um);
- `livraria_postgresql_anonimizado.json` (exportação relacional do banco, com 10 tabelas e 231 registros; dados pessoais dos clientes substituídos por identificadores);
- `philos.html` (painel visual de demonstração Philos — Biblioteca Escolar; dados fixos; a página não lê os JSONs);
- `livros.md` (descrição do projeto).

Para usar a interface do acervo, abra `biblioteca.html` em um navegador. Os dados ficam salvos nesse navegador. Para carregar um arquivo, use "Importar arquivo JSON" e escolha o modo: acrescentar ao acervo atual, ignorando títulos com o mesmo título e autor que já existem; ou substituir o acervo atual, depois de confirmar. Para levar os dados para outro lugar, use "Copiar JSON".

Para abrir o painel, baixe a pasta e abra `philos.html` em um navegador.

**Formato do `livraria.json`**

O arquivo é uma lista de objetos, um por título, em UTF-8. Cada objeto tem estes campos:

- `livro_id`: número inteiro que identifica o livro na tabela `livro` do banco. Opcional: os livros cadastrados pela interface não têm esse campo;
- `titulo`, `autor` e `genero`: texto não vazio;
- `quantidade`: número inteiro, igual a zero ou maior.

Exemplo, com os dois primeiros registros:

```json
[
    {
        "livro_id": 1,
        "titulo": "O Homem de Aço",
        "autor": "John Byrne",
        "genero": "Quadrinhos / Super-heróis",
        "quantidade": 5
    },
    {
        "livro_id": 2,
        "titulo": "Man of Steel",
        "autor": "Alan Moore",
        "genero": "Quadrinhos / Super-heróis",
        "quantidade": 0
    }
]
```

O código Python original do sistema (notebook e pacote) não está nesta pasta. A pasta `api/` é um protótipo novo, alimentado pelo `livraria.json`.
