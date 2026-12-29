# Spec — Log das rejeições de reserva

- Estado: pronto
- Atualizado em: 2026-12-29
- Caminho leve: só o adaptador HTTP muda; contrato, saldo, concorrência e decisões arquiteturais ficam iguais, e nenhum dado do cliente vai para o log.

## Objetivo e limites

Quem opera a API não sabe por que uma reserva foi rejeitada sem reproduzir a chamada. A API passa a registrar o código de cada rejeição. Métricas, tracing e log de sucesso ficam fora. Esta spec não define respostas HTTP: elas são de [reserva-estoque](../prd-reserva-estoque/techspec.md#contrato) e de [codigo-midia-nao-suportada](../prd-codigo-midia-nao-suportada/techspec.md#contrato), onde estão especificadas as que mudaram em 2026-12-29. Em 2026-12-28, o CA-01 passou a nomear os códigos, sem mudar de sentido, porque o contrato ganhou um quinto, verificado em [codigo-midia-nao-suportada](../prd-codigo-midia-nao-suportada/prd.md). Na mesma data, por decisão do usuário, o CA-02 foi ampliado às recusas do servidor, que expunham a chave.

## Critérios de aceitação

- **CA-01** — Dada uma solicitação rejeitada com `INVALID_REQUEST`, `SKU_NOT_FOUND`, `KEY_REUSED` ou `INSUFFICIENT_STOCK`, quando a API responde, então o log ganha exatamente uma linha WARN, com o mesmo `code` da resposta.
- **CA-02** — Dada uma solicitação rejeitada pela API ou pelo servidor antes de chegar a ela, com a configuração de log padrão, o valor de `Idempotency-Key` e o conteúdo do corpo recebido não aparecem na saída.

## Desenho

Registrar em `ReservationHttpErrors`, que traduz as rejeições do CA-01. O núcleo continua sem dependência de log. A regra ARQ-01 do adaptador HTTP passa a permitir `org.slf4j`; a direção das dependências do [ADR 0002](../../docs/architecture/adr/0002-ports-and-adapters.md) não muda.

O Tomcat recusa requisições malformadas antes da aplicação e cita o trecho recebido em INFO. `application.properties` sobe só esse logger, `Http11Processor`, para `warn`. A contrapartida é não ver essas recusas no log padrão; para diagnosticar, reative o nível por configuração, sabendo que ele expõe a chave.

O Spring lê corpos `multipart` e, em `PUT`, `PATCH` e `DELETE`, formulários antes de escolher o controller, e o erro de leitura cita o trecho recebido. A API só aceita JSON, então `application.properties` desliga os dois. O `UnreadableBodyFilter`, descrito em [reserva-estoque](../prd-reserva-estoque/techspec.md#contexto-e-componentes), mantém o `code` da resposta igual ao do log quando a conexão interrompe o corpo.

## Verificações

| ID | CA | Cenário e resultado esperado | Implementação incorreta reprovada |
| --- | --- | --- | --- |
| TC-01 | CA-01 | Provocar cada um dos códigos do CA-01, incluindo JSON malformado, e encontrar uma única linha WARN com o `code` da resposta. | Registrar só as rejeições de domínio ou registrar duas vezes |
| TC-02 | CA-01, CA-02 | Rejeitar por domínio, por formato e por JSON malformado com marcadores na chave e no corpo e não encontrar nenhum deles na saída; repetir a entrada inválida com `Accept` que exclui JSON. | Registrar a requisição ou a mensagem da exceção de leitura do JSON, inclusive pelo tratamento padrão do Spring |
| TC-03 | CA-02 | Enviar ao servidor em execução um header de chave com caractere de controle, um header sem dois-pontos e um corpo maior que o declarado: resposta 400 do servidor e nenhum marcador na saída. | Manter o nível INFO do log de protocolo do Tomcat |
| TC-04 | CA-01, CA-02 | Interromper a conexão no meio do corpo, truncado, em blocos ou com o cliente parado: uma única linha WARN, com o mesmo `code` da resposta, sem dados da requisição. | Deixar o Tomcat trocar a resposta da API pela página de erro dele |
| TC-05 | CA-02 | Enviar `multipart` ilegível e formulário com codificação inválida, em `POST`, `PUT`, `PATCH` e `DELETE`: resposta 415 ou 405, nenhum marcador e nenhuma linha ERROR na saída. | Manter ligada a leitura de `multipart` ou de formulário do Spring |

Entradas fora dos CA: `Accept`, em TC-02; requisição malformada, em TC-03; corpo interrompido, em TC-04; corpo de outro formato, em TC-05. Bytes enviados além do `Content-Length` são, pelo protocolo, outra requisição: se formarem uma linha de requisição válida, o nome do método aparece no log do Spring, e isso fica fora do CA-02. Cookies e query string também ficam fora: a API não os usa, e o CA-02 trata da chave e do corpo.

## Entregas

- [x] 1.0 — Log no adaptador HTTP: TC-01, TC-02, TC-03, TC-04, TC-05

## Resultado

`mvn -B -ntp verify` em `example/`, Java 21.0.12, em 2026-12-17: `BUILD SUCCESS`, 46 testes, zero falhas. Os 12 casos novos falharam antes da implementação.

- TC-01 — PASSOU · `ReservationRejectionLogTest#logsDomainRejectionOnce` e `#logsInvalidRequestOnce`
- TC-02 — PASSOU · `ReservationRejectionLogTest#domainRejectionKeepsTheRequestOutOfTheLog` e `#invalidRequestStaysOutOfTheLog`
- TC-03 — PASSOU · `ServerRejectionLogTest#malformedRequestStaysOutOfTheLog` (3 casos), em 2026-12-28
- TC-04 — PASSOU · `UnreadableBodyTest#unreadableBodyIsLoggedOnce` (6 casos), em 2026-12-29
- TC-05 — PASSOU · `UnusedBodyParsersTest#bodyStaysOutOfTheLog` (6 casos), em 2026-12-29

As implementações incorretas da tabela foram aplicadas temporariamente e reprovadas, inclusive a que registra a chave. Review independente e execução do JAR não foram feitos.

Correção de 2026-12-28: com `Accept: text/plain`, o Spring descartava a resposta e registrava mais duas linhas, uma delas com parte do corpo, contra CA-01 e CA-02. `ReservationHttpErrors#reject` passou a fixar o formato JSON. O caso novo de TC-02, `ReservationRejectionLogTest#acceptHeaderDoesNotChangeTheLog`, falhou antes e passou depois; `mvn -o -f example/pom.xml -B -ntp verify` na raiz terminou com 77 testes, zero falhas.

Ampliação de 2026-12-28: por decisão do usuário, o CA-02 passou a cobrir as recusas do servidor. O Tomcat repetia em INFO o header malformado, com a chave, ou o trecho do corpo além do tamanho declarado; TC-03 falhava antes da correção. O CA mudou sem a verificação independente, feita só em 2026-12-29.

Correções de 2026-12-29: TC-04 e TC-05 falharam antes e passam agora, com 101 testes no total e zero falhas. O veredito vigente é o da última passagem.

### De-para — 2026-12-29, primeira passagem

Veredito: **REPROVADO**. Agente em contexto novo, sobre a ampliação e TC-04, junto com reserva-estoque e codigo-midia-nao-suportada: 13 de 14 CA confirmados, 1 falso aprovado, nada fora de escopo, nenhum falso positivo.

- CA-01 — PASSOU · uma linha por rejeição, também com a conexão abortada no meio do corpo.
- CA-02 — FALHOU · **DP-01, bloqueador:** `multipart` com charset ou nome de arquivo inválido respondia 500 e gravava parte do corpo no log. **DP-02, melhoria:** formulário inválido em `PUT` gravava dois caracteres. Corrigidos, com TC-05.

### De-para — 2026-12-29, passagem vigente

Veredito: **APROVADO**, por outro agente em contexto novo, depois da correção.

- Critérios conferidos: CA-01 047dbfd9, CA-02 8aaea74f
- CA-01 — PASSOU · TC-01, TC-02 e TC-04; 96 corpos truncados intercalados com reservas válidas geraram uma linha cada.
- CA-02 — PASSOU · TC-02 a TC-05; chaves, headers, métodos e corpos malformados fora do plano não deixaram marcador na saída.

As duas melhorias dessa passagem eram de texto e foram aplicadas: o limite dos bytes além do `Content-Length` e a origem das respostas que mudaram.

### Histórico

- 2026-12-28 — De-para: aprovado, 2 de 2 CA, antes da ampliação do CA-02 · `8e381c9`
