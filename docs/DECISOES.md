# Decisões técnicas

## wordcount
- **Problema:** Contabilizar frequências de termos/chaves nos eventos e registros da MercadoFacil de forma reprodutível, evidenciando as fases clássicas de processamento distribuído.
- **Escolha:** Decomposição explícita em três etapas (`map_stage`, `shuffle_sort_stage` e `reduce_stage`) com persistência determinística via `io_utils` (`write_csv` e `write_json_sorted`) e validação por teste unitário (`tests/test_wordcount_stages.py`).
- **Alternativas consideradas:** Contagem direta em um único laço ou agregação em memória sem ordenação explícita do estágio de shuffle.
- **Por que a escolha:** Separar `map`, `shuffle/sort` e `reduce` torna o fluxo auditável e testável isoladamente (validado em `tests/test_wordcount_stages.py`), enquanto a ordenação determinística evita saídas instáveis entre execuções.
- **Limitações e riscos:** O agrupamento e a ordenação em memória podem pressionar a heap em volumes muito maiores ou com chaves altamente enviesadas (`skew`).
- **O que mudaria em outro cenário:** Se o volume exceder a memória de um único processo ou exigir execução distribuída contínua, eu migraria o `shuffle_sort_stage` para operações particionadas em Spark/cluster.

## stream
- **Problema:** Processar eventos contínuos/em janelas da MercadoFacil mantendo consistência de esquema e evitando falhas por eventos malformados ou fora de ordem.
- **Escolha:** Processamento em fluxo com Spark Structured Streaming / micro-lotes (conforme `src/stages/stream.py`), validando campos essenciais e tratando exceções de esquema/tempo de execução (conforme ajustes documentados em `docs/USO_DE_IA.md` e `docs/ia/erro no estágio stream do Spark.png`).
- **Alternativas consideradas:** Reprocessamento em lote completo a cada chegada de novos eventos ou leitura bruta sem validação de esquema.
- **Por que a escolha:** O processamento incremental reduz latência em relação a reprocessar todo o histórico e o tratamento explícito de esquema evita que um evento fora do padrão derrube o estágio inteiro.
- **Limitações e riscos:** Eventos atrasados (`late data`) além da janela/watermark podem ser descartados ou exigir reprocessamento; checkpoints mal gerenciados podem causar reprocessamento duplicado.
- **O que mudaria em outro cenário:** Em picos de ingestão contínua de alta taxa ou exigência estrita de `exactly-once` em produção, eu adicionaria broker particionado (ex.: Kafka/Kinesis) e checkpointing dedicado em armazenamento durável.

## NoSQL
- **Problema:** Ler, normalizar e serializar documentos/catálogos semiestruturados da MercadoFacil sem perda de informação nem divergência entre leitura e escrita.
- **Escolha:** Parser e serializador dedicados (`parse_catalog`, `print_catalog` e `_normalize_doc`) com propriedade de round-trip verificada em `tests/test_nosql_roundtrip.py` e saída ordenada via `io_utils.write_json_sorted`.
- **Alternativas consideradas:** Manipulação direta de dicionários soltos sem normalização prévia ou serialização sem ordenação de chaves.
- **Por que a escolha:** A normalização (`_normalize_doc`) garante estrutura consistente antes da escrita, e o teste de round-trip assegura que parsear e imprimir preserva os dados essenciais de forma determinística.
- **Limitações e riscos:** Documentos com estruturas profundamente aninhadas ou campos novos inesperados podem exigir evolução explícita do normalizador para não descartar ou truncar atributos.
- **O que mudaria em outro cenário:** Se a base NoSQL crescer para dezenas de milhões de documentos com consultas por chave/filtro de baixa latência, eu usaria um banco de documentos/chave-valor indexado em vez de arquivos locais.

## RDD
- **Problema:** Executar transformações de baixo nível sobre os dados da MercadoFacil usando o modelo de coleções distribuídas imutáveis e avaliação preguiçosa (`lazy evaluation`) do Spark.
- **Escolha:** Uso explícito de `SparkContext` / RDDs em `src/stages/rdd.py` rodando no ambiente conteinerizado (`mercadofacil-pipeline:latest` com OpenJDK 17 e PySpark, validado conforme `docs/ia/validacao-rdd-sql.png`).
- **Alternativas consideradas:** Fazer todas as transformações apenas em Python puro ou apenas via DataFrame/SQL sem exercer a API de RDD.
- **Por que a escolha:** A API de RDD permite controle fino de transformações (`map`, `filter`, `reduceByKey`) e particionamento, atendendo ao requisito de competência de programação distribuída em RDD.
- **Limitações e riscos:** RDDs não carregam catalisador de otimização de esquema (`Catalyst`) nem `Tungsten` como DataFrames, podendo ser menos eficientes para consultas tabulares complexas.
- **O que mudaria em outro cenário:** Para transformações tabulares estruturadas com joins e agregações SQL em grandes volumes, eu priorizaria DataFrames/Spark SQL e reservaria RDDs para parsing customizado não estruturado.

## SQL
- **Problema:** Realizar consultas analíticas, agregações e cruzamentos tabulares sobre os dados da MercadoFacil de forma declarativa e padronizada.
- **Escolha:** Consultas e transformações via Spark SQL / DataFrame SQL em `src/stages/sql.py`, com verificação explícita de colunas/esquema (incluindo correções de referência à coluna `quantity`, conforme `docs/ia/erro-spark-sql-coluna-quantity.png` e `docs/ia/validacao-rdd-sql.png`).
- **Alternativas consideradas:** Agregar tudo manualmente em Python com loops e dicionários após `collect()`.
- **Por que a escolha:** SQL expressa agregações e filtros com clareza e permite que o motor do Spark otimize o plano de execução sem trazer todos os dados para o driver.
- **Limitações e riscos:** Nomes de colunas divergentes, tipos nulos ou casts implícitos incorretos causam falhas em tempo de execução se o esquema de entrada variar.
- **O que mudaria em outro cenário:** Se o conjunto de dados exigisse concorrência multiusuário, índices e transações ACID frequentes, eu carregaria os resultados em um banco relacional ou data warehouse dedicado.

## ML
- **Problema:** Gerar uma previsão supervisionada útil a partir dos dados da MercadoFacil usando um pipeline reproduzível e interpretável.
- **Escolha:** Treinamento e inferência com `scikit-learn` (ex.: `LogisticRegression` em `src/stages/ml.py`) dentro da imagem `mercadofacil-pipeline:latest`, preparando features numéricas/categóricas e salvando métricas/saídas de forma determinística.
- **Alternativas consideradas:** Modelos profundos/redes neurais complexas ou regras heurísticas fixas baseadas apenas em um limiar manual.
- **Por que a escolha:** Modelos lineares/clássicos do `scikit-learn` treinam rápido em ambiente local/Docker, têm baixo custo computacional e permitem inspecionar pesos/coeficientes com facilidade.
- **Limitações e riscos:** Desbalanceamento de classes, vazamento de dados (`data leakage`) ou `drift` na distribuição dos eventos da MercadoFacil degradam a precisão em novos lotes.
- **O que mudaria em outro cenário:** Se houver relações fortemente não lineares e volume/features maiores, eu testaria modelos baseados em árvores (`GradientBoosting` / `RandomForest`) com validação temporal/estratificada rigorosa.

## NLP
- **Problema:** Extrair sinais estruturados e frequências relevantes a partir de campos textuais presentes nos registros/eventos da MercadoFacil.
- **Escolha:** Pré-processamento textual e extração de termos/tokens em `src/stages/nlp.py` (normalização de caixa/pontuação e contagem/análise de frequência determinística).
- **Alternativas consideradas:** Usar modelos pré-treinados pesados de linguagem natural com download remoto de pesos.
- **Por que a escolha:** Pipelines textuais leves e determinísticos funcionam sem acesso à rede (`--network none`), têm execução rápida e não dependem de baixar pesos externos durante a correção.
- **Limitações e riscos:** Abreviações, gírias, erros ortográficos ou variações regionais no texto podem gerar tokens fragmentados ou perda semântica.
- **O que mudaria em outro cenário:** Se o texto exigisse análise semântica profunda, detecção de intenção ou múltiplos idiomas em escala, eu usaria embeddings/modelos especializados em ambiente com artefatos pré-empacotados.

## DW
- **Problema:** Estruturar os dados analíticos da MercadoFacil para consultas multidimensionais, filtragens por tempo/entidade e agregações históricas confiáveis.
- **Escolha:** Modelagem dimensional em esquema estrela (`fact` e `dim_*`, detalhada em `docs/modelo-dimensional.md` e `docs/modelo-dimensional.sql`) com chaves e granularidade bem definidas.
- **Alternativas consideradas:** Consultar tabelas transacionais normalizadas (`3NF`) ou arquivos brutos diretamente para cada pergunta analítica.
- **Por que a escolha:** O modelo dimensional separa fatos mensuráveis de dimensões descritivas, simplificando joins e tornando consultas analíticas mais legíveis e previsíveis.
- **Limitações e riscos:** Granularidade mal definida pode causar duplicação de métricas em joins; alterações tardias em atributos dimensionais exigem política clara (`SCD`).
- **O que mudaria em outro cenário:** Se surgissem novas entidades ou requisitos de auditoria histórica linha a linha, eu revisaria a granularidade da tabela fato e aplicaria `SCD Type 2` nas dimensões afetadas.

## visualização
- **Problema:** Comunicar de forma visual e objetiva os principais padrões e métricas encontrados nos dados da MercadoFacil.
- **Escolha:** Geração de gráficos estáticos em PNG salvos em `docs/img/` e descritos em `docs/visualizacao.md` (junto ao diagrama de arquitetura em `docs/img/arquitetura.png`), com títulos, eixos e legendas explícitos.
- **Alternativas consideradas:** Apresentar apenas tabelas numéricas brutas no markdown ou depender de dashboards interativos externos.
- **Por que a escolha:** Imagens PNG versionadas no repositório permanecem visíveis na correção offline/estática e permitem comparar categorias e distribuições de relance.
- **Limitações e riscos:** Gráficos sem normalização ou com escalas truncadas podem distorcer a leitura; alterações nos dados exigem regerar as imagens.
- **O que mudaria em outro cenário:** Para exploração contínua por áreas de negócio com filtros dinâmicos, eu conectaria as tabelas analíticas a uma ferramenta de BI.

## pipeline integrado
- **Problema:** Orquestrar os estágios do projeto de ponta a ponta de forma repetível, sem dependência de rede externa e com rastreabilidade de entradas e saídas.
- **Escolha:** Execução orquestrada via `src/stages/pipeline.py` / CLI dentro da imagem Docker `mercadofacil-pipeline:latest`, padronizando I/O por meio de `io_utils` e isolando o ambiente com `--network none`.
- **Alternativas consideradas:** Rodar cada script manualmente em ordens diferentes ou depender de pacotes baixados em tempo de execução.
- **Por que a escolha:** A orquestração centralizada reduz erro humano na sequência dos estágios, e o contêiner isolado garante reprodutibilidade entre máquinas.
- **Limitações e riscos:** Uma falha intermediária sem limpeza ou isolamento de diretório de saída pode deixar artefatos parciais; falta de isolamento de rede exige que todas as dependências estejam na imagem.
- **O que mudaria em outro cenário:** Em produção com agendamentos frequentes e dependências entre jobs, eu usaria um orquestrador dedicado com retries, logs centralizados e alertas.

## api
- **Problema:** Expor os resultados e operações do pipeline/dados da MercadoFacil por meio de uma interface programática clara e testável.
- **Escolha:** Módulo `src/stages/api.py` (documentado em `docs/api.md` e coberto por `tests/test_api.py`), integrando com os estágios do pipeline e retornando respostas estruturadas.
- **Alternativas consideradas:** Expor apenas saída em linha de comando (CLI) ou leitura direta de arquivos internos sem camada de interface.
- **Por que a escolha:** Uma camada de API desacopla o consumo dos resultados da execução interna do CLI e permite validar importação, rotas/funções e respostas em testes automatizados.
- **Limitações e riscos:** Acoplamento na importação de módulos pesados (`pyspark` / `scikit-learn`) aumenta o tempo de startup e exige ambiente com essas dependências instaladas.
- **O que mudaria em outro cenário:** Se a API fosse exposta a múltiplos clientes externos em produção, eu adicionaria autenticação, paginação, validação estrita de payload e servidor ASGI/WSGI dedicado.

## Nuvem (AWS)

### Alternativa ao recurso bloqueado para criar o bucket
- **Problema:** Criar o armazenamento de objetos na AWS quando a permissão direta de criação de bucket (`s3:CreateBucket`) ou recurso específico está bloqueada no ambiente/conta do laboratório.
- **Escolha:** [preencher com o recurso/abordagem usada no lab, ex.: reutilizar bucket pré-provisionado/nomeado pelo laboratório ou configurar prefixos/políticas no bucket permitido via Terraform/AWS CLI].
- **Alternativas consideradas:** Tentar contornar permissões manualmente ou interromper o provisionamento sem bucket configurado.
- **Por que a escolha:** Reutilizar ou endereçar o bucket permitido mantém o fluxo de infraestrutura como código (`Terraform`) funcional dentro das restrições IAM do ambiente.
- **Limitações e riscos:** Compartilhar um bucket existente exige prefixos bem isolados para evitar colisão de objetos ou permissões amplas demais.
- **O que mudaria em outro cenário:** Com permissão IAM completa em conta própria, eu criaria buckets dedicados por ambiente (`dev`/`prod`) com versionamento, criptografia KMS e bloqueio de acesso público explícitos.

### Definição e propósito de cada camada (`raw`, `silver`, `gold`)
- **Problema:** Organizar os dados da MercadoFacil na nuvem de forma que o dado bruto seja preservado e os dados refinados atendam consultas e análises sem retrabalho.
- **Escolha:** Arquitetura medalhão em três camadas no S3: `raw` (dados brutos/gerados preservados conforme origem), `silver` (dados limpos, tipados e validados segundo `aws-lab/REGRAS_SILVER.md`) e `gold` (tabelas agregadas/consumíveis para análise e consulta).
- **Alternativas consideradas:** Gravar tudo em uma única pasta sem separação de estágios ou sobrescrever os arquivos brutos durante a limpeza.
- **Por que a escolha:** Preservar `raw` permite reprocessar `silver` e `gold` caso as regras mudem, enquanto `silver` e `gold` reduzem custo e complexidade nas leituras analíticas.
- **Limitações e riscos:** Manter cópias em três camadas aumenta o armazenamento total e exige políticas de retenção/ciclo de vida para não inflar custos.
- **O que mudaria em outro cenário:** Se houvesse requisitos regulatórios mais estritos ou necessidade de auditoria por lote, eu adicionaria particionamento por data de ingestão (`dt=AAAA-MM-DD`) e manifesto de execução em todas as camadas.

### Regras de validação da silver e tratamento dos rejeitados
- **Problema:** Impedir que registros inválidos, nulos obrigatórios ou fora de formato contaminem as camadas analíticas (`silver` e `gold`).
- **Escolha:** Aplicar regras explícitas documentadas em `aws-lab/REGRAS_SILVER.md` no job ETL, separando registros válidos (gravados em `silver`) dos registros inválidos/rejeitados (direcionados a um caminho/quarentena de rejeitados em vez de descartar silenciosamente ou abortar o lote inteiro).
- **Alternativas consideradas:** Descartar linhas inválidas silenciosamente ou interromper todo o job ao encontrar o primeiro registro inconsistente.
- **Por que a escolha:** Isolar rejeitados preserva visibilidade sobre problemas na origem dos dados e permite que o restante do lote válido continue sendo processado.
- **Limitações e riscos:** Regras permissivas demais deixam sujeira passar; regras rígidas demais podem enviar registros recuperáveis para quarentena.
- **O que mudaria em outro cenário:** Se a taxa de rejeição subisse acima do esperado, eu adicionaria métricas de qualidade por regra e alertas automáticos na execução do job.

### Escolha das tabelas gold
- **Problema:** Disponibilizar visões prontas para perguntas de negócio e análise sobre a MercadoFacil sem recalcular agregações pesadas a cada consulta.
- **Escolha:** Modelar tabelas `gold` agregadas por dimensões-chave do domínio (ex.: volume/receita/eventos por categoria, período e entidade, conforme o recorte do dataset `escala`).
- **Alternativas consideradas:** Expor diretamente a camada `silver` granular para todas as consultas analíticas.
- **Por que a escolha:** Tabelas `gold` pré-agregadas reduzem o volume de dados lido nas consultas e simplificam análises recorrentes.
- **Limitações e riscos:** Agregações fixas limitam recortes não previstos na modelagem `gold` e exigem novo processamento se novas métricas forem solicitadas.
- **O que mudaria em outro cenário:** Se os analistas precisassem de consultas ad-hoc em granularidade fina, eu manteria tabelas `gold` resumidas ao lado de tabelas `silver` particionadas e colunares.

### Tipo e número de workers do job
- **Problema:** Dimensionar a capacidade computacional do job ETL na nuvem para processar o volume da MercadoFacil com bom custo-benefício e sem estourar memória.
- **Escolha:** [preencher com o tipo e quantidade exatos de workers configurados no seu job, ex.: `G.1X` com `2` workers / `N` executores].
- **Alternativas consideradas:** Usar quantidade excessiva de workers (custo maior que o ganho por overhead de coordenação/shuffle) ou apenas 1 worker em volume maior (risco de lentidão ou falta de memória).
- **Por que a escolha:** O dimensionamento escolhido atende ao volume de teste/escala do laboratório com tempo de execução previsível e custo controlado.
- **Limitações e riscos:** Particionamento desbalanceado (`skew`) ou arquivos pequenos demais podem subutilizar os workers mesmo aumentando a contagem.
- **O que mudaria em outro cenário:** Para volumes maiores (como o cenário de 1 TB por base mencionado no dimensionamento), eu reavaliaria o tipo de worker e o número de executores com base no tempo de estágio e no tamanho das partições.

### Organização física dos dados comparada no Athena
- **Problema:** Reduzir o volume escaneado (`Data scanned`) e o tempo/custo das consultas no Amazon Athena na comparação entre layouts físicos.
- **Escolha:** Comparar formato colunar (`Parquet`) e particionamento em colunas de filtro frequente frente a formato não particionado / linha (`CSV` ou `Parquet` sem partição).
- **Alternativas consideradas:** Manter arquivos planos (`CSV`) sem partição em um único diretório para todas as consultas analíticas.
- **Por que a escolha:** Como o Athena cobra por volume de dados lidos, formato colunar + particionamento permite `partition pruning` e leitura apenas das colunas necessárias.
- **Limitações e riscos:** Particionar por coluna de altíssima cardinalidade cria milhares de arquivos pequenos (`small file problem`), prejudicando listagem e leitura.
- **O que mudaria em outro cenário:** Se as consultas filtrassem majoritariamente por outro campo ou precisassem de atualizações frequentes, eu ajustaria as colunas de partição e compactaria os arquivos periodicamente.

## Estágio `nlp`

- **Problema:** Classificar o sentimento das avaliações de clientes em `reviews.jsonl` e contabilizar o número de tokens por avaliação de forma determinística e reproduzível.
- **Escolha:** Tokenizar o campo `text` por separação em espaço em branco (`text.split()`), contabilizar ocorrências nos dois léxicos fixos do contrato (`POSITIVE_WORDS` e `NEGATIVE_WORDS`, normalizando caixa baixa), atribuir `pos` quando `pos > neg`, `neg` quando `neg > pos` e `neu` em caso de empate (inclusive `0` a `0`), ordenar por `review_id` crescente e gravar `review_id,tokens,sentiment`.
- **Alternativas consideradas:** Usar regex `[a-z0-9]+` desconsiderando tokens separados por espaço, usar modelo pré-treinado externo (sem acesso à internet no container) ou contar frequência global de termos do catálogo.
- **Por que a escolha:** O contrato define explicitamente a contagem de tokens por espaço em branco, as duas listas fechadas de palavras positivas e negativas e a regra de desempate `neu`, garantindo execução determinística e offline.
- **Limitações e riscos:** Abordagem puramente lexical não captura negações compostas (ex.: "nao e ruim"), ironia, flexões de gênero/número fora da lista ou palavras acentuadas não normalizadas.
- **O que mudaria em outro cenário:** Em produção com volume maior e variedade linguística, eu combinaria normalização morfológica/lematização ou um classificador supervisionado treinado sobre o histórico de `rating` e texto.
- **Validação da execução:** Executado `./run.sh nlp --input data/amostra/reviews.jsonl --output .tmp_out/nlp/sentiment.csv`; conferidos cabeçalho `review_id,tokens,sentiment`, ordenação crescente por `review_id` e classes `pos`, `neg` e `neu`.

## Estágio `ml`

- **Problema:** Treinar e avaliar um modelo reproduzível de classificação de conversão (`converteu`) a partir de `features.parquet` e gravar `ml_metrics.json` com a acurácia no conjunto de teste.
- **Escolha:** Selecionar as features `price`, `price_ratio` e `user_bucket` nessa ordem e o rótulo `converteu`, dividir com `train_test_split(..., test_size=0.3, random_state=42, shuffle=True)`, treinar `DecisionTreeClassifier(random_state=42)` e salvar `{"accuracy": round(float(accuracy_score(y_test, preds)), 4)}` em `ml_metrics.json`.
- **Alternativas consideradas:** Usar `LogisticRegression` com `products.json`, avaliar em treino em vez de holdout de teste, ou incluir `event_type_idx` como feature.
- **Por que a escolha:** Garante aderência estrita ao contrato de entrada, features, divisão, modelo, sementes aleatórias e arredondamento exigidos para reprodutibilidade.
- **Limitações e riscos:** Árvores de decisão sem poda podem sobreajustar (`overfitting`) em amostras pequenas, e `event_type_idx` não pode ser usada por vazamento/relação direta com o evento de conversão.
- **O que mudaria em outro cenário:** Em produção, eu avaliaria validação cruzada, métricas adicionais (`precision`, `recall`, `F1`, `ROC-AUC`) e controle de profundidade/regularização em bases maiores.
- **Validação da execução:** Executado `./run.sh ml --input data/amostra/features.parquet --output .tmp_out/ml/ml_metrics.json`; conferido o formato `{"accuracy": <float>}` no arquivo gerado.

## Estágio `ml`

- **Problema:** Treinar e avaliar um modelo reproduzível de classificação de conversão (`converteu`) a partir de `features.parquet` e gravar `ml_metrics.json` com a acurácia no conjunto de teste.
- **Escolha:** Selecionar as features `price`, `price_ratio` e `user_bucket` nessa ordem e o rótulo `converteu`, dividir com `train_test_split(..., test_size=0.3, random_state=42, shuffle=True)`, treinar `DecisionTreeClassifier(random_state=42)` e salvar `{"accuracy": round(float(accuracy_score(y_test, preds)), 4)}` em `ml_metrics.json`.
- **Alternativas consideradas:** Usar `LogisticRegression` com `products.json`, avaliar em treino em vez de holdout de teste, ou incluir `event_type_idx` como feature.
- **Por que a escolha:** Garante aderência estrita ao contrato de entrada, features, divisão, modelo, sementes aleatórias e arredondamento exigidos para reprodutibilidade.
- **Limitações e riscos:** Árvores de decisão sem poda podem sobreajustar (`overfitting`) em amostras pequenas, e `event_type_idx` não pode ser usada por vazamento/relação direta com o evento de conversão.
- **O que mudaria em outro cenário:** Em produção, eu avaliaria validação cruzada, métricas adicionais (`precision`, `recall`, `F1`, `ROC-AUC`) e controle de profundidade/regularização em bases maiores.
- **Validação da execução:** Executado `./run.sh ml --input data/amostra/features.parquet --output .tmp_out/ml/ml_metrics.json`; conferido o formato `{"accuracy": 0.9444}` no arquivo gerado.

## Estágio `dw`

- **Problema:** Consolidar as categorias de maior receita a partir de `revenue_by_category.csv` em um ranking reproduzível para consumo analítico e de visualização (`top_categories.csv`).
- **Escolha:** Ler `revenue_by_category.csv`, ordenar por receita decrescente e `category` crescente (`(-revenue, category)`), limitar às 5 maiores categorias, atribuir `rank` iniciando em `1`, formatar `revenue` com 2 casas decimais e gravar `category,revenue,rank` ordenado por `rank` crescente.
- **Alternativas consideradas:** Gerar JSON complexo com dimensões e fatos a partir de `products.json` e `events.jsonl` em vez de consumir `revenue_by_category.csv`, ou desempatar por receita decrescente sem ordem alfabética fixa.
- **Por que a escolha:** Respeita o encadeamento do pipeline (`sql` -> `dw` -> `viz`), garante desempate determinístico e mantém a formatação numérica padronizada.
- **Limitações e riscos:** Se `revenue_by_category.csv` contiver valores nulos ou categorias vazias, registros inválidos são ignorados; em bases com muitas categorias, o limite de 5 oculta a cauda longa.
- **O que mudaria em outro cenário:** Em um data warehouse de produção, eu materializaria tabelas dimensionais e de fatos no warehouse (com chaves substitutas, datas/partições e DDL versionado) em vez de depender apenas de CSVs locais.
- **Validação da execução:** Executado `./run.sh dw --input .tmp_out/dw/revenue_by_category.csv --output .tmp_out/dw/top_categories.csv`; conferidos cabeçalho `category,revenue,rank`, `rank` iniciando em `1` e 2 casas decimais.

## Estágio `dw`

- **Problema:** Consolidar as categorias de maior receita a partir de `revenue_by_category.csv` em um ranking reproduzível para consumo analítico e de visualização (`top_categories.csv`).
- **Escolha:** Ler `revenue_by_category.csv`, ordenar por receita decrescente e `category` crescente (`(-revenue, category)`), limitar às 5 maiores categorias, atribuir `rank` iniciando em `1`, formatar `revenue` com 2 casas decimais e gravar `category,revenue,rank` ordenado por `rank` crescente.
- **Alternativas consideradas:** Gerar JSON complexo com dimensões e fatos a partir de `products.json` e `events.jsonl` em vez de consumir `revenue_by_category.csv`, ou desempatar por receita decrescente sem ordem alfabética fixa.
- **Por que a escolha:** Respeita o encadeamento do pipeline (`sql` -> `dw` -> `viz`), garante desempate determinístico e mantém a formatação numérica padronizada.
- **Limitações e riscos:** Se `revenue_by_category.csv` contiver valores nulos ou categorias vazias, registros inválidos são ignorados; em bases com muitas categorias, o limite de 5 oculta a cauda longa.
- **O que mudaria em outro cenário:** Em um data warehouse de produção, eu materializaria tabelas dimensionais e de fatos no warehouse (com chaves substitutas, datas/partições e DDL versionado) em vez de depender apenas de CSVs locais.
- **Validação da execução:** Executado `./run.sh dw --input .tmp_out/dw/revenue_by_category.csv --output .tmp_out/dw/top_categories.csv`; conferidos cabeçalho `category,revenue,rank`, `rank` iniciando em `1` e 2 casas decimais.

## Estágio `viz`

- **Problema:** Calcular a participação percentual de receita (`pct_share`) de cada categoria ranqueada para alimentar painéis e visualizações (`dashboard_dataset.csv`).
- **Escolha:** Ler `top_categories.csv`, ordenar por `rank` crescente, calcular `(revenue / soma_das_revenue) * 100` e gravar `category,revenue,rank,pct_share` com `revenue` e `pct_share` em 2 casas decimais.
- **Alternativas consideradas:** Calcular participação sobre todas as categorias fora do top 5 sem usar a entrada do estágio `dw`, ou usar fração decimal (`0.xx`) em vez de percentual (`0-100`).
- **Por que a escolha:** Segue o encadeamento `dw` -> `viz` e aplica exatamente a fórmula e as casas decimais exigidas pelo contrato.
- **Limitações e riscos:** Arredondamentos independentes por linha em 2 casas decimais podem fazer a soma exibida de `pct_share` diferir levemente de `100.00`; caso `total_revenue` seja zero, `pct_share` é `0.00`.
- **O que mudaria em outro cenário:** Em produção, eu disponibilizaria o dataset em camada semântica/BI integrada a gráficos de barra e participação acumulada (`Pareto`) com atualização agendada.
- **Validação da execução:** Executado `./run.sh viz --input .tmp_out/dw/top_categories.csv --output .tmp_out/viz/dashboard_dataset.csv`; conferidos cabeçalho `category,revenue,rank,pct_share`, ordenação por `rank` e 2 casas decimais.

## Estágio `sql`

- **Problema:** Calcular a receita por categoria a partir de `events.jsonl` e `products.json` usando Spark SQL.
- **Escolha:** Registrar visualizações temporárias (`events` e `products`), executar agregação `SUM(p.price)` filtrando `event_type = 'purchase'` agrupado por `p.category` e gravar `category,revenue` com 2 casas decimais.
- **Alternativas consideradas:** Agregar em memória com dicionários Python ou gerar JSON de métricas no lugar do CSV tabular exigido pelo estágio `dw`.
- **Por que a escolha:** Atende ao requisito de Spark SQL e entrega o CSV esperado como entrada direta do estágio `dw`.
- **Limitações e riscos:** Produtos ausentes no catálogo não entram no `INNER JOIN`; valores nulos são tratados com fallback para `0.0`.
- **O que mudaria em outro cenário:** Em bases maiores, eu particionaria os dados de origem e faria `LEFT JOIN` com tratamento explícito de categoria desconhecida para auditoria.
- **Validação da execução:** Executado como parte do pipeline em `data/amostra`, gerando `revenue_by_category.csv` com 2 casas decimais.

## Estágio `pipeline`

- **Problema:** Orquestrar os estágios do pipeline a partir do diretório bruto e consolidar `pipeline_summary.json` com as métricas exigidas.
- **Escolha:** Executar internamente `stream`, `nosql`, `rdd`, `sql`, `dw`, `viz`, `ml` e `nlp` em diretório temporário e gravar `pipeline_summary.json` com as 7 chaves exatas (`event_counts`, `products_por_categoria`, `usuarios_com_receita`, `categorias_ranqueadas`, `top_category`, `ml_accuracy`, `sentiment_counts`).
- **Alternativas consideradas:** Retornar apenas lista de estágios executados ou depender de arquivos pré-gerados fora do diretório de entrada.
- **Por que a escolha:** Garante execução isolada, reprodutível e aderente ao contrato do `README.md`.
- **Limitações e riscos:** Executa múltiplos jobs Spark em sequência dentro da mesma chamada, o que aumenta o tempo total em volumes maiores.
- **O que mudaria em outro cenário:** Em produção, eu reutilizaria uma única `SparkSession` e orquestraria via Airflow/Step Functions com persistência intermediária.
- **Validação da execução:** Executado `./run.sh pipeline --input data/amostra --output .tmp_out/pipeline/pipeline_summary.json` e conferidas as 7 chaves no JSON de saída.

## Estágio `wordcount`

- **Problema:** Contabilizar ocorrências de palavras em `titles.txt` seguindo o modelo distribuído MapReduce e o sistema de blocos do HDFS.
- **Escolha:** Estruturar o processamento em três etapas explícitas em `src/stages/wordcount.py` (`map_stage`, `shuffle_sort_stage` e `reduce_stage`), separando tokens por espaço em branco (`split()`) sem alterar maiúsculas/minúsculas e ordenando por contagem decrescente e palavra crescente (`word,count`).
- **Alternativas consideradas:** Contagem direta via `collections.Counter` sem separação explícita das fases Map, Shuffle/Sort e Reduce, ou normalização de caixa que alterasse a grafia original.
- **Por que a escolha:** Torna explícitas as etapas clássicas do MapReduce no código e respeita a regra de preservação de caixa e ordenação.
- **Limitações e riscos:** Execução local em processo único não simula partição física em múltiplos nós de DataNode/TaskTracker do HDFS.
- **O que mudaria em outro cenário:** Em cluster Hadoop/Spark distribuído, eu executaria o job paralelizado em partições de blocos (ex.: 128 MB) com replicação (ex.: 3x) no armazenamento distribuído.
- **Validação da execução:** Executado `./run.sh wordcount --input data/amostra/titles.txt --output .tmp_out/wordcount/wordcount.csv` e conferida a ordenação por frequência decrescente e ordem alfabética crescente em empates.

## Estágio `api`

- **Problema:** Disponibilizar via HTTP os artefatos consolidados do pipeline em modo somente leitura, com respostas JSON em UTF-8 e chaves ordenadas.
- **Escolha:** Implementar serviço HTTP concorrente com `ThreadingHTTPServer` (`0.0.0.0`, porta configurável via `--port`, padrão `8000`), carregando na inicialização `revenue_by_category.csv`, `top_categories.csv`, `dashboard_dataset.csv` e `pipeline_summary.json` sem gravar arquivos em disco.
- **Alternativas consideradas:** Recalcular o pipeline inteiro a cada requisição HTTP ou usar framework web externo não listado no ambiente.
- **Por que a escolha:** Carregar os artefatos na inicialização garante respostas rápidas, leitura em memória e aderência estrita ao comportamento somente leitura sem dependência de rede ou AWS.
- **Limitações e riscos:** Como os arquivos são lidos na inicialização, atualizações posteriores nos CSVs/JSON exigem reiniciar o serviço; o servidor HTTP padrão é adequado para consulta local/acadêmica e não substitui um servidor de produção com TLS/reverse proxy.
- **O que mudaria em outro cenário:** Em produção, eu adicionaria recarga controlada/versionada de artefatos, autenticação, métricas e execução atrás de um reverse proxy/load balancer.
- **Validação da execução:** Testado `./run.sh api` em porta local validando `GET /health` (`200`), `GET /receita-por-categoria` (`200`), `GET /top-categorias` (`200`), `GET /resumo` (`200`), rota inexistente (`404`) e método `POST` (`405`).

---

# Consolidado de DECISOES.md (raiz)

# Decisões Técnicas — Parte A

## Estágio `rdd`

- **Problema:** Executar a agregação de receita por usuário sobre os eventos da MercadoFacil usando a API de mais baixo nível do Spark (RDD), sem depender da API de DataFrames/SQL nem do catálogo de produtos.
- **Escolha:** Ler exclusivamente `events.jsonl` via `sc.textFile(...)` em `src/stages/rdd.py`, filtrar registros inválidos e eventos com `event_type == "purchase"`, somar `price` por `user_id` usando `.reduceByKey(...)`, ordenar numericamente por `user_id` com `.sortBy(lambda kv: int(kv[0]), ascending=True)` e gravar `user_id,revenue` com `revenue` em 2 casas decimais.
- **Alternativas consideradas:** Ler `products.json` com broadcast, agrupar por `category` em dicionário Python após `.collect()`, ou usar DataFrame/Spark SQL.
- **Por que a escolha:** O contrato exige entrada única (`events.jsonl`), agrupamento por `user_id` apenas para usuários com compra, uso explícito da API de RDD e ordenação numérica crescente de `user_id` (evitando ordem alfabética como `"10"` antes de `"2"`).
- **Limitações e riscos:** RDDs não utilizam otimizações automáticas de esquema (`Catalyst`/`Tungsten`) de DataFrames, e a conversão `int(user_id)`/`float(price)` exige filtrar registros malformados para evitar falhas na tarefa.
- **O que mudaria em outro cenário:** Em cargas tabulares maiores com múltiplos joins e agregações analíticas complexas, eu priorizaria DataFrames/Spark SQL e reservaria RDDs para transformações de baixo nível e parsing customizado.
- **Validação da execução:** Executado `./run.sh rdd --input data/amostra/events.jsonl --output .tmp_out/rdd/revenue_by_user.csv`; conferidos o cabeçalho `user_id,revenue`, a ordenação numérica crescente de `user_id` e os valores formatados com 2 casas decimais.

## Estágio `nlp`

- **Problema:** Classificar o sentimento das avaliações de clientes em `reviews.jsonl` e contabilizar o número de tokens por avaliação de forma determinística e reproduzível.
- **Escolha:** Tokenizar o campo `text` por separação em espaço em branco (`text.split()`), contabilizar ocorrências nos dois léxicos fixos do contrato (`POSITIVE_WORDS` e `NEGATIVE_WORDS`, normalizando caixa baixa), atribuir `pos` quando `pos > neg`, `neg` quando `neg > pos` e `neu` em caso de empate (inclusive `0` a `0`), ordenar por `review_id` crescente e gravar `review_id,tokens,sentiment`.
- **Alternativas consideradas:** Usar regex `[a-z0-9]+` desconsiderando tokens separados por espaço, usar modelo pré-treinado externo (sem acesso à internet no container) ou contar frequência global de termos do catálogo.
- **Por que a escolha:** O contrato define explicitamente a contagem de tokens por espaço em branco, as duas listas fechadas de palavras positivas e negativas e a regra de desempate `neu`, garantindo execução determinística e offline.
- **Limitações e riscos:** Abordagem puramente lexical não captura negações compostas (ex.: "nao e ruim"), ironia, flexões de gênero/número fora da lista ou palavras acentuadas não normalizadas.
- **O que mudaria em outro cenário:** Em produção com volume maior e variedade linguística, eu combinaria normalização morfológica/lematização ou um classificador supervisionado treinado sobre o histórico de `rating` e texto.
- **Validação da execução:** Executado `./run.sh nlp --input data/amostra/reviews.jsonl --output .tmp_out/nlp/sentiment.csv`; conferidos cabeçalho `review_id,tokens,sentiment`, ordenação crescente por `review_id` e classes `pos`, `neg` e `neu`.

## Estágio `ml`

- **Problema:** Treinar e avaliar um modelo reproduzível de classificação de conversão (`converteu`) a partir de `features.parquet` e gravar `ml_metrics.json` com a acurácia no conjunto de teste.
- **Escolha:** Selecionar as features `price`, `price_ratio` e `user_bucket` nessa ordem e o rótulo `converteu`, dividir com `train_test_split(..., test_size=0.3, random_state=42, shuffle=True)`, treinar `DecisionTreeClassifier(random_state=42)` e salvar `{"accuracy": round(float(accuracy_score(y_test, preds)), 4)}` em `ml_metrics.json`.
- **Alternativas consideradas:** Usar `LogisticRegression` com `products.json`, avaliar em treino em vez de holdout de teste, ou incluir `event_type_idx` como feature.
- **Por que a escolha:** Garante aderência estrita ao contrato de entrada, features, divisão, modelo, sementes aleatórias e arredondamento exigidos para reprodutibilidade.
- **Limitações e riscos:** Árvores de decisão sem poda podem sobreajustar (`overfitting`) em amostras pequenas, e `event_type_idx` não pode ser usada por vazamento/relação direta com o evento de conversão.
- **O que mudaria em outro cenário:** Em produção, eu avaliaria validação cruzada, métricas adicionais (`precision`, `recall`, `F1`, `ROC-AUC`) e controle de profundidade/regularização em bases maiores.
- **Validação da execução:** Executado `./run.sh ml --input data/amostra/features.parquet --output .tmp_out/ml/ml_metrics.json`; conferido o formato `{"accuracy": <float>}` no arquivo gerado.

## Estágio `ml`

- **Problema:** Treinar e avaliar um modelo reproduzível de classificação de conversão (`converteu`) a partir de `features.parquet` e gravar `ml_metrics.json` com a acurácia no conjunto de teste.
- **Escolha:** Selecionar as features `price`, `price_ratio` e `user_bucket` nessa ordem e o rótulo `converteu`, dividir com `train_test_split(..., test_size=0.3, random_state=42, shuffle=True)`, treinar `DecisionTreeClassifier(random_state=42)` e salvar `{"accuracy": round(float(accuracy_score(y_test, preds)), 4)}` em `ml_metrics.json`.
- **Alternativas consideradas:** Usar `LogisticRegression` com `products.json`, avaliar em treino em vez de holdout de teste, ou incluir `event_type_idx` como feature.
- **Por que a escolha:** Garante aderência estrita ao contrato de entrada, features, divisão, modelo, sementes aleatórias e arredondamento exigidos para reprodutibilidade.
- **Limitações e riscos:** Árvores de decisão sem poda podem sobreajustar (`overfitting`) em amostras pequenas, e `event_type_idx` não pode ser usada por vazamento/relação direta com o evento de conversão.
- **O que mudaria em outro cenário:** Em produção, eu avaliaria validação cruzada, métricas adicionais (`precision`, `recall`, `F1`, `ROC-AUC`) e controle de profundidade/regularização em bases maiores.
- **Validação da execução:** Executado `./run.sh ml --input data/amostra/features.parquet --output .tmp_out/ml/ml_metrics.json`; conferido o formato `{"accuracy": 0.9444}` no arquivo gerado.

## Estágio `dw`

- **Problema:** Consolidar as categorias de maior receita a partir de `revenue_by_category.csv` em um ranking reproduzível para consumo analítico e de visualização (`top_categories.csv`).
- **Escolha:** Ler `revenue_by_category.csv`, ordenar por receita decrescente e `category` crescente (`(-revenue, category)`), limitar às 5 maiores categorias, atribuir `rank` iniciando em `1`, formatar `revenue` com 2 casas decimais e gravar `category,revenue,rank` ordenado por `rank` crescente.
- **Alternativas consideradas:** Gerar JSON complexo com dimensões e fatos a partir de `products.json` e `events.jsonl` em vez de consumir `revenue_by_category.csv`, ou desempatar por receita decrescente sem ordem alfabética fixa.
- **Por que a escolha:** Respeita o encadeamento do pipeline (`sql` -> `dw` -> `viz`), garante desempate determinístico e mantém a formatação numérica padronizada.
- **Limitações e riscos:** Se `revenue_by_category.csv` contiver valores nulos ou categorias vazias, registros inválidos são ignorados; em bases com muitas categorias, o limite de 5 oculta a cauda longa.
- **O que mudaria em outro cenário:** Em um data warehouse de produção, eu materializaria tabelas dimensionais e de fatos no warehouse (com chaves substitutas, datas/partições e DDL versionado) em vez de depender apenas de CSVs locais.
- **Validação da execução:** Executado `./run.sh dw --input .tmp_out/dw/revenue_by_category.csv --output .tmp_out/dw/top_categories.csv`; conferidos cabeçalho `category,revenue,rank`, `rank` iniciando em `1` e 2 casas decimais.

## Estágio `dw`

- **Problema:** Consolidar as categorias de maior receita a partir de `revenue_by_category.csv` em um ranking reproduzível para consumo analítico e de visualização (`top_categories.csv`).
- **Escolha:** Ler `revenue_by_category.csv`, ordenar por receita decrescente e `category` crescente (`(-revenue, category)`), limitar às 5 maiores categorias, atribuir `rank` iniciando em `1`, formatar `revenue` com 2 casas decimais e gravar `category,revenue,rank` ordenado por `rank` crescente.
- **Alternativas consideradas:** Gerar JSON complexo com dimensões e fatos a partir de `products.json` e `events.jsonl` em vez de consumir `revenue_by_category.csv`, ou desempatar por receita decrescente sem ordem alfabética fixa.
- **Por que a escolha:** Respeita o encadeamento do pipeline (`sql` -> `dw` -> `viz`), garante desempate determinístico e mantém a formatação numérica padronizada.
- **Limitações e riscos:** Se `revenue_by_category.csv` contiver valores nulos ou categorias vazias, registros inválidos são ignorados; em bases com muitas categorias, o limite de 5 oculta a cauda longa.
- **O que mudaria em outro cenário:** Em um data warehouse de produção, eu materializaria tabelas dimensionais e de fatos no warehouse (com chaves substitutas, datas/partições e DDL versionado) em vez de depender apenas de CSVs locais.
- **Validação da execução:** Executado `./run.sh dw --input .tmp_out/dw/revenue_by_category.csv --output .tmp_out/dw/top_categories.csv`; conferidos cabeçalho `category,revenue,rank`, `rank` iniciando em `1` e 2 casas decimais.

## Estágio `viz`

- **Problema:** Calcular a participação percentual de receita (`pct_share`) de cada categoria ranqueada para alimentar painéis e visualizações (`dashboard_dataset.csv`).
- **Escolha:** Ler `top_categories.csv`, ordenar por `rank` crescente, calcular `(revenue / soma_das_revenue) * 100` e gravar `category,revenue,rank,pct_share` com `revenue` e `pct_share` em 2 casas decimais.
- **Alternativas consideradas:** Calcular participação sobre todas as categorias fora do top 5 sem usar a entrada do estágio `dw`, ou usar fração decimal (`0.xx`) em vez de percentual (`0-100`).
- **Por que a escolha:** Segue o encadeamento `dw` -> `viz` e aplica exatamente a fórmula e as casas decimais exigidas pelo contrato.
- **Limitações e riscos:** Arredondamentos independentes por linha em 2 casas decimais podem fazer a soma exibida de `pct_share` diferir levemente de `100.00`; caso `total_revenue` seja zero, `pct_share` é `0.00`.
- **O que mudaria em outro cenário:** Em produção, eu disponibilizaria o dataset em camada semântica/BI integrada a gráficos de barra e participação acumulada (`Pareto`) com atualização agendada.
- **Validação da execução:** Executado `./run.sh viz --input .tmp_out/dw/top_categories.csv --output .tmp_out/viz/dashboard_dataset.csv`; conferidos cabeçalho `category,revenue,rank,pct_share`, ordenação por `rank` e 2 casas decimais.

## Estágio `sql`

- **Problema:** Calcular a receita por categoria a partir de `events.jsonl` e `products.json` usando Spark SQL.
- **Escolha:** Registrar visualizações temporárias (`events` e `products`), executar agregação `SUM(p.price)` filtrando `event_type = 'purchase'` agrupado por `p.category` e gravar `category,revenue` com 2 casas decimais.
- **Alternativas consideradas:** Agregar em memória com dicionários Python ou gerar JSON de métricas no lugar do CSV tabular exigido pelo estágio `dw`.
- **Por que a escolha:** Atende ao requisito de Spark SQL e entrega o CSV esperado como entrada direta do estágio `dw`.
- **Limitações e riscos:** Produtos ausentes no catálogo não entram no `INNER JOIN`; valores nulos são tratados com fallback para `0.0`.
- **O que mudaria em outro cenário:** Em bases maiores, eu particionaria os dados de origem e faria `LEFT JOIN` com tratamento explícito de categoria desconhecida para auditoria.
- **Validação da execução:** Executado como parte do pipeline em `data/amostra`, gerando `revenue_by_category.csv` com 2 casas decimais.

## Estágio `pipeline`

- **Problema:** Orquestrar os estágios do pipeline a partir do diretório bruto e consolidar `pipeline_summary.json` com as métricas exigidas.
- **Escolha:** Executar internamente `stream`, `nosql`, `rdd`, `sql`, `dw`, `viz`, `ml` e `nlp` em diretório temporário e gravar `pipeline_summary.json` com as 7 chaves exatas (`event_counts`, `products_por_categoria`, `usuarios_com_receita`, `categorias_ranqueadas`, `top_category`, `ml_accuracy`, `sentiment_counts`).
- **Alternativas consideradas:** Retornar apenas lista de estágios executados ou depender de arquivos pré-gerados fora do diretório de entrada.
- **Por que a escolha:** Garante execução isolada, reprodutível e aderente ao contrato do `README.md`.
- **Limitações e riscos:** Executa múltiplos jobs Spark em sequência dentro da mesma chamada, o que aumenta o tempo total em volumes maiores.
- **O que mudaria em outro cenário:** Em produção, eu reutilizaria uma única `SparkSession` e orquestraria via Airflow/Step Functions com persistência intermediária.
- **Validação da execução:** Executado `./run.sh pipeline --input data/amostra --output .tmp_out/pipeline/pipeline_summary.json` e conferidas as 7 chaves no JSON de saída.

## Estágio `wordcount`

- **Problema:** Contabilizar ocorrências de palavras em `titles.txt` seguindo o modelo distribuído MapReduce e o sistema de blocos do HDFS.
- **Escolha:** Estruturar o processamento em três etapas explícitas em `src/stages/wordcount.py` (`map_stage`, `shuffle_sort_stage` e `reduce_stage`), separando tokens por espaço em branco (`split()`) sem alterar maiúsculas/minúsculas e ordenando por contagem decrescente e palavra crescente (`word,count`).
- **Alternativas consideradas:** Contagem direta via `collections.Counter` sem separação explícita das fases Map, Shuffle/Sort e Reduce, ou normalização de caixa que alterasse a grafia original.
- **Por que a escolha:** Torna explícitas as etapas clássicas do MapReduce no código e respeita a regra de preservação de caixa e ordenação.
- **Limitações e riscos:** Execução local em processo único não simula partição física em múltiplos nós de DataNode/TaskTracker do HDFS.
- **O que mudaria em outro cenário:** Em cluster Hadoop/Spark distribuído, eu executaria o job paralelizado em partições de blocos (ex.: 128 MB) com replicação (ex.: 3x) no armazenamento distribuído.
- **Validação da execução:** Executado `./run.sh wordcount --input data/amostra/titles.txt --output .tmp_out/wordcount/wordcount.csv` e conferida a ordenação por frequência decrescente e ordem alfabética crescente em empates.

## Estágio `api`

- **Problema:** Disponibilizar via HTTP os artefatos consolidados do pipeline em modo somente leitura, com respostas JSON em UTF-8 e chaves ordenadas.
- **Escolha:** Implementar serviço HTTP concorrente com `ThreadingHTTPServer` (`0.0.0.0`, porta configurável via `--port`, padrão `8000`), carregando na inicialização `revenue_by_category.csv`, `top_categories.csv`, `dashboard_dataset.csv` e `pipeline_summary.json` sem gravar arquivos em disco.
- **Alternativas consideradas:** Recalcular o pipeline inteiro a cada requisição HTTP ou usar framework web externo não listado no ambiente.
- **Por que a escolha:** Carregar os artefatos na inicialização garante respostas rápidas, leitura em memória e aderência estrita ao comportamento somente leitura sem dependência de rede ou AWS.
- **Limitações e riscos:** Como os arquivos são lidos na inicialização, atualizações posteriores nos CSVs/JSON exigem reiniciar o serviço; o servidor HTTP padrão é adequado para consulta local/acadêmica e não substitui um servidor de produção com TLS/reverse proxy.
- **O que mudaria em outro cenário:** Em produção, eu adicionaria recarga controlada/versionada de artefatos, autenticação, métricas e execução atrás de um reverse proxy/load balancer.
- **Validação da execução:** Testado `./run.sh api` em porta local validando `GET /health` (`200`), `GET /receita-por-categoria` (`200`), `GET /top-categorias` (`200`), `GET /resumo` (`200`), rota inexistente (`404`) e método `POST` (`405`).
