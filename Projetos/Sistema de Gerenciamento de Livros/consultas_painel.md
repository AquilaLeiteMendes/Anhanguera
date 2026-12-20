# Pacote de Consultas SQL — Painel de Gerenciamento

```sql
-- =========================================================================
-- Pacote de Consultas SQL — Painel de Gerenciamento (PostgreSQL 19 / pgAdmin 4)
-- Base de dados: livraria (esquema criado por livraria_postgresql.sql)
-- =========================================================================
-- Como usar no pgAdmin 4:
-- 1. Conecte-se ao banco 'livraria' e abra a Ferramenta de Consulta.
-- 2. Selecione apenas o bloco da consulta desejada e pressione F5.
-- 3. (Opcional) Execute o Bloco 7 inteiro para criar as visualizações prontas no banco.
-- =========================================================================

-- =========================================================================
-- 1. CARTÕES DE KPI (Topo do Painel)
-- Alimenta: Acervo Catalogado, Vendas/Receita, Estoque (%) e Clientes Ativos
-- =========================================================================
SELECT
    (SELECT COUNT(*) FROM livro) AS total_titulos,
    (SELECT COUNT(*) FILTER (WHERE situacao = 'Em estoque') FROM livro) AS titulos_em_estoque,
    (SELECT ROUND(
        100.0 * COUNT(*) FILTER (WHERE situacao = 'Em estoque') / NULLIF(COUNT(*), 0), 1
    ) FROM livro) AS pct_em_estoque,
    (SELECT COUNT(*) FROM compra) AS total_vendas,
    (SELECT ROUND(COALESCE(SUM(valor), 0), 2) FROM compra) AS receita_total,
    (SELECT ROUND(COALESCE(SUM(custo), 0), 2) FROM compra) AS custo_total,
    (SELECT ROUND(COALESCE(SUM(valor - custo), 0), 2) FROM compra) AS lucro_bruto,
    (SELECT ROUND(
        100.0 * COALESCE(SUM(valor - custo), 0) / NULLIF(SUM(valor), 0), 2
    ) FROM compra) AS margem_media_pct,
    (SELECT ROUND(COALESCE(AVG(valor), 0), 2) FROM compra) AS ticket_medio,
    (SELECT COUNT(DISTINCT cpf) FROM itemdacompra) AS clientes_ativos,
    (SELECT COUNT(*) FROM cliente) AS total_clientes,
    ROUND(
        (SELECT COUNT(*)::NUMERIC FROM compra) / NULLIF((SELECT COUNT(*) FROM livro), 0), 2
    ) AS giro_medio_por_titulo;

-- =========================================================================
-- 2A. GRÁFICO DE LINHAS / CURVAS — Sazonalidade Mensal (Jan a Dez)
-- Garante todos os 12 meses (mesmo sem vendas) + acumulado anual.
-- Dica: descomente o filtro de ano no JOIN para recortar um ano específico.
-- =========================================================================
WITH mensal AS (
    SELECT
        m.id_mes,
        m.mes AS nome_mes,
        COUNT(c.compra_id) AS qtd_vendas,
        ROUND(COALESCE(SUM(c.valor), 0), 2) AS receita_mensal,
        ROUND(COALESCE(SUM(c.custo), 0), 2) AS custo_mensal,
        ROUND(COALESCE(SUM(c.valor - c.custo), 0), 2) AS lucro_mensal
    FROM mes m
    LEFT JOIN compra c
        ON c.id_mes = m.id_mes
        -- AND c.ano_id = 2017  -- Descomente para filtrar um único ano
    GROUP BY m.id_mes, m.mes
)
SELECT
    id_mes,
    nome_mes,
    qtd_vendas,
    receita_mensal,
    custo_mensal,
    lucro_mensal,
    ROUND(SUM(receita_mensal) OVER (ORDER BY id_mes), 2) AS receita_acumulada
FROM mensal
ORDER BY id_mes;

-- =========================================================================
-- 2B. GRÁFICO DE LINHAS / BARRAS — Evolução Anual com Variação YoY (%)
-- Compara Receita, Custo, Lucro e crescimento percentual ano contra ano.
-- =========================================================================
WITH anual AS (
    SELECT
        a.ano_id,
        COUNT(c.compra_id) AS qtd_vendas,
        ROUND(COALESCE(SUM(c.valor), 0), 2) AS receita_total,
        ROUND(COALESCE(SUM(c.custo), 0), 2) AS custo_total,
        ROUND(COALESCE(SUM(c.valor - c.custo), 0), 2) AS lucro_bruto,
        ROUND(
            100.0 * COALESCE(SUM(c.valor - c.custo), 0) / NULLIF(SUM(c.valor), 0), 2
        ) AS margem_pct
    FROM ano a
    LEFT JOIN compra c ON c.ano_id = a.ano_id
    GROUP BY a.ano_id
)
SELECT
    ano_id,
    qtd_vendas,
    receita_total,
    custo_total,
    lucro_bruto,
    margem_pct,
    ROUND(
        100.0 * (receita_total - LAG(receita_total) OVER (ORDER BY ano_id))
        / NULLIF(LAG(receita_total) OVER (ORDER BY ano_id), 0), 1
    ) AS variacao_receita_yoy_pct
FROM anual
ORDER BY ano_id;

-- =========================================================================
-- 3A. GRÁFICO DONUT — Participação da Receita por Editora (%)
-- Pronto para fatias fornecidas no Donut (soma = 100%).
-- =========================================================================
WITH por_editora AS (
    SELECT
        e.nome_editora,
        p.nome_pais AS pais,
        COUNT(c.compra_id) AS qtd_vendas,
        ROUND(SUM(c.valor), 2) AS receita_total,
        ROUND(SUM(c.valor - c.custo), 2) AS lucro_bruto
    FROM compra c
    JOIN livro l ON l.livro_id = c.livro_id
    JOIN editora e ON e.editora_id = l.editora_id
    JOIN paiseditora p ON p.pais_id = e.pais_id
    GROUP BY e.editora_id, e.nome_editora, p.nome_pais
)
SELECT
    nome_editora,
    pais,
    qtd_vendas,
    receita_total,
    lucro_bruto,
    ROUND(100.0 * receita_total / NULLIF(SUM(receita_total) OVER (), 0), 1) AS share_receita_pct
FROM por_editora
ORDER BY receita_total DESC;

-- =========================================================================
-- 3B. GRÁFICO DONUT (Alternativa) — Distribuição do Catálogo por Tipo de Capa
-- Mostra a composição física do acervo (Capa Dura, Brochura, Capa Cartonada).
-- =========================================================================
SELECT
    ac.capa AS categoria_capa,
    COUNT(l.livro_id) AS qtd_titulos,
    COUNT(*) FILTER (WHERE l.situacao = 'Em estoque') AS em_estoque,
    COUNT(*) FILTER (WHERE l.situacao = 'Indisponível') AS indisponiveis,
    ROUND(
        100.0 * COUNT(l.livro_id) / NULLIF(SUM(COUNT(l.livro_id)) OVER (), 0), 1
    ) AS pct_acervo
FROM livro l
JOIN acabamento ac ON ac.acabamento_id = l.acabamento_id
GROUP BY ac.capa
ORDER BY qtd_titulos DESC;

-- =========================================================================
-- 4A. BARRAS HORIZONTAIS — Ranking de Autores por Receita e Margem
-- =========================================================================
SELECT
    a.nome_autor,
    COUNT(DISTINCT l.livro_id) AS titulos_vendidos,
    COUNT(c.compra_id) AS qtd_vendas,
    ROUND(SUM(c.valor), 2) AS receita_total,
    ROUND(SUM(c.valor - c.custo), 2) AS lucro_bruto,
    ROUND(100.0 * SUM(c.valor - c.custo) / NULLIF(SUM(c.valor), 0), 1) AS margem_pct
FROM compra c
JOIN livro l ON l.livro_id = c.livro_id
JOIN autores a ON a.autor_id = l.autor_id
GROUP BY a.autor_id, a.nome_autor
ORDER BY receita_total DESC, qtd_vendas DESC;

-- =========================================================================
-- 4B. BARRAS HORIZONTAIS — Ranking de Clientes (Volume e Classificação ABC)
-- Nota: compras compartilhadas em itemdacompra contam na participação individual
-- de cada cliente vinculado.
-- =========================================================================
WITH base_clientes AS (
    SELECT
        cl.cpf,
        cl.nome,
        COUNT(ic.compra_id) AS qtd_compras,
        ROUND(COALESCE(SUM(c.valor), 0), 2) AS valor_participacao
    FROM cliente cl
    LEFT JOIN itemdacompra ic ON ic.cpf = cl.cpf
    LEFT JOIN compra c ON c.compra_id = ic.compra_id
    GROUP BY cl.cpf, cl.nome
),
acumulado AS (
    SELECT
        cpf,
        nome,
        qtd_compras,
        valor_participacao,
        ROUND(
            100.0 * SUM(valor_participacao) OVER (ORDER BY valor_participacao DESC, nome)
            / NULLIF(SUM(valor_participacao) OVER (), 0), 1
        ) AS pct_acumulado
    FROM base_clientes
)
SELECT
    cpf,
    nome,
    qtd_compras,
    valor_participacao,
    pct_acumulado,
    CASE
        WHEN valor_participacao = 0 THEN 'Sem compras'
        WHEN pct_acumulado <= 70.0 THEN 'Classe A'
        WHEN pct_acumulado <= 90.0 THEN 'Classe B'
        ELSE 'Classe C'
    END AS curva_abc
FROM acumulado
ORDER BY valor_participacao DESC, nome;

-- =========================================================================
-- 5. AUDITORIA E ALERTAS OPERACIONAIS (Semáforo do Painel)
-- Lista (a) títulos sem venda e (b) compras sem cliente vinculado.
-- =========================================================================
-- 5A. Títulos sem registro de vendas (ruptura ou estoque parado)
SELECT
    l.livro_id,
    l.titulo,
    a.nome_autor,
    e.nome_editora,
    l.situacao,
    l.anopub
FROM livro l
JOIN autores a ON a.autor_id = l.autor_id
JOIN editora e ON e.editora_id = l.editora_id
LEFT JOIN compra c ON c.livro_id = l.livro_id
WHERE c.compra_id IS NULL
ORDER BY l.situacao, l.livro_id;

-- 5B. Compras sem cliente garantido em itemdacompra (ex.: compra_id = 32)
SELECT
    c.compra_id,
    l.titulo,
    c.ano_id,
    m.mes AS nome_mes,
    c.valor,
    c.custo
FROM compra c
JOIN livro l ON l.livro_id = c.livro_id
JOIN mes m ON m.id_mes = c.id_mes
LEFT JOIN itemdacompra ic ON ic.compra_id = c.compra_id
WHERE ic.compra_id IS NULL
ORDER BY c.compra_id;

-- =========================================================================
-- 6. PAYLOAD ÚNICO JSONB — Alimenta Todo o Painel de Gestão em 1 Query
-- Ideal para devolver direto de uma API Python/Node para o frontend HTML/SVG.
-- =========================================================================
SELECT jsonb_pretty(
    jsonb_build_object(
        'kpis', (
            SELECT jsonb_build_object(
                'total_titulos',      (SELECT COUNT(*) FROM livro),
                'titulos_em_estoque', (SELECT COUNT(*) FILTER (WHERE situacao = 'Em estoque') FROM livro),
                'pct_em_estoque',     (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE situacao = 'Em estoque') / NULLIF(COUNT(*), 0), 1) FROM livro),
                'total_vendas',       (SELECT COUNT(*) FROM compra),
                'receita_total',      (SELECT ROUND(COALESCE(SUM(valor), 0), 2) FROM compra),
                'custo_total',        (SELECT ROUND(COALESCE(SUM(custo), 0), 2) FROM compra),
                'lucro_bruto',        (SELECT ROUND(COALESCE(SUM(valor - custo), 0), 2) FROM compra),
                'margem_pct',         (SELECT ROUND(100.0 * COALESCE(SUM(valor - custo), 0) / NULLIF(SUM(valor), 0), 2) FROM compra),
                'clientes_ativos',    (SELECT COUNT(DISTINCT cpf) FROM itemdacompra)
            )
        ),
        'circulacao_mensal', (
            SELECT jsonb_agg(row_to_json(t) ORDER BY t.id_mes)
            FROM (
                SELECT
                    m.id_mes,
                    m.mes                                         AS nome_mes,
                    COUNT(c.compra_id)                            AS qtd_vendas,
                    ROUND(COALESCE(SUM(c.valor), 0), 2)           AS receita,
                    ROUND(COALESCE(SUM(c.valor - c.custo), 0), 2) AS lucro
                FROM mes m
                LEFT JOIN compra c ON c.id_mes = m.id_mes
                GROUP BY m.id_mes, m.mes
            ) t
        ),
        'donut_editoras', (
            SELECT jsonb_agg(row_to_json(t) ORDER BY t.receita_total DESC)
            FROM (
                SELECT
                    e.nome_editora,
                    COUNT(c.compra_id)                            AS qtd_vendas,
                    ROUND(SUM(c.valor), 2)                        AS receita_total,
                    ROUND(100.0 * SUM(c.valor) / NULLIF(SUM(SUM(c.valor)) OVER (), 0), 1) AS share_pct
                FROM compra c
                JOIN livro l   ON l.livro_id   = c.livro_id
                JOIN editora e ON e.editora_id = l.editora_id
                GROUP BY e.editora_id, e.nome_editora
            ) t
        ),
        'ranking_autores', (
            SELECT jsonb_agg(row_to_json(t) ORDER BY t.receita_total DESC)
            FROM (
                SELECT
                    a.nome_autor,
                    COUNT(c.compra_id)                            AS qtd_vendas,
                    ROUND(SUM(c.valor), 2)                        AS receita_total,
                    ROUND(SUM(c.valor - c.custo), 2)              AS lucro_bruto
                FROM compra c
                JOIN livro l   ON l.livro_id = c.livro_id
                JOIN autores a ON a.autor_id = l.autor_id
                GROUP BY a.autor_id, a.nome_autor
            ) t
        )
    )
) AS painel_gestao_json;

-- ============================================================================
-- 7. (OPCIONAL) CRIAÇÃO DE VIEWS PERMANENTES NO BANCO 'livraria'
-- Execute este bloco uma única vez para reutilizar com SELECT * FROM vw_...
-- ============================================================================
CREATE OR REPLACE VIEW vw_painel_mensal AS
SELECT
    m.id_mes,
    m.mes                                                AS nome_mes,
    COUNT(c.compra_id)                                   AS qtd_vendas,
    ROUND(COALESCE(SUM(c.valor), 0), 2)                  AS receita_mensal,
    ROUND(COALESCE(SUM(c.custo), 0), 2)                  AS custo_mensal,
    ROUND(COALESCE(SUM(c.valor - c.custo), 0), 2)        AS lucro_mensal
FROM mes m
LEFT JOIN compra c ON c.id_mes = m.id_mes
GROUP BY m.id_mes, m.mes
ORDER BY m.id_mes;

CREATE OR REPLACE VIEW vw_painel_autores AS
SELECT
    a.autor_id,
    a.nome_autor,
    COUNT(DISTINCT l.livro_id)                           AS titulos_vendidos,
    COUNT(c.compra_id)                                   AS qtd_vendas,
    ROUND(SUM(c.valor), 2)                               AS receita_total,
    ROUND(SUM(c.valor - c.custo), 2)                     AS lucro_bruto,
    ROUND(100.0 * SUM(c.valor - c.custo) / NULLIF(SUM(c.valor), 0), 1) AS margem_pct
FROM compra c
JOIN livro l   ON l.livro_id = c.livro_id
JOIN autores a ON a.autor_id = l.autor_id
GROUP BY a.autor_id, a.nome_autor
ORDER BY receita_total DESC;

CREATE OR REPLACE VIEW vw_painel_capa_acervo AS
SELECT
    ac.capa                                              AS categoria_capa,
    COUNT(l.livro_id)                                    AS qtd_titulos,
    COUNT(*) FILTER (WHERE l.situacao = 'Em estoque')    AS em_estoque,
    COUNT(*) FILTER (WHERE l.situacao = 'Indisponível')  AS indisponiveis,
    ROUND(
        100.0 * COUNT(l.livro_id) / NULLIF(SUM(COUNT(l.livro_id)) OVER (), 0),
        1
    )                                                    AS pct_acervo
FROM livro l
JOIN acabamento ac ON ac.acabamento_id = l.acabamento_id
GROUP BY ac.capa
ORDER BY qtd_titulos DESC;
```


## Variante para MySQL 8.0 ou superior

As consultas acima são para PostgreSQL. A consulta abaixo lista todos os livros, com a situação e a contagem de títulos por situação, e foi adaptada para MySQL 8.0 ou superior.

A coluna `DISPONIVEL` indica se o livro está em estoque (1) ou indisponível (0). Ela não é a quantidade de exemplares, que não existe na tabela `livro`.

```sql
SELECT
    LIVRO_ID,
    TITULO,
    SITUACAO,
    CASE
        WHEN UPPER(SITUACAO) = 'EM ESTOQUE' THEN 1
        ELSE 0
    END AS DISPONIVEL,
    COUNT(*) OVER (
        PARTITION BY UPPER(SITUACAO)
    ) AS TOTAL_POR_SITUACAO
FROM LIVRO
ORDER BY SITUACAO, TITULO;
```

Status: a lógica foi verificada em SQLite sobre os 22 registros da exportação anonimizada, com 17 livros em estoque e 5 indisponíveis. A sintaxe segue a documentação do MySQL 8.0, mas a consulta ainda não foi executada em um servidor MySQL.
