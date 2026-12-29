# Spec — Validar a resposta da API na tela

- Estado: pronto
- Atualizado em: 2026-12-28
- Caminho leve: muda só como `frontend/` interpreta respostas que a API atual não emite; API, contrato, dados e ADRs ficam iguais.

## Objetivo e limites

A tela aceita como definitiva uma resposta que o contrato não prevê, como 500 com `INSUFFICIENT_STOCK`, e descarta a chave de reenvio. Se a reserva tiver sido feita, um novo envio reserva de novo. A tela passa a tratar essas respostas como resultado desconhecido. A mudança trata o achado DP-01 de [tela-reserva](../prd-tela-reserva/spec.md) e fixa o que é “corpo fora do contrato” no CA-04 daquela spec, sem alterar os CA dela.

Fica fora comparar o SKU e a quantidade devolvidos com os enviados: a tela mostra o que a API confirmou, como exige o CA-01 de tela-reserva.

## Critérios de aceitação

- **CA-01** — Dada uma resposta de erro cujo status e `code` não formam um par da [tabela do contrato](../prd-reserva-estoque/techspec.md#contrato) usado pela tela (400 `INVALID_REQUEST`, 404 `SKU_NOT_FOUND`, 409 `KEY_REUSED` ou `INSUFFICIENT_STOCK`), quando ela chega, então a tela avisa que não sabe se a reserva foi feita, e reenviar a mesma quantidade repete a chave.
- **CA-02** — Dada uma resposta de sucesso com status diferente de 200 e 201, quantidade fora de 1 a 2147483647, SKU fora do formato do contrato ou código que não seja UUID, quando ela chega, então a tela não mostra confirmação e se comporta como no CA-01.

## Desenho

`api/reservations.ts` troca a lista de códigos por uma tabela de códigos por status, e a validação da reserva usa o formato de SKU e o limite de quantidade do contrato. O limite é o mesmo de `quantity.ts`, que passa a exportá-lo. O 415 com `UNSUPPORTED_MEDIA_TYPE` fica fora da tabela de propósito: a tela sempre envia JSON, então essa resposta indicaria algo alterando a requisição no caminho.

## Verificações

| ID | CA | Cenário e resultado esperado | Implementação incorreta reprovada |
| --- | --- | --- | --- |
| TC-01 | CA-01 | 500 com `INSUFFICIENT_STOCK`, 404 com `KEY_REUSED`, 409 com `SKU_NOT_FOUND`, 409 com `INVALID_REQUEST` e 415 com `UNSUPPORTED_MEDIA_TYPE` avisam a incerteza e repetem a chave no reenvio. | Conferir só o código, ou só o status |
| TC-02 | CA-02 | 202 com corpo válido, quantidade 2147483648, código `abc`, SKU `outro item` e SKU de 41 caracteres não mostram confirmação e repetem a chave no reenvio. | Aceitar qualquer 2xx, quantidade acima de 32 bits ou qualquer texto como código ou SKU |

O código vazio e a quantidade negativa continuam cobertos por TC-04 de tela-reserva; os pares válidos, por TC-01 e TC-02 de lá.

## Entregas

- [x] 1.0 — Validação da resposta em `api/reservations.ts`: TC-01, TC-02

## Resultado

### Implementação — 2026-12-28

Sobre `54eecd6` com as mudanças locais, no Windows com Node 26.15.0. Em `example/frontend/`, `npm run lint`, `npm run typecheck` e `npm run build` sem erros; `npm test` com 49 testes, zero falhas, em DOM simulado. Antes da implementação, oito dos nove casos iniciais falharam; o do 415 já passava, porque o código era desconhecido. O caso do código `abc` veio do de-para e reprova a versão que aceita qualquer texto como código.

- TC-01 — PASSOU · `ReservationScreen.test.tsx › validar-resposta-da-api/TC-01 — CA-01: recusa com status trocado` (5 testes)
- TC-02 — PASSOU · `ReservationScreen.test.tsx › validar-resposta-da-api/TC-02 — CA-02: confirmação fora do contrato` (5 testes)

Review e QA separados não foram feitos.

### De-para — 2026-12-28

Veredito: **APROVADO**. Passagem por outro agente em contexto novo, em cópia sem histórico do Git nem esta seção, antes de o caso do código `abc` ser acrescentado; o código de produção é o mesmo.

- Critérios conferidos: CA-01 e9a41491, CA-02 d23415ad
- CA-01 — PASSOU · TC-01 e 100 pares inválidos de status e código; no Edge, com a API real, uma reserva respondida como 500 `INSUFFICIENT_STOCK` foi reenviada com a mesma chave e não debitou de novo.
- CA-02 — PASSOU · TC-02 e variações de status, quantidade, SKU e código; no Edge, uma confirmação trocada para 202 e depois para SKU inválido manteve a chave, e o saldo final fechou em dez unidades.

Assertividade: 2 de 2 CA. Falsos aprovados: 0. Fora de escopo: 0. Falsos positivos: 0. Um achado, DP-01, melhoria: a spec dizia que o código não UUID já era testado, e a versão que o aceitava passava na suíte. Corrigido com o caso novo em TC-02.

Não verificado: no navegador, as respostas fora do contrato foram simuladas por interceptação, porque a API atual não as emite.
