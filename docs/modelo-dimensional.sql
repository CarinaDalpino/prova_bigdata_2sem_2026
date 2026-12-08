-- Modelo dimensional da MercadoFacil
-- Dialeto: PostgreSQL

CREATE TABLE dim_produto (
    product_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id INTEGER NOT NULL UNIQUE,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    brand VARCHAR(100) NOT NULL,
    catalog_price NUMERIC(12, 2) NOT NULL
);

CREATE TABLE dim_usuario (
    user_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE,
    user_bucket INTEGER NOT NULL
);

CREATE TABLE dim_tipo_evento (
    event_type_key SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_type VARCHAR(30) NOT NULL UNIQUE
);

CREATE TABLE dim_data (
    date_key INTEGER PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    year SMALLINT NOT NULL,
    month SMALLINT NOT NULL,
    quarter SMALLINT NOT NULL,
    day SMALLINT NOT NULL
);

CREATE TABLE fato_evento (
    event_id VARCHAR(64) PRIMARY KEY,
    date_key INTEGER NOT NULL REFERENCES dim_data(date_key),
    product_key BIGINT NOT NULL REFERENCES dim_produto(product_key),
    user_key BIGINT NOT NULL REFERENCES dim_usuario(user_key),
    event_type_key SMALLINT NOT NULL
        REFERENCES dim_tipo_evento(event_type_key),
    event_timestamp BIGINT NOT NULL,
    event_price NUMERIC(12, 2) NOT NULL,
    event_count SMALLINT NOT NULL DEFAULT 1
        CHECK (event_count = 1)
);

-- Pergunta de negócio:
-- Quais categorias geram maior receita de compras em cada mês?

SELECT
    d.year,
    d.month,
    p.category,
    SUM(f.event_price) AS revenue,
    SUM(f.event_count) AS total_purchases
FROM fato_evento AS f
INNER JOIN dim_data AS d
    ON f.date_key = d.date_key
INNER JOIN dim_produto AS p
    ON f.product_key = p.product_key
INNER JOIN dim_tipo_evento AS t
    ON f.event_type_key = t.event_type_key
WHERE t.event_type = 'purchase'
GROUP BY
    d.year,
    d.month,
    p.category
ORDER BY
    d.year,
    d.month,
    revenue DESC,
    p.category;
