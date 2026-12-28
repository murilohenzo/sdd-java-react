# QA — Código de erro na resposta 415 da reserva

- Data: 2026-12-28
- Código/configuração/ambiente: `54eecd6` com as mudanças locais; Windows, Java 21.0.12, Maven 3.9.16; JAR empacotado em porta local
- Specs de referência: [PRD revisão 3](prd.md), [TechSpec revisão 2](techspec.md) e [tarefas revisão 2](tasks.md)

## De-para — primeira passagem, 2026-12-28

Veredito: REPROVADO. Agente em contexto novo, em cópia sem histórico nem resultados.

- Assertividade: 2 de 6 CA declarados aprovados. Falsos aprovados: 4 (CA-01, CA-02, CA-03 e CA-06), todos pela mesma causa. Fora de escopo: 0. Falsos positivos: 0.
- **DP-01, bloqueador** — com `Accept` que exclui JSON, a resposta saía sem o `code` e o log ganhava três linhas, uma delas com o tipo recebido. Os testes e o QA do autor só tinham usado `Accept` compatível. Corrigido, com TC-05.
- **DP-02, melhoria** — `multipart` sem `boundary` responde 500 antes de a operação ser escolhida. Já era assim; passou a constar do escopo do PRD.
- **DP-03, melhoria** — textos de tela-reserva e log-rejeicoes ainda falavam de todos os códigos do contrato. Corrigidos.

## De-para — passagem vigente, 2026-12-28

Veredito: APROVADO. Uma segunda passagem confirmou os seis CA depois da correção de DP-01 e mostrou que as outras rejeições tinham o mesmo defeito. A correção foi para o ponto comum, e uma terceira passagem, por outro agente, conferiu esta funcionalidade e os CA afetados de [reserva-estoque](../prd-reserva-estoque/qa.md) e [log-rejeicoes](../prd-log-rejeicoes/spec.md).

- CA-01 — PASSOU · TC-01 e TC-05; também com header vazio, corpo `chunked` e HTTP/1.0.
- CA-02 — PASSOU · TC-01; também sem corpo, com chave inválida e com SKU desconhecido.
- CA-03 — PASSOU · TC-01; também com formulário, curingas, lista de tipos e `problem+json`.
- CA-04 — PASSOU · TC-02; 30 recusas em paralelo com 20 reservas de uma unidade não debitaram a mais.
- CA-05 — PASSOU · TC-03 e os casos HTTP de reserva-estoque; respostas comparadas com a versão anterior.
- CA-06 — PASSOU · TC-04 e TC-05; 30 recusas em paralelo geraram 30 linhas, sem dados da requisição.

Fora de escopo: 0. Falsos positivos: 0. As melhorias da terceira passagem foram aplicadas depois dela: o teste do log ignora maiúsculas, porque o Spring converte o tipo para minúsculas, e dois textos das specs ficaram mais precisos. O código de produção não mudou.

## Fechamento da rastreabilidade

RF-01 a RF-04 têm CA aprovados, a tarefa 1.0 está concluída e a revisão do contrato foi reconciliada na origem.

## Recursos e limitações

Os processos iniciados foram encerrados. O 413 por tamanho do `multipart` foi observado na segunda passagem e não tem teste automatizado.
