# API HTTP Somente Leitura - MercadoFacil

## Visao Geral
O estagio `api` (`src/stages/api.py`) expoe um servico HTTP concorrente baseado em `ThreadingHTTPServer` (`0.0.0.0:<porta>`) em modo somente leitura sobre os artefatos previamente gerados pelo pipeline.

## Arquivos Carregados na Inicializacao
- `revenue_by_category.csv`
- `top_categories.csv`
- `dashboard_dataset.csv`
- `pipeline_summary.json`

## Endpoints GET
- `GET /health`: retorna `200` com `{"status": "ok"}`.
- `GET /receita-por-categoria`: retorna `200` com lista de categorias e `revenue` em duas casas decimais.
- `GET /receita-por-categoria/{categoria}`: retorna `200` com o objeto da categoria ou `404` com `{"erro": ...}` caso nao exista.
- `GET /top-categorias`: retorna `200` com lista ranqueada (`rank` inteiro; `revenue` e `pct_share` em duas casas decimais; chaves ordenadas).
- `GET /resumo`: retorna `200` com o JSON de `pipeline_summary.json` com chaves ordenadas.

## Cabecalhos e Erros
- Respostas JSON utilizam `Content-Type: application/json; charset=utf-8`.
- Caminhos inexistentes retornam `404` com `{"erro": "..."}`.
- Metodos nao permitidos (`POST`, `PATCH`, etc.) retornam `405` com `{"erro": "..."}`.
