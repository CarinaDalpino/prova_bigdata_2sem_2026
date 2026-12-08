# Visualização dos resultados

Os gráficos apresentam resultados do processamento da amostra e da execução em escala. O objetivo é facilitar a interpretação dos dados e apoiar decisões relacionadas às categorias de produtos e ao comportamento dos usuários.

## 1. Receita por categoria

![Receita por categoria](img/receita_por_categoria.png)

**Pergunta de negócio:** quais categorias de produtos geram maior receita com compras?

**Leitura do gráfico:** a categoria Livros apresenta a maior receita, com R$ 885,52 (48,76% do total). Eletrônicos aparece em segundo lugar, com R$ 679,58 (37,42%), enquanto Moda registra R$ 251,16 (13,83%).

**Justificativa do gráfico:** o gráfico de barras permite comparar diretamente os valores de receita entre categorias, facilitando a identificação das categorias com maior contribuição financeira.

## 2. Volume de eventos por tipo

![Volume de eventos por tipo](img/volume_eventos.png)

**Pergunta de negócio:** como se distribuem as visualizações, adições ao carrinho e compras na amostra e na execução em escala?

**Leitura do gráfico:** nos dois conjuntos, as visualizações representam o maior volume de eventos, seguidas pelas adições ao carrinho e pelas compras. Na execução com 50 mil eventos, foram registrados 30.109 visualizações, 14.968 adições ao carrinho e 4.923 compras. Na amostra, foram 40 visualizações, 14 adições ao carrinho e 6 compras.

**Justificativa do gráfico:** as barras agrupadas permitem comparar o volume de cada tipo de evento entre os dois conjuntos de dados, evidenciando as diferenças de escala e a distribuição das interações.

## Fonte dos dados

O primeiro gráfico foi gerado a partir do resultado da consulta SQL de receita por categoria, processado pelos estágios `dw` e `viz`.

O segundo gráfico utiliza os resumos do pipeline executado sobre `data/amostra` e `aws-lab/data/escala`.

Os arquivos PNG foram gerados com Python e Matplotlib e estão armazenados em `docs/img/`.
