# Fundamentos de Big Data — MercadoFacil

## 1. Características do problema como Big Data

O cenário da MercadoFacil apresenta características associadas a Big Data principalmente pela variedade dos dados, pela geração contínua de eventos e pela possibilidade de crescimento do volume. A amostra disponibilizada é pequena e serve para validar o funcionamento do processamento; portanto, seus números não devem ser confundidos com o volume de uma operação real em produção.

### Volume

A amostra contém:

- 60 eventos em `events.jsonl`, ocupando 7.730 bytes;
- 10 produtos em `products.json`, ocupando 1.416 bytes;
- 15 avaliações em `reviews.jsonl`, ocupando 1.772 bytes;
- 10 linhas de texto em `titles.txt`, com 30 palavras e 14 palavras distintas;
- aproximadamente 44 KB considerando todo o diretório `data/amostra`.

Esses números demonstram a estrutura dos dados e permitem validar os estágios, mas não representam, isoladamente, um grande volume. Em produção, o histórico de navegação, carrinhos, compras e avaliações pode crescer continuamente, exigindo armazenamento e processamento escaláveis.

### Variedade

A amostra contém diferentes estruturas e formatos:

- JSONL para eventos e avaliações;
- JSON para o catálogo de produtos;
- Parquet para eventos, produtos e features;
- TXT para o processamento de texto.

Também existem diferentes entidades e atributos. Os eventos relacionam usuários e produtos por identificadores, registram o tipo de interação, o preço e o instante do evento (`ts`). O catálogo contém categoria, marca, preço e título. As avaliações possuem nota e texto livre.

Essa variedade exige estratégias distintas de leitura, normalização, transformação e análise, justificando a utilização de diferentes estágios de processamento.

### Velocidade

Os eventos possuem marca temporal (`ts`) e representam ações dos usuários, como visualização, adição ao carrinho e compra. Na amostra, foram identificados:

- 40 eventos `view`;
- 14 eventos `add_to_cart`;
- 6 eventos `purchase`.

A presença de registros temporais permite organizar o processamento por período e acompanhar a evolução das interações. Em uma operação real, a chegada contínua desses eventos pode exigir processamento incremental ou próximo do tempo real.

A amostra, entretanto, não permite afirmar uma taxa elevada de geração de eventos por segundo. Ela demonstra a estrutura necessária para esse tipo de processamento, não a velocidade de uma operação em produção.

### Diversidade de entidades e relacionamentos

Os 60 eventos envolvem 39 usuários distintos e fazem referência a 10 produtos. O catálogo possui 10 produtos distribuídos em três categorias: eletrônicos (4), livros (3) e moda (3).

Esses relacionamentos permitem análises como comportamento dos usuários, produtos mais visualizados, conversão de carrinho em compra e receita por categoria. Com o crescimento da base, essas consultas passam a exigir maior capacidade de armazenamento, processamento e agregação.

### Critérios utilizados

Foram priorizadas as características de volume, variedade e velocidade, pois estão diretamente relacionadas aos dados fornecidos e aos estágios implementados no projeto. A diversidade de entidades complementa a análise ao demonstrar os relacionamentos necessários para as consultas de negócio.

Não foi atribuída uma classificação de Big Data apenas pelo tamanho da amostra. A justificativa considera o potencial de crescimento dos eventos e a necessidade de integrar dados estruturados, semiestruturados e textuais.

## 2. Estratégia de escalabilidade

### Estratégia escolhida

Para uma evolução do projeto em produção, adotaria uma arquitetura distribuída, mantendo o Apache Spark como mecanismo de processamento e utilizando armazenamento de objetos na nuvem, como Amazon S3, para os dados.

A estratégia seria organizar os dados em camadas:

- **Raw:** preservar os dados recebidos, mantendo os arquivos originais para rastreabilidade e reprocessamento.
- **Silver:** validar, padronizar e tratar os registros, incluindo duplicidades, campos inválidos e inconsistências.
- **Gold:** disponibilizar conjuntos agregados e preparados para consultas analíticas, como receita por categoria e funil de eventos.

Os dados processados seriam armazenados preferencialmente em Parquet, formato colunar que permite selecionar apenas as colunas necessárias nas consultas. Quando o volume justificar, os dados de eventos poderiam ser particionados por data derivada do campo `ts`, facilitando consultas por período e reduzindo a leitura desnecessária de arquivos.

Para eventos que precisem ser processados continuamente, adotaria uma solução de ingestão por streaming, integrada ao processamento incremental do Spark. O dimensionamento dos recursos seria ajustado conforme o volume, a frequência de chegada e a complexidade das transformações.

### Justificativa

Essa estratégia atende à natureza dos dados da MercadoFacil: eventos associados a usuários e produtos, catálogo, avaliações e textos. A separação em camadas permite preservar a origem, controlar a qualidade e disponibilizar informações consolidadas para análises.

O Spark permite distribuir o processamento entre diferentes executores, enquanto o armazenamento em objetos separa a capacidade de armazenamento da capacidade computacional. O Parquet favorece consultas analíticas sobre grandes conjuntos de dados, especialmente quando apenas algumas colunas são necessárias.

A arquitetura também permite evoluir gradualmente: a amostra local continua útil para testes, enquanto uma operação maior pode utilizar recursos distribuídos sem exigir que todo o processamento fique limitado a uma única máquina.

### Alternativas consideradas

- **Processamento local com Python:** simples e adequado para a amostra atual, mas limitado pela memória e pelos recursos de uma única máquina.
- **Processamento em lote com Spark:** adequado para processar conjuntos maiores de dados, mas não atende sozinho a requisitos de atualização contínua com baixa latência.
- **Streaming com Spark Structured Streaming:** permite processar eventos à medida que chegam, mas exige maior cuidado com checkpoints, tolerância a falhas, estado do processamento e destino dos dados.

A estratégia escolhida combina processamento distribuído em lote com a possibilidade de streaming quando a necessidade operacional justificar sua adoção.

### Trade-offs e limitações

- A arquitetura distribuída aumenta a complexidade de configuração, monitoramento e manutenção.
- Serviços de nuvem e recursos computacionais geram custos, que precisam ser acompanhados.
- O particionamento inadequado pode criar muitos arquivos pequenos e prejudicar o desempenho.
- A distribuição dos dados precisa considerar o volume e a concentração dos registros para evitar desequilíbrio entre partições.
- O streaming exige controle de falhas, checkpoints e consistência para evitar perda ou processamento indevido de eventos.
- Para a amostra atual, com aproximadamente 44 KB, o processamento distribuído representa uma estrutura de evolução, não uma necessidade de desempenho.

### Evolução conforme o crescimento

A evolução seria gradual. Inicialmente, manteria os testes locais e os arquivos Parquet. Com o aumento do volume, migraria o armazenamento para S3 e executaria os processamentos em ambiente distribuído. Quando a frequência de chegada dos eventos exigisse atualização contínua, incorporaria uma camada de ingestão e processamento por streaming.

O dimensionamento seria baseado em métricas observáveis, como quantidade de eventos por período, tamanho dos arquivos, tempo de processamento, volume de dados lidos e custo computacional. Assim, a infraestrutura cresceria conforme a necessidade real da MercadoFacil, evitando complexidade e custos antecipados.



## 3. Sistema de arquivos distribuído — HDFS

O Hadoop Distributed File System (HDFS) é um sistema de arquivos distribuído projetado para armazenar grandes volumes de dados em diferentes máquinas de um cluster.

Seu funcionamento é baseado na divisão dos arquivos em blocos, distribuídos entre os nós de armazenamento. Essa arquitetura permite ampliar a capacidade de armazenamento e oferece tolerância a falhas por meio da replicação dos blocos.

Os principais componentes são:

- **NameNode:** gerencia os metadados, a estrutura de diretórios e a localização dos blocos.
- **DataNode:** armazena os blocos de dados e atende às operações de leitura e escrita.

No contexto da MercadoFacil, o HDFS poderia armazenar o histórico crescente de eventos, produtos e avaliações, permitindo que os dados fossem acessados por ferramentas de processamento distribuído, como o Apache Spark.

Embora o projeto atual utilize arquivos locais e armazenamento de objetos na nuvem, o HDFS representa uma alternativa de arquitetura para ambientes Hadoop. O Amazon S3, por sua vez, oferece armazenamento distribuído de objetos, mas não é um sistema HDFS.

### Exemplo de dimensionamento da escala

Considerando um cenário hipotético de crescimento:

- 1 milhão de eventos por dia;
- tamanho médio de 1 KB por evento;
- aproximadamente 1 GB de dados por dia;
- aproximadamente 30 GB em 30 dias, sem considerar compressão;
- aproximadamente 90 GB em 90 dias, sem considerar compressão.

Em um cluster HDFS com fator de replicação 3, o armazenamento físico necessário para 90 GB de dados seria aproximadamente 270 GB, desconsiderando metadados e outros custos operacionais.

Esses valores são estimativas ilustrativas para demonstrar o dimensionamento. Não representam medições da amostra atual da MercadoFacil.

## 4. Riscos éticos e de privacidade

### 4.1 Dados que exigem proteção

O projeto MercadoFacil utiliza diferentes informações que exigem cuidados relacionados à privacidade dos consumidores. Entre elas estão os identificadores de usuários (`user_id`), o histórico de visualizações de produtos, adições ao carrinho, compras e horários das interações registrados no campo `ts`.

As avaliações também merecem atenção, principalmente o campo `text`, pois os consumidores podem inserir espontaneamente informações pessoais nos comentários. Embora identificadores como `user_id` não sejam necessariamente dados pessoais sensíveis, podem permitir a identificação de uma pessoa quando associados a outras informações.

### 4.2 Riscos éticos e de privacidade identificados

Um dos principais riscos é a exposição dos identificadores dos consumidores, permitindo relacionar diferentes interações a uma mesma pessoa. A combinação de histórico de navegação, compras e horários pode revelar hábitos de consumo, preferências e padrões de comportamento.

Outro risco está relacionado ao vazamento de avaliações que contenham informações pessoais. Também existe a possibilidade de utilização dos dados para finalidades diferentes daquelas informadas aos consumidores, além de análises automatizadas que possam gerar recomendações discriminatórias ou tratamentos injustos.

Por isso, o tratamento dos dados deve considerar a privacidade dos usuários durante todas as etapas do pipeline, desde a ingestão até a disponibilização das informações para análise.

### 4.3 Base normativa — Lei Geral de Proteção de Dados (LGPD)

A principal referência normativa é a Lei nº 13.709/2018, conhecida como Lei Geral de Proteção de Dados Pessoais (LGPD), que estabelece regras para o tratamento de dados pessoais no Brasil.

O artigo 6º apresenta princípios que devem orientar o tratamento dos dados, entre eles:

- **Finalidade:** utilizar os dados para objetivos legítimos, específicos e informados ao titular.
- **Adequação:** garantir que o tratamento seja compatível com a finalidade informada.
- **Necessidade:** limitar a utilização dos dados ao mínimo necessário.
- **Segurança:** proteger os dados contra acessos não autorizados e situações acidentais ou ilícitas.
- **Prevenção:** adotar medidas para evitar danos relacionados ao tratamento dos dados.

O artigo 7º estabelece as hipóteses legais que autorizam o tratamento de dados pessoais, enquanto o artigo 46 determina a adoção de medidas de segurança técnicas e administrativas para proteger essas informações.

### 4.4 Medidas técnicas e administrativas de proteção

Para reduzir os riscos identificados, adotaria as seguintes medidas:

- **Controle de acesso:** permitir o acesso aos dados somente a usuários autorizados, conforme suas responsabilidades.
- **Criptografia:** proteger os arquivos armazenados e os dados transmitidos entre os serviços.
- **Minimização:** coletar e processar somente as informações necessárias para cada finalidade.
- **Pseudonimização:** substituir identificadores diretos por códigos, mantendo separadas as informações adicionais que permitem a associação com os titulares.
- **Anonimização:** utilizar dados anonimizados em análises quando possível, desde que não seja razoavelmente possível identificar os titulares.
- **Política de retenção:** estabelecer prazos para armazenamento e descarte seguro dos dados.
- **Auditoria:** registrar e monitorar acessos e operações realizadas sobre as informações.

Essas medidas devem ser aplicadas às diferentes camadas do pipeline, incluindo Raw, Silver e Gold, evitando exposição desnecessária de informações pessoais. Dessa forma, a MercadoFacil pode utilizar seus dados para análises de negócio, mantendo a segurança, a privacidade e o respeito aos direitos dos consumidores.

