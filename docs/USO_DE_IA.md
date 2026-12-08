# Relatório de Uso de IA — `prova_bigdata_2sem_2026`

Este documento registra a utilização de ferramentas de Inteligência Artificial durante o desenvolvimento, a depuração, os testes e a validação do projeto `prova_bigdata_2sem_2026`. As atividades foram documentadas com base nas conversas disponíveis, nos registros do terminal, no histórico do Git e nas evidências armazenadas em `docs/ia/`.

## 1. Depuração do ambiente Docker e Java

**Evidências:** `docs/ia/Erro no docker build.png` e `docs/ia/erro-docker-openjdk17.png`.

- **Data:** sessão anterior, em 06/12/2026 (data inferida).
- **Ferramenta/modelo:** Kiro IDE. O modelo exato não foi recuperado.
- **Etapa do projeto:** preparação do ambiente de execução e construção da imagem Docker.
- **Pergunta original:** não recuperada integralmente.
- **Uso da IA:** apoio na interpretação das mensagens de erro do Docker e na investigação de problemas relacionados à configuração do Java/OpenJDK 17.
- **O que foi aproveitado ou descartado:** as orientações foram utilizadas como apoio à investigação e à correção do ambiente. Não há registro suficiente para detalhar cada decisão.
- **Validação:** execução dos comandos de construção e teste do ambiente, com conferência das mensagens apresentadas no terminal.

## 2. Investigação de erro durante a execução do pipeline

**Evidência:** `docs/ia/ERRO.png`.

- **Data:** sessão anterior, não recuperada com precisão.
- **Ferramenta/modelo:** Kiro IDE; modelo não identificado.
- **Etapa do projeto:** desenvolvimento e execução do pipeline.
- **Pergunta original:** não recuperada.
- **Uso da IA:** apoio na leitura da mensagem de erro e na investigação do comportamento da execução.
- **O que foi aproveitado ou descartado:** as orientações serviram como apoio ao diagnóstico. Não foi possível recuperar quais sugestões específicas foram aproveitadas ou descartadas.
- **Validação:** conferência da execução posterior no terminal.

## 3. Depuração do estágio Stream do Spark

**Evidência:** `docs/ia/erro no estágio stream do Spark.png`.

- **Data:** sessão anterior, em 06/12/2026 (data inferida).
- **Ferramenta/modelo:** Kiro IDE; modelo não identificado.
- **Etapa do projeto:** desenvolvimento e depuração do estágio `stream`, localizado em `src/stages/stream.py`.
- **Pergunta original:** não recuperada.
- **Uso da IA:** auxílio na interpretação do traceback e na identificação de possíveis causas para a falha durante o processamento.
- **O que foi aproveitado ou descartado:** a análise foi utilizada como apoio à investigação. Não há informação suficiente para atribuir à IA a implementação da correção.
- **Validação:** execução posterior do estágio e conferência do resultado apresentado no terminal.

## 4. Erro no Spark SQL e validação dos estágios RDD e SQL

**Evidências:** `docs/ia/erro-spark-sql-coluna-quantity.png` e `docs/ia/validacao-rdd-sql.png`.

- **Data:** sessão anterior, em 06/12/2026 (data inferida).
- **Ferramenta/modelo:** Kiro IDE; modelo não identificado.
- **Etapa do projeto:** processamento de dados com Spark, especialmente nos estágios `rdd` e `sql`.
- **Pergunta original:** não recuperada.
- **Uso da IA:** apoio na análise do erro relacionado à coluna `quantity`, na verificação do esquema dos dados e na interpretação dos resultados dos estágios.
- **O que foi aproveitado ou descartado:** foram consideradas as orientações relacionadas à investigação do esquema e à validação do processamento. Não há registro suficiente para detalhar todas as decisões.
- **Validação:** execução dos estágios e conferência das saídas produzidas.

## 5. Análise de `parse_args` e tratamento de parâmetros

**Evidências:** `docs/ia/Erro parse_args().png` e `docs/ia/solução parse.png`.

- **Data:** sessão anterior; data exata não recuperada.
- **Ferramenta/modelo:** Kiro IDE; modelo não identificado.
- **Etapa do projeto:** investigação de erro relacionado à função `parse_args` e ao tratamento de parâmetros.
- **Pergunta original:** não recuperada.
- **Uso da IA:** as capturas foram preservadas como evidência de uma sessão de análise e investigação do problema.
- **O que foi aproveitado ou descartado:** não foi possível recuperar o conteúdo completo da conversa para identificar as sugestões aproveitadas ou descartadas.
- **Validação:** não há informação suficiente no histórico disponível para descrever a validação específica dessa atividade.

## 6. Validação de MapReduce, catálogo NoSQL e testes

- **Data:** sessão anterior; data exata não recuperada.
- **Ferramenta/modelo:** Kiro IDE; modelo não identificado.
- **Etapa do projeto:** conferência das funções de processamento MapReduce, do catálogo NoSQL e da organização dos testes.
- **Pergunta original:** não recuperada.
- **Uso da IA:** apoio na análise da separação das etapas `map_stage`, `shuffle_sort_stage` e `reduce_stage`, na compreensão do fluxo `parse_catalog` / `print_catalog` e na organização do ambiente de desenvolvimento.
- **O que foi aproveitado ou descartado:** as orientações foram utilizadas como apoio à revisão. A autoria da implementação e dos testes deve ser atribuída a quem efetivamente realizou as alterações; não há confirmação suficiente para afirmar que a IA escreveu os testes.
- **Validação:** conferência das funções e dos testes disponíveis no projeto. O histórico registra posteriormente a execução de 12 testes com sucesso.

## 7. Validação geral do projeto e preparação do ambiente

- **Data:** 07 e 08/12/2026.
- **Ferramenta/modelo:** Kiro IDE — modelo `Auto`, selecionado automaticamente pelo servidor. O nome exato do modelo não estava disponível.
- **Etapa do projeto:** conferência da estrutura do repositório, comparação das cópias do projeto e preparação do ambiente para a validação final.
- **Perguntas localizadas:** "oi, validar se esta tudo certo", "pode validar tudo" e "pode testar se tudo ewsta aqui".
- **Uso da IA:** o assistente analisou a estrutura dos diretórios, consultou arquivos de configuração, verificou o estado e o histórico do Git e comparou as duas cópias do projeto. Também identificou que o ambiente virtual `.venv` estava corrompido e auxiliou na recriação do ambiente, além de inicializar novamente o diretório do Terraform.
- **O que foi aproveitado ou descartado:** foi escolhida a cópia `~/prova_bigdata_2sem_2026` para continuidade do trabalho. A explicação de que a cópia pelo Windows teria substituído links simbólicos por arquivos vazios foi tratada como hipótese, não como causa comprovada.
- **Validação:** execução de `pytest`, com 12 testes passando, `terraform validate` com resultado válido e `terraform fmt -check` sem apontar problemas.

## 8. Testes dos estágios do pipeline

- **Data:** 08/12/2026 (data inferida).
- **Ferramenta/modelo:** Kiro IDE — modelo `Auto`.
- **Etapa do projeto:** validação funcional dos dez estágios do pipeline.
- **Pergunta localizada:** "preciso que faça um chcelist em tudo validando passo a passo".
- **Uso da IA:** o assistente executou os estágios utilizando os dados de amostra, conferiu os códigos de saída, os cabeçalhos e o formato dos resultados. Também verificou os comportamentos esperados para estágio desconhecido e entrada inexistente.
- **O que foi aproveitado ou descartado:** a conferência foi utilizada para verificar o funcionamento dos estágios. Não foi realizada comparação dos valores produzidos com um gabarito.
- **Validação:** os dez estágios terminaram com código de saída `0`. Os testes de estágio inválido e entrada inexistente terminaram com código `1`, conforme esperado.

## 9. Docker e testes da API

- **Data:** 08/12/2026 (data inferida).
- **Ferramenta/modelo:** Kiro IDE — modelo `Auto`.
- **Etapa do projeto:** validação da execução em container e dos endpoints da API.
- **Perguntas localizadas:** "me manda o comando", "manda o coando" e "tem q usar 8001".
- **Uso da IA:** o assistente forneceu comandos para construção e execução da imagem Docker, execução dos estágios sem rede e testes da API com `curl`. Também explicou problemas relacionados ao `ENTRYPOINT`, ao uso de `--network none` e à ocupação da porta 8000. Nesta etapa, os comandos foram orientados pelo assistente e executados por mim.
- **O que foi aproveitado ou descartado:** foram utilizados os comandos ajustados para executar os testes na porta 8001. As orientações foram conferidas conforme os resultados reais do ambiente.
- **Validação:** os dez estágios foram executados com sucesso. A API respondeu aos endpoints `/health`, `/receita-por-categoria`, `/top-categorias` e `/resumo`. Também foram verificados os retornos HTTP 404 e 405 e realizadas 20 requisições simultâneas, todas com resposta 200.

## 10. Análise e organização das evidências AWS

- **Data:** 08/12/2026.
- **Ferramenta/modelo:** Kiro IDE — modelo `Auto`.
- **Etapa do projeto:** conferência das capturas de tela e preparação das evidências da infraestrutura AWS.
- **Perguntas localizadas:** "o que precs pegar na aws", "mascara", "esse?", "assim", "deixa assim mesmo" e "onde nao achei".
- **Uso da IA:** o assistente analisou as imagens e indicou onde estavam visíveis informações como o ID da conta AWS, a data, a hora e a região. Também conferiu arquivos, comparou imagens e identificou uma evidência temporária.
- **O que foi aproveitado ou descartado:** as orientações foram utilizadas para localizar as informações que precisavam de tratamento. As máscaras, os renomes e as edições das imagens foram realizados por mim. O assistente recusou-se a editar diretamente as evidências.
- **Validação:** conferência visual das imagens e busca do ID da conta nos arquivos de texto versionados. A busca textual não substituiu a inspeção visual das capturas.

## 11. Organização do Git e limpeza de arquivos temporários

- **Data:** 08/12/2026.
- **Ferramenta/modelo:** Kiro IDE — modelo `Auto`.
- **Etapa do projeto:** organização do histórico de versões e limpeza de arquivos temporários do ambiente.
- **Perguntas localizadas:** "pode fazer", "Pastas de backup .venv.quebrado e .terraform.quebrado: já podem ser apagadas. pode ajustar" e "pode fazer esse ajuste".
- **Uso da IA:** o assistente executou operações de Git, incluindo comandos de `git add`, `git commit` e `git push`, organizando commits por assunto. Também removeu as pastas de backup solicitadas e arquivos `Zone.Identifier` localizados dentro de `.git`.
- **O que foi aproveitado ou descartado:** foram aproveitadas as operações de organização do histórico e limpeza solicitadas. A remoção dos arquivos temporários foi conferida após a execução.
- **Validação:** conferência do `git status`, do histórico de commits e execução de `git fsck`, sem erros identificados. O estado de `HEAD` e de `origin/master` também foi conferido.

## 12. Documentação e entrega final

- **Data:** 08/12/2026.
- **Ferramenta/modelo:** Kiro IDE — modelo `Auto`.
- **Etapa do projeto:** revisão da documentação, preparação da branch de entrega e abertura da solicitação de integração.
- **Perguntas localizadas:** "o que tem que fazer aqui", "o B", "ajustado 1 e 2 por favor, conferir tudo novamente antes do commit" e "pode ajustar esses detalhes".
- **Uso da IA:** o assistente explicou os pontos que precisavam ser conferidos nos documentos, mas não escreveu `nuvem.md` nem `USO_DE_IA.md`. Na etapa de entrega, configurou o remoto `professor`, buscou as referências, criou a branch `entrega-6325109`, removeu um arquivo com nome incorreto e escreveu o arquivo `6325109.md` com os dados fornecidos. Também executou o comando para criar a PR #7.
- **O que foi aproveitado ou descartado:** as orientações de documentação foram utilizadas como referência, e os textos dos documentos foram escritos por mim. O arquivo `6325109.md` foi escrito pelo assistente a meu pedido. Também realizei o checkout da branch, o commit e o push da entrega.
- **Validação:** conferência do conteúdo da PR #7, da quantidade de arquivos alterados e da visibilidade do repositório. A PR apresentou apenas um arquivo alterado, `6325109.md`, e o fork estava público.

## Reflexão final

- **Onde a IA ajudou mais:** na interpretação de mensagens de erro, na investigação de problemas do Docker, OpenJDK e Spark, na organização dos comandos de terminal, na validação dos estágios do pipeline e nos testes da API. Também auxiliou na conferência das evidências AWS e na organização do histórico do Git.

- **Onde a IA exigiu cautela e validação manual:** algumas explicações eram hipóteses e precisaram ser conferidas no ambiente real. Comandos de terminal também exigiram ajustes conforme a configuração local, especialmente em relação ao Docker, às portas utilizadas e à execução dos containers. As alterações no Git e os resultados dos testes foram conferidos antes de considerar as etapas concluídas.

- **O que foi aprendido:** o processo permitiu desenvolver maior familiaridade com o terminal Linux, Docker, Terraform, execução de testes, interpretação de erros, validação de APIs e controle de versão com Git. Também reforçou a importância de não aceitar automaticamente uma sugestão da IA, mas verificar sua aplicação, conferir os resultados e compreender as alterações realizadas.

