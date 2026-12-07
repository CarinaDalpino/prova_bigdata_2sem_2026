# Regras da Camada Silver e Quarentena (`aws-lab`)

A camada **Silver** armazena dados em formato **Parquet**, tipados e validados a partir da camada **Raw**. Eventos inválidos e duplicados são enviados para `quarentena/` com o campo `motivo_rejeicao`. Produtos inválidos são filtrados e não entram na Silver; atualmente, não são enviados para quarentena.

## Regras de validação de eventos (`events`)

1. **Campos obrigatórios não nulos/vazios:** `event_id`, `user_id`, `product_id`, `event_type` e `ts` devem estar preenchidos (`campo_obrigatorio_nulo_ou_vazio`).
2. **Tipos e faixas válidas:** `price` deve ser numérico `>= 0` e `ts` inteiro `> 0` (`tipo_ou_valor_invalido_price_ts`).
3. **Domínio de `event_type`:** deve pertencer a `{"view", "add_to_cart", "purchase"}` (`event_type_fora_do_dominio`).
4. **Regra de compra:** se `event_type == "purchase"`, `price` deve ser estritamente maior que `0` (`compra_sem_preco_positivo`).
5. **Deduplicação por `event_id`:** mantém um registro por identificador na `silver/`, priorizando o maior `ts` e, em caso de empate, o maior `price`. Os excedentes vão para `quarentena/` com `duplicata_event_id`.

## Regras de validação de produtos (`products`)

1. `product_id` e `category` obrigatórios e não vazios.
2. `price` numérico `>= 0` e deduplicação por `product_id`.
3. Produtos que não atendem às validações são filtrados e não gravados na Silver nem na quarentena. A deduplicação utiliza `dropDuplicates`, sem critério explícito para escolher qual duplicata será mantida.
