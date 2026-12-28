---
name: sdd-light-path
description: Regras do caminho leve do SDD, com um único spec.md, registro do resultado vigente e conversão para o caminho completo.
---

# Caminho leve

Complementa o [núcleo do contrato SDD](spec-driven-development.md), que define quando este caminho se aplica.

`tasks/prd-<slug>/spec.md` reúne em um arquivo curto o que o caminho completo distribui. Crie-o com [criar-spec](../skills/criar-spec/SKILL.md). As skills de execução, review, QA e validação valem nele com estas equivalências:

- **Requisito** — o próprio CA, sem RF/RNF. A cadeia é `CA → verificação → entrega → teste → resultado`.
- **Desenho e verificações** — as seções do `spec.md`. Blueprint, mapa de cobertura e `task_<n>.md` não existem neste caminho.
- **Estado da entrega** — só o checkbox. Marque `[x]` com todas as verificações da entrega em `PASSOU` na seção “Resultado”. Depois de um `REPROVADO`, isso não basta: a entrega fica `[ ]` até a [verificação independente](spec-driven-development.md#verificação-independente-da-execução). Uma entrega bloqueada fica desmarcada, com a causa no “Resultado”.
- **Review e QA** — o veredito e as evidências entram em “Resultado”. Crie `codereview.md`, `qa.md` ou `spec-review.md` somente quando um relatório separado for pedido.

## Resultado vigente

“Resultado” descreve o estado atual, não a sequência de passagens. Quem retoma a entrega deve encontrar ali o que vale e o que falta.

- Use no máximo uma subseção por etapa, com data: implementação, review, QA e de-para. Registre `Veredito: ...` e o aceite de cada CA em linha própria, como `- CA-01 — PASSOU · evidência`. Vale o último na ordem do arquivo; mantenha a implementação primeiro e as passagens independentes depois, por data. Uma passagem `NÃO EXECUTADO` traz a causa e o próximo passo, sem linha de veredito.
- Uma passagem nova substitui a anterior da mesma etapa. Um review, QA ou de-para também substitui as passagens independentes que tornou inválidas, sem reescrever o registro da implementação. Quem corrige não remove a reprovação: ela só vai para o histórico quando uma passagem independente posterior a substituir. Leve adiante os achados abertos, as decisões do usuário e o que continua sem verificação.
- Resuma cada passagem substituída em uma linha de `### Histórico`, a última subseção: data, etapa, desfecho, achados que mudaram o código e um commit que contenha o texto integral. Não repita ali linhas `Veredito:` nem o aceite por CA.
- Só remova um `REPROVADO` que já esteja em um commit; sem commit, mantenha-o e abra “Resultado” dizendo qual é o vigente. Outra passagem pode ser resumida antes do commit, com `sem commit` no lugar do hash.

## Mudança de caminho e evolução

Se um gatilho surgir em um `spec.md` com entrega aberta, interrompa a parte afetada e converta o `spec.md` em PRD, blueprint, TechSpec e tarefas, preservando os IDs de CA e verificação e os resultados ainda válidos. Acrescente a origem RF/RNF de cada CA e remova o `spec.md`; os dois caminhos não convivem na mesma pasta.

Concluída a mudança, os CA continuam descrevendo o comportamento vigente. Uma mudança posterior escolhe seu próprio caminho e, se alterar um desses CA, atualiza o CA e a verificação na origem, com o motivo. Não converta um `spec.md` concluído: se a mudança nova tiver gatilho, crie ou revise o PRD dela e vincule o CA alterado.
