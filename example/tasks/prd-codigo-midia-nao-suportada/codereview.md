# Revisão de código — Código de erro na resposta 415 da reserva

- Data: 2026-12-28, com revalidação em 2026-12-29
- Base e código revisado: `54eecd6` com as mudanças locais em `example/src/`
- Specs de referência: [PRD revisão 4](prd.md), [TechSpec revisão 3](techspec.md), [tarefas revisão 3](tasks.md) e [ADR 0002](../../docs/architecture/adr/0002-ports-and-adapters.md)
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

Nenhuma pendência.

## Revalidação de 2026-12-29

A revisão 3 da TechSpec desliga a leitura de `multipart` por configuração, sem código novo nesta funcionalidade. `mvn -o -f example/pom.xml -B -ntp verify` na raiz passou com 101 testes. O veredito se mantém.
