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

## 6. Revisão final da infraestrutura AWS, evidências e documentação (08/12/2026)

* **Ferramenta/modelo:** ChatGPT — GPT-6.
* **Etapa:** revisão final da documentação em nuvem, conferência das evidências AWS e validação do encerramento da infraestrutura.

### Perguntas literais realizadas

* "1. Acrescente ao nuvem.md uma frase explicando que as consultas do Athena de 07 e 08/12 foram feitas em uma sessão posterior, com a infraestrutura recriada, para que as datas dos prints façam sentido."
* "pode fazer direto pelo terminal"
* "Depois disso, para finalizar - Terminar o USO_DE_IA.md, com a pergunta literal, o que você aproveitou ou descartou e como validou. Inclua esta sessão."

### O que foi aproveitado

* A orientação para esclarecer no `aws-lab/nuvem.md` que as consultas do Athena registradas em 07 e 08/12 ocorreram em uma sessão posterior, após a recriação da infraestrutura AWS, e que a infraestrutura foi destruída novamente depois da coleta das evidências.
* A orientação para separar as alterações das evidências da alteração da documentação, facilitando a organização dos commits.
* As orientações de conferência do estado do Terraform e das alterações do Git.

### O que foi descartado

* A segunda evidência `05-athena-gold-query2.png`, cuja exclusão foi confirmada como intencional.
* Orientações de organização que não correspondiam ao estado atualizado dos arquivos.
* Não foram consideradas válidas alterações sem conferência do resultado no terminal.

### Como foi validado

* A execução de `terraform destroy` terminou com a mensagem `Destroy complete! Resources: 5 destroyed.`
* A execução de `terraform state list` não apresentou recursos restantes.
* A região AWS foi conferida como `us-east-1`.
* O `git diff -- aws-lab/nuvem.md` confirmou a inclusão da explicação sobre as datas das consultas Athena.
* O comando `git diff --check` terminou sem mensagens, não identificando problemas de espaços em branco.
* O `git diff --stat -- aws-lab/evidencias/` confirmou nove imagens modificadas e uma imagem excluída.

## Reflexão final

* **Onde a IA ajudou mais:** acelerar a leitura de stack traces (Docker, OpenJDK 17, Spark Stream e Spark SQL), sugerir testes unitários objetivos (como a propriedade de round-trip do catálogo NoSQL e as etapas do WordCount) e organizar comandos repetitivos de terminal e Git.
* **Onde a IA exigiu cautela e validação manual:** sugestões de código ou comandos de shell nem sempre refletem de imediato os detalhes exatos do repositório local ou o comportamento real do ambiente (como ocorreu em cortes ao colar comandos no terminal, diferenças de nomes/assinaturas entre módulos e decisões de negócio/arquitetura do projeto). Toda mudança só foi considerada válida após execução real no terminal, inspeção do código e conferência com `git status` e testes automatizados.
