# TechSpec — Reserva de estoque

- Estado — pronto.
- Revisão — 5.
- Atualizado em — 2026-12-29.
- Origem — [PRD revisão 2](prd.md), [blueprint](blueprint.md), [ADR 0001](../../docs/architecture/adr/0001-consistencia-em-memoria.md) e [ADR 0002](../../docs/architecture/adr/0002-ports-and-adapters.md).

## Contexto e componentes

O componente começou greenfield e usa Java 21, Spring Boot 3.5.10, Maven e Spring MVC. A revisão 3 aplica o perfil hexagonal ao pacote `br.example.reservation`.

- `ReservationLedger` aplica as regras de saldo e idempotência. Seu estado representa uma única instância do estoque.
- `ReserveStockService` implementa `ReserveStock` e chama `ReservationStore` para aplicar a operação com acesso exclusivo.
- `InMemoryReservationStore` controla a sincronização. `ReservationConfiguration` compõe o caso de uso, o armazenamento e a carga inicial.
- `ReservationController` recebe a requisição e entrega o DTO HTTP de resposta. `ReservationHttpRequest` valida o protocolo e o JSON. `ReservationHttpErrors` traduz rejeições para status e códigos públicos.
- `UnreadableBodyFilter` devolve a rejeição já decidida quando o Tomcat a descarta porque a conexão falhou durante a leitura do corpo.

## Contrato

`POST /reservations` recebe JSON com `sku` (string com maiúsculas ASCII, números ou hífen, 1 a 40 caracteres) e `quantity` (número inteiro positivo de 32 bits). Valores ausentes, nulos, strings numéricas, frações e notação exponencial são inválidos para `quantity`. O header obrigatório `Idempotency-Key` aceita 1 a 64 caracteres ASCII alfanuméricos, hífen ou sublinhado. O seed é `DEMO-1` com dez unidades. O identificador da reserva é um UUID.

| Situação | HTTP | Corpo |
| --- | --- | --- |
| Primeira confirmação | 201 | `id`, `sku`, `quantity` |
| Replay da mesma chave e dados | 200 | Mesma reserva |
| Chave confirmada com outros dados | 409 | `code: KEY_REUSED` |
| SKU válido desconhecido | 404 | `code: SKU_NOT_FOUND` |
| Quantidade superior ao saldo | 409 | `code: INSUFFICIENT_STOCK` |
| Chave ausente/inválida, corpo JSON inválido ou corpo que a conexão não entrega inteiro | 400 | `code: INVALID_REQUEST` |
| `Content-Type` ausente ou não aceito | 415 | `code: UNSUPPORTED_MEDIA_TYPE` |

Todas essas respostas são JSON, qualquer que seja o header `Accept`.

## Consistência

Valide a entrada HTTP antes de chamar a porta de entrada. Sob o bloqueio exclusivo do adaptador, o agregado consulta a chave confirmada, verifica existência do item e disponibilidade e então debita e grava a confirmação. Compare SKU e quantidade em valor no replay. Somente uma confirmação vincula a chave. Use uma instância de armazenamento por processo e confirme que as chaves são descartadas ao reiniciar. Configure a escuta em `127.0.0.1`.

## Verificações

Os casos automatizados são executáveis via `mvn -B -ntp verify` em `example/`. TC-01, TC-03 e TC-04 usam HTTP com porta aleatória. TC-02 usa slice MVC para provar que entradas inválidas são rejeitadas antes de chegar à porta de entrada. Os casos TU usam JUnit sem Spring.

| ID | CA | Cenário e resultado esperado |
| --- | --- | --- |
| TC-01 | CA-01, CA-02, CA-03 | Conferir 201 e corpo, 200 com corpo idêntico, 409 `KEY_REUSED` nos conflitos de SKU e quantidade e um novo replay do corpo original. Provar saldo exato verificando rejeição de cinco e confirmação de quatro. |
| TC-02 | CA-04 | Em casos independentes, conferir 400 `INVALID_REQUEST` e nenhuma chamada ao serviço para header ausente/inválido, SKU inválido, chave acima de 64 e SKU acima de 40 caracteres, quantidade ausente/nula/inválida, formato de número vedado e JSON malformado. |
| TC-03 | CA-04 | SKU válido desconhecido produz 404 `SKU_NOT_FOUND`. |
| TC-04 | CA-04 | Quantidade acima do saldo produz 409 `INSUFFICIENT_STOCK`. |
| TC-05 | CA-01, CA-02, CA-04 | Com `Accept` que exclui JSON, no slice MVC, primeira confirmação, replay e entrada inválida mantêm status e corpo em JSON. |
| TC-06 | CA-04 | Com HTTP em porta aleatória, corpo truncado, bloco truncado ou inválido e cliente que para no meio do envio produzem 400 `INVALID_REQUEST` em JSON, também com `Accept` que exclui JSON. |
| TU-01 | CA-01, CA-02, CA-03 | Isolar primeira confirmação, replay, conflito de SKU e conflito de quantidade. Em cada cenário provar que restam exatamente quatro unidades e que a reserva original continua recuperável quando houver conflito. |
| TU-02 | CA-04 | Em fixtures independentes, rejeitar item desconhecido ou excesso. Reutilizar a própria chave para reservar as dez unidades originais. |
| TU-04 | CA-05 | Disputar seis unidades com chaves distintas e observar uma confirmação, rejeição por saldo e quatro unidades restantes. |
| TU-05 | CA-05 | Disputar com a mesma chave e os mesmos dados e observar a mesma reserva e um único débito. |
| MAN-01 | CA-06 | Iniciar o JAR empacotado, verificar socket em `127.0.0.1` do processo e reservar dez unidades com uma chave inédita. Reiniciar o processo e repetir a requisição. Esperar 201 nos dois casos e identificadores distintos. |

Entradas fora dos CA: `Accept`, em TC-05 e TC-06; `Content-Type`, em [codigo-midia-nao-suportada](../prd-codigo-midia-nao-suportada/techspec.md); corpo que a conexão interrompe, em TC-06; requisição que o Tomcat recusa antes da aplicação, em TC-03 de [log-rejeicoes](../prd-log-rejeicoes/spec.md#verificações). Outros métodos e caminhos ficam fora: o contrato só define `POST /reservations`.

**ARQ-01** — executar `ArchitectureRulesTest` para conferir isolamento do domínio e da aplicação, dependências dos adaptadores pelas portas e enquadramento das classes nas fronteiras adotadas. É um check obrigatório do ADR 0002 na tarefa 3.0.

## Entrega e operação

A primeira entrega disponibiliza a reserva, o contrato e os casos HTTP. A segunda verifica a consistência concorrente do mesmo serviço. Em reinício, o seed retorna e as chaves são descartadas conforme o ADR.

## Alteração da revisão 2

Aprovada a correção documental de EG-01 a EG-04 conforme o [relatório](spec-review.md). A representação numérica foi fixada para manter o contrato previsível.

## Alteração da revisão 3

Adotado o perfil hexagonal após revisão do código e das responsabilidades. Os CA continuam na revisão 2 do PRD. A tarefa 3.0 valida a direção das dependências e reexecuta o aceite do contrato HTTP, consistência e reinício.

## Alteração da revisão 4

O contrato ganhou a resposta 415 com `code`, especificada e verificada em [codigo-midia-nao-suportada](../prd-codigo-midia-nao-suportada/prd.md). A mesma revisão fixa o formato das respostas em JSON. Antes, um `Accept` que exclui JSON fazia a API debitar o estoque e responder 406 sem o identificador, ou rejeitar sem o `code`, contra CA-01, CA-02 e CA-04. TC-05 cobre a correção, e TC-02 ganhou os limites de tamanho da chave e do SKU. Os CA não mudaram.

## Alteração da revisão 5

Correção direta, sem mudança de CA. Quando a conexão falhava durante a leitura do corpo, o Tomcat descartava a resposta da API e servia a página de erro padrão: 400 ou, com o cliente parado, 408, sem o `code` do contrato. O log registrava `INVALID_REQUEST` mesmo assim. O filtro responde nesse redirecionamento com a rejeição já decidida. ARQ-01 passa a permitir ao adaptador HTTP `jakarta.servlet`, `java.io` e as anotações de componente do Spring; a direção das dependências do ADR 0002 não muda.
