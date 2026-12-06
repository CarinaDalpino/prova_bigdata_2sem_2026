# Relatório de Uso de IA — `prova_bigdata_2sem_2026`

Este documento registra como ferramentas de Inteligência Artificial foram utilizadas durante o desenvolvimento, depuração e validação do projeto, vinculando cada etapa às evidências salvas em `docs/ia/`.

## Evidências em `docs/ia/` e usos registrados

1. **`docs/ia/Erro no docker build.png` e `docs/ia/erro-docker-openjdk17.png`**
   * **Contexto:** Diagnóstico de falhas durante a construção da imagem Docker e configuração do ambiente Java/OpenJDK 17 necessário para execução em ambiente isolado/offline.
   * **Uso da IA:** Auxílio na leitura das mensagens de erro de build e ajuste das dependências/variáveis da imagem base.

2. **`docs/ia/ERRO.png`**
   * **Contexto:** Investigação de erro de execução durante o desenvolvimento/testes do pipeline.
   * **Uso da IA:** Apoio na identificação da causa raiz e na verificação do fluxo antes de avançar para os estágios seguintes.

3. **`docs/ia/erro no estágio stream do Spark.png`**
   * **Contexto:** Falha ocorrida no estágio `stream` do Spark (`src/stages/stream.py`).
   * **Uso da IA:** Apoio na interpretação do traceback do Spark e na correção da lógica de processamento de fluxo.

4. **`docs/ia/erro-spark-sql-coluna-quantity.png` e `docs/ia/validacao-rdd-sql.png`**
   * **Contexto:** Erro relacionado à coluna `quantity` no estágio SQL do Spark e posterior validação dos estágios `rdd` e `sql`.
   * **Uso da IA:** Auxílio na verificação de esquema/nomes de colunas e na conferência dos resultados após a correção.

5. **Validação de MapReduce (`wordcount`), round-trip (`nosql`) e organização de testes/documentação**
   * **Contexto:** Conferência da separação explícita entre `map_stage`, `shuffle_sort_stage` e `reduce_stage`, verificação do round-trip `parse_catalog` / `print_catalog`, criação de testes unitários em `tests/` e limpeza de metadados `:Zone.Identifier` no WSL 2.
   * **Uso da IA:** Apoio na revisão das funções, escrita de testes automatizados e estruturação da documentação.

## Reflexão final

* **Onde a IA ajudou mais:** acelerar a leitura de stack traces (Docker, OpenJDK 17, Spark Stream e Spark SQL), sugerir testes unitários objetivos (como a propriedade de round-trip do catálogo NoSQL e as etapas do WordCount) e organizar comandos repetitivos de terminal e Git.
* **Onde a IA exigiu cautela e validação manual:** sugestões de código ou comandos de shell nem sempre refletem de imediato os detalhes exatos do repositório local ou o comportamento real do ambiente (como ocorreu em cortes ao colar comandos no terminal, diferenças de nomes/assinaturas entre módulos e decisões de negócio/arquitetura do projeto). Toda mudança só foi considerada válida após execução real no terminal, inspeção do código e conferência com `git status` e testes automatizados.
