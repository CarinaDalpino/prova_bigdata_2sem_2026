# Regras da Camada Silver e Quarentena (`aws-lab`)

A camada **Silver** armazena dados em formato **Parquet**, tipados e validados a partir da camada Raw. Registros inválidos e duplicados de eventos e produtos são enviados para `quarentena/`, com o campo `motivo_rejeicao`.

## Regras de validação de eventos (`events`)

1. **Campos obrigatórios não nulos/vazios:** `event_id`, `user_id`, `product_id`, `event_type` e `ts` devem estar preenchidos (`campo_obrigatorio_nulo_ou_vazio`).
2. **Tipos e faixas válidas:** `price` deve ser numérico `>= 0` e `ts` inteiro `> 0` (`tipo_ou_valor_invalido_price_ts`).
3. **Domínio de `event_type`:** deve pertencer a `view`, `add_to_cart` ou `purchase` (`event_type_fora_do_dominio`).
4. **Regra de compra:** se `event_type == purchase`, `price` deve ser estritamente maior que `0` (`compra_sem_preco_positivo`).
5. **Deduplicação por `event_id`:** mantém um registro por identificador na Silver, priorizando o maior `ts` e, em caso de empate, o maior `price`. Os excedentes vão para `quarentena/events` com `duplicata_event_id`.

## Regras de validação de produtos (`products`)

1. **Campos obrigatórios:** `product_id` e `category` devem estar preenchidos e não vazios (`campo_obrigatorio_nulo_ou_vazio`).
2. **Preço:** deve ser numérico e maior ou igual a zero (`tipo_ou_valor_invalido_price`).
3. **Deduplicação:** mantém um registro por `product_id`. A escolha é determinística: prioriza o maior preço; em caso de empate, ordena por categoria, marca e título em ordem crescente.
4. **Quarentena:** produtos inválidos são gravados em `quarentena/products` com o motivo da rejeição. Registros excedentes da deduplicação recebem `duplicata_product_id`.

## Observação sobre outros arquivos Raw

O job atual processa `events` e `products` para gerar Silver e Gold. Os arquivos `reviews` e `features` são preservados na camada Raw, mas não são transformados por este job.
