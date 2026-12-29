# QA — Reserva de estoque

- Data — 2026-11-20, com revalidações até 2026-12-29.
- Base — implementação da tarefa 3.0 em `example/`, Java 21.0.12, Maven 3.9.16 e Spring Boot 3.5.10.
- Referências — [PRD 2](prd.md), [TechSpec 5](techspec.md), [plano 5](tasks.md), [ADR 0001](../../docs/architecture/adr/0001-consistencia-em-memoria.md) e [ADR 0002](../../docs/architecture/adr/0002-ports-and-adapters.md).
- Veredito — **APROVADO**.

## Aceite verificado

Comando da suíte — `mvn -B -ntp -o verify` no diretório `example/`. Maven concluiu com `BUILD SUCCESS` e 32 testes, zero falhas, erros ou skips. O Surefire registrou nove casos no [caso de uso e adaptador em memória](../../src/test/java/br/example/reservation/ReserveStockServiceTest.java), dezesseis no [slice MVC](../../src/test/java/br/example/reservation/adapters/inbound/http/ReservationValidationTest.java), uma jornada [HTTP em porta aleatória](../../src/test/java/br/example/reservation/ReservationHttpTest.java) e seis regras [ArchUnit](../../src/test/java/br/example/reservation/ArchitectureRulesTest.java). Os relatórios são gerados em `example/target/surefire-reports/`.

| Requisito e aceite | Verificação → tarefa | Resultado observado |
| --- | --- | --- |
| RF-01 / CA-01 | TC-01, TU-01 → 1.0 | **PASSOU** · 201 com UUID e seis unidades. A rejeição de cinco seguida da confirmação de quatro prova o saldo exato. |
| RF-02 / CA-02 | TC-01, TU-01 → 1.0 | **PASSOU** · 200 devolveu a confirmação original. A fixture de replay manteve o saldo em quatro. |
| RF-02 / CA-03 | TC-01, TU-01 → 1.0 | **PASSOU** · mudanças isoladas de SKU e quantidade retornaram 409 `KEY_REUSED`. Replay posterior manteve a reserva, e o saldo continuou em quatro. |
| RF-03 / CA-04 | TC-02, TC-03, TC-04, TU-02 → 1.0 | **PASSOU** · 400 `INVALID_REQUEST` sem chamar a porta de entrada, 404 `SKU_NOT_FOUND` e 409 `INSUFFICIENT_STOCK`. Cada rejeição de domínio preservou as dez unidades em fixture própria. |
| RNF-01 / CA-05 | TU-04, TU-05 → 2.0 | **PASSOU** · duas chaves disputando seis unidades geraram uma confirmação e uma rejeição. Com a mesma chave houve uma confirmação e um replay idêntico. Ambas as disputas deixaram quatro unidades. |
| RNF-02 / CA-06 | MAN-01 → 1.0 | **PASSOU** · escuta em loopback nas duas inicializações. A mesma chave confirmou dez unidades novamente com novo UUID após reiniciar. |

## MAN-01 — Escuta local e reinício

1. Em `example/`, inicie `java -jar target/stock-reservation-0.1.0-SNAPSHOT.jar --server.port=0`. Anote a porta e o PID exibidos no log. Use `netstat -ano -p tcp` para conferir o endereço local associado a esse PID e porta.
2. Envie `POST /reservations` em `127.0.0.1`, com `Idempotency-Key: restart-proof` e `{"sku":"DEMO-1","quantity":10}`. Espere 201. Repita para obter 200 com o mesmo corpo. Peça uma unidade com outra chave e espere 409 `INSUFFICIENT_STOCK`.
3. Encerre a aplicação, inicie novamente e repita as chamadas. Espere a mesma sequência de status e um novo identificador de confirmação.

Execução observada — o PID 28736 escutou em `127.0.0.1:53852` e retornou 201/200/409, com id `9d7740d6-ec59-4261-9774-3205c852884f`. Após encerrar, o PID 28832 escutou em `127.0.0.1:53856` e retornou 201/200/409, com id `c04b8266-b2e0-4d1d-a29f-c6875e2eea9e`. Os dois processos eram da verificação e foram encerrados. SHA-256 do JAR usado — `ff8ab4f2c451c1cdffe3f621cfbeff7a6669b609de4891bae9fae08e50807a96`.

## Verificação arquitetural

ARQ-01 passou na [tarefa 3.0](task_3.md). O teste negativo isolado compilou em `target/classes` uma classe temporária de domínio anotada com `@Service` e confirmou a falha esperada em `ArchitectureRulesTest`. Após a remoção da sonda, o build passou e empacotou o JAR validado em MAN-01.

## Fechamento

Todos os seis CA do PRD 2 foram revalidados no desenho hexagonal da TechSpec 3. A suíte e o JAR usaram portas locais dinâmicas. O [review de código](codereview.md) aprovou também as fronteiras e a separação das responsabilidades. Os achados [Elephant-Goldfish](spec-review.md) do piloto inicial continuam cobertos no aceite.

## Revalidação de 2026-12-17

Mudança avaliada — os testes passaram a citar os IDs das verificações em `@DisplayName`, e a jornada HTTP foi dividida em um teste por caso: `ReservationHttpTest#confirmsReplaysAndRejectsKeyReuseOverHttp` (TC-01), `#unknownSkuIsNotFound` (TC-03) e `#quantityAboveStockIsRejected` (TC-04). TC-03 e TC-04 não alteram o saldo, então TC-01 continua partindo de dez unidades em qualquer ordem. O código de produção não mudou.

- `mvn -B -ntp verify` em `example/`, Java 21.0.13 — **PASSOU** · `BUILD SUCCESS`, 34 testes, zero falhas, erros ou skips: 9 no caso de uso, 3 HTTP, 16 no slice MVC e 6 regras ArchUnit.
- `python scripts/check_traceability.py` na raiz — **PASSOU** · zero erros; um aviso porque o [relatório do piloto](spec-review.md) usa o formato anterior, sem matriz por CA.
- MAN-01 — **NÃO EXECUTADO** nesta revalidação; o resultado acima continua válido porque o código de produção e o empacotamento não mudaram.

Na mesma data, os testes passaram a citar `reserva-estoque/<ID>`, para não servirem de evidência a outra funcionalidade do módulo. Só os nomes de exibição mudaram; `mvn -B -ntp verify` com Java 21.0.12 repetiu `BUILD SUCCESS` com 34 testes, e o checker manteve zero erros e um aviso.

O veredito **APROVADO** se mantém para o PRD 2 e a TechSpec 3.

## Revalidação de 2026-12-28

Mudança avaliada — a TechSpec 4 acrescenta a resposta 415, entregue em [codigo-midia-nao-suportada](../prd-codigo-midia-nao-suportada/prd.md), e fixa JSON em todas as respostas. Os CA deste PRD não mudaram.

Defeito encontrado e corrigido — com `Accept` que exclui JSON, a API debitava o estoque e respondia 406 sem o identificador, ou rejeitava sem o `code`, contra CA-01, CA-02 e CA-04. As validações anteriores não variavam esse header. TC-05 falhava antes da correção e passa agora.

- `mvn -o -f example/pom.xml -B -ntp verify` na raiz, Java 21.0.12 — **PASSOU** · `BUILD SUCCESS`, 77 testes, zero falhas ou skips, incluindo TC-01 a TC-05, TU-01, TU-02, TU-04, TU-05 e ARQ-01.
- MAN-01 — **PASSOU** · com o JAR empacotado, os PIDs 22204 e 18052 escutaram só em `127.0.0.1`. Cada um retornou 201/200/409, com ids diferentes: `89dc36b2-d2a9-4948-b7b3-ed2a89f0a7b8` e `5e0d522f-b77c-409d-bbd0-560002158354`. Os dois foram encerrados. SHA-256 do JAR — `8563be04a7f56066fc2d1ed616aa1cad129f8b374e74abbddb111cde50fe1896`.
- De-para, por outro agente em contexto novo — CA-01 a CA-04 **confirmados** depois da correção, sem achado bloqueador. CA-05 e CA-06 ficaram fora dessa passagem e se apoiam nos testes e no MAN-01 acima.

Veredito — **APROVADO** para o PRD 2 e a TechSpec 4.

## Revalidação de 2026-12-29

Defeito encontrado e corrigido — quando a conexão não entregava o corpo inteiro, o Tomcat trocava a resposta da API pela página de erro dele, 400 ou 408 sem `code`, contra o contrato. TC-06 falhava antes da correção. Os CA não mudaram.

- `mvn -o -f example/pom.xml -B -ntp verify` na raiz, Java 21.0.12 — **PASSOU** · `BUILD SUCCESS`, 101 testes, zero falhas ou skips.
- MAN-01 — **PASSOU** · os PIDs 27928 e 21648 escutaram só em `127.0.0.1:18501`. Cada um retornou 201/200/409, com ids diferentes: `37dd56d6-0253-4e41-b8b4-b8194b10e741` e `5e4d226e-e58d-4b92-978b-95742989ec8b`. Os dois foram encerrados. SHA-256 do JAR — `28c7674e076b63b8c79b0176100e3d2d3a9e9c6b6d43031f4b3fe657bbfd46a8`.

### De-para — 2026-12-29

Veredito: **APROVADO**. Um agente em contexto novo confirmou os seis CA. Depois dele, só duas propriedades de leitura de corpo do Spring mudaram, e outro agente conferiu de novo o CA-04, o único que elas poderiam afetar.

- Critérios conferidos: CA-01 89153e44, CA-02 4a4d24c3, CA-03 6fcabf47, CA-04 b82fbc40, CA-05 b80dba23, CA-06 991d654a
- CA-01 — PASSOU · TC-01, TC-05 e TU-01; depois de seis unidades, cinco são recusadas e quatro confirmadas.
- CA-02 — PASSOU · TC-01, TC-05 e TU-01; replays intercalados de duas chaves mantiveram os ids.
- CA-03 — PASSOU · TC-01 e TU-01; a chave recusada por saldo continua livre para outra quantidade.
- CA-04 — PASSOU · TC-02 a TC-06 e TU-02; depois de todas as recusas, reservar dez unidades respondeu 201.
- CA-05 — PASSOU · TU-04 e TU-05; 24 requisições HTTP simultâneas deixaram exatamente quatro unidades.
- CA-06 — PASSOU · MAN-01, refeito também pelo agente.

Assertividade: 6 de 6 CA declarados aprovados. Fora de escopo: 0. Falsos positivos: 0.
