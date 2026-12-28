# Blueprint da funcionalidade — Código de erro na resposta 415 da reserva

- PRD analisado — [PRD revisão 3](prd.md).
- Atualizado em — 2026-12-28.
- Referências — código em `54eecd6`, [contrato vigente](../prd-reserva-estoque/techspec.md#contrato), [ADR 0001](../../docs/architecture/adr/0001-consistencia-em-memoria.md) e [ADR 0002](../../docs/architecture/adr/0002-ports-and-adapters.md). Não há perfil local, blueprint macro nem OpenAPI.

## Arquitetura observada

Componente Java 21 com Spring Boot 3.5.10 e Spring MVC ([pom.xml](../../pom.xml)). Caminhos Java abaixo são de `adapters/inbound/http/`.

- **Entrada:** `ReservationController#reserve` declara `consumes = application/json`. É essa restrição que recusa o `Content-Type` ausente ou diferente.
- **Erros:** `ReservationHttpErrors` traduz entrada inválida e rejeições de domínio para `{"code": ...}` e registra uma linha WARN. Ele não trata a recusa do tipo de conteúdo e se limita a `ReservationController` (`assignableTypes`).
- **Contrato:** a tabela vigente tem quatro códigos e não cita o 415.
- **Consumidor:** `frontend/src/api/reservations.ts#postReservation` sempre envia `application/json` e trata código desconhecido como resultado incerto. Os testes e o README também enviam JSON.
- **Testes:** nenhum cobre o 415.

Observado em execução, antes da mudança: sem `Content-Type`, com `text/plain` ou com um tipo malformado, a resposta é 415 com o erro padrão do Spring Boot (`timestamp`, `status`, `error`, `path`), o header `Accept: application/json` e uma linha WARN que repete o tipo recebido. A recusa acontece antes de o controller ser escolhido.

## Impacto da funcionalidade

A mudança fica no adaptador HTTP de entrada (RF-01, RF-02, RF-04). Domínio, caso de uso, portas, estoque e tela não mudam (RF-03).

O contrato público ganha um valor de `code`, e o corpo do 415 troca de formato. Status 415 e regra de aceitação do tipo permanecem. Na tela, o valor novo não exige publicação coordenada.

## Matriz de impacto e trade-offs

Sem matriz: o pedido já fixou o valor do código e o formato, e a mudança tem uma única fronteira possível, a tradução de erros HTTP definida no ADR 0002. As escolhas de alcance estão em D1 a D3 do [PRD](prd.md#premissas-dependências-e-pendências).

## ADRs e próximos passos de desenho

Não cabe ADR novo: a mudança segue o padrão de erros existente, e os ADRs 0001 e 0002 continuam válidos.

As dúvidas de desenho, como manter o header `Accept` e alcançar a recusa fora do controller, estão resolvidas na [TechSpec](techspec.md).
