# Arquitetura em Nuvem – MercadoFácil

## 1. Arquitetura e reprodução

O projeto utiliza serviços AWS para armazenar, processar e consultar dados.

| Serviço | Responsabilidade |
|---|---|
| Amazon S3 | Armazenamento Raw, Silver, Gold e quarentena |
| AWS Glue ETL | Processamento dos dados com Spark |
| Glue Crawler | Criação das tabelas no catálogo a partir da camada Gold |
| Glue Data Catalog | Armazenamento dos metadados |
| Amazon Athena | Consultas SQL |
| Terraform | Gerenciamento da infraestrutura |

As camadas são:
- Raw: dados originais.
- Silver: dados tratados e validados em Parquet.
- Gold: dados agregados para análise.
- Quarentena: registros rejeitados pelas regras de qualidade.

### Reprodução do ambiente

Configurar as credenciais temporárias do AWS Learner Lab. O arquivo `terraform.tfvars` contém `lab_role_arn`, `bucket_name` e `script_s3_path`; é ignorado pelo Git e não deve ser versionado.

1. Gerar o dataset em escala, com 5 milhões de eventos e seed 42. O modo `escala` já utiliza esse volume por padrão:

    `python3 gerar_dados.py --modo escala --seed 42 --saida aws-lab/data/escala_5m`

2. Inicializar, validar e criar a infraestrutura:

    `cd aws-lab/infra`

    `terraform init`

    `terraform fmt -check`

    `terraform validate`

    `terraform plan -var-file="terraform.tfvars"`

    `terraform apply -var-file="terraform.tfvars"`

3. Enviar o script ETL e os dados para o S3:

    `cd ../..`

    `TFVARS="aws-lab/infra/terraform.tfvars"`

    `BUCKET_NAME=$(sed -nE 's/^bucket_name[[:space:]]*=[[:space:]]*"([^"]+)".*/\1/p' "$TFVARS")`

    `SCRIPT_S3_PATH=$(sed -nE 's/^script_s3_path[[:space:]]*=[[:space:]]*"([^"]+)".*/\1/p' "$TFVARS")`

    `aws s3 cp aws-lab/job/etl_job.py "$SCRIPT_S3_PATH" --region us-east-1`

    `aws s3 sync aws-lab/data/escala_5m/ "s3://${BUCKET_NAME}/raw/" --exclude "*:Zone.Identifier" --region us-east-1`

4. Executar o Glue Job:

    `JOB_RUN_ID=$(aws glue start-job-run --job-name mercadofacil-lab-etl --region us-east-1 --query 'JobRunId' --output text)`

    `aws glue get-job-run --job-name mercadofacil-lab-etl --run-id "$JOB_RUN_ID" --region us-east-1 --query 'JobRun.{Status:JobRunState,Tempo:ExecutionTime,Erro:ErrorMessage}' --output table`

    Acompanhar a execução até o estado `SUCCEEDED`. O ETL atual processa os arquivos de eventos e produtos; os demais arquivos permanecem na camada Raw.

5. Executar o Crawler e aguardar sua conclusão:

    `aws glue start-crawler --name mercadofacil-lab-gold-crawler --region us-east-1`

6. Consultar os resultados no Athena, selecionando o banco `mercadofacil_lab_db` e as tabelas `receita_por_categoria` e `funil_por_categoria`.

7. Após validar os resultados e preservar as evidências, remover a infraestrutura:

    `cd aws-lab/infra`

    `terraform destroy -var-file="terraform.tfvars"`

O Terraform esvazia automaticamente o bucket S3 antes de remover a infraestrutura. Portanto, não é necessário esvaziá-lo manualmente.

## 2. Custos e dimensionamento

Foi considerado um cenário teórico com quatro conjuntos de dados: eventos, produtos, avaliações e features, cada um com 1 TB, totalizando 4 TB.

### Dimensionamento do laboratório

Para a execução no laboratório, o AWS Glue ETL foi configurado no Terraform com:
- Tipo de worker: `G.1X`.
- Quantidade: 2 workers.
- Capacidade configurada: 2 DPUs no total.
- Tempo observado na execução registrada: 180 segundos (3 minutos).
- Resultado da execução: `SUCCEEDED`, sem mensagem de erro.

A escolha de 2 workers G.1X considera o volume de teste do laboratório, buscando manter um tempo de execução previsível e custo controlado. A configuração é parametrizada no Terraform pelas variáveis `glue_worker_type` e `glue_number_of_workers`, permitindo ajustes sem alterar a definição do job.

O tempo de 180 segundos corresponde à execução observada no laboratório. Ele não representa uma medição do processamento dos 4 TB do cenário teórico.

### Cenário teórico de 4 TB

Para o cenário de maior volume, considera-se 1 TB para cada conjunto de dados, totalizando 4 TB. A estimativa de armazenamento utiliza 6 TiB, incluindo uma margem de 50%.

Não é adequado presumir que os mesmos 2 workers processem esse volume no mesmo tempo observado no laboratório. Seria necessário realizar testes de carga e reavaliar:
- Tipo e quantidade de workers e capacidade de memória.
- Paralelismo, número e tamanho das partições.
- Distribuição dos dados e possíveis desequilíbrios (`skew`).
- Arquivos pequenos (`small files`) e necessidade de compactação.
- Tempo por etapa do ETL e custo total de processamento.

O dimensionamento final para 4 TB dependeria dos resultados desses testes. Essa abordagem mantém a estimativa coerente com a configuração implementada no Terraform e com as limitações registradas em `docs/DECISOES.md`.

### Premissas da estimativa de custos

- Região AWS: us-east-1.
- Armazenamento: S3 Standard.
- Volume armazenado estimado: 6 TiB, considerando margem de 50%.
- Glue ETL: 2 DPUs por 3 minutos, diariamente.
- Crawler: 2 DPUs por 1 minuto, diariamente.
- Athena: 1 TB examinado por mês.
- Período de cálculo: 30 dias.

### Preços de referência

| Serviço | Preço considerado |
|---|---:|
| S3 Standard | US$ 0,023 por GB-mês |
| AWS Glue | US$ 0,44 por DPU-hora |
| Amazon Athena | US$ 5,00 por TB examinado |
| Glue Data Catalog | Faixa gratuita considerada |

### Estimativa mensal

| Serviço | Custo estimado |
|---|---:|
| S3 | US$ 141,31 |
| Glue ETL | US$ 1,32 |
| Crawler | US$ 0,44 |
| Athena | US$ 5,00 |
| Data Catalog | US$ 0,00 |
| **Total** | **US$ 148,07** |

A estimativa é teórica e não representa uma fatura real. Não inclui solicitações S3, logs, transferência externa, impostos ou custos adicionais.

O uso de Parquet, compressão, filtros nas consultas e ajuste da quantidade de workers pode reduzir os custos. Para o cenário de 4 TB, os custos de processamento também deverão ser recalculados após os testes de dimensionamento.

## 3. Comparação de layouts físicos

Foi realizado um teste com a tabela de eventos em Parquet, utilizando duas organizações físicas dos mesmos dados no Amazon S3.

**Layout A – Sem particionamento**

A tabela `events_layout_base` aponta para os arquivos Parquet no diretório `silver/events/`, sem particionamento.

**Layout B – Particionado por tipo de evento**

A tabela `events_layout_particionado` foi criada com CTAS (CREATE TABLE AS SELECT), particionada pela coluna `event_type`. Os dados foram organizados em diretórios:

- event_type=add_to_cart
- event_type=purchase
- event_type=view

**Metodologia**

Foi executada a mesma consulta lógica nas duas tabelas, filtrando `event_type = 'purchase'` e calculando a quantidade de compras e a soma dos preços.

**Resultados iguais nas duas tabelas:**

- Total de compras: 500.338.
- Soma dos preços: 127.579.287,65.

**Métricas registradas no Athena**

| Métrica | Sem particionamento | Particionado |
|---|---:|---:|
| Dados examinados | 25.296.552 bytes | 1.154.358 bytes |
| Tempo de execução | 937 ms | 996 ms |
| Status | SUCCEEDED | SUCCEEDED |

A redução no volume de dados examinados foi de aproximadamente 95,44%.

Nesta execução, o layout particionado levou 59 ms a mais. Portanto, não foi observada melhora no tempo de execução, embora tenha ocorrido uma redução expressiva nos dados lidos. O tempo pode variar conforme fatores como concorrência e condições de execução do Athena.

A comparação foi realizada sobre os dados disponíveis no ambiente de laboratório e não representa uma garantia de desempenho para outros volumes ou cargas de trabalho.

As consultas do Athena registradas nas evidências de 07 e 08/12 foram executadas em uma sessão posterior, após a infraestrutura AWS ter sido recriada. Após a coleta dessas evidências, a infraestrutura foi destruída novamente.

**Evidência da execução do Glue Job (print 04).** A captura registra o
resultado `SUCCEEDED`, com tempo de execução de 180 segundos e `Error: null`.
Entretanto, a imagem não contém o relógio do sistema nem o nome do job,
impossibilitando identificar o horário exato da execução. A evidência 03
registra o envio dos dados ao S3 em 06/12, às 11:17.
A evidência 02 mostra o Glue Job `mercadofacil-lab-etl` na infraestrutura.
As evidências 03 e 06 registram, respectivamente, o envio dos dados ao S3 e o encerramento da infraestrutura. Entretanto, como o print 04 não registra data ou horário, não é possível determinar quando exatamente o Glue Job foi executado. A consulta Athena apresentada no print 05, em 08/12, foi
realizada após a recriação do ambiente e demonstra a disponibilidade dos
dados Gold nessa sessão posterior, não sendo um registro do horário da execução apresentada no print 04.


## 4. Segurança e menor privilégio

O projeto utiliza a role disponibilizada pelo AWS Learner Lab. Em um ambiente de produção, as permissões devem ser limitadas aos recursos necessários para cada serviço.

| Serviço | Permissões necessárias |
|---|---|
| Glue ETL | Ler dados Raw e gravar dados Silver, Gold e quarentena no S3 |
| Glue Crawler | Ler os dados Gold e atualizar metadados no Glue Data Catalog |
| Athena | Consultar o catálogo, ler os dados no S3 e gravar resultados das consultas |
| CloudWatch | Registrar e consultar logs de execução |
| Terraform | Gerenciar os recursos necessários à infraestrutura |

Controles de segurança recomendados:
- Manter o bucket S3 privado e bloquear acesso público.
- Restringir permissões de leitura e gravação aos prefixos necessários.
- Utilizar criptografia para os dados armazenados.
- Não armazenar credenciais no código ou no Git.
- Utilizar credenciais temporárias.
- Conceder somente as permissões necessárias a cada serviço.

No AWS Learner Lab existem restrições para criação de recursos IAM. Por isso, foi utilizada a role preexistente do ambiente e uma stack CloudFormation para criar o bucket S3.

## 5. Encerramento

Após validar o projeto e preservar as evidências, a infraestrutura pode ser removida com Terraform.

A destruição configurada neste projeto esvazia o bucket S3 antes de remover a infraestrutura.

Atenção: essa operação apaga os arquivos Raw, Silver, Gold, scripts e resultados do Athena. As evidências devem ser preservadas antes da execução.

## Referências

- AWS Glue: https://aws.amazon.com/glue/pricing/
- Amazon S3: https://aws.amazon.com/s3/pricing/
- Amazon Athena: https://aws.amazon.com/athena/pricing/
- Calculadora AWS: https://calculator.aws/

Os preços são referências estimadas e devem ser conferidos na data da entrega.
