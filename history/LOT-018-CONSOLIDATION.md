# LOTE-018 — Extração e conversão privada de addons

**Estado:** `PARTIAL / SANITIZED_PUBLICATION_PENDING_FINAL_VALIDATION`.

## Base, decisões e escopo

- base revisada: `v0.1.25-lot017` / `be333b845d73c54cb65f97ad3f0a65b46796513f`;
- autorização: `SRC-019`, quatro decisões E02 aprovadas pela opção `D`;
- escopo exclusivo: lista lógica zero-based `0` de uma variante autorizada de
  `elements.data`; nenhuma outra lista foi extraída neste lote;
- nenhuma fonte original, registro binário, IR privada, cache, log, caminho
  pessoal, credencial ou dado de usuário integra esta publicação.

| Decisão | Opção | Estado |
|---|---|---|
| E02-A extração seletiva e desconhecidos | `D` | `APPROVED / EXECUTED_PARTIAL` |
| E02-B registro especializado/progressivo | `D` | `APPROVED / EXECUTED_PARTIAL` |
| E02-C resolução comprovada de referências | `D` | `APPROVED / NOT_DECODED` |
| E02-D piloto, validação e expansão | `D` | `APPROVED / EXECUTED_PARTIAL` |

## Resultado estrutural e determinismo

| Item | Resultado |
|---|---|
| Fonte / integridade antes e depois | SHA-256 `e5f294ed6ce90191687c73a2875cc336f9138f71b4e93f76c08a40b040d4ec6b` |
| Lista / cabeçalho / registros / fim | `0` / `4` / `8` / `138524` |
| Registros / tamanho / volume de registros | `1.649` / `84 B` / `138.516 B` |
| Piloto A/B | `10` registros por execução, hashes idênticos |
| Expansão privada | `1.649` registros, sem somar novamente o piloto |
| Manifesto piloto / conversão | `2439f3ac…` / `de7dfabcf…` |
| Manifesto expansão / conversão | `8da9fe45…` / `9bbbf5aa…` |

## Correção do contrato

A hipótese inicial de que `+0x48` seria uma contagem de argumentos foi
contradita pelos valores observados e removida do contrato final, sem apagar o
registro da investigação. O schema expõe apenas:

- ID `uint32@0x00` e nome UTF-16LE `@0x04`;
- metadado estrutural não interpretado `uint32@0x44`;
- três palavras preservadas `uint32@0x48..+0x50`;
- referência privada ao registro opaco, procedência e hash.

Não há significado funcional, unidade, tipo numérico, cardinalidade ou efeito
atribuído a esses campos. A representação de cabeçalhos empacotados de 13 bits
e contagem de 2 bits pertence a propriedades de instância cuja origem esteja
comprovada; ela não foi generalizada à tabela estática.

## Referências e validação

As IRs E01 originais permaneceram inalteradas. Foram lidas estruturalmente
1.489 armas, 1.036 armaduras e 561 acessórios (`3.086` equipamentos). Nenhum
campo de origem de referência estática a addon foi comprovado: identificadas
`0`, resolvidas `0`, não resolvidas `0`, ambíguas `0` e inválidas `0`.
O estado é `NOT_DECODED`; isso não significa que os equipamentos não possuam
addons.

| Nível | Estado | Justificativa |
|---|---|---|
| V01 / V02 / V05 | `PASS` | integridade, estrutura e preservação aritmética das palavras armazenadas |
| V03 | `NOT_APPLICABLE` | o recurso isolado não contém campo relacional comprovado; a validação entre equipamento/addon permanece pendente, não aprovada |
| V04 | `NOT_TESTED` | sem efeito ou semântica comprovados |
| V06–V09 | `NOT_TESTED` | nenhuma validação especializada/fidelidade foi executada |
| V10 | `NOT_APPLICABLE` | não existe referência comparativa adequada para o recurso convertido; regressões de implementação são controles separados |

Logo, qualquer promoção funcional permanece `BLOCKED`.

## Cobertura E02

| Subdivisões | Resultado |
|---|---|
| E02-01–04 | `VALIDATED` estruturalmente |
| E02-05–08 | `PARTIAL` — contrato, valores e desconhecidos preservados sem semântica |
| E02-09–11 | `NOT_DECODED` — referências de equipamentos sem campo de origem comprovado |
| E02-12 | `VALIDATED` — fixtures e rejeições sintéticas |
| E02-13–14 | `VALIDATED` — piloto duplo e expansão privada |
| E02-15 | `PARTIAL` — somente níveis aplicáveis do Resource Validator |
| E02-16 | `PARTIAL` — relatório sem inventar cobertura referencial |
| E02-17 | `VALIDATED` — determinismo e regressões aplicáveis |
| E02-18 | `PARTIAL` — TK-01/TK-02 sintéticos; dados privados em rota direta controlada |
| E02-19 | `VALIDATED` — documentação e manifestos sanitizados |
| E02-20 | `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` |

As 25 demonstrações estão preservadas na matriz específica: 1–19, 21 e 25
passaram no escopo demonstrável; 20 é `NOT_DECODED`; 22–24 são `PARTIAL`
porque os controles de Batch/Validator foram sintéticos e não transportam
fontes privadas.

| ID | Estado | ID | Estado |
|---|---|---|---|
| E02-01 | `VALIDATED` | E02-11 | `NOT_DECODED` |
| E02-02 | `VALIDATED` | E02-12 | `VALIDATED` |
| E02-03 | `VALIDATED` | E02-13 | `VALIDATED` |
| E02-04 | `VALIDATED` | E02-14 | `VALIDATED` |
| E02-05 | `PARTIAL` | E02-15 | `PARTIAL` |
| E02-06 | `PARTIAL` | E02-16 | `PARTIAL` |
| E02-07 | `PARTIAL` | E02-17 | `VALIDATED` |
| E02-08 | `PARTIAL` | E02-18 | `PARTIAL` |
| E02-09 | `NOT_DECODED` | E02-19 | `VALIDATED` |
| E02-10 | `NOT_DECODED` | E02-20 | `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` |

## Inventário acumulado e estados de módulos

| Conjunto convertido privadamente | Quantidade |
|---|---:|
| Experiência | 150 |
| Classes | 8 |
| Armas / armaduras / acessórios | 1.489 / 1.036 / 561 |
| Addons | 1.649 |
| **Total** | **4.893** |

TK-03 e TK-04 continuam `PARTIAL`. TK-04 suporta seletivamente apenas as
listas `0` (addons), `3` (armas), `6` (armaduras) e `9` (acessórios), todas
sob autorização de arquivo exato e hash. Não há suporte consolidado para PCK,
receitas ou outras listas.

## Próximas decisões humanas

1. autorizar ou não a investigação de campos de origem de referência entre
   templates de equipamento e addons;
2. aprovar separadamente a implementação de E03, incluindo fonte, listas,
   schema, limites e critérios V03–V05;
3. definir evidência comparativa para V10 e critérios de promoção funcional.
