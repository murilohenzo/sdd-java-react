# Revisão de código — Código de erro na resposta 415 da reserva

- Data: 2026-12-28
- Base e código revisado: `54eecd6` com as mudanças locais em `example/src/`
- Specs de referência: [PRD revisão 3](prd.md), [TechSpec revisão 2](techspec.md), [tarefas revisão 2](tasks.md) e [ADR 0002](../../docs/architecture/adr/0002-ports-and-adapters.md)
- Veredito: APROVADO

Revisão feita por quem implementou; a conferência independente é o de-para do [QA](qa.md).

## Achados

Nenhum em aberto. O advice sem limite de controller trata uma única exceção, por isso não alcança 404, 405 nem outras rotas. O formato do corpo, o tipo da resposta e a linha de log têm uma só origem, `ReservationHttpErrors#reject`.

## Conformidade e tarefas

- Fronteiras: as classes ficam em `adapters/inbound/http`, e ARQ-01 passou sem mudar as regras.
- Mudanças do diff além do 415: respostas em JSON com qualquer `Accept`, com origem na [TechSpec 4 de reserva-estoque](../prd-reserva-estoque/techspec.md#alteração-da-revisão-4), e casos de tamanho em TC-02 de lá.
- Dados sensíveis: nem o tipo recebido, nem a chave, nem o corpo vão para a resposta ou para o log.

## Validação

- `mvn -o -f example/pom.xml -B -ntp verify` na raiz — PASSOU, 77 testes, zero falhas ou skips.

## Limitações e próximo passo

O `multipart` ilegível continua respondendo 500 ou 413, fora do escopo do PRD.
