---
name: spec-driven-development
description: Núcleo do contrato SDD, com escolha do caminho, contexto mínimo, evidências, aceite e controle de mudança.
---

# Contrato do fluxo SDD

Este núcleo vale para todo trabalho orientado por especificação; as skills detalham cada etapa. Escolhido o caminho, leia também só o arquivo dele:

- `spec.md` na pasta, ou caminho leve → [sdd-light-path.md](sdd-light-path.md);
- `prd.md` na pasta, ou caminho completo → [sdd-full-path.md](sdd-full-path.md).

## Escolha do caminho

| Caminho | Quando usar | Artefatos |
| --- | --- | --- |
| Direto | Correção que restaura o comportamento já esperado, refatoração sem mudança observável ou edição de texto | Nenhum novo; mantenha coerente a spec já existente |
| Leve | Muda um comportamento em um módulo, ou no par backend e frontend descrito abaixo, sem nenhum gatilho do completo | `spec.md` |
| Completo | Pelo menos um gatilho abaixo | PRD, blueprint, TechSpec e tarefas |

Gatilhos do caminho completo:

- quebra um contrato público ou exige coordenar consumidores, conforme a definição de mudança aditiva abaixo;
- migra ou altera o significado de dados persistidos;
- muda concorrência, consistência, autorização ou exposição de dados sensíveis;
- envolve mais de um módulo ou equipe, salvo a mudança full stack aditiva;
- cria o primeiro frontend ou outro módulo, salvo o piloto local descrito abaixo;
- exige um ADR novo ou a revisão de um vigente.

**Mudança aditiva de contrato.** Vale para qualquer mudança, só no backend ou full stack. É aditivo o que os consumidores atuais podem ignorar, como operação nova, campo opcional na requisição ou campo novo na resposta. Campo obrigatório novo, valor novo em enum de resposta, inclusive código de erro, e mudança de significado não são aditivos: seguem o completo, mesmo que os consumidores conferidos não falhem ou que o campo seja novo naquela resposta. Se o contrato ganhar algo e faltar evidência sobre quem mais o consome, trate-o como público e siga o completo.

**Mudança full stack aditiva.** Backend e frontend contam como um só módulo para esta escolha quando todas as condições valem: a mesma equipe mantém os dois no mesmo repositório; o contrato entre eles não muda ou a mudança é aditiva; e nenhum outro gatilho se aplica. No motivo, registre que a mudança é aditiva e quais consumidores foram conferidos.

**Frontend ou módulo novo.** Criar o primeiro frontend, ou outro módulo, costuma exigir ADR, porque a stack, a publicação e a autenticação viram padrão para o que vier depois: siga o completo. Cabe no leve somente um piloto local e reversível, sem publicação nem autenticação e sem compromisso de adotar a mesma stack adiante. Registre essas condições no motivo; quando uma delas deixar de valer, a decisão pede ADR.

Registre o motivo da escolha em uma linha. Siga o caminho que o usuário indicar. Se houver gatilho contrário, aponte a consequência e aguarde a decisão antes de começar; confirmado o caminho leve, registre no motivo o gatilho e quem decidiu. O checker confere se o motivo existe; avaliar se ele é correto cabe ao review.

## Seleção e contexto mínimo

- Resolva a funcionalidade pelo caminho/slug informado ou pelo contexto inequívoco da conversa. Sem indicação, use a única pasta candidata em `tasks/prd-*/`; se houver várias candidatas plausíveis, pergunte qual é o alvo. Não escolha pela data de modificação.
- Caminhos de artefatos são relativos à raiz do repositório. Referências de uma skill são relativas ao seu `SKILL.md`. O texto `--prd <slug>` é uma convenção de entrada, não um comando executável obrigatório.
- Comece pelas entradas da etapa e siga os links/IDs até as seções que controlam a entrega. Leia os CA, a solução e as verificações referenciadas, incluindo restrições transversais. Amplie a leitura se uma referência faltar ou se o código divergir da especificação. Na validação da funcionalidade inteira, confira todos os requisitos vigentes.
- Se faltar um pré-requisito, informe o caminho exato. Produza-o se o pedido já abranger essa etapa; caso contrário, não fabrique o documento nem prossiga com trabalho dependente. Continue o que for independente.
- Trate uma lacuna como bloqueadora da etapa se ela impedir definir, entregar ou verificar uma obrigação vigente daquela etapa. Indique o ID ou trecho afetado, a consequência e a decisão ou evidência necessária. Para escolhas reversíveis de baixo impacto, registre uma premissa e avance. Pergunte quando as fontes disponíveis e a autorização já dada forem insuficientes para resolver uma lacuna material.

## Rastreabilidade e prontidão

- Preserve IDs existentes e não os renumere por estética. Novos IDs devem ser únicos dentro da funcionalidade. Um requisito pode ter vários critérios e verificações; toda obrigação no escopo deve ser rastreada.
- Verificações usam `TU-*`, `TI-*`, `TC-*`, `E2E-*`, `MAN-*` ou `ARQ-*`. `MAN-*` identifica uma verificação manual reproduzível; `ARQ-*`, uma verificação arquitetural automatizada que protege um ADR ou perfil adotado. Cada caso nomeia uma implementação incorreta plausível que ele reprova.
- Testes automatizados citam `<slug>/<ID>` da verificação, como `reserva-estoque/TC-01`, conforme [a regra de testes](tests.md), no módulo em que o comportamento é verificado.
- As especificações usam os estados `rascunho`, `pronto` e `desatualizado`, com data. O estado `pronto` registra a checagem dos critérios da etapa. Registre a autoria das decisões conforme a fonte. O pedido define quais etapas estão autorizadas; não crie pausas de aprovação mecânicas entre etapas já solicitadas.
- Antes de implementar, verifique ambiguidades, contradições, cobertura e dependências. `scripts/check_traceability.py`, quando disponível, confere a parte mecânica da cadeia, estados e dependências; sem erros nele, a cadeia está ligada, não necessariamente correta. Use `validar-spec` para a análise semântica dedicada; o checklist pode ser feito na própria execução sem criar outro relatório obrigatório. Não existe certificação automática de prontidão por mera presença dos arquivos.

Quando solicitada ou autorizada por convenção local, a revisão independente do [validar-spec](../skills/validar-spec/SKILL.md) pode assumir a checagem de compreensão da especificação no escopo avaliado. Use uma passagem em contexto novo, com prompt fixo, fontes permitidas explícitas e intenção do autor registrada antes da delegação, e consolide achados no mesmo relatório. Preserve a revisão de código e o QA do ciclo.

## Evidências e aceite

- Verificações: `PASSOU`, `FALHOU`, `BLOQUEADO`, `NÃO EXECUTADO` ou `NÃO APLICÁVEL`, este último com motivo. Não descarte um CA usando `NÃO APLICÁVEL` sem mudança explícita de escopo.
- Para cada execução, registre comando/procedimento, diretório, revisão ou estado do código, resultado observado e evidência mínima. Não invente contagens de testes ou cobertura.
- Uma entrega está concluída com implementação presente, critérios satisfeitos e verificações exigidas aprovadas com evidências. Mudanças apenas escritas ou testes bloqueados a mantêm aberta. Não confunda a conclusão de uma entrega com o aceite de toda a funcionalidade.
- Relatórios devem distinguir falha do produto, limitação do ambiente e melhoria opcional. Sem validação obrigatória, o veredito é `BLOQUEADO`; com falha comprovada bloqueante, é `REPROVADO`, mesmo que existam também impedimentos de ambiente. `REPROVADO` exige ao menos uma entrega aberta.
- Um pedido restrito a review ou QA não corrige o produto: registra a lacuna e o próximo passo e reabre a entrega cujo CA comprovadamente falhou.
- O CA prevalece sobre o desenho e as verificações. Se as verificações passam, mas um cenário coberto pelo CA falha, o CA está em `FALHOU` e a verificação é fraca. Se o desenho aceita algo que o CA não ressalva, registre a divergência; mudar o CA é decisão de requisito, não de review.

## Verificação independente da execução

O aceite de quem implementou não basta quando o risco é maior. Execute [verificar-depara](../skills/verificar-depara/SKILL.md), em contexto novo, antes de considerar validada:

- uma funcionalidade do caminho completo;
- uma mudança full stack no caminho leve;
- uma correção feita após veredito `REPROVADO`, em qualquer caminho;
- a ampliação de um CA já entregue, descrita em [mudanças](#mudanças-e-retomada).

Nos demais casos do caminho leve, a passagem é opcional, assim como review e QA separados; no direto, não se aplica. Depois de um `REPROVADO`, a entrega só volta a `[x]` com um veredito posterior de quem não fez a correção. Sem delegação em contexto novo, registre a passagem como `NÃO EXECUTADO` e mantenha a entrega aberta, salvo se o usuário aceitar a limitação; nesse caso, registre o veredito com quem decidiu e o motivo.

## Mudanças e retomada

Quando um requisito ou decisão mudar, registre motivo e origem. Atualize primeiro a fonte da mudança, revise os contratos, testes e entregas afetados e marque as especificações dependentes como `desatualizado` até reconciliá-las. Se a mudança altera um CA de funcionalidade já entregue, especifique-a em pasta própria e atualize o CA e a verificação na origem junto com a implementação. Um efeito novo que não contradiz o CA vigente fica só na spec nova, que cita a origem.

**Ampliação de um CA entregue.** Dispensa a pasta própria quando a mudança só estende o CA a casos que ele não cobria, mantém tudo o que ele já exigia, fica no mesmo módulo e não aciona outro gatilho do completo. Restringir a exposição de um dado sensível cabe aqui; ampliá-la, não. Na spec de origem, altere o CA com o motivo e quem decidiu, acrescente a verificação e reabra a entrega. No completo, isso é uma revisão do PRD e dos documentos derivados. A entrega volta a `[x]` depois do de-para dos CA alterados.

Se a entrega resolver um achado aberto em outra spec, acrescente nele a data e o link, sem mudar o veredito registrado. Reabra entregas concluídas somente se seus critérios deixarem de estar satisfeitos e indique as evidências a refazer.

Em retomadas, comece pelo registro de execução da entrega. Compare o estado local do código, contratos e configuração relevantes e os requisitos e verificações referenciados com a base registrada. Uma revisão nova pede avaliar o que mudou e quais resultados dependem disso. Reuse evidências cuja base ainda seja válida e repita as verificações afetadas. Registre trabalho feito, bloqueio, próximo passo e recursos iniciados.

Quando o pedido incluir commit, use [criar-commit](../skills/criar-commit/SKILL.md) após a entrega, reutilizando diff e evidências vigentes. O vínculo `--prd <slug> --task <n>` é opcional; commit não substitui aceite nem dispara publicação.

## Proporcionalidade

Use os templates para conferir o conteúdo necessário e remova seções opcionais sem aplicação. Referencie documentos e contratos vigentes para evitar duplicação.
