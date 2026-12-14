# TK-03-E04 — Matriz de aceite: criaturas

**Estado:** `PARTIAL / PRIVATE_STRUCTURAL_CREATURE_EXTRACTION_AND_CONVERSION_VALIDATED`.

## Vinte subdivisões autorizadas

| ID | Resultado | Limite preservado |
|---|---|---|
| E04-01 evidência histórica | `VALIDATED` | LAB-005D/L07-08 não provam comportamento de servidor. |
| E04-02 isolamento | `VALIDATED` | allow-list do único arquivo e listas 37/38. |
| E04-03 estrutura | `VALIDATED` | só tabelas de tamanho fixo. |
| E04-04 TK-04 | `VALIDATED` | nenhum segundo extrator. |
| E04-05 schema de tipo | `VALIDATED` | somente ID é semântico. |
| E04-06 schema de definição | `VALIDATED` | somente campos de offsets observados. |
| E04-07 IDs/classificações | `PARTIAL` | categorias como elite/chefe não inferidas. |
| E04-08 atributos | `PARTIAL` | valores armazenados, não fórmulas ou regras. |
| E04-09 movimento/física | `PARTIAL` | velocidades/ranges armazenados, sem unidade ou comportamento. |
| E04-10 habilidade/IA | `NOT_DECODED` | nenhum arquivo de habilidade ou AI Policy aberto. |
| E04-11 recompensas | `NOT_DECODED` | nenhum drop ou probabilidade inferido. |
| E04-12 recursos visuais | `NOT_DECODED` | dependências não foram abertas. |
| E04-13 desconhecidos | `VALIDATED` | registros completos opacos permanecem privados. |
| E04-14 referências | `PARTIAL` | relação tipo-definição não foi provada. |
| E04-15 fixtures | `VALIDATED` | fixtures não comprovam o formato original. |
| E04-16 piloto/expansão | `VALIDATED` | expansão limitada às duas categorias. |
| E04-17 V01–V10/regressão | `PARTIAL` | V04–V09 não são promovidos. |
| E04-18 integração | `PARTIAL` | TK-01/TK-02 apenas com dados sintéticos. |
| E04-19 documentação | `VALIDATED` | conteúdo original não publicado. |
| E04-20 plano E05 | `VALIDATED` | plano apenas; `gshop.data` não foi aberto. |

## Quinze critérios gerais

| Critério | Estado | Evidência sanitizada |
|---|---|---|
| TK-AC-01 contratos/schemas | `VALIDATED` | schemas especializados de tipo e definição. |
| TK-AC-02 testes | `VALIDATED` | testes sintéticos para campos, truncamento e referências. |
| TK-AC-03 determinismo | `VALIDATED` | piloto A/B com hashes idênticos. |
| TK-AC-04 fontes preservadas | `VALIDATED` | SHA-256 antes/depois idêntico. |
| TK-AC-05 procedência/hash | `VALIDATED` | allow-list, descritor, offset, hash e checkpoint privado. |
| TK-AC-06 Batch Processor | `PARTIAL` | integração somente sintética; dados privados em rota direta. |
| TK-AC-07 Resource Validator | `PARTIAL` | V01/V02 e estrutura; sem fidelidade funcional. |
| TK-AC-08 incremento | `PARTIAL` | piloto/expansão privados; cache privado não promovido. |
| TK-AC-09 cancelamento/recuperação | `PARTIAL` | controles TK-01 sintéticos reutilizados. |
| TK-AC-10 limites | `PARTIAL` | perfil Econômico declarado, sem telemetria aplicada. |
| TK-AC-11 desconhecidos | `VALIDATED` | hash, offset e registro opaco privado por entrada. |
| TK-AC-12 erros | `VALIDATED` | hash, versão, contagem, limites e truncamento rejeitados. |
| TK-AC-13 documentação | `VALIDATED` | relatório, checkpoint, schemas, manifesto e plano E05. |
| TK-AC-14 sem IA generativa | `VALIDATED` | biblioteca padrão e procedimento determinístico. |
| TK-AC-15 regressões | `VALIDATED` | 85 testes: 81 aprovados, 0 falhas, 4 skips justificados. |

## Vinte e cinco demonstrações

| # | Demonstração | Resultado |
|---:|---|---|
| 1–2 | identificação estrutural de tipo/definição | `PASS` |
| 3–5 | fonte, hash e estrutura/truncamento rejeitados | `PASS` sintético |
| 6–8 | extração e conversão sintéticas seletivas | `PASS` |
| 9–15 | IDs, atributos, movimento, recompensa, referências e desconhecidos | `PASS` para preservação estrutural; sem semântica funcional |
| 16 | resolução tipo-definição sintética | `PASS` |
| 17 | referência pendente na fonte privada | `NOT_DECODED` |
| 18–20 | piloto, determinismo e expansão privados | `PASS` |
| 21 | resolução referencial privada | `NOT_DECODED` |
| 22 | fontes anteriores preservadas | `PASS` — hash imutável; IRs E01 não abertas |
| 23 | integração sintética TK-01 | `PARTIAL` |
| 24 | TK-02, cache, invalidação e recuperação | `PARTIAL` |
| 25 | regressão das categorias anteriores | `PASS` — suíte TK-00–TK-04 sem falhas |

V03 é estruturalmente aplicável, mas a relação entre tabelas está
`NOT_DECODED`. V04–V09 permanecem pendentes; V10 passou como regressão de
implementação, não como comparação de fidelidade.
