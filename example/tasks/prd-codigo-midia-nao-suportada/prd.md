# PRD — Código de erro na resposta 415 da reserva

- Estado: pronto
- Revisão: 4
- Atualizado em: 2026-12-29
- Origem: decisão pendente apontada no de-para de [reserva-estoque](../prd-reserva-estoque/techspec.md#contrato) e pedido do usuário em 2026-12-28 para aplicá-la.
- Caminho completo: `UNSUPPORTED_MEDIA_TYPE` é um valor novo de código de erro no contrato público, o que o [contrato SDD](../../../.agents/rules/spec-driven-development.md#escolha-do-caminho) não considera aditivo.
- Blueprint da funcionalidade — [blueprint.md](blueprint.md).

## Problema e resultado esperado

Quem chama `POST /reservations` identifica o motivo de uma rejeição pelo campo `code`. Quando falta o `Content-Type`, a resposta é 415 sem `code`, e o consumidor precisa tratar esse caso de outra forma. O resultado esperado é que essa resposta traga `code: UNSUPPORTED_MEDIA_TYPE`, no formato das outras rejeições.

## Escopo e exclusões

- Incluído: a resposta 415 quando falta o `Content-Type`.
- Incluído: a resposta 415 quando o `Content-Type` não é aceito (D1), inclusive `multipart` com corpo ilegível, e o log dessa rejeição (D2).
- Fora do escopo: aceitar outros formatos além de JSON, mudar o status 415, dar `code` a outros erros, como rota inexistente ou método não permitido, e mudar a tela de reserva (D3).

## Requisitos

- US-01: Como consumidor da API, quero reconhecer pelo `code` que o tipo de conteúdo foi recusado, para corrigir a chamada sem tratar um formato de erro à parte.
- **RF-01** — Sem `Content-Type`, `POST /reservations` responde 415 com `code: UNSUPPORTED_MEDIA_TYPE`. Origem: pedido.
- **RF-02** — Com um `Content-Type` que a operação não aceita, a resposta é a mesma do RF-01. Origem: D1.
- **RF-03** — A rejeição não altera saldo nem chaves, e as demais respostas previstas no contrato não mudam. Com `Accept` que exclui JSON, elas já saíam fora do contrato e foram corrigidas na [origem](../prd-reserva-estoque/techspec.md#alteração-da-revisão-4). Origem: [CA-04 de reserva-estoque](../prd-reserva-estoque/prd.md#critérios-de-aceitação) e limite do pedido.
- **RF-04** — A rejeição entra no log segundo as regras de [log-rejeicoes](../prd-log-rejeicoes/spec.md#critérios-de-aceitação). Origem: D2.

## Critérios de aceitação

- **CA-01 (RF-01)** — Dada uma solicitação com chave e corpo válidos e sem `Content-Type`, quando ela é enviada, então a resposta é 415 com um corpo JSON que contém só `code`, com o valor `UNSUPPORTED_MEDIA_TYPE`.
- **CA-02 (RF-01)** — Dada uma solicitação sem `Content-Type` e também sem `Idempotency-Key` ou com corpo inválido, quando ela é enviada, então a resposta é a do CA-01, e não 400 `INVALID_REQUEST`.
- **CA-03 (RF-02)** — Dada uma solicitação com chave e corpo válidos e `Content-Type: text/plain`, quando ela é enviada, então a resposta é a do CA-01.
- **CA-04 (RF-03)** — Dado um item com dez unidades e uma solicitação de dez rejeitada com 415, quando ela é reenviada com a mesma chave e `Content-Type: application/json`, então a resposta é 201 com uma reserva de dez unidades.
- **CA-05 (RF-03)** — Dadas solicitações que hoje recebem 201, 200, 400, 404 ou 409 pelo [contrato vigente](../prd-reserva-estoque/techspec.md#contrato), ou 405 por usar `GET` em `/reservations`, quando são enviadas depois da mudança, então status e corpo seguem o comportamento atual.
- **CA-06 (RF-04)** — Dada uma solicitação rejeitada com 415, quando a API responde, então o log ganha exatamente uma linha WARN, com `UNSUPPORTED_MEDIA_TYPE`, e a saída não contém o valor de `Idempotency-Key` nem o conteúdo do corpo.

## Premissas, dependências e pendências

Decisões, adotadas conforme a proposta desta especificação. O usuário pediu em 2026-12-28 que as melhorias pendentes fossem aplicadas, sem detalhar estes pontos:

- **D1 — `Content-Type` presente, mas não aceito.** Incluído. É a mesma regra do endpoint, e o nome do código descreve os dois casos.
- **D2 — Log.** Incluído, para que toda rejeição com `code` apareça no log.
- **D3 — Tela de reserva.** Não muda. Ela sempre envia `application/json`; se recebesse o código novo, avisaria que o resultado é incerto e manteria a chave.

Premissas:

- “Como as outras rejeições” significa corpo só com `code`. Os campos do corpo de erro atual deixam de existir; eles não fazem parte do contrato documentado.
- Os consumidores conhecidos são a tela, os testes e o roteiro do README. O repositório não mostra outros. Se houver algum que leia o corpo atual do 415, o CA-01 precisa ser revisto.

Reconciliado na implementação: a tabela do contrato na [TechSpec de reserva-estoque](../prd-reserva-estoque/techspec.md#contrato) e os CA de [log-rejeicoes](../prd-log-rejeicoes/spec.md#critérios-de-aceitação) e [tela-reserva](../prd-tela-reserva/spec.md#critérios-de-aceitação) que falavam em “quatro códigos do contrato” e agora os nomeiam.

## Alterações desta revisão

Revisão 4: o `multipart` ilegível volta ao escopo e recebe o 415. A API deixou de interpretar esse formato, porque a falha de leitura gravava parte do corpo no log, contra o CA-02 de [log-rejeicoes](../prd-log-rejeicoes/spec.md#critérios-de-aceitação). Critérios não mudaram.

Revisão 3: a exceção do `multipart` ilegível, encontrada no de-para, passa a constar do escopo. Requisitos e critérios não mudaram.

Revisão 2: D1 a D3 decididas; o PRD passa a `pronto`. Requisitos e critérios não mudaram.
