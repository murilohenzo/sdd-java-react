---
name: sdd-full-path
description: Regras do caminho completo do SDD, com responsabilidade dos artefatos, prontidão por etapa, estados das tarefas e encerramento.
---

# Caminho completo

Complementa o [núcleo do contrato SDD](spec-driven-development.md), que define quando este caminho se aplica. A cadeia é `RF/RNF → CA → verificação → tarefa → teste → evidência`.

## Responsabilidade dos artefatos

- `prd.md`: problema, usuários, escopo, requisitos funcionais (`RF-*`), não funcionais (`RNF-*`) e critérios observáveis (`CA-*`).
- `blueprint.md`: contexto arquitetural e impacto da funcionalidade. Nasce com o PRD, cita o estado observado, identifica fronteiras afetadas, registra a matriz de trade-offs materiais e indica se cabe ADR. Referencia o blueprint macro quando houver.
- `techspec.md`: desenho técnico, contratos, decisões locais, riscos e casos de verificação (`TU-*`, `TI-*`, `TC-*`, `E2E-*`, `MAN-*` ou `ARQ-*`). Usa o blueprint e os ADRs aplicáveis como entradas. TechSpecs anteriores à convenção da implementação incorreta podem mantê-la implícita até a próxima revisão material.
- **ADR (Architecture Decision Record)**: decisão arquitetural duradoura, motivo, consequências e condições de revisão. Use a convenção do projeto ou `docs/architecture/adr/NNNN-<slug>.md`. O blueprint e a TechSpec vinculam o registro aplicável.
- `tasks.md`: índice, dependências e mapa de cobertura `RF/RNF → CA → verificação → tarefa`. É a fonte do estado global das tarefas.
- `task_<n>.md`: escopo de uma entrega, subtarefas, referências e evidências de execução. Não copie a TechSpec.
- `spec-review.md`, `codereview.md`, `qa.md`: resultados de validação de especificação, código e comportamento, respectivamente. Crie cada relatório quando sua etapa for executada.
- `evidences/`: saídas necessárias para reproduzir uma conclusão, sem segredos. Não crie pasta vazia; screenshots são úteis apenas para fluxos visuais.

Use os formatos reconhecidos pelo checker: `- **RF-01** —` e `- **CA-01 (RF-01)** —` no PRD, linhas de tabela `| TC-01 | CA-01 | ...` ou `**ARQ-01** —` na TechSpec, `- [ ] 1.0 — [Entrega](task_1.md) — estado: ...; depende de: ...` e `- RF-01 → CA-01 → TC-01 → 1.0` no plano, e `- Estado: ...` em cada tarefa.

Tarefas habilitadoras podem não verificar um CA diretamente, desde que indiquem qual entrega viabilizam. Na execução, use `tasks.md` para selecionar a tarefa e localizar dependências.

Crie ou reconcilie `blueprint.md` ao criar um PRD ou alterar materialmente seu escopo, requisitos ou restrições arquiteturais. Se a funcionalidade tiver impacto localizado, descreva em poucas linhas a fronteira afetada e o motivo da ausência de trade-offs materiais ou de novo ADR. Uma edição textual pode manter a revisão analisada no blueprint se escopo, requisitos e restrições continuarem equivalentes. Para PRDs anteriores a essa convenção, a TechSpec e a execução podem seguir com as evidências disponíveis até uma revisão material do PRD. Mantenha o blueprint proporcional ao impacto; ADR, blueprint macro e release de contexto seguem seus próprios gatilhos, na [regra de análise](project-analysis.md#onde-registrar).

## Prontidão por etapa

PRD, TechSpec e plano registram estado, revisão e data. Encaminhe dúvidas de desenho para a TechSpec quando o aceite já estiver definido.

1. **PRD pronto para desenho** quando problema e escopo estiverem claros, RF/RNF tiverem CA verificáveis e o blueprint exigido estiver vinculado e coerente. Resolva pendências que impeçam fixar escopo, restrições ou aceite. Decisões que dependam do desenho podem seguir para a TechSpec com a lacuna explícita.
2. **TechSpec pronta para tarefas** quando identificar a revisão do PRD e descrever os componentes e integrações observados ou propostos. Resolva pendências de desenho que afetam o plano, justifique decisões materiais com base nas evidências e nos ADRs aplicáveis e ligue cada CA a uma verificação com resultado esperado.
3. **Tarefas prontas para execução:** cobertura completa, dependências existentes e sem ciclos, entregas delimitadas, comandos/ambiente de validação identificados e ausência de bloqueadores do escopo selecionado. Se uma tarefa depender de decisão externa e as demais não dependerem dela, o plano pode ficar `pronto`: marque essa tarefa como `bloqueada`, com a causa e quem resolve, e diga quais tarefas estão liberadas.
4. **Tarefa concluída:** atende ao critério de entrega concluída do núcleo.
5. **Funcionalidade validada:** todas as obrigações vigentes do PRD percorrem `RF/RNF → CA → verificação → tarefa → evidência` no código/configuração avaliados; tarefas do plano vigente concluídas, CA e checks exigidos atendidos, sem defeitos bloqueantes, specs coerentes e etapas exigidas sem veredito bloqueado ou reprovado.

## Estados e revisões

- Tarefas: `pendente`, `em_andamento`, `bloqueada`, `concluida`. Checkboxes `[x]` são reservados a `concluida`; mantenha índice e arquivo da tarefa sincronizados.
- Em `qa.md` e `codereview.md`, vale o último `Veredito: ...` do arquivo.
- Documento derivado cita no cabeçalho a revisão da origem, como `[PRD revisão 2](prd.md)`. Se a origem mudar, reconcilie-o ou marque `desatualizado`. Quando outra funcionalidade ampliar um contrato já entregue, revise a TechSpec de origem, repita as verificações existentes e acrescente ao `qa.md` e ao `codereview.md` uma revalidação datada; os CA da mudança ficam na pasta dela.
- A fonte de uma mudança é o PRD para requisitos, a TechSpec para desenho e o ADR para decisão arquitetural registrada. Revise o impacto no blueprint e nas demais especificações. Se uma premissa do blueprint perder validade, registre a revisão do PRD que foi analisada e o ponto que precisa ser atualizado.

## Encerramento

Ao encerrar uma entrega SDD completa, reconcilie review e QA com o PRD e o plano. Confira referências sem origem, CA sem evidência atual e trabalho em aberto. Verifique também se mudanças materiais no desenho foram refletidas no blueprint e nas decisões vinculadas. Se houver obrigação pendente, corrija dentro do escopo autorizado, reabra a tarefa afetada ou acrescente uma entrega rastreável e repita as verificações pertinentes.

Por fim, execute `python scripts/check_traceability.py --final tasks/prd-<slug>`, quando disponível. Sem `--final`, falta de review, QA ou de-para é só aviso, porque a etapa ainda pode estar por vir; com ele, é erro.
