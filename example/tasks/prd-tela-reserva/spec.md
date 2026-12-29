# Spec — Tela de reserva de estoque

- Estado: pronto
- Atualizado em: 2026-12-28
- Caminho leve: mudança full stack aditiva; a tela nova consome `POST /reservations` sem alterar API, contrato, dados ou concorrência, no mesmo repositório e com a mesma equipe. Consumidores conferidos: os testes do módulo e o roteiro do README. Sem ADR: é um piloto local e reversível, sem publicação nem autenticação, e a stack não obriga telas futuras.

## Objetivo e limites

Quem reserva estoque hoje precisa montar a chamada HTTP. A tela recebe a quantidade, envia e mostra a confirmação ou o motivo da recusa. Ficam fora escolha de SKU, consulta de saldo, histórico, autenticação e publicação fora de loopback. Saldo, idempotência e códigos de erro continuam garantidos por [reserva-estoque](../prd-reserva-estoque/prd.md). Em 2026-12-28, o CA-02 passou a nomear os códigos, sem mudar de sentido, porque o contrato ganhou [um quinto](../prd-codigo-midia-nao-suportada/prd.md), que a tela não provoca.

## Critérios de aceitação

- **CA-01** — Dada uma quantidade com saldo, quando a pessoa envia, então a tela mostra a quantidade, o SKU e o código da reserva devolvidos pela API e limpa o campo.
- **CA-02** — Dada uma recusa com `INVALID_REQUEST`, `SKU_NOT_FOUND`, `KEY_REUSED` ou `INSUFFICIENT_STOCK`, quando a resposta chega, então a tela mostra em português o motivo próprio daquele código e mantém a quantidade digitada.
- **CA-03** — Dada uma quantidade que não seja um inteiro de 1 a 2147483647 escrito só com algarismos, quando a pessoa envia, então o campo mostra o erro e recebe o foco, e nenhuma requisição é feita.
- **CA-04** — Dado um envio sem resposta reconhecível (falha de rede, dez segundos sem resposta ou corpo fora do contrato), quando ele termina, então a tela avisa que não sabe se a reserva foi feita, e reenviar a mesma quantidade na mesma página não reserva duas vezes, mesmo depois de outros envios, enquanto a API não reiniciar ([ADR 0001](../../docs/architecture/adr/0001-consistencia-em-memoria.md)). Com o armazenamento da aba disponível, vale também depois de recarregar no mesmo endereço. Se a reserva já existia, a tela diz isso.
- **CA-05** — Dado um envio em andamento, quando a pessoa tenta enviar de novo, então a tela indica que está enviando e não faz outra requisição.
- **CA-06** — Dada a tela em 360 px ou 1280 px de largura, quando é usada só por teclado, então todos os estados cabem sem rolagem lateral nem texto cortado e o foco continua visível.

## Desenho

O contrato é o da [TechSpec de reserva-estoque](../prd-reserva-estoque/techspec.md#contrato) e não muda. Não há OpenAPI, então `frontend/src/api/reservations.ts` escreve os tipos à mão e valida a resposta.

- A tela é um módulo npm em `frontend/`, com React, TypeScript e Vite. O Maven não a constrói, para que a API siga exigindo só Java.
- O navegador fala só com o servidor do Vite, que encaminha `/reservations` à API (`API_URL`, padrão `http://127.0.0.1:8080`). Assim a API não precisa de CORS. Servir a tela pelo JAR fica para quando houver publicação.
- O SKU é fixo em `DEMO-1`, o único do estoque e o único dado que a pessoa não informa; a tela o exibe.
- `unresolvedKeys` guarda na memória uma chave de idempotência por quantidade enquanto o resultado é desconhecido, com cópia em `sessionStorage` para resistir à recarga. Se o navegador negar o armazenamento, a tela segue só com a memória. Só a resposta definitiva daquela quantidade descarta a chave. Uma aba nova começa sem chaves, salvo se for cópia de outra.
- O contrato distingue 201 de 200; a tela usa o 200 para dizer que a reserva já existia, porque depois de uma recarga a pessoa pode não lembrar do envio incerto.
- A mensagem de incerteza pede para não recarregar: é o que vale em qualquer navegador.
- Durante o envio, o botão usa `aria-disabled` em vez de `disabled`, para não perder o foco do teclado.

Premissas: larguras de 360 px e 1280 px, porque o projeto não define outras; prazo de dez segundos para a resposta.

## Verificações

| ID | CA | Cenário e resultado esperado | Implementação incorreta reprovada |
| --- | --- | --- | --- |
| TC-01 | CA-01 | A API devolve 201 com quantidade diferente da digitada, e 200; a tela mostra os dados devolvidos, limpa o campo e envia rota, cabeçalhos e corpo do contrato. | Mostrar o valor digitado, tratar 200 como erro ou enviar a quantidade como texto |
| TC-02 | CA-02 | Cada um dos códigos do CA-02 mostra seu motivo e mantém a quantidade. | Mensagem única para toda recusa |
| TC-03 | CA-03 | Vazio, zero, negativo, decimal, exponencial, espaços, texto e 2147483648 são recusados no campo sem requisição; 1 e 2147483647 são enviados. | Converter com `Number()` sem conferir o formato, aceitando `1e3` |
| TC-04 | CA-04 | Falha de rede, tempo esgotado, 500, código desconhecido e 201 fora do contrato avisam a incerteza e repetem a chave no reenvio; outra quantidade usa outra chave sem descartar a pendente, que também sobrevive a recarregar a página, inclusive durante o envio; a resposta definitiva a descarta. Sem armazenamento da aba, o envio funciona. A espera termina em dez segundos. | Gerar chave a cada envio, guardar só a última, apagar todas ao confirmar uma, nunca descartá-la, depender do armazenamento ou esperar sem prazo |
| TC-05 | CA-05 | Com a resposta pendente, Enter e clique não geram segunda requisição. | Só mudar a aparência do botão |
| MAN-01 | CA-01, CA-02, CA-04 | Em navegador real, com a API real e dez unidades: reservar 6; pedir 5 e ver a recusa; perder a resposta de 3 depois que a API a processou e reenviar; pedir 2 e ver a recusa; reservar 1. Deixar um envio sem resposta e outro com a API parada: a tela avisa a incerteza. | Encaminhamento quebrado, chave trocada no reenvio (3 seria recusado) ou espera sem fim |
| MAN-03 | CA-04 | Em navegador real, com a API real e vinte unidades: perder a resposta de 5, ter 99 recusado e reenviar 5; perder a de 4, recarregar e reenviar 4; pedir 12 e ver a recusa; reservar 11. Repetir com outra API de vinte: 4 perdido, 2 confirmado e 4; 3 com recarga durante o envio e 3; 1 perdido e 1 com a cota da aba cheia; 2 perdido, 9 recusado e 2 com o armazenamento negado. | Guardar só a última chave, guardá-la só em memória ou só no armazenamento: o saldo não fecharia |
| MAN-02 | CA-06 | Em navegador real, percorrer a tela por teclado e medir cada estado em 360 px e 1280 px, incluindo a maior quantidade. | Código da reserva estourando a largura, contorno de foco removido ou foco perdido no envio |

## Entregas

- [x] 1.0 — Tela de reserva em `frontend/`: TC-01, TC-02, TC-03, TC-04, TC-05, MAN-01, MAN-02, MAN-03

## Resultado

### Implementação — 2026-12-23

Código em `33c0201`, no Windows com Node 26.15.0, npm 11.21.3 e Java 21.0.12. O limite do CA-04, garantia só enquanto a API não reiniciar, foi proposto por quem corrigiu, a partir do ADR 0001, e aceito pelo usuário em 2026-12-23.

Em `example/frontend/`, `npm ci`, `npm run lint`, `npm run typecheck` e `npm run build` sem erros; `npm test` com 34 testes, zero falhas. Na raiz, `mvn -f example/pom.xml -B -ntp verify`: `BUILD SUCCESS`, 51 testes, zero falhas.

- TC-01 — PASSOU · `ReservationScreen.test.tsx › tela-reserva/TC-01 — CA-01: confirmação` (2 testes)
- TC-02 — PASSOU · `ReservationScreen.test.tsx › tela-reserva/TC-02 — CA-02: motivo da recusa` (4 testes)
- TC-03 — PASSOU · `ReservationScreen.test.tsx › tela-reserva/TC-03 — CA-03: quantidade inválida` (11 testes)
- TC-04 — PASSOU · `ReservationScreen.test.tsx › tela-reserva/TC-04 — CA-04: resultado desconhecido` (16 testes)
- TC-05 — PASSOU · `ReservationScreen.test.tsx › tela-reserva/TC-05 — CA-05: envio em andamento` (1 teste)
- MAN-01 — PASSOU · Edge 159 sem janela, build em `vite preview` e API real: 201, 409, 201 com resposta perdida, 200, 409 e 201. Sem resposta, aviso em 10,4 s; com a API parada, aviso de incerteza.
- MAN-02 — PASSOU · seis estados em 360 × 640 e 1280 × 800, por teclado, com o texto mais longo, o de reserva já existente. Respostas simuladas na rede nos estados depois do envio.
- MAN-03 — PASSOU · as duas partes fecharam o saldo exato, sem débito repetido. A cota foi enchida de verdade; o acesso negado foi simulado na página com `SecurityError`.

Os TC rodaram em DOM simulado. Os casos de armazenamento negado, valores fora do contrato e status perdido falharam antes da correção. Seis implementações incorretas, em cópias do código, foram reprovadas, entre elas duas que reservavam em dobro e passavam nos testes anteriores.

Não verificado por quem implementou: bloqueio de armazenamento pelas configurações do navegador, leitor de tela, outros navegadores, aparelho físico e outras versões do Node.

### De-para — 2026-12-28

Veredito: **APROVADO COM RESSALVAS**. Verificação independente do código da segunda correção (`33c0201`, sem mudanças em `frontend/` desde então), em cópia sem histórico do Git, relatórios nem esta seção. Os 34 testes do frontend e os 51 da API passaram; MAN-01, MAN-02 e MAN-03 foram refeitos em Edge sem janela, com a API real.

- Critérios conferidos: CA-01 c0e7130e, CA-02 6cf81164, CA-03 0b9863fc, CA-04 1c11a4c1, CA-05 be6df406, CA-06 6a97b2cb; o CA-02 mudou depois só na redação, para nomear os códigos
- CA-01 — PASSOU · TC-01 e MAN-01; `0002` confirma 2 unidades e confirmar após uma recusa remove o alerta.
- CA-02 — PASSOU · TC-02; as quatro recusas em sequência, três delas simuladas na rede, mantêm o texto digitado.
- CA-03 — PASSOU · TC-03; treze entradas fora do plano, como `+5`, `５` e `1_0`, foram recusadas sem requisição.
- CA-04 — PASSOU · TC-04, MAN-01 e MAN-03; também com o corpo interrompido no meio, duas pendências com recarga e o envio original chegando depois do reenvio, sem débito repetido.
- CA-05 — PASSOU · TC-05; Enter repetido, clique e duplo clique geraram uma requisição.
- CA-06 — PASSOU · MAN-02, em onze estados por largura.

Assertividade: 6 de 6 CA declarados aprovados. Falsos aprovados: 0. Fora de escopo: 0. Falsos positivos: 0. O verificador usou 124 mil tokens em 7 minutos.

- **DP-01 — melhoria** (CA-04) — `frontend/src/api/reservations.ts:28-39,59-68`: a tela não confere o par status e código nem o limite da quantidade. Um 500 com `INSUFFICIENT_STOCK` aparece como recusa e descarta a chave; um 201 com `quantity: 99999999999` aparece como confirmação. A API atual não emite essas respostas, e a spec não diz se elas são “corpo fora do contrato”. Tratado em 2026-12-28 por [validar-resposta-da-api](../prd-validar-resposta-da-api/spec.md); este de-para não cobre essa mudança.
- **DP-02 — melhoria** — aberto desde o primeiro review, como M2 (`frontend/src/ReservationScreen.tsx:22-28`): com o campo inválido, o resultado anterior continua na tela. Tratado em 2026-12-28 por [limpar-resultado-anterior](../prd-limpar-resultado-anterior/spec.md), que mantém só o aviso de resultado desconhecido; este de-para não cobre essa mudança.

Não verificado: leitor de tela, zoom de texto, aba duplicada, outros navegadores e aparelho físico.

### Histórico

O texto integral de cada passagem está em `git show <commit>:example/tasks/prd-tela-reserva/spec.md`.

- 2026-12-23 — Implementação: 24 testes e dois roteiros manuais passaram · `e148896`
- 2026-12-23 — Review e QA: reprovados, com CA-03 e CA-04 em falha. Enviar outra quantidade apagava a chave pendente e reservava duas vezes (D1); espaços eram aceitos (V1); a perda da chave na recarga não estava no CA (V2) · `e148896`
- 2026-12-23 — Primeira correção: tratou D1, V1, V2, R1, R2, M1 e M3 e acrescentou MAN-03 · `e148896`
- 2026-12-23 — Review da correção: reprovado. Sem armazenamento a tela travava (D2), corpo fora do contrato virava confirmação (D3) e o CA-04 prometia mais do que a API garante (V3) · `33c0201`
- 2026-12-23 — Segunda correção: tratou D2, D3, V3, V4, R3, M4 e M5; é a implementação vigente · `33c0201`
