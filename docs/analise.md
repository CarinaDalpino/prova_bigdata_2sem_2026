# Análise dos resultados — MercadoFacil

## 1. Objetivo

Esta análise apresenta os resultados do pipeline MercadoFacil na amostra original e na base de escala. Também avalia o modelo de Machine Learning, compara o sentimento calculado com o rating das avaliações e apresenta limitações e melhorias propostas.

Os dados são sintéticos. Portanto, os resultados demonstram o funcionamento técnico da solução, mas não comprovam desempenho equivalente em dados reais.

## 2. Resultados do pipeline

### 2.1. Comparação entre amostra e escala

| Indicador | Amostra | Escala |
|---|---:|---:|
| Total de eventos | 60 | 50.000 |
| Visualizações (`view`) | 40 | 30.109 |
| Adições ao carrinho (`add_to_cart`) | 14 | 14.968 |
| Compras (`purchase`) | 6 | 4.923 |
| Usuários com receita | 6 | 50 |
| Acurácia do modelo | 94,44% | 80,77% |
| Categoria mais bem ranqueada | livros | livros |

Na amostra, foram processados 60 eventos. Na base de escala, foram processados 50.000 eventos, mantendo a estrutura de saída do pipeline.

### 2.2. Produtos por categoria

Na amostra, foram identificados:
- Eletrônicos: 4 produtos.
- Livros: 3 produtos.
- Moda: 3 produtos.

Na base de escala:
- Casa: 490 produtos.
- Eletrônicos: 498 produtos.
- Esporte: 502 produtos.
- Livros: 501 produtos.
- Moda: 509 produtos.

O ranking do Data Warehouse apontou livros como primeira categoria nas duas execuções. Na escala, a sequência foi livros, esporte, moda, eletrônicos e casa.

### 2.3. Resultados de sentimento

| Sentimento | Amostra (15 avaliações) | Escala (12.500 avaliações) |
|---|---:|---:|
| Negativo | 10 | 4.173 |
| Neutro | 3 | 4.052 |
| Positivo | 2 | 4.275 |

Na amostra pequena houve predominância de avaliações negativas. Na base de escala, a distribuição ficou mais equilibrada entre as três classes.

## 3. Avaliação do modelo de Machine Learning

### 3.1. Configuração

O modelo utilizado foi `DecisionTreeClassifier`, com `random_state=42`. A separação dos dados foi realizada com 70% para treinamento e 30% para teste, utilizando `random_state=42` e embaralhamento dos registros.

As variáveis utilizadas foram:
- `price`: preço do evento.
- `price_ratio`: relação entre o preço do evento e o preço de referência do produto.
- `user_bucket`: agrupamento do usuário pelo resto da divisão do identificador por 10.

A variável-alvo foi `converteu`, que indica se o evento representa uma compra.

### 3.2. Comparação com o baseline

Foi utilizado como baseline o `DummyClassifier(strategy="most_frequent")`, que sempre prevê a classe mais frequente. Essa comparação é importante porque a variável-alvo apresenta desequilíbrio entre as classes: aproximadamente 90% dos registros representam não conversão.

| Base | Baseline | Árvore de decisão | Diferença |
|---|---:|---:|---:|
| Amostra (60 registros) | 88,89% | 94,44% | +5,55 pontos percentuais |
| Escala (50.000 registros) | 90,16% | 80,77% | -9,39 pontos percentuais |

Na amostra, a árvore apresentou resultado superior ao baseline. Entretanto, essa base possui poucos registros e somente seis conversões, o que torna a avaliação pouco representativa.

Na base de escala, a árvore ficou abaixo do baseline. Isso indica que as variáveis utilizadas não conseguiram identificar adequadamente os padrões associados à conversão.

### 3.3. Análise das métricas

Na amostra, a matriz de confusão foi:

| | Previsto: não conversão | Previsto: conversão |
|---|---:|---:|
| Real: não conversão | 16 | 0 |
| Real: conversão | 1 | 1 |

Apesar da acurácia de 94,44%, o modelo identificou apenas uma das duas conversões presentes no conjunto de teste.

Na base de escala, a matriz de confusão foi:

| | Previsto: não conversão | Previsto: conversão |
|---|---:|---:|
| Real: não conversão | 11.961 | 1.563 |
| Real: conversão | 1.321 | 155 |

O modelo identificou somente 155 das 1.476 conversões reais no conjunto de teste. O recall da classe de conversão foi de aproximadamente 10,50%, e o F1-score dessa classe foi de aproximadamente 9,71%.

Portanto, a acurácia isolada não é suficiente para avaliar esse modelo. O desequilíbrio entre as classes pode produzir uma impressão positiva mesmo quando o modelo apresenta dificuldade para reconhecer a classe minoritária.

### 3.4. Justificativa para não utilizar `event_type_idx`

A variável `event_type_idx` não foi utilizada como atributo preditivo porque representa numericamente o tipo do evento.

No conjunto sintético, a variável `converteu` é criada diretamente a partir de `event_type`: eventos do tipo `purchase` recebem valor 1 e os demais recebem valor 0.

Assim, utilizar `event_type_idx` permitiria que o modelo obtivesse indiretamente a resposta que deveria prever. Isso caracteriza vazamento de dados (*data leakage*) e produziria uma avaliação artificialmente elevada, sem demonstrar capacidade real de previsão.

## 4. Relação entre sentimento e avaliação (`rating`)

O estágio de NLP classifica o texto das avaliações em três categorias: positivo, negativo e neutro. A classificação utiliza um vocabulário fixo de palavras positivas e negativas, contando as ocorrências em cada texto.

A comparação entre o sentimento calculado e a nota atribuída pelo usuário apresentou a seguinte relação:

| Sentimento | Nota média na amostra | Nota média na escala |
|---|---:|---:|
| Negativo | 1,50 | 1,49 |
| Neutro | 3,00 | 3,00 |
| Positivo | 4,00 | 4,51 |

Nos dados utilizados, os sentimentos negativos estão associados principalmente às notas 1 e 2, os neutros à nota 3 e os positivos às notas 4 e 5.

Essa correspondência indica coerência entre o texto gerado e as notas da base sintética. Entretanto, não comprova que o classificador terá o mesmo desempenho em avaliações reais, nas quais o texto pode não corresponder diretamente à nota atribuída.

## 5. Limitações da abordagem de sentimento

A abordagem utilizada é simples e adequada para demonstrar o funcionamento inicial de um processamento de linguagem natural, mas apresenta limitações:

- Utiliza um vocabulário pequeno e fixo de palavras positivas e negativas.
- Não compreende adequadamente negações e o contexto das frases.
- Não identifica ironia, sarcasmo ou expressões ambíguas.
- Não considera erros de digitação, gírias e variações de linguagem.
- Atribui o mesmo peso às palavras, independentemente da intensidade ou do contexto.
- Classifica empates entre palavras positivas e negativas como neutros.

Por exemplo, uma frase como "não é ruim" pode ser interpretada incorretamente, pois o método contabiliza as palavras individualmente, sem compreender o sentido da expressão.

## 6. Melhorias propostas

Para melhorar os resultados do projeto, algumas evoluções seriam importantes:

### Machine Learning

- Criar atributos comportamentais, como quantidade de visualizações e adições ao carrinho antes da compra.
- Avaliar técnicas para lidar com o desequilíbrio entre as classes, como pesos de classe ou reamostragem.
- Utilizar validação cruzada e comparar diferentes algoritmos e parâmetros.
- Acompanhar precisão, recall e F1-score da classe de conversão, além da acurácia.

### Processamento de linguagem natural

- Ampliar o vocabulário de palavras positivas e negativas.
- Implementar tratamento de negações e expressões compostas.
- Aplicar técnicas de normalização, como lematização.
- Avaliar modelos de linguagem mais robustos.
- Validar os resultados com avaliações reais classificadas manualmente.

## 7. Conclusão

Os resultados demonstram que o pipeline consegue processar os dados da amostra e da base de escala, gerando informações sobre eventos, categorias, conversões e sentimentos.

A avaliação do modelo de Machine Learning mostrou que a acurácia pode ser enganosa em bases desbalanceadas. Na base de 50.000 eventos, a árvore de decisão ficou abaixo do baseline e apresentou baixo desempenho na identificação de conversões. Portanto, o modelo deve ser considerado experimental e precisa de melhorias antes de ser utilizado em uma situação real.

A análise de sentimento apresentou correspondência com as notas da base sintética, mas essa relação precisa ser validada com textos reais para avaliar a capacidade de generalização do método.

Conclui-se que o projeto atende ao objetivo de demonstrar um fluxo de processamento e análise de dados em escala, ao mesmo tempo que evidencia limitações que devem ser consideradas em uma aplicação de produção.
