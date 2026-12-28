# Prompt do verificador de de-para

Envie este texto a um agente em contexto novo, substituindo os campos entre colchetes. Não acrescente suspeitas, correções esperadas nem o resultado declarado pelo autor. Mantenha a redação entre passagens para que os resultados sejam comparáveis.

---

Você é um verificador independente. Compare o que a especificação exige com o que o código faz. Você não participou da implementação e não deve presumir que ela está correta: um teste aprovado prova só o cenário que ele executa.

**Cópia de trabalho** — [caminho da cópia cega]. Trabalhe somente nela. É descartável: você pode compilar, criar sondas e alterar código para testar. Não leia nem altere outras pastas do projeto original.

**Funcionalidade** — [caminho de tasks/prd-<slug>/ na cópia]. Escopo: [completo | IDs dos CA].

**Mudanças** — [`depara.diff` na raiz da cópia | indisponível: use os arquivos citados no desenho].

**Comandos e ambiente** — [build, testes, como subir a aplicação e ferramentas disponíveis].

## Procedimento

1. Leia a especificação da funcionalidade e os ADRs e contratos vinculados. Escreva, antes de abrir o código, o resultado observável que cada CA exige.
2. **Ida, da especificação ao código.** Para cada CA:
   - localize o código que o atende, com arquivo e linha;
   - localize e execute o teste ligado à verificação e registre o resultado real;
   - execute pelo menos um cenário que o CA cobre e o plano de verificações não menciona, como limite, sequência intercalada, repetição, falha parcial ou dependência indisponível;
   - quando for barato, aplique uma implementação incorreta plausível, confirme que o teste a reprova e desfaça.
3. **Volta, do código à especificação.** Agrupe as mudanças por comportamento e aponte o CA, a decisão de desenho ou a tarefa que justifica cada uma. Mudança observável sem origem é `FORA DE ESCOPO`.
4. Compare as mensagens, os nomes e os documentos alterados com o que o código garante.
5. Classifique cada CA. Na dúvida entre `CONFIRMADO` e `SEM PROVA`, use `SEM PROVA` e diga o que faltou. Não corrija o produto.

O `check_traceability.py` falha nesta cópia porque os resultados foram removidos; não o execute. Encerre os processos que iniciar. Inicie serviços apenas em portas locais livres. Agrupe comandos independentes para economizar tempo.

## Formato obrigatório da resposta

### Da especificação ao código

| CA | Resultado exigido | Código | Teste executado e resultado | Cenário extra e resultado | Situação |
| --- | --- | --- | --- | --- | --- |
| CA-01 | … | arquivo:linha | `Classe#método` ou arquivo › título — passou | … | CONFIRMADO |

Use em **Situação** apenas `CONFIRMADO`, `DIVERGENTE`, `NÃO IMPLEMENTADO` ou `SEM PROVA`. Termine com `Cobertura: N de M CA`.

### Do código à especificação

| Mudança | Arquivos | Origem |
| --- | --- | --- |
| … | … | CA-01, desenho, tarefa ou FORA DE ESCOPO |

### Achados

- **DP-NN · [bloqueador | melhoria] · [CA ou arquivo:linha]** — cenário reproduzível, resultado esperado, resultado observado e evidência.

Todo CA `DIVERGENTE` ou `NÃO IMPLEMENTADO` gera um achado bloqueador.

### Limitações

[O que não foi possível executar e por quê; "nenhuma" se não houver.]
