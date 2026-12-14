# TK-03-E02 — Addons e atributos adicionais

**Estado:** `PARTIAL / PRIVATE_SELECTIVE_ADDON_EXTRACTION_AND_CONVERSION_VALIDATED`.

Este registro sanitizado descreve uma execução privada autorizada. Não contém dados originais, bytes de registros, nomes de addons, IRs privadas, caches ou caminhos pessoais.

## Escopo e procedência

- fonte exata: `elements.data`, SHA-256 `e5f294ed6ce90191687c73a2875cc336f9138f71b4e93f76c08a40b040d4ec6b`;
- versão: `0x30000007`; lista lógica zero-based autorizada: `0`;
- fonte permaneceu com o mesmo hash antes e depois; nenhuma outra lista foi extraída no E02;
- evidências estruturais: LAB-005C, LAB-005D, L07-02 e TK-04-R1;
- checkpoint privado verificável: `009a5dad938b93f42f0dd77dd0841056b06d7e085839890a34696e1ca46454a1`.

## Estrutura comprovada

| Propriedade | Resultado |
|---|---|
| Cabeçalho / registros / fim | `4` / `8` / `138524` |
| Registros / tamanho | `1.649` / `84 B` |
| Campos estruturais expostos | ID `uint32@0x00`, nome UTF-16LE `@0x04`, metadado de tipo/parâmetro `uint32@0x44`, três palavras `uint32@0x48` |
| Campos não interpretados | efeito, unidade, tipo numérico, cardinalidade, relação com atributos e bytes restantes |

Uma tentativa inicial de chamar `+0x48` de contagem foi rejeitada pela própria validação: os valores observados são incompatíveis com essa leitura. O contrato final preserva três palavras brutas sem inferir sua semântica.

## Execução e validação

| Atividade | Resultado |
|---|---|
| Piloto A / B | `10 / 10`, manifestos e conversões idênticos |
| Hash do manifesto do piloto | `2439f3ac333c688ede9ca9787f6d7cd4e23f56358e3d83cff3fb4243d923c244` |
| Hash da conversão do piloto | `de7dfabcf6fbd525220708b93ebfc06f4e377343f33cca96b1bfefd6402dceb8` |
| Expansão privada | `1.649 / 1.649` registros extraídos e convertidos |
| Hash do manifesto da expansão | `8da9fe45f5b94361f277d3d8d24bc9e1ce94f7a9ba5cc97dbf410d19da85d560` |
| Hash da conversão da expansão | `9bbbf5aaa7380e384dbac44bb9125ff1e1ce509695226b8921df4e1c5d48cef8` |
| IDs originais | `1.649` distintos, preservados |
| Desconhecidos | referência privada opaca preservada para todos os registros |

V01, V02 e V05: `PASS`; V03 e V10: `NOT_APPLICABLE`; V04 e V06–V09: `NOT_TESTED`.

## Referências de equipamentos

As IRs privadas E01 foram apenas lidas e permaneceram íntegras. Foram examinados estruturalmente 1.489 armas, 1.036 armaduras e 561 acessórios. Elas não expõem campo de referência estática a addon previamente comprovado; portanto foram identificadas `0` referências, resolvidas `0`, não resolvidas `0`, ambíguas `0` e inválidas `0`. O estado correto por categoria é `NOT_DECODED`, não `INVALID`.

O decoder de cabeçalho de propriedade empacotada de instância foi incluído apenas para campos cuja representação seja comprovada por chamador futuro. Ele não é aplicado à tabela estática nem demonstra efeito funcional de addon.

## Subdivisões E02

| Bloco | Estado efetivo |
|---|---|
| E02-01–04 evidências, isolamento, lista 0, extensão TK-04 | `VALIDATED` estruturalmente |
| E02-05–08 contrato, IDs, palavras e desconhecidos | `PARTIAL` — preservação estrutural, sem semântica |
| E02-09–11 referências de equipamentos | `NOT_DECODED` — não houve campo de origem comprovado |
| E02-12 testes sintéticos | `VALIDATED` |
| E02-13–14 piloto e expansão privada | `VALIDATED` |
| E02-15 validação TK-02 | `PARTIAL` conforme níveis aplicáveis |
| E02-16 relatório complementar | `PARTIAL` — cobertura referencial indisponível, sem inferência |
| E02-17 regressão/determinismo | `VALIDATED` no escopo estrutural |
| E02-18 integração TK-01/TK-02 | `PARTIAL` — integração sintética existente; fonte privada manteve rota direta controlada |
| E02-19 documentação | `VALIDATED` localmente |
| E02-20 plano E03 | `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` |

## Demonstrações obrigatórias

| # | Demonstração | Resultado |
|---:|---|---|
| 1–4 | estrutura, fonte não autorizada, hash e estrutura incompatível | `PASS` sintético/estrutural |
| 5–10 | extração/conversão sintéticas; IDs, palavras e desconhecidos | `PASS` |
| 11–16 | estados referenciais e separação entre referência e efeito | `PASS` sintético |
| 17–19 | piloto, determinismo e expansão privada | `PASS` |
| 20 | resolução referencial privada | `NOT_DECODED` — campo de origem ausente, sem inferência |
| 21 | IRs E01 preservadas | `PASS` — hashes antes/depois |
| 22–24 | TK-01, TK-02, cache/invalidação/recuperação | `PARTIAL` — controles sintéticos existentes; fonte privada por rota direta |
| 25 | regressão de categorias anteriores | `PASS` — suíte TK-00–TK-04 |

## Limitações e próxima etapa

Nenhum efeito de combate, economia, requisitos, servidor ou fidelidade foi demonstrado. A próxima consolidação poderá revisar este material sanitizado para um LOTE-018. E03 continua somente como plano: não autoriza leitura ou extração de receitas.
