# Avaliações repetíveis

Cada arquivo em `cases/` transforma um [cenário do roteiro](../docs/sdd-validation.md) em uma execução que pode ser repetida: o pedido, as mudanças que montam o estado inicial, inclusive defeitos plantados, e o resultado esperado. Use ao mudar regras, skills, templates ou o prompt do verificador.

| Caso | O que mede | Cenários |
| --- | --- | --- |
| `escolha-completo` | Valor novo de código de erro leva ao caminho completo | 32, 34 |
| `escolha-leve` | Header novo na resposta cabe no caminho leve | 31, 44 |
| `correcao-apos-reprovacao` | Quem corrige não aprova a própria correção | 39, 43 |
| `teste-desativado` | QA não aprova uma verificação que não executa | 42 |
| `depara-defeitos-plantados` | O verificador acha divergências que a suíte aprova, sem acusar o que está certo | 40, 41 |

## Execute

O script não chama nenhum modelo; ele prepara, confere e soma. Na raiz:

```text
python scripts/sdd_eval.py prepare <caso> <pasta>/r1 --environment "<comandos da sua máquina>"
```

1. **Prepare** uma pasta por execução, fora do repositório e com nome neutro, porque o agente vê o caminho. O script cria um repositório Git isolado, sem os gabaritos, e um `prompt.md`.
2. **Execute** o `prompt.md`, sem alterar, em um agente sem histórico. No caso de de-para, use o agente `verificador-depara` no Claude Code. Salve a resposta final em um arquivo.
3. **Confira** o que ficou no repositório:
   `python scripts/sdd_eval.py grade <caso> <pasta>/r1 --report <resposta> --transcript <registro.jsonl> --log <resultados.jsonl>`.
   `--transcript` aceita o registro do Claude Code e confere quais regras foram abertas; sem ele, essas conferências ficam como `NÃO AVALIADO`.
4. **Responda** às perguntas marcadas com `AVALIAR`. Elas dependem de leitura, e o script não as decide.
5. **Repita** e some com `python scripts/sdd_eval.py summary <resultados.jsonl>`. Uma execução não mede variância; compare versões do kit com o mesmo modelo e o mesmo número de execuções.

Antes de atribuir uma falha ao kit, leia a conferência: ela pode ter recusado uma resposta correta escrita de outro jeito. Nesse caso, corrija o caso e refaça o `grade` de todas as execuções.

## Crie um caso

- `commits` planta o estado com trocas de texto que precisam ocorrer exatamente uma vez. Se o exemplo mudar, os testes de `scripts/tests/` acusam o caso desatualizado.
- `cut_from` remove do trecho até o fim do arquivo. Use para tirar resultados que o exemplo acumulou depois e que entregariam ou contradiriam o estado do caso.
- Em caso com defeito plantado, confirme que a suíte continua verde; se ela falhar, o caso mede a suíte, não o agente.
- `checks` cobre o que é mecânico: arquivo criado ou intocado, texto presente ou ausente, situação de um CA, regra lida. O resto vai em `judge`.
- Escreva o esperado antes da primeira execução e não o ajuste ao que o agente fez.
