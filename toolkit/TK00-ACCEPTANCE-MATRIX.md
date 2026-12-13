# TK-00 — Matriz local de critérios de aceite (R1)

**Estado:** `VALIDATED / FOUNDATION_COMPLETE` para a fundação mínima; esta matriz não autoriza TK-01 nem transforma perfis declarativos em limitação efetiva de recursos.

| Critério | Resultado | Evidência R1 | Limite preservado |
|---|---|---|---|
| TK-AC-01 — contratos/schemas versionados | `VALIDATED` | contratos 0.1, dois schemas JSON e teste de manifesto | especializações futuras continuam pendentes |
| TK-AC-02 — testes aprovados | `VALIDATED` | `unittest`: 8 aprovados; 1 pulado por privilégio de symlink | cobertura é somente da fundação |
| TK-AC-03 — determinismo aplicável | `VALIDATED` | duas demos idênticas; SHA-256 `659109…a8dd` | não cobre conversores futuros |
| TK-AC-04 — fontes preservadas | `VALIDATED` | somente fixtures sintéticas; configuração recusa raiz sobreposta, relativos e travessia | redirecionamento de diretório permanece `UNVERIFIED` por falta de privilégio de symlink |
| TK-AC-05 — procedência/hash | `VALIDATED` | envelope IR, comando `integrity` e teste de corrupção divergente | fontes privadas permanecem fora do Git |
| TK-AC-06 — Batch Processor | `NOT_APPLICABLE / TK-01` | fora do escopo autorizado | requer TK-01 |
| TK-AC-07 — Resource Validator | `NOT_APPLICABLE / TK-02` | fora do escopo autorizado | requer TK-02 |
| TK-AC-08 — incremento | `NOT_APPLICABLE / TK-01` | fora do escopo autorizado | requer TK-01 |
| TK-AC-09 — cancelamento/recuperação | `VALIDATED` | contrato `Task`, checkpoint e cancelamento testados | recuperação em lote requer TK-01 |
| TK-AC-10 — limites | `PARTIAL / DECLARED` | perfis Econômico/Equilibrado/Intensivo configuráveis | `enforced=false`; sem enforcement real |
| TK-AC-11 — desconhecidos preservados | `VALIDATED` | campo `unknown` no envelope IR, testado | sem semântica automática |
| TK-AC-12 — erros adequados | `VALIDATED` | manifesto inválido retorna JSON e código 2 | não cobre todos os módulos futuros |
| TK-AC-13 — documentação técnica/operacional | `VALIDATED` | README, checkpoint, matriz e tutorial humano validado | documentação de módulos futuros pendente |
| TK-AC-14 — independência de IA generativa | `VALIDATED` | biblioteca padrão; `dependencies = []` testado | não avalia executores externos |
| TK-AC-15 — ausência de regressões aplicáveis | `VALIDATED` | testes, JSON, integridade e revisão de diff locais | primeira implementação; sem baseline funcional anterior |

## Resultado de runtime

- Python: runtime privado `3.13.17` recuperado por caminho absoluto local; o caminho pessoal não é publicado.
- Demos: duas execuções independentes equivalentes, SHA-256 `65910984699bfe8b5cebaef4f7c8c303add9098bc54bbb9e2174599785c9a8dd`.
- Integridade da fixture válida: `551445137eaba3971c440e1a56dea3e26053e4cff6544120e7e24a47b858651e`.

Nenhum destes resultados demonstra fidelidade ao Perfect World, limita recursos efetivamente ou autoriza uso de materiais privados.
