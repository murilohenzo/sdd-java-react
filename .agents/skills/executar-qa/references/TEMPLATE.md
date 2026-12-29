# QA — [funcionalidade]

- Data: [AAAA-MM-DD]
- Código/configuração/ambiente: [revisão e contexto real da execução]
- Specs de referência: [documentos e revisões]
- Veredito: [APROVADO | REPROVADO | BLOQUEADO]

## Aceite verificado

- CA-01 — [PASSOU | FALHOU | BLOQUEADO | NÃO EXECUTADO] · [evidência]

Uma linha como a acima por CA, lida pelo checker, e o detalhe:

- Requisito, ID e verificações associadas: [RF/RNF-*, CA-* e casos da TechSpec].
- Tarefa responsável: [ID do plano].
- Resultado esperado: [resumo fiel ao PRD].
- Procedimento/comando e diretório: [como reproduzir].
- Resultado observado: [evidência concreta].
- Estado do CA e de cada verificação exigida: [PASSOU | FALHOU | BLOQUEADO | NÃO EXECUTADO].
- Evidência: [log, resposta, evento, estado persistido ou captura pertinente].

## De-para — [AAAA-MM-DD]

[No caminho completo, a seção é exigida. Veredito, linha `- Critérios conferidos: CA-01 1a2b3c4d`, declarado e confirmado por CA, assertividade, falsos aprovados, mudanças fora de escopo, falsos positivos, achados e limitações. Sem delegação, registre `NÃO EXECUTADO`, quem aceitou e o motivo.]

## Fechamento da rastreabilidade

[Para cada RF/RNF vigente, indique os CA e seu resultado. Registre CA sem verificação, tarefa ou evidência da revisão avaliada; IDs sem origem e tarefas ainda abertas. Não repita os detalhes de execução já registrados acima.]

## Checks complementares

[Testes obrigatórios, cobertura se configurada, contratos e regressões. Acessibilidade e responsividade somente quando aplicáveis. Registre NÃO APLICÁVEL com motivo para verificações opcionais, nunca para dispensar CA vigente.]

## Defeitos e correções

Para cada defeito: [ID, severidade, reprodução, impacto, estado, correção quando autorizada e resultado da regressão].

## Recursos e limitações

[Serviços próprios iniciados/encerrados, dependências indisponíveis, verificações pendentes e próximos passos.]

## Conclusão

[Fundamento do veredito, estado das tarefas do plano vigente, revisões reconciliadas e pendências que impedem aceite. Não concluir APROVADO sem todas as obrigações, CA e checks exigidos atendidos.]
