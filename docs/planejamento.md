# Planejamento do Projeto — Pipeline de Dados MercadoFacil

## 1. Problema de negócio
A **MercadoFacil** é um marketplace de e-commerce que gera registros contínuos de navegação (`view`, `add_to_cart`, `purchase`), catálogo de produtos e avaliações de clientes em múltiplos formatos (JSONL, JSON, Parquet e texto livre). Atualmente, esses dados estão dispersos sem uma camada analítica unificada, o que impede responder com confiabilidade e escala:
- Qual é o faturamento por categoria e quais são as top categorias do marketplace?
- Como os usuários avançam no funil de conversão e quais padrões de preço influenciam a compra?
- Qual é a percepção dos clientes nas avaliações textuais e quais termos predominam nos títulos do catálogo?

O projeto resolve esse problema construindo um pipeline de dados ponta a ponta determinístico, reproduzível localmente em container Docker e escalável na nuvem AWS.

---

## 2. Objetivos (mensuráveis)
1. **Confiabilidade e contrato de dados:** Implementar os 11 estágios executáveis via `./run.sh` retornando código de saída `0` em 100% dos casos válidos e conformidade total com schema, ordenação e precisão de 2 casas decimais.
2. **Isolamento e reprodutibilidade local:** Empacotar o ambiente em `Dockerfile` (Python 3.10 + OpenJDK 17) capaz de executar todos os estágios e responder ao endpoint `GET /health` da API local em menos de `30 segundos`, sem acesso à internet.
3. **Qualidade e arquitetura Medallion na AWS:** Processar o dataset em escala (`5.000.000` de eventos) no AWS Glue (PySpark) aplicando regras de validação na camada `silver`, desviando 100% dos registros inválidos para `quarentena/` e disponibilizando ao menos 2 tabelas analíticas na camada `gold` consultáveis via Amazon Athena.
4. **Automação de infraestrutura:** Provisionar e destruir 100% dos recursos na AWS (`us-east-1`) via Terraform (`aws` `5.31.0`) sem vazamento de credenciais ou recursos órfãos.

---

## 3. Dados e fontes
Os dados são gerados de forma determinística pelo `gerar_dados.py` (`seed = 42`), mantendo o mesmo schema entre a amostra local (`60` eventos) e o dataset em escala (`5.000.000` de eventos):

| Artefato | Formato | Cardinalidade (Amostra / Escala) | Principais Campos |
| :--- | :--- | :--- | :--- |
| `events.jsonl` / `events.parquet` | JSON Lines / Parquet | 60 / 5.000.000 | `event_id`, `user_id`, `product_id`, `event_type`, `price`, `ts` |
| `products.json` / `products.parquet` | JSON Array / Parquet | 10 / 250.000 | `product_id`, `category`, `brand`, `price`, `title` |
| `reviews.jsonl` | JSON Lines | 15 / 1.250.000 | `review_id`, `product_id`, `rating`, `text` |
| `titles.txt` | Texto plano | 10 / 250.000 | Título livre derivado do catálogo |
| `features.parquet` | Parquet | 60 / 5.000.000 | `event_id`, `price`, `price_ratio`, `event_type_idx`, `user_bucket`, `converteu` |

---

## 4. Ferramentas de Big Data (e por que cada uma)
- **Python 3.10 + Paradigma MapReduce (`wordcount`):** Explicitamente estruturado nas fases *Map*, *Shuffle/Sort* e *Reduce* para contagem distribuída de tokens em `titles.txt`.
- **PySpark Structured Streaming (`stream`):** Consumo incremental em micro-batches de `events.jsonl` como fluxo contínuo, permitindo agregação stateful por `event_type`.
- **Modelo Documental NoSQL (`nosql`):** Representação do catálogo semiestruturado (`products.json`) com normalização via *parser/printer* determinístico e agregação por categoria.
- **Apache Spark RDD (`rdd`):** Transformações distribuídas de baixo nível (`map`, `filter`, `reduceByKey`, `sortByKey`) para cálculo de receita por usuário sem overhead de otimizador relacional.
- **Apache Spark SQL & DataFrames (`sql`):** Leitura colunar de arquivos Parquet e junção relacional expressa em SQL padrão para receita por categoria.
- **Scikit-Learn (`ml`):** Treinamento determinístico de `DecisionTreeClassifier` sobre `features.parquet` para predição de conversão (`converteu`).
- **Processamento Léxico em Python (`nlp`):** Tokenização por espaço em branco e pontuação baseada em léxico controlado para classificar sentimento em `reviews.jsonl`.
- **Modelagem Dimensional & Agregação Analítica (`dw` e `viz`):** Ranqueamento das Top 5 categorias e cálculo de participação percentual (`pct_share`) para consumo em BI/Dashboard.
- **FastAPI / Uvicorn (`api`):** Serviço HTTP assíncrono em processo próprio para servir os artefatos analíticos em baixa latência.
- **Terraform + AWS S3 + AWS Glue + Amazon Athena (Nuvem):** Provisionamento declarativo (IaC), armazenamento em camadas (`raw`, `silver`, `gold`), ETL distribuído em PySpark e consultas SQL serverless.

---

## 5. Arquitetura

![Arquitetura do Pipeline MercadoFacil](img/arquitetura.png)

### Decisões de desenho
1. **Separação entre execução local determinística e processamento em escala na nuvem:** O ambiente local (container Docker isolado de rede) valida os paradigmas e contratos de cada estágio sobre a amostra, enquanto a AWS executa a arquitetura Medallion (`raw` -> `silver` -> `gold`) sobre milhões de registros.
2. **Orquestração desacoplada via CLI (`run.sh`):** Cada estágio recebe `--input` e grava `--output` como arquivo único, permitindo execução isolada pela suíte de correção e encadeamento no estágio `pipeline`.
3. **Camada de consumo dual:** Os resultados consolidados alimentam tanto os relatórios/gráficos estáticos quanto a API HTTP local (`/health`, `/receita-por-categoria`, `/top-categorias`, `/resumo`) e o Amazon Athena na nuvem.

---

## 6. Riscos e Mitigações

| Risco | Impacto | Mitigação |
| :--- | :--- | :--- |
| **Expiração de sessão do AWS Academy Learner Lab (4h)** | Perda de credenciais temporárias no meio da execução do Glue/Crawler | Validar toda a lógica PySpark localmente no Docker antes de subir para a AWS; rodar primeiro com volume reduzido e executar `terraform destroy` ao fim de cada sessão. |
| **Bloqueio de `aws_s3_bucket` por SCP no Learner Lab** | Falha no `terraform apply` | Utilizar alternativa compatível com as SCPs do Lab (ex.: `aws_cloudformation_stack` provisionando `AWS::S3::Bucket`) e documentar em `aws-lab/nuvem.md`. |
| **Divergência de formatação de saída (Spark `part-*`, casas decimais, ordenação)** | Perda de pontos na correção automática | Consolidar partições Spark em arquivo único UTF-8 (`\n`), aplicar `f"{x:.2f}"` e validar com testes automatizados em `tests/`. |
| **Vazamento de alvo (*Target Leakage*) no modelo de ML** | Métricas irreais ao incluir `event_type_idx` | Excluir `event_type_idx` das features de treino, utilizando estritamente `price`, `price_ratio` e `user_bucket`. |

---

## 7. Cronograma

| Etapa | Entregáveis | Status |
| :--- | :--- | :--- |
| **Etapa 1** | Setup do repositório, geração da amostra (`seed 42`) e planejamento + diagrama de arquitetura | Concluído |
| **Etapa 2** | `Dockerfile` (Python 3.10 + JDK 17) e interface `run.sh` | Pendente |
| **Etapa 3** | Estágios distribuídos e de dados (`wordcount`, `stream`, `nosql`, `rdd`, `sql`) | Pendente |
| **Etapa 4** | Estágios analíticos, orquestrador e API (`ml`, `nlp`, `dw`, `viz`, `pipeline`, `api`) + testes | Pendente |
| **Etapa 5** | Infra Terraform, Job PySpark Medallion (`raw`/`silver`/`gold`), execução no Learner Lab e evidências | Pendente |
| **Etapa 6** | Documentação final (`fundamentos`, `modelo-dimensional`, `visualizacao`, `analise`, `api`, `DECISOES`, `USO_DE_IA`) e PR | Pendente |

---

## 8. Revisão pós-execução (O que mudou em relação ao planejado)
*(Esta seção será preenchida ao final do projeto após a conclusão da implementação e dos testes na AWS.)*