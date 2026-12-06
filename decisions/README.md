# Índice de decisões

## Fonte e cobertura

| Faixa | Cobertura | Estado |
|---|---|---|
| DEC-001–DEC-005 | Texto preservado por extração mecânica de `REA_PERFECT_WORLD.md`; escolhas e respostas de aprovação observadas diretamente em SRC-005 no Lote 1 | PARTIAL; elementos observados RECOVERED_ORIGINAL |
| DEC-006–DEC-009 | Texto preservado por extração mecânica de `REA_PERFECT_WORLD.md`; escolhas D e respostas de aprovação observadas diretamente em SRC-005 no Lote 2 | PARTIAL; elementos observados RECOVERED_ORIGINAL |
| DEC-010 | Texto preservado por extração mecânica de `REA_PERFECT_WORLD.md`; escolha A observada no Lote 2 e resposta formal observada diretamente em SRC-005 no Lote 3 | PARTIAL; escolha/resposta RECOVERED_ORIGINAL |
| DEC-011–DEC-015 | Texto preservado por extração mecânica de `REA_PERFECT_WORLD.md`; escolhas D e respostas formais observadas diretamente em SRC-005 no Lote 3 | PARTIAL; elementos observados RECOVERED_ORIGINAL |
| DEC-016 | Texto preservado por extração mecânica de `REA_PERFECT_WORLD.md`; escolha D e resposta formal observadas diretamente em SRC-005 no Lote 4A | PARTIAL; elementos observados RECOVERED_ORIGINAL |
| DEC-017–DEC-020 | Lote 4B preserva estado anterior à escolha; exportação oficial SRC-006 recuperou escolhas e respostas posteriores | PARTIAL; APPROVED / RECOVERED_ORIGINAL |
| DEC-021–DEC-023 | Texto preservado por extração mecânica de `REA_PERFECT_WORLD.md`; sem cobertura primária nova neste lote | PARTIAL |
| DEC-024–DEC-025 | Conteúdo decisório consultado em SRC-005 e registrado sem transcrição bruta | PARTIAL |
| DEC-026 | Opção, sequência e limites consultados em SRC-005, com confirmação por SRC-002 | PARTIAL |
| DEC-027–DEC-030 | Aprovações conceituais recebidas no LOTE-002 (SRC-007); critérios completos, artefatos e validação técnica seguem pendentes | APPROVED / PARTIAL |

## Evidência posterior de laboratório

O LOTE-003 (SRC-008) adiciona [registros de laboratório](../governance/labs/README.md) para DEC-028 e DEC-029. São evidências de protótipos e validações locais, não novas decisões ou alteração silenciosa das aprovações: coordenador Python/SQLite, adaptadores, painel localhost, investigação REA supervisionada e pendências de integração permanecem explicitamente classificadas.

Os arquivos DEC-001–DEC-023 são gerados com:

```text
node tools/documentation/build-recovered-index.mjs
```

O gerador apenas reparte o texto já presente na fonte preservada e acrescenta as adendas SRC-005 especificamente inventariadas para DEC-001–DEC-020. Ele não inventa alternativas, datas ou critérios de aceite ausentes.
