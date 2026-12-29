# Tarefa 1.0 — API de reserva e replay

- Estado — concluida.
- Dependências — nenhuma.
- Base — [PRD revisão 2](prd.md) e [TechSpec revisão 2](techspec.md).
- Critérios — CA-01, CA-02, CA-03, CA-04 e CA-06.

## Entrega e conclusão

- [x] Criar o módulo Maven e a borda HTTP com o contrato descrito.
- [x] Implementar saldo e confirmações como uma operação atômica no serviço.
- [x] Executar TC-01 a TC-04 e TU-01/TU-02 conforme a TechSpec.
- [x] Executar MAN-01 com o JAR empacotado.

## Execução

Na revisão 2, TC-01 a TC-04 e TU-01/TU-02 passaram em `mvn -B -ntp verify` com diretório `example/`. MAN-01 passou em duas inicializações sucessivas do JAR. A [tarefa 3.0](task_3.md) revalidou o contrato e transferiu o acesso exclusivo ao adaptador em memória. Consulte os [resultados vigentes](qa.md#aceite-verificado).

Em 2026-12-28, as respostas passaram a ser JSON com qualquer `Accept`, conforme a TechSpec 4. TC-05 passou em `ReservationAcceptHeaderTest` (6 casos, todos reprovados antes da correção) e TC-02 ganhou dois casos de tamanho.

Em 2026-12-29, o corpo que a conexão não entrega inteiro passou a receber 400 `INVALID_REQUEST`, conforme a TechSpec 5. TC-06 passou em `UnreadableBodyTest#unreadableBodyIsInvalidRequest` (6 casos, todos reprovados antes da correção).
