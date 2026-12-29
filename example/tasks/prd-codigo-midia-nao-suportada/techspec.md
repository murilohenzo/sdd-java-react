# TechSpec — Código de erro na resposta 415 da reserva

- Estado: pronto
- Revisão: 3
- Atualizado em: 2026-12-29
- Origem: [PRD revisão 4](prd.md), [blueprint](blueprint.md) e [ADR 0002](../../docs/architecture/adr/0002-ports-and-adapters.md).

## Desenho

A mudança fica em `adapters/inbound/http`. Domínio, caso de uso, portas e tela não mudam.

- `UnsupportedMediaTypeErrors`, um `@RestControllerAdvice` novo, traduz `HttpMediaTypeNotSupportedException`. O Spring recusa o tipo antes de escolher o controller, por isso `ReservationHttpErrors`, limitado a `ReservationController`, não recebe esse erro. O advice novo não tem limite de controller, mas trata só essa exceção; 404 e 405 seguem no tratamento padrão.
- `ReservationHttpErrors#reject` passa a ser usado pelos dois, com os headers da exceção como parâmetro. Assim o formato do corpo e a linha de log têm uma só origem, e o header `Accept: application/json` da resposta atual é mantido.
- A resposta fixa `Content-Type: application/json` em `reject`, para todas as rejeições. Sem isso, um header `Accept` que exclui JSON faz o Spring descartar o corpo e voltar ao tratamento padrão, que registra o tipo recebido.
- `application.properties` desliga a leitura de `multipart` do Spring. Ligada, ela interpreta o corpo antes de o tipo ser recusado, e uma falha vira 500.

Alternativa descartada: remover `consumes` do controller faria o erro chegar ao advice existente, mas a API passaria a aceitar tipos derivados, como `application/vnd.stock+json`, que hoje recusa.

## Contrato

| Situação | HTTP | Corpo |
| --- | --- | --- |
| `Content-Type` ausente, malformado ou diferente de `application/json` | 415 | `code: UNSUPPORTED_MEDIA_TYPE` |

A resposta é a mesma com qualquer `Accept`. Um parâmetro incompleto em `application/json` é ignorado pelo Spring, e a requisição segue aceita.

A recusa do tipo vem antes da validação da chave e do corpo. O valor recebido em `Content-Type` não vai para a resposta nem para o log. A tela não provoca esse caso: para ela, 415 é resposta fora do contrato, conforme [validar-resposta-da-api](../prd-validar-resposta-da-api/spec.md).

## Verificações

Os casos são executados com `mvn -f example/pom.xml -B -ntp verify`, por HTTP em porta aleatória, com um cliente que não acrescenta `Content-Type`.

| ID | CA | Cenário e resultado esperado | Implementação incorreta reprovada |
| --- | --- | --- | --- |
| TC-01 | CA-01, CA-02, CA-03 | Sem tipo, com requisição válida, sem chave ou com corpo quebrado; com `text/plain`, tipo derivado de JSON e tipo malformado: 415, corpo só com `code` e header `Accept`. | Tratar o erro no advice limitado ao controller, remover `consumes` ou validar a chave antes do tipo |
| TC-02 | CA-04 | Dez unidades recusadas com 415 e reenviadas com a mesma chave e tipo correto: 201 com dez. | Debitar ou gravar a chave antes de recusar |
| TC-03 | CA-05 | `GET /reservations` responde 405 e outra rota responde 404, ambos sem `code`; entrada inválida continua 400 `INVALID_REQUEST`. Os casos TC-01 a TC-04 de reserva-estoque cobrem 201, 200, 404 e 409. | Tratar toda exceção do Spring no advice sem limite de controller |
| TC-04 | CA-06 | Sem tipo, com tipo desconhecido e com tipo malformado, com marcadores no tipo, na chave e no corpo: uma linha WARN com o código e nenhum marcador na saída. | Registrar a mensagem da exceção, que repete o tipo recebido |
| TC-05 | CA-01, CA-06 | Tipo não aceito com `Accept` de texto, HTML, XML ou malformado: a mesma resposta em JSON, uma linha WARN e nenhum marcador na saída. | Deixar o corpo do erro passar pela negociação de conteúdo |
| TC-06 | CA-03, CA-06 | `multipart` com e sem `boundary` e corpo com charset desconhecido, nome de arquivo inválido ou truncado: a mesma resposta e uma linha WARN com o código por requisição. | Manter ligada a leitura de `multipart` |

O isolamento dos adaptadores continua coberto por ARQ-01 de reserva-estoque.

## Alterações desta revisão

Revisão 3: `multipart` ilegível recebe o mesmo 415, com TC-06, a partir de um achado no de-para de [log-rejeicoes](../prd-log-rejeicoes/spec.md).

Revisão 2: resposta independente do `Accept` e TC-05, a partir do achado DP-01 do [de-para](qa.md).
