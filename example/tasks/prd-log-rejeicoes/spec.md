# Spec — Log das rejeições de reserva

- Estado: pronto
- Atualizado em: 2026-12-28
- Caminho leve: só o adaptador HTTP muda; contrato, saldo, concorrência e decisões arquiteturais ficam iguais, e nenhum dado do cliente vai para o log.

## Objetivo e limites

Quem opera a API não sabe por que uma reserva foi rejeitada sem reproduzir a chamada. A API passa a registrar o código de cada rejeição. Métricas, tracing e log de sucesso ficam fora. As respostas HTTP não mudam e continuam cobertas por TC-01 a TC-04 de [reserva-estoque](../prd-reserva-estoque/techspec.md#verificações). Em 2026-12-28, o CA-01 passou a nomear os códigos, sem mudar de sentido, porque o contrato ganhou um quinto, verificado em [codigo-midia-nao-suportada](../prd-codigo-midia-nao-suportada/prd.md).

## Critérios de aceitação

- **CA-01** — Dada uma solicitação rejeitada com `INVALID_REQUEST`, `SKU_NOT_FOUND`, `KEY_REUSED` ou `INSUFFICIENT_STOCK`, quando a API responde, então o log ganha exatamente uma linha WARN, com o mesmo `code` da resposta.
- **CA-02** — Dada uma solicitação rejeitada pela API ou pelo servidor antes de chegar a ela, com a configuração de log padrão, o valor de `Idempotency-Key` e o conteúdo do corpo recebido não aparecem na saída.

## Desenho

Registrar em `ReservationHttpErrors`, que traduz as rejeições do CA-01. O núcleo continua sem dependência de log. A regra ARQ-01 do adaptador HTTP passa a permitir `org.slf4j`; a direção das dependências do [ADR 0002](../../docs/architecture/adr/0002-ports-and-adapters.md) não muda.

O Tomcat recusa requisições malformadas antes da aplicação e cita o trecho recebido em INFO. `application.properties` sobe só esse logger, `Http11Processor`, para `warn`. A contrapartida é não ver essas recusas no log padrão; para diagnosticar, reative o nível por configuração, sabendo que ele expõe a chave.

## Verificações

| ID | CA | Cenário e resultado esperado | Implementação incorreta reprovada |
| --- | --- | --- | --- |
| TC-01 | CA-01 | Provocar cada um dos códigos do CA-01, incluindo JSON malformado, e encontrar uma única linha WARN com o `code` da resposta. | Registrar só as rejeições de domínio ou registrar duas vezes |
| TC-02 | CA-01, CA-02 | Rejeitar por domínio, por formato e por JSON malformado com marcadores na chave e no corpo e não encontrar nenhum deles na saída; repetir a entrada inválida com `Accept` que exclui JSON. | Registrar a requisição ou a mensagem da exceção de leitura do JSON, inclusive pelo tratamento padrão do Spring |
| TC-03 | CA-02 | Enviar ao servidor em execução um header de chave com caractere de controle, um header sem dois-pontos e um corpo maior que o declarado: resposta 400 do servidor e nenhum marcador na saída. | Manter o nível INFO do log de protocolo do Tomcat |

## Entregas

- [x] 1.0 — Log no adaptador HTTP: TC-01, TC-02, TC-03

## Resultado

`mvn -B -ntp verify` em `example/`, Java 21.0.12, em 2026-12-17: `BUILD SUCCESS`, 46 testes, zero falhas. Os 12 casos novos falharam antes da implementação.

- TC-01 — PASSOU · `ReservationRejectionLogTest#logsDomainRejectionOnce` e `#logsInvalidRequestOnce`
- TC-02 — PASSOU · `ReservationRejectionLogTest#domainRejectionKeepsTheRequestOutOfTheLog` e `#invalidRequestStaysOutOfTheLog`
- TC-03 — PASSOU · `ServerRejectionLogTest#malformedRequestStaysOutOfTheLog` (3 casos), em 2026-12-28

As implementações incorretas da tabela foram aplicadas temporariamente e reprovadas, inclusive a que registra a chave. Review independente e execução do JAR não foram feitos.

Correção de 2026-12-28: com `Accept: text/plain`, o Spring descartava a resposta e registrava mais duas linhas, uma delas com parte do corpo, contra CA-01 e CA-02. `ReservationHttpErrors#reject` passou a fixar o formato JSON. O caso novo de TC-02, `ReservationRejectionLogTest#acceptHeaderDoesNotChangeTheLog`, falhou antes e passou depois; `mvn -o -f example/pom.xml -B -ntp verify` na raiz terminou com 77 testes, zero falhas.

### De-para — 2026-12-28

Veredito: **APROVADO**, por outro agente em contexto novo, depois dessa correção.

- CA-01 — PASSOU · TC-01 e TC-02; os quatro códigos com e sem `Accept` incompatível, uma linha cada, também com dez recusas em paralelo.
- CA-02 — PASSOU · TC-02; marcadores na chave, no SKU, em campo extra e em corpos ilegíveis não apareceram no log do JAR.

LG-01, tratado depois dessa passagem — a decisão do usuário, em 2026-12-28, estendeu o CA-02 às recusas do servidor. O Tomcat repetia em INFO o header malformado, com a chave, ou o trecho do corpo além do tamanho declarado. A correção é a de TC-03, conferida por quem a fez: os três casos falharam antes dela, a suíte passou com 80 testes e, no JAR, seis requisições malformadas não deixaram a chave nem o corpo no log. O de-para acima não cobre essa parte.
