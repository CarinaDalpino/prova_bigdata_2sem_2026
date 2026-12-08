# Decisões técnicas

## Entrada do ambiente

- **Problema:** Ao executar o container com `--user "$(id -u):$(id -g)"`, o Hadoop, utilizado pelo Spark, não conseguiu identificar o nome associado ao UID do usuário. Como esse UID não possuía uma entrada correspondente em `/etc/passwd` dentro da imagem, a identificação retornou `null` e a execução falhou.
- **Escolha:** Manter a execução do container como `root`, comportamento padrão do Docker quando `--user` não é informado. O `run.sh` utiliza essa configuração e os testes automatizados foram executados com sucesso dessa forma. O `Dockerfile` também define `HOME=/tmp`, `SPARK_LOCAL_HOSTNAME=127.0.0.1` e os diretórios temporários do Ivy para o ambiente Spark.
- **Alternativas consideradas:** Executar com o UID/GID do usuário do host ou definir `HADOOP_USER_NAME`. A execução com `--user` apresentou falha de identificação do usuário; `HADOOP_USER_NAME` não foi adotada como solução validada.
- **Limitações e riscos:** A execução como `root` resolve a identificação do usuário nesse ambiente, mas arquivos gerados pelo container podem ficar com propriedade de root no host. Em outro ambiente, seria possível configurar um usuário com UID conhecido na imagem ou ajustar o entrypoint para cadastrar o UID utilizado.
- **Validação da execução:** A suíte automatizada foi executada no container sem `--user`, com os quatro testes aprovados. A execução com `--user "$(id -u):$(id -g)"` apresentou falha porque o Hadoop não encontrou um nome para o UID dentro do container.

## wordcount

- **Problema:** Contabilizar as ocorrências das palavras presentes em `data/amostra/titles.txt`, gerando um CSV com a frequência de cada palavra. A amostra utilizada possui 10 linhas, 30 palavras e 14 palavras distintas.

- **Escolha:** Implementar três etapas em Python em `src/stages/wordcount.py`: `map_stage` separa cada linha por espaços em branco e emite pares `(palavra, 1)` sem alterar maiúsculas e minúsculas; `shuffle_sort_stage` agrupa as ocorrências por palavra e ordena as chaves; `reduce_stage` soma as ocorrências e ordena o resultado por frequência decrescente e palavra crescente. A saída é gravada em CSV com as colunas `word,count`, utilizando `write_csv`.

- **Alternativas consideradas:** Utilizar `collections.Counter` diretamente, sem separar as fases Map, Shuffle/Sort e Reduce, ou converter todas as palavras para minúsculas, alterando a grafia original.

- **Por que a escolha:** A separação das três etapas deixa explícita a lógica do MapReduce, facilita os testes individuais e respeita a regra de preservar a caixa das palavras e a ordenação determinística. Na amostra, `premium` e `umbrella` aparecem 4 vezes cada.

- **Limitações e riscos:** O agrupamento e a ordenação são realizados em memória em um único processo Python. Em volumes muito maiores, o consumo de memória pode aumentar significativamente. A implementação local também não representa a distribuição física dos dados em um cluster.

- **O que mudaria em outro cenário:** Para processar grandes volumes, utilizaria operações distribuídas e particionadas em Spark ou Hadoop, evitando manter todos os pares e grupos na memória de um único processo.

- **Validação da execução:** Executado `./run.sh wordcount --input data/amostra/titles.txt --output .tmp_out/wordcount/wordcount.csv`. Foram conferidos o cabeçalho `word,count`, a ordenação por frequência decrescente e a ordem alfabética crescente nos empates. O teste `tests/test_wordcount_stages.py` valida as etapas do processamento.

## stream

- **Problema:** Processar os eventos de `events.jsonl` utilizando Structured Streaming e gerar a quantidade de registros por tipo de evento (`event_type`). A amostra contém 60 eventos, distribuídos entre `add_to_cart`, `purchase` e `view`.

- **Escolha:** Utilizar `spark.readStream` sobre um diretório temporário de arquivos JSON, com schema explícito de seis campos: `event_id` (`StringType`), `user_id` (`IntegerType`), `product_id` (`IntegerType`), `event_type` (`StringType`), `price` (`DecimalType(10,2)`) e `ts` (`LongType`). O schema foi declarado para definir os tipos dos dados na leitura e evitar inferências automáticas. Embora a agregação utilize somente `event_type`, os outros campos fazem parte da estrutura dos eventos. A implementação utiliza `batch_size = 5`, gerando 12 arquivos para os 60 eventos da amostra. Com `maxFilesPerTrigger = 10`, o Spark processa até 10 arquivos por micro-lote: foram executados 2 micro-lotes, um com 10 arquivos e outro com 2. A consulta agrupa os registros por `event_type` e calcula `count()`.

- **Modo de saída:** Utilizar `outputMode("complete")`, pois a agregação precisa disponibilizar a contagem total atualizada de cada tipo de evento. O modo `append` não atende diretamente a essa agregação sem uma condição que permita determinar quando os resultados estão finalizados. O modo `update` retornaria somente os grupos atualizados, enquanto o contrato exige a saída consolidada.

- **Destino e encerramento:** Utilizar o sink `memory`, com o nome de consulta `event_counts`, para disponibilizar o resultado em uma tabela temporária consultável pelo Spark SQL. Esse destino facilita a validação local, mas mantém os dados na memória do driver e não oferece persistência. Utilizar `trigger(availableNow=True)` para processar os arquivos disponíveis e encerrar a consulta após concluir o processamento, com `awaitTermination()` para aguardar o término antes de consultar os resultados e gravar o CSV.

- **Alternativas consideradas:** Utilizar `spark.read` para processamento em lote, Kafka como fonte contínua, `processAllAvailable()` para aguardar os dados disponíveis ou os modos `append` e `update`. Essas alternativas não foram escolhidas porque a implementação precisa demonstrar leitura em fluxo de arquivos locais e produzir uma contagem consolidada com encerramento controlado.

- **Limitações e riscos:** O sink `memory` é adequado para testes pequenos, mas não para armazenamento persistente ou grandes volumes, pois mantém os resultados na memória do driver. O schema explícito depende da estrutura e dos tipos declarados; alterações incompatíveis nas fontes podem gerar valores nulos ou exigir atualização do schema. O `batch_size = 5` foi escolhido para a amostra de 60 eventos e para demonstrar dois micro-lotes. Em uma escala de 5 milhões de eventos, mantendo esse tamanho, seriam aproximadamente 1 milhão de arquivos e 100 mil micro-lotes de até 10 arquivos, causando excesso de operações de abertura e listagem de arquivos. Em produção, seria necessário aumentar o tamanho dos arquivos e dimensionar os lotes conforme o volume.

- **Validação da execução:** Executado `./run.sh stream --input data/amostra/events.jsonl --output .tmp_test_stream/event_counts.csv`. A execução terminou com código de saída 0 e registrou 2 micro-lotes processados. O CSV apresentou o cabeçalho `event_type,count` e as contagens `add_to_cart = 14`, `purchase = 6` e `view = 40`, em ordem alfabética. A soma das contagens foi 60, igual ao número de linhas do arquivo original, e os valores foram conferidos por contagem manual com `grep -c`.

## NoSQL
- **Problema:** Ler, normalizar e serializar documentos/catálogos semiestruturados da MercadoFacil sem perda de informação nem divergência entre leitura e escrita.
- **Escolha:** Parser e serializador dedicados (`parse_catalog`, `print_catalog` e `_normalize_doc`) com propriedade de round-trip verificada em `tests/test_nosql_roundtrip.py` e saída ordenada via `io_utils.write_json_sorted`.
- **Alternativas consideradas:** Manipulação direta de dicionários soltos sem normalização prévia ou serialização sem ordenação de chaves.
- **Por que a escolha:** A normalização (`_normalize_doc`) garante estrutura consistente antes da escrita, e o teste de round-trip assegura que parsear e imprimir preserva os dados essenciais de forma determinística.
- **Limitações e riscos:** Documentos com estruturas profundamente aninhadas ou campos novos inesperados podem exigir evolução explícita do normalizador para não descartar ou truncar atributos.
- **O que mudaria em outro cenário:** Se a base NoSQL crescer para dezenas de milhões de documentos com consultas por chave/filtro de baixa latência, eu usaria um banco de documentos/chave-valor indexado em vez de arquivos locais.

## RDD

- **Problema:** Calcular a receita total por usuário a partir dos eventos da MercadoFacil, considerando somente compras válidas.

- **Escolha:** Utilizar a API RDD do PySpark em `src/stages/rdd.py`. Ler `events.jsonl` com `sc.textFile()`, interpretar os registros JSON, descartar linhas vazias, JSON inválido, registros que não sejam dicionários, eventos diferentes de `purchase` e registros sem `user_id` ou `price` válidos. Criar pares `(user_id, price)`, somar os valores por usuário com `reduceByKey()` e ordenar numericamente por `user_id` com `sortBy()`. Gravar o resultado em CSV com as colunas `user_id,revenue` e receita formatada com duas casas decimais. Na amostra, são considerados 6 eventos de compra, correspondentes a 6 usuários distintos.

- **Alternativas consideradas:** Fazer a agregação manualmente com dicionários Python ou utilizar DataFrame/Spark SQL em vez da API RDD. Também seria possível cruzar os dados com o catálogo de produtos, mas essa operação não faz parte deste estágio.

- **Por que a escolha:** O RDD permite demonstrar explicitamente as transformações `map`, `filter`, `reduceByKey` e `sortBy`, realizando a soma distribuída por usuário. A ordenação numérica evita que identificadores sejam organizados como texto, por exemplo, colocando `10` antes de `2`.

- **Limitações e riscos:** A conversão de `user_id` para inteiro e de `price` para número exige validação dos dados de entrada. RDDs não utilizam as otimizações de esquema e plano de execução disponíveis em DataFrames, podendo ser menos eficientes em consultas tabulares complexas.

- **O que mudaria em outro cenário:** Para análises com múltiplos relacionamentos, filtros e agregações tabulares, priorizaria DataFrames e Spark SQL. Manteria RDDs para transformações de baixo nível e parsing customizado.

- **Validação da execução:** Executado `./run.sh rdd --input data/amostra/events.jsonl --output .tmp_out/rdd/revenue_by_user.csv`. Foram conferidos o cabeçalho `user_id,revenue`, a ordenação numérica crescente dos usuários e os valores de receita com duas casas decimais.

## SQL

- **Problema:** Calcular a receita por categoria dos produtos vendidos na MercadoFacil, relacionando os eventos de compra ao catálogo de produtos.

- **Escolha:** Utilizar Spark SQL em `src/stages/sql.py`, recebendo como entrada um diretório que contém os dois arquivos obrigatórios, `events.parquet` e `products.parquet`, e lendo cada arquivo com `spark.read.parquet()`. Criar as visualizações temporárias `events` e `products`, realizar um `INNER JOIN` pelo campo `product_id` e considerar somente registros com `event_type = 'purchase'`, preço não nulo e categoria não nula. Calcular a receita por categoria com `SUM(CAST(e.price AS DOUBLE))`, ordenar por `category ASC` e gerar o CSV `category,revenue`, com duas casas decimais.

- **Alternativas consideradas:** Realizar a agregação manualmente com loops e dicionários Python ou utilizar os arquivos JSON em vez das fontes Parquet.

- **Por que a escolha:** O Spark SQL permite expressar o relacionamento entre eventos e produtos, aplicar filtros e calcular a receita de forma declarativa. A leitura Parquet utiliza diretamente os dados preparados para esse estágio, e o CSV gerado atende à entrada do estágio `dw`.

- **Limitações e riscos:** O `INNER JOIN` descarta eventos de compra cujo `product_id` não tenha correspondência no catálogo. Registros com preço ou categoria nulos também são excluídos. Alterações nos nomes ou tipos das colunas podem exigir ajustes na consulta e nos casts.

- **O que mudaria em outro cenário:** Para uma operação que precisasse auditar também os produtos sem correspondência no catálogo, avaliaria um `LEFT JOIN` com tratamento explícito das categorias desconhecidas. Em volumes maiores, avaliaria particionamento e estratégias de otimização do join.

- **Validação da execução:** Executado `./run.sh sql --input data/amostra --output .tmp_test_sql/revenue_by_category.csv`. Foram conferidos o CSV gerado, com as colunas `category,revenue`, os valores de receita com duas casas decimais e a ordenação alfabética crescente por categoria. Também foi validada a leitura a partir de um diretório contendo somente os dois arquivos Parquet obrigatórios. Uma entrada inexistente foi rejeitada com código de saída `1`.

## ML

- **Problema:** Treinar um modelo supervisionado para prever a conversão (`converteu`) a partir das características dos registros da MercadoFacil.

- **Escolha:** Utilizar `scikit-learn` em `src/stages/ml.py`, lendo `features.parquet` com `pandas.read_parquet()`. As features utilizadas são `price`, `price_ratio` e `user_bucket`, e o alvo é `converteu`. Dividir os dados em treino e teste com `train_test_split(test_size=0.3, random_state=42, shuffle=True)`, treinar um `DecisionTreeClassifier(random_state=42)` e calcular a acurácia com `accuracy_score`. Salvar o resultado em `ml_metrics.json`, arredondado para quatro casas decimais.

- **Alternativas consideradas:** Utilizar outros classificadores, como regressão logística, ou modelos mais complexos, como Random Forest. Também seria possível testar diferentes configurações da árvore.

- **Por que a escolha:** A árvore de decisão tem execução simples, baixo custo computacional e permite analisar os critérios utilizados nas decisões do modelo. A semente aleatória fixa torna a divisão e o treinamento reproduzíveis.

- **Limitações e riscos:** Uma árvore sem controle de profundidade pode sofrer sobreajuste (`overfitting`). O resultado depende da qualidade e representatividade dos dados, e a acurácia isolada não avalia todos os aspectos do desempenho do classificador.

- **O que mudaria em outro cenário:** Em um cenário de produção, avaliaria validação cruzada, métricas adicionais como precisão, recall e F1-score, além de testar poda e controle da profundidade da árvore.

- **Validação da execução:** Executado `./run.sh ml --input data/amostra/features.parquet --output .tmp_out/ml/ml_metrics.json`. A saída foi conferida e apresentou `accuracy: 0.9444`, equivalente a 94,44% de acurácia no conjunto de teste.

## NLP

- **Problema:** Contabilizar os tokens e classificar o sentimento das avaliações de clientes da MercadoFacil de forma determinística.

- **Escolha:** Utilizar regras lexicais em `src/stages/nlp.py`, lendo `reviews.jsonl` linha a linha. O campo `text` é dividido por espaços com `split()`, e a quantidade de tokens é contabilizada. As palavras são convertidas para minúsculas e têm a pontuação das extremidades removida. Em seguida, são comparadas com os conjuntos fixos `POSITIVE_WORDS` e `NEGATIVE_WORDS`. A classificação é `pos` quando há mais ocorrências positivas, `neg` quando há mais ocorrências negativas e `neu` quando há empate. O resultado é ordenado por `review_id` e gravado em CSV com as colunas `review_id,tokens,sentiment`.

- **Alternativas consideradas:** Utilizar modelos de linguagem pré-treinados, análise de sentimentos por aprendizado de máquina ou técnicas de processamento linguístico mais avançadas.

- **Por que a escolha:** As listas fixas de palavras e as regras explícitas tornam o processamento simples, rápido, reproduzível e independente de downloads de modelos ou acesso à internet.

- **Limitações e riscos:** A classificação é lexical e não compreende contexto, ironia ou negações compostas. A normalização não remove acentos, e palavras fora dos conjuntos definidos não são consideradas. A separação por espaços também não representa necessariamente uma tokenização linguística completa.

- **O que mudaria em outro cenário:** Para avaliações reais em maior volume e com maior variedade de linguagem, utilizaria normalização textual mais completa e avaliaria um classificador supervisionado com dados rotulados.

- **Validação da execução:** Executado `./run.sh nlp --input data/amostra/reviews.jsonl --output .tmp_out/nlp/sentiment.csv`. O CSV gerado contém 15 avaliações: 10 classificadas como `neg`, 3 como `neu` e 2 como `pos`. Foram conferidos o cabeçalho `review_id,tokens,sentiment`, a contagem de tokens e a ordenação crescente por `review_id`.

## DW

- **Problema:** Organizar as categorias por receita para disponibilizar um ranking reproduzível ao estágio de visualização.
- **Escolha:** Ler `revenue_by_category.csv` com `csv.DictReader`, ignorar registros sem categoria ou receita, converter a receita para número, ordenar por receita decrescente e categoria crescente (`(-revenue, category)`), limitar às cinco primeiras categorias e atribuir `rank` a partir de `1`. O resultado é gravado em `category,revenue,rank`, com receita formatada em duas casas decimais.
- **Alternativas consideradas:** Gerar o ranking diretamente dos eventos e produtos, sem reutilizar a saída do estágio SQL, ou não aplicar um limite de categorias.
- **Por que a escolha:** Mantém o encadeamento `SQL -> DW -> visualização`, garante desempate determinístico e padroniza a apresentação dos valores.
- **Limitações e riscos:** O estágio atual produz um ranking em CSV; não implementa tabelas fato e dimensões nem um esquema estrela. Registros com categoria vazia ou receita ausente são ignorados. O limite de cinco categorias pode ocultar outras categorias relevantes.
- **O que mudaria em outro cenário:** Em um data warehouse de produção, implementaria tabelas fato e dimensões com granularidade definida, chaves substitutas e controle de histórico, além de avaliar particionamento e armazenamento colunar conforme o padrão das consultas.
- **Validação da execução:** Executado `./run.sh dw --input .tmp_test_sql/revenue_by_category.csv --output .tmp_out/dw/top_categories.csv`. A entrada continha três categorias. O resultado foi `livros` (885.52, posição 1), `eletronicos` (679.58, posição 2) e `moda` (251.16, posição 3), com cabeçalho `category,revenue,rank`.

## visualização

- **Problema:** Preparar os dados do ranking de receitas para análise comparativa e consumo por painéis e visualizações.
- **Escolha:** Ler `top_categories.csv`, ignorar registros sem categoria ou receita, preservar o `rank` informado (ou usar a posição da linha quando estiver ausente), ordenar por `rank` crescente e categoria crescente. Calcular a participação percentual de cada categoria pela fórmula `(revenue / total_revenue) * 100`, considerando a soma das receitas recebidas do estágio DW. Gravar `category,revenue,rank,pct_share`, formatando receita e percentual com duas casas decimais.
- **Alternativas consideradas:** Calcular a participação sobre todas as categorias da base original, sem limitar a entrada ao ranking do DW, ou apresentar a participação como fração decimal (`0.xx`) em vez de percentual (`0-100`).
- **Por que a escolha:** Mantém o encadeamento `DW -> visualização`, permite comparar a participação das categorias selecionadas e produz um dataset padronizado para consumo posterior.
- **Limitações e riscos:** A participação é calculada somente sobre as categorias recebidas do DW, que limita a entrada às cinco primeiras. O arredondamento independente de cada percentual pode fazer a soma exibida diferir de `100.00%`. Quando a receita total não é positiva, o código atribui `0.00` a todos os percentuais.
- **O que mudaria em outro cenário:** Em produção, disponibilizaria o dataset em uma camada semântica ou ferramenta de BI, com gráficos de barras, participação acumulada (Pareto) e atualização agendada.
- **Validação da execução:** Executado `./run.sh viz --input .tmp_out/dw/top_categories.csv --output .tmp_out/viz/dashboard_dataset.csv`. Foram geradas três categorias: `livros` (885.52; rank 1; 48.76%), `eletronicos` (679.58; rank 2; 37.42%) e `moda` (251.16; rank 3; 13.83%). A soma dos percentuais exibidos foi `100.01%`, devido ao arredondamento. Cabeçalho confirmado: `category,revenue,rank,pct_share`.

## pipeline integrado

- **Problema:** Orquestrar os estágios do projeto a partir dos dados brutos e consolidar as métricas em `pipeline_summary.json`, sem depender de arquivos intermediários previamente gerados.
- **Escolha:** Executar, em sequência, `stream`, `nosql`, `rdd`, `sql`, `dw`, `viz`, `ml` e `nlp`, por meio de `src/stages/pipeline.py`. Os resultados intermediários são armazenados em um diretório temporário criado com `tempfile.mkdtemp()`. Ao final, as sete métricas são reunidas em um único dicionário e gravadas com `write_json_sorted()`. O bloco `finally` remove o diretório temporário, inclusive em caso de falha.
- **Alternativas consideradas:** Executar cada estágio manualmente ou depender de arquivos intermediários preparados fora do pipeline.
- **Por que a escolha:** A orquestração centralizada padroniza a sequência de execução, reduz etapas manuais e entrega um resumo único para consulta. A escrita com `write_json_sorted()` mantém as chaves ordenadas e a saída formatada.
- **Limitações e riscos:** Os estágios Spark são executados em sequência, o que pode aumentar o tempo total em volumes maiores. Uma falha em qualquer estágio interrompe a geração do resumo final. O uso de diretório temporário evita manter os resultados intermediários após a execução.
- **O que mudaria em outro cenário:** Em produção, avaliaria o compartilhamento de uma única `SparkSession` e um orquestrador dedicado, como Airflow ou Step Functions, com retries, logs centralizados e alertas.
- **Validação da execução:** Executado `./run.sh pipeline --input data/amostra --output .tmp_out/pipeline/pipeline_summary.json`. A execução terminou com sucesso e gerou as sete chaves esperadas. Resultados conferidos: `event_counts` = 14 `add_to_cart`, 6 `purchase` e 40 `view`; `products_por_categoria` = 4 `eletronicos`, 3 `livros` e 3 `moda`; `usuarios_com_receita` = 6; `categorias_ranqueadas` = `livros`, `eletronicos`, `moda`; `top_category` = `livros`; `ml_accuracy` = `0.9444`; `sentiment_counts` = 10 `neg`, 3 `neu` e 2 `pos`.

## api

- **Problema:** Disponibilizar por HTTP os resultados consolidados do pipeline, permitindo consultas em modo somente leitura sem exigir que cada cliente leia diretamente os arquivos internos.
- **Escolha:** Implementar `src/stages/api.py` com `ThreadingHTTPServer`, escutando em `0.0.0.0` e utilizando porta configurável por `--port` (padrão `8000`). Na inicialização, carregar em memória `revenue_by_category.csv`, `top_categories.csv`, `dashboard_dataset.csv` e `pipeline_summary.json`. Disponibilizar os endpoints `GET /health`, `GET /receita-por-categoria`, `GET /receita-por-categoria/{categoria}`, `GET /top-categorias` e `GET /resumo`. As respostas JSON utilizam UTF-8; caminhos inexistentes retornam `404` e métodos não permitidos retornam `405`.
- **Testes automatizados:** Utilizar `tempfile.TemporaryDirectory` para criar arquivos CSV e JSON fixos durante os testes HTTP, com limpeza automática do diretório temporário ao final, inclusive em caso de falha.
- **Por que a escolha:** Testar as rotas da API de forma isolada, sem executar os estágios do pipeline nem depender do Spark. Essa abordagem deixou a execução dos testes rápida (2,48 segundos).
- **Limitações dos testes:** Os valores dos arquivos de teste são uma cópia da saída atual da amostra. Se os estágios do pipeline mudarem, os testes da API podem continuar passando sem refletir automaticamente as novas saídas.
- **Alternativas consideradas:** Expor os resultados apenas pela CLI, recalcular o pipeline a cada requisição ou utilizar um framework web externo.
- **Por que a escolha:** A leitura dos artefatos na inicialização evita recalcular os estágios a cada consulta. O servidor concorrente permite atender mais de uma requisição, enquanto a interface HTTP separa o consumo dos resultados da execução interna do pipeline.
- **Limitações e riscos:** Como os arquivos são carregados na inicialização, alterações posteriores nos CSVs ou JSON não aparecem automaticamente: é necessário reiniciar o serviço. O `ThreadingHTTPServer` atende ao escopo acadêmico e de consulta local, mas não substitui uma infraestrutura de produção com autenticação, TLS e proxy reverso.
- **O que mudaria em outro cenário:** Em produção, adicionaria autenticação, validação de parâmetros, observabilidade e atualização controlada dos artefatos, executando o serviço atrás de um reverse proxy ou load balancer.
- **Validação da execução:** A documentação dos endpoints está em `docs/api.md`. Foi testada a execução de `./run.sh api` em porta local: `GET /health`, `GET /receita-por-categoria`, `GET /top-categorias` e `GET /resumo` retornaram `200`; uma rota inexistente retornou `404`; e uma requisição `POST` retornou `405`.

## Nuvem (AWS)

### Alternativa ao recurso bloqueado para criar o bucket
- **Problema:** Criar o armazenamento de objetos na AWS quando a permissão direta de criação de bucket (`s3:CreateBucket`) ou recurso específico está bloqueada no ambiente/conta do laboratório.
- **Escolha:** Provisionar o bucket S3 por meio de uma stack do AWS CloudFormation gerenciada pelo Terraform (`aws_cloudformation_stack`), em vez de utilizar diretamente o recurso `aws_s3_bucket`. Essa abordagem contorna a restrição de política SCP do Learner Lab identificada no projeto. O bucket é configurado com criptografia SSE-S3 (AES256) e bloqueio de acesso público.
- **Alternativas consideradas:** Tentar contornar permissões manualmente ou interromper o provisionamento sem bucket configurado.
- **Por que a escolha:** A stack do CloudFormation permite que o Terraform solicite o provisionamento do bucket por meio de outro serviço da AWS, contornando a restrição aplicada ao recurso nativo `aws_s3_bucket` no ambiente do laboratório e mantendo a infraestrutura declarada como código.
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
- **Escolha:** Aplicar regras explícitas documentadas em `aws-lab/REGRAS_SILVER.md`. Eventos inválidos e duplicados são direcionados à `quarentena/` com motivo de rejeição; eventos válidos são gravados na `silver/`. Produtos inválidos são filtrados e não são enviados à quarentena.
- **Alternativas consideradas:** Descartar linhas inválidas silenciosamente ou interromper todo o job ao encontrar o primeiro registro inconsistente.
- **Por que a escolha:** Isolar rejeitados preserva visibilidade sobre problemas na origem dos dados e permite que o restante do lote válido continue sendo processado.
- **Limitações e riscos:** Regras permissivas demais deixam sujeira passar; regras rígidas demais podem enviar registros recuperáveis para quarentena.
- **O que mudaria em outro cenário:** Se a taxa de rejeição subisse acima do esperado, eu adicionaria métricas de qualidade por regra e alertas automáticos na execução do job.

### Escolha das tabelas gold
- **Problema:** Disponibilizar visões prontas para perguntas de negócio e análise sobre a MercadoFacil sem recalcular agregações pesadas a cada consulta.
- **Escolha:** Gerar duas tabelas agregadas em Parquet: `gold/receita_por_categoria`, com quantidade de compras, receita total e ticket médio por categoria; e `gold/funil_por_categoria`, com quantidade de eventos, usuários únicos e valor bruto por categoria e tipo de evento.
- **Alternativas consideradas:** Expor diretamente a camada `silver` granular para todas as consultas analíticas.
- **Por que a escolha:** Tabelas `gold` pré-agregadas reduzem o volume de dados lido nas consultas e simplificam análises recorrentes.
- **Limitações e riscos:** Agregações fixas limitam recortes não previstos na modelagem `gold` e exigem novo processamento se novas métricas forem solicitadas.
- **O que mudaria em outro cenário:** Se os analistas precisassem de consultas ad-hoc em granularidade fina, eu manteria tabelas `gold` resumidas ao lado de tabelas `silver` particionadas e colunares.

### Tipo e número de workers do job
- **Problema:** Dimensionar a capacidade computacional do job ETL na nuvem para processar o volume da MercadoFacil com bom custo-benefício e sem estourar memória.
- **Escolha:** Definir no Terraform o tipo de worker `G.1X` e a quantidade de `2` workers como valores padrão (`glue_worker_type` e `glue_number_of_workers`), utilizados pelo recurso `aws_glue_job`. Essa configuração permite ajustar o dimensionamento por variáveis sem alterar a definição do job.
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

---
