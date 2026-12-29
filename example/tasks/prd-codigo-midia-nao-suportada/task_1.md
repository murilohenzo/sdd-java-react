# Tarefa 1.0 — Código no 415

- Estado: concluida
- Dependências: nenhuma.
- Base: [PRD revisão 4](prd.md) e [TechSpec revisão 3](techspec.md).
- Critérios: CA-01 a CA-06.

## Subtarefas

- [x] Reproduzir a resposta e o log atuais do 415.
- [x] Escrever TC-01 a TC-04 e confirmar a falha.
- [x] Traduzir a recusa no adaptador HTTP.
- [x] Tornar a resposta independente do `Accept` (DP-01), com TC-05.
- [x] Desligar a leitura de `multipart`, com TC-06.
- [x] Reconciliar o contrato e os CA que citavam os quatro códigos.

## Execução

Em 2026-12-28, sobre `54eecd6` com as mudanças locais, no Windows com Java 21.0.12 e Maven 3.9.16.

- Antes da implementação, 10 dos 11 casos de `UnsupportedMediaTypeTest` falharam; TC-03 já passava, porque protege o que não muda.
- Depois da correção de DP-01, `mvn -o -f example/pom.xml -B -ntp verify` na raiz: `BUILD SUCCESS`, 77 testes, zero falhas, incluindo ARQ-01. Os quatro casos de TC-05 falharam antes da correção.
- TC-01 — PASSOU · `UnsupportedMediaTypeTest#answersOnlyTheCode` (6 casos)
- TC-02 — PASSOU · `UnsupportedMediaTypeTest#keepsStockAndKeyAvailable`
- TC-03 — PASSOU · `UnsupportedMediaTypeTest#leavesOtherErrorsUnchanged`
- TC-04 — PASSOU · `UnsupportedMediaTypeTest#logsTheCodeOnce` (3 casos)
- TC-05 — PASSOU · `UnsupportedMediaTypeTest#ignoresTheAcceptHeader` (4 casos)
- TC-06 — PASSOU · `UnusedBodyParsersTest#unreadableMultipartIsUnsupported` (3 casos), em 2026-12-29, com 101 testes no total; os três falharam antes de desligar a leitura de `multipart`

O aceite por CA e as passagens independentes estão no [QA](qa.md); a revisão, em [codereview.md](codereview.md).
