# Arquitetura em Nuvem – MercadoFácil

## 1. Arquitetura e reprodução

O projeto utiliza serviços AWS para armazenar, processar e consultar dados.

| Serviço | Responsabilidade |
|---|---|
| Amazon S3 | Armazenamento Raw, Silver, Gold e quarentena |
| AWS Glue ETL | Processamento dos dados com Spark |
| Glue Crawler | Criação das tabelas no catálogo |
| Glue Data Catalog | Armazenamento dos metadados |
| Amazon Athena | Consultas SQL |
| Terraform | Gerenciamento da infraestrutura |

As camadas são:
- Raw: dados originais.
- Silver: dados tratados e validados em Parquet.
- Gold: dados agregados para análise.
- Quarentena: registros rejeitados pelas regras de qualidade.

Para reproduzir o ambiente:

1. Configurar as credenciais temporárias do AWS Learner Lab.
2. Inicializar o Terraform.
3. Validar e aplicar a infraestrutura.
4. Enviar os arquivos para o S3.
5. Executar o Glue Job.
6. Executar o Crawler.
7. Consultar as tabelas no Athena.

Comandos principais:

```bash
cd aws-lab/infra
terraform init
terraform fmt -check
terraform validate
terraform plan
terraform apply
```

## 2. Custos e dimensionamento

Foi considerado um cenário teórico com quatro conjuntos de dados: eventos, produtos, avaliações e features, cada um com 1 TB, totalizando 4 TB.

Premissas da estimativa:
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

O uso de Parquet, compressão, filtros nas consultas e ajuste da quantidade de workers pode reduzir os custos.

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
