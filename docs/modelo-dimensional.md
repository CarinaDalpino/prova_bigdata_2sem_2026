# Modelo dimensional — MercadoFacil

## 1. Objetivo

O modelo dimensional proposto organiza os eventos da MercadoFacil para permitir análises de comportamento dos usuários, desempenho dos produtos e receita gerada pelas compras.

Foi adotado o esquema estrela (*star schema*), com uma tabela fato central relacionada a dimensões descritivas. Essa organização facilita consultas analíticas e permite agregar os dados por produto, usuário, tipo de evento e período.

## 2. Definição do grão

O grão da tabela `fato_evento` é **um registro para cada evento realizado por um usuário**.

Cada linha representa uma interação, que pode ser:
- `view`: visualização de produto;
- `add_to_cart`: adição de produto ao carrinho;
- `purchase`: compra.

O campo `event_id` identifica individualmente cada evento. Esse grão foi escolhido porque preserva o histórico das interações e permite analisar o funil de conversão sem misturar diferentes tipos de ocorrência.

## 3. Tabelas dimensionais

### 3.1. dim_produto

Armazena as características descritivas dos produtos.

| Campo | Descrição |
|---|---|
| product_key | Chave substituta da dimensão |
| product_id | Identificador original do produto |
| title | Título do produto |
| category | Categoria do produto |
| brand | Marca do produto |
| catalog_price | Preço de referência do catálogo |

A chave substituta `product_key` desacopla a tabela fato do identificador operacional. O preço do catálogo é mantido como atributo descritivo; o preço efetivamente registrado no evento permanece na tabela fato.

### 3.2. dim_usuario

Armazena os identificadores dos usuários e um agrupamento derivado para análises.

| Campo | Descrição |
|---|---|
| user_key | Chave substituta da dimensão |
| user_id | Identificador original do usuário |
| user_bucket | Agrupamento calculado por user_id módulo 10 |

O agrupamento permite comparar grupos de usuários sem criar atributos pessoais que não existem na base. Os identificadores são sintéticos no conjunto utilizado.

### 3.3. dim_tipo_evento

Descreve a natureza da interação realizada.

| Campo | Descrição |
|---|---|
| event_type_key | Chave substituta da dimensão |
| event_type | Tipo do evento |

Os valores esperados são `view`, `add_to_cart` e `purchase`. A dimensão facilita a separação das etapas do funil de interação.

### 3.4. dim_data

Permite agrupar os eventos por dia, mês, trimestre e ano.

| Campo | Descrição |
|---|---|
| date_key | Chave no formato AAAAMMDD |
| full_date | Data completa |
| year | Ano |
| month | Mês numérico |
| quarter | Trimestre |
| day | Dia do mês |

A data é derivada do campo `ts`, originalmente armazenado como epoch em segundos.

## 4. Tabela fato

### fato_evento

Armazena os eventos e as medidas numéricas utilizadas nas análises.

| Campo | Descrição |
|---|---|
| event_id | Identificador do evento |
| date_key | Chave estrangeira para dim_data |
| product_key | Chave estrangeira para dim_produto |
| user_key | Chave estrangeira para dim_usuario |
| event_type_key | Chave estrangeira para dim_tipo_evento |
| event_timestamp | Instante original do evento |
| event_price | Preço registrado no evento |
| event_count | Medida aditiva, com valor 1 por evento |

O campo `event_price` preserva o preço associado à interação. Para calcular receita, ele deve ser somado somente quando o tipo do evento for `purchase`. O campo `event_count` permite contar eventos por qualquer dimensão.

## 5. Chaves e relacionamentos

As dimensões utilizam chaves substitutas como chaves primárias. Os identificadores originais (`product_id` e `user_id`) são mantidos como atributos para rastreabilidade e integração com os arquivos de origem.

A tabela fato contém as chaves estrangeiras que relacionam cada evento às dimensões. Cada registro da fato aponta para um produto, um usuário, um tipo de evento e uma data.

O relacionamento é de um para muitos entre cada dimensão e a tabela fato.

## 6. Medidas e regras de negócio

As principais medidas são:

- **Quantidade de eventos:** soma de `event_count`.
- **Quantidade de compras:** soma de `event_count` somente para o tipo `purchase`.
- **Receita:** soma de `event_price` somente para eventos `purchase`.
- **Preço médio das compras:** receita dividida pela quantidade de compras.

Visualizações e adições ao carrinho não representam receita. Por isso, seus valores não devem ser somados ao indicador de faturamento.

## 7. Pergunta analítica

**Quais categorias geram maior receita de compras em cada mês?**

A consulta apresentada no arquivo `modelo-dimensional.sql` relaciona a fato às dimensões de produto, data e tipo de evento, filtra somente compras e agrega a receita por mês e categoria.

## 8. Justificativa e limitações

O esquema estrela foi escolhido por sua simplicidade de consulta e facilidade de agregação. As dimensões concentram atributos descritivos, enquanto a fato mantém as ocorrências e medidas.

O modelo utiliza os campos existentes em `events.jsonl` e `products.json`. Não foram criados atributos demográficos ou dados pessoais inexistentes na origem.

A base de eventos não possui data de avaliação no arquivo de reviews. Por isso, as avaliações não foram misturadas à fato de eventos: possuem outro grão e exigiriam uma fato própria para evitar duplicações e agregações incorretas.

O modelo apresentado é uma proposta lógica. A carga das dimensões e da tabela fato deve resolver os identificadores originais para suas respectivas chaves substitutas, preservando a integridade referencial.
