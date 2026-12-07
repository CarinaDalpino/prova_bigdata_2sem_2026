# API HTTP Somente Leitura - MercadoFacil

## 1. Visão geral

O estágio `api` (`src/stages/api.py`) disponibiliza um serviço HTTP concorrente baseado em `ThreadingHTTPServer`, em modo somente leitura.

O servidor escuta em `0.0.0.0`, permitindo atender requisições de diferentes clientes. Os dados são obtidos dos artefatos previamente gerados pelo pipeline. A API não executa novamente o processamento dos estágios.

## 2. Inicialização

Com o pipeline já executado e os arquivos disponíveis no diretório de entrada, iniciar o servidor:

```bash
./run.sh api --input .tmp_out/api
```

A porta padrão é 8000. Para usar outra porta, acrescente `--port` ao comando.

O servidor permanece em execução no terminal até ser interrompido com Ctrl+C.

Na inicialização, são validados os arquivos `revenue_by_category.csv`, `top_categories.csv`, `dashboard_dataset.csv` e `pipeline_summary.json`.

## 3. Endpoints GET
- `GET /health`: retorna `200` com `{"status": "ok"}`.
- `GET /receita-por-categoria`: retorna `200` com lista de categorias; `revenue` é retornado como texto com duas casas decimais.
- `GET /receita-por-categoria/{categoria}`: retorna `200` com o objeto da categoria ou `404` com `{"erro": ...}` caso não exista.
- `GET /top-categorias`: retorna `200` com lista ranqueada (`rank` inteiro; `revenue` e `pct_share` como textos com duas casas decimais; chaves ordenadas).
- `GET /resumo`: retorna `200` com o JSON de `pipeline_summary.json` com chaves ordenadas.

### 3.1 Cabeçalhos e erros
- Respostas JSON utilizam `Content-Type: application/json; charset=utf-8`.
- Caminhos inexistentes retornam `404` com `{"erro": "..."}`.
- Métodos não permitidos (`POST`, `PATCH`, etc.) retornam `405` com `{"erro": "..."}`.


## 4. Exemplos de requisição e resposta

### Verificação de disponibilidade

Requisição: `curl http://localhost:8000/health`

Resposta: `{"status": "ok"}`

### Receita por categoria

Requisição: `curl http://localhost:8000/receita-por-categoria`

Resposta:

```json
[{"category":"eletronicos","revenue":"679.58"},{"category":"livros","revenue":"885.52"},{"category":"moda","revenue":"251.16"}]
```

### Receita de uma categoria específica

Requisição: `curl http://localhost:8000/receita-por-categoria/livros`

Resposta:

```json
{"category":"livros","revenue":"885.52"}
```

### Categorias mais relevantes

Requisição: `curl http://localhost:8000/top-categorias`

Resposta:

```json
[{"category":"livros","pct_share":"48.76","rank":1,"revenue":"885.52"},{"category":"eletronicos","pct_share":"37.42","rank":2,"revenue":"679.58"},{"category":"moda","pct_share":"13.83","rank":3,"revenue":"251.16"}]
```

Os campos `revenue` e `pct_share` são textos com duas casas decimais; `rank` é inteiro.

### Resumo do pipeline

Requisição: `curl http://localhost:8000/resumo`

Resposta:

```json
{"categorias_ranqueadas":["livros","eletronicos","moda"],"event_counts":{"add_to_cart":14,"purchase":6,"view":40},"ml_accuracy":0.9444,"products_por_categoria":{"eletronicos":4,"livros":3,"moda":3},"sentiment_counts":{"neg":10,"neu":3,"pos":2},"top_category":"livros","usuarios_com_receita":6}
```


### 4.1 Testes de erros HTTP

#### Teste 404 — Categoria inexistente

Requisição:

```bash
curl -i http://localhost:8001/receita-por-categoria/inexistente
```

Resposta HTTP: `404 Not Found`

Corpo da resposta:

```json
{
  "erro": "Categoria nao encontrada: inexistente"
}
```

#### Teste 405 — Método não permitido

Requisição:

```bash
curl -i -X POST http://localhost:8001/health
```

Resposta HTTP: `405 Method Not Allowed`

Corpo da resposta:

```json
{
  "erro": "Metodo nao permitido: POST"
}
```
