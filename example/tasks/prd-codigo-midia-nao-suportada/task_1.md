# Tarefa 1.0 — Código no 415

- Estado: concluida
- Dependências: nenhuma.
- Base: [PRD revisão 3](prd.md) e [TechSpec revisão 2](techspec.md).
- Critérios: CA-01 a CA-06.

## Subtarefas

- [x] Reproduzir a resposta e o log atuais do 415.
- [x] Escrever TC-01 a TC-04 e confirmar a falha.
- [x] Traduzir a recusa no adaptador HTTP.
- [x] Tornar a resposta independente do `Accept` (DP-01), com TC-05.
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

O aceite por CA e as passagens independentes estão no [QA](qa.md); a revisão, em [codereview.md](codereview.md).
