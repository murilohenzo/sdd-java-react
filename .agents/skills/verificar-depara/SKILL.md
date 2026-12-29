---
name: verificar-depara
description: Confere uma entrega implementada em contexto novo, da especificação ao código e do código à especificação, e mede a assertividade da execução por CA. Use ao encerrar uma entrega do caminho completo, em mudança full stack ou em correção feita após reprovação; não substitui o review de código.
---

# Verificar de-para

Quem implementa tende a confirmar o que já concluiu. Nesta passagem, outro agente recebe só a especificação e o código, refaz a ligação nos dois sentidos e o agente principal compara o resultado com o que o autor declarou.

## Quando usar

O [contrato SDD](../../rules/spec-driven-development.md#verificação-independente-da-execução) define quando a passagem é exigida. Fora desses casos, use quando o usuário pedir.

## Procedimento

1. **Feche a parte mecânica.** Execute os testes do projeto e `python scripts/check_traceability.py tasks/prd-<slug> --results <relatórios>`. Corrija os erros antes de delegar, exceto os que só pedem o novo veredito.
2. **Guarde o declarado.** Liste, por CA, o estado que o autor registrou. É o denominador da métrica: não o altere depois da passagem nem o envie ao verificador. Guarde também a linha que `python scripts/check_traceability.py --fingerprints tasks/prd-<slug>` imprime: ela identifica o texto dos CA conferidos.
3. **Prepare a cópia cega** em uma pasta temporária fora do repositório:
   `python scripts/prepare_depara.py <pasta> --base <commit anterior à entrega>`.
   Ela leva o estado atual dos arquivos, sem histórico do Git, relatórios nem resultados. Se houver mudanças de outra entrega desde esse commit, limite o diff com `--path`. Exclua com `--exclude` outros documentos que contem as conclusões, como notas de avaliação. Sem o script, reproduza essas exclusões à mão.
4. **Delegue uma passagem em contexto novo**, sem herdar a conversa, com [o prompt fixo](references/verificador-prompt.md) e sem alterar a redação. Informe só os campos pedidos; não antecipe suspeitas nem o declarado. No Claude Code, use o agente `verificador-depara`. Sem delegação disponível, registre a passagem como `NÃO EXECUTADO`; o autor não a substitui.
5. **Confira a resposta.** Deve haver uma linha por CA e uma por mudança do diff. Se faltar, peça uma única complementação ao mesmo verificador. CA não avaliado conta como `SEM PROVA`.
6. **Confirme os achados** no código ou reproduzindo o cenário. Um achado que não se confirma é falso positivo e fica registrado como tal. Não descarte um achado só porque os testes passam: o CA prevalece.
7. **Registre e decida.** Consolide em uma seção `De-para — <data>` do `qa.md` ou, no caminho leve, de “Resultado”, substituindo as passagens que esta tornou inválidas, com `Veredito: ...`, a linha `- Critérios conferidos: ...` guardada no passo 2, só com os CA avaliados, uma linha `- CA-01 — PASSOU · evidência` por CA, as métricas e os achados. Se houver `DIVERGENTE` ou `NÃO IMPLEMENTADO` confirmado, o veredito é `REPROVADO` e a entrega é reaberta; `SEM PROVA` em CA vigente é `BLOQUEADO`.
8. **Depois de uma correção**, confirme que a mesma causa foi procurada nos outros pontos, como pede [executar-task](../executar-task/SKILL.md), e repita a passagem para os CA afetados com um verificador novo. Quem corrigiu não revalida a própria correção. Se um CA mudar depois da passagem, o checker acusa a entrega que continua concluída. Quando a mudança for só de redação, atualize a linha e registre o motivo.

## Situação de cada CA

| Verificador | Estado registrado |
| --- | --- |
| `CONFIRMADO` — código, teste executado e cenário extra sustentam o CA | `PASSOU` |
| `DIVERGENTE` — o comportamento observado contraria o CA | `FALHOU` |
| `NÃO IMPLEMENTADO` — nenhum código atende o CA | `FALHOU` |
| `SEM PROVA` — não foi possível executar ou observar | `BLOQUEADO` ou `NÃO EXECUTADO`, com a causa |

## Métricas

- **Assertividade** — CA `CONFIRMADO` sobre CA que o autor declarou aprovados, na primeira passagem. Não recalcule após corrigir; registre outra rodada.
- **Falsos aprovados** — CA declarados aprovados que terminaram em outra situação depois da confirmação dos achados.
- **Fora de escopo** — mudanças do diff sem CA, desenho ou tarefa que as justifique.
- **Falsos positivos** — achados do verificador que não se confirmaram.
- Tempo e tokens, quando disponíveis.

Compare entregas só com o mesmo modelo e escopo semelhante. Uma rodada isolada não mede variância.

## Relação com review e QA

O QA reutiliza os CA confirmados nesta passagem se o código não mudou e executa o que faltar, como jornadas em navegador. O review continua responsável por qualidade, segurança e arquitetura.
