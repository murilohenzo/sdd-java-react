# Spec — Limpar o resultado anterior na quantidade inválida

- Estado: pronto
- Atualizado em: 2026-12-28
- Caminho leve: muda só o que a tela de `frontend/` mostra; API, contrato, chaves de idempotência, dados e ADRs ficam iguais.

## Objetivo e limites

Quem envia uma quantidade inválida vê o erro do campo ao lado da confirmação ou da recusa do envio anterior e não sabe a qual envio cada mensagem se refere. O resultado anterior passa a sumir nesse caso, exceto o aviso de resultado desconhecido, que orienta como não reservar em dobro. A mudança trata o achado DP-02 de [tela-reserva](../prd-tela-reserva/spec.md), cujos CA continuam valendo sem alteração, inclusive o CA-03 daquela spec, que exige o erro, o foco e nenhuma requisição.

Fica fora: apagar o resultado enquanto a pessoa digita, antes de enviar, e manter o aviso de resultado desconhecido depois que um envio válido recebe outra resposta; nesse caso, a resposta nova continua a substituí-lo.

## Critérios de aceitação

- **CA-01** — Dada a confirmação ou a recusa de um envio anterior na tela, quando a pessoa envia uma quantidade inválida, então esse resultado some, só o erro do campo aparece e o resultado não volta quando ela corrige o texto. A exceção é o CA-03.
- **CA-02** — Dado o aviso de que não se sabe se a reserva foi feita, quando a pessoa envia uma quantidade inválida, então o aviso continua visível junto do erro do campo.
- **CA-03** — Dada uma confirmação na tela, quando a pessoa envia com o campo vazio, como em um clique duplo, então a confirmação e o código da reserva continuam visíveis junto do erro do campo.

## Desenho

O resultado pertence a `useReservation`, então o hook ganha a operação que o descarta e a tela a chama ao recusar o texto. O hook preserva o estado `unknown`, porque só ele sabe que a chave ainda está pendente. Esconder o resultado na renderização enquanto o campo está inválido não serve: o erro sai na primeira tecla e o resultado antigo voltaria. As chaves pendentes não são tocadas.

A tela esvazia o campo ao confirmar. Se a resposta chega entre os dois cliques de um clique duplo, o segundo envia uma quantidade vazia que a pessoa não escolheu. Sem o CA-03, a confirmação sumiria, e quem não a viu poderia reservar de novo. A recusa mantém o campo preenchido, então a exceção vale só para a confirmação.

## Verificações

| ID | CA | Cenário e resultado esperado | Implementação incorreta reprovada |
| --- | --- | --- | --- |
| TC-01 | CA-01 | Depois de uma confirmação e depois de uma recusa, enviar `0` remove o resultado e mostra o erro do campo sem nova requisição; ao digitar um valor válido, o erro sai e o resultado não volta. | Limpar só a confirmação ou só a recusa, ou apenas esconder o resultado enquanto o campo está inválido |
| TC-02 | CA-02 | Depois de uma falha de rede, enviar `0` mantém o aviso com a quantidade incerta junto do erro do campo; reenviar a mesma quantidade repete a chave. | Limpar qualquer resultado ou descartar a chave pendente |
| TC-03 | CA-03 | Depois de uma confirmação, acionar o botão com o campo vazio mantém a confirmação e o código, sem requisição; enviar `0` em seguida a remove. Depois de uma recusa, o campo vazio remove a recusa. | Descartar em todo envio inválido, preservar qualquer resultado com o campo vazio ou nunca mais remover a confirmação |
| MAN-01 | CA-01, CA-02, CA-03 | Em navegador real, com a API real, em 360 px e 1280 px: por teclado, enviar quantidade inválida depois de uma confirmação, de uma recusa e, com a rede interrompida, de um resultado desconhecido; dar clique duplo e Enter duplo em um envio válido. O foco fica no campo, a tela não rola para o lado e o envio duplicado faz uma requisição e mantém o código visível. | Foco perdido, mensagens sem caber juntas na tela estreita ou confirmação apagada pelo segundo clique |

## Entregas

- [x] 1.0 — Descarte do resultado anterior na tela: TC-01, TC-02, TC-03, MAN-01

## Resultado

### Implementação — 2026-12-28

Sobre `829a8e9` com as mudanças locais em `useReservation.ts`, `ReservationScreen.tsx` e `ReservationScreen.test.tsx`, no Windows com Node 26.15.0 e Java 21.0.12. Em `example/frontend/`, `npm run lint`, `npm run typecheck` e `npm run build` sem erros; `npm test` com 39 testes, zero falhas, incluindo os 34 de tela-reserva. Antes de cada mudança, TC-01 e o primeiro teste de TC-03 falharam; TC-02 já passava.

- TC-01 — PASSOU · `ReservationScreen.test.tsx › limpar-resultado-anterior/TC-01 — CA-01: resultado conhecido` (2 testes)
- TC-02 — PASSOU · `ReservationScreen.test.tsx › limpar-resultado-anterior/TC-02 — CA-02: resultado desconhecido` (1 teste)
- TC-03 — PASSOU · `ReservationScreen.test.tsx › limpar-resultado-anterior/TC-03 — CA-03: envio repetido depois da confirmação` (2 testes)
- MAN-01 — PASSOU · Edge 159 sem janela, conduzido por roteiro Playwright fora do repositório, build em `vite preview` e API real com cem unidades, em 360 × 640 e 1280 × 800. Nos envios inválidos, foco no campo com contorno de 3 px, nenhuma rolagem lateral e nenhuma requisição. O clique duplo, com 0, 100 e 250 ms, e o Enter duplo, com 100 ms, geraram uma requisição e mantiveram a confirmação com o código. A falha de rede foi simulada no navegador.

Oito implementações incorretas foram aplicadas temporariamente e reprovadas pelos testes, entre elas descartar sempre, nunca descartar e preservar qualquer resultado com o campo vazio.

Review e QA separados não foram feitos. Não verificado: leitor de tela, outros navegadores e aparelho físico.

### De-para — 2026-12-28

Veredito: **APROVADO**. Segunda passagem, por outro agente em contexto novo, sobre o mesmo código, em cópia sem histórico do Git nem esta seção. Os 39 testes da tela e os 51 da API passaram, e MAN-01 foi refeito no Edge sem janela com a API real.

- Critérios conferidos: CA-01 24dfccc4, CA-02 be186371, CA-03 5437aefc
- CA-01 — PASSOU · TC-01 e MAN-01; também com `-1`, espaço, `abc`, `2147483648` e `1.5`, depois de uma recusa 404 e de um replay 200.
- CA-02 — PASSOU · TC-02 e MAN-01; o aviso resiste a quatro envios inválidos seguidos, e reenviar uma quantidade já processada não reserva de novo.
- CA-03 — PASSOU · TC-03 e MAN-01; 204 envios duplos, com intervalos de 0 a 200 ms, fizeram uma requisição cada e mantiveram o código visível.

Assertividade: 3 de 3 CA declarados aprovados; na primeira passagem, 2 de 2. Falsos aprovados: 0. Fora de escopo: 0. Falsos positivos: 0. As oito implementações incorretas aplicadas pelo verificador foram reprovadas. A única melhoria, um resumo incompleto no README do exemplo, foi corrigida depois da passagem.

Não verificado: leitor de tela, outros navegadores e aparelho físico.

### Histórico

- 2026-12-28 — Implementação: 37 testes e MAN-01 passaram, com CA-01 e CA-02 · sem commit
- 2026-12-28 — De-para: aprovado com ressalva, 2 de 2 CA. Um clique duplo apagava a confirmação da reserva recém-feita (DP-01), porque a spec não previa o campo esvaziado pela própria tela; deu origem ao CA-03 · sem commit
