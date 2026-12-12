# Plano preliminar TK-00 — Fundação

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`

## Resultado esperado

Uma fundação mínima, sem conversão de fontes originais: contratos versionados, envelope de IR, estados operacionais, configuração de perfis, fixture sintética, manifesto de execução, convenção de hashes e esqueleto de testes automatizados.

## Sequência proposta

1. Confirmar diretórios configuráveis e exclusões de fontes privadas.
2. Definir contrato mínimo compartilhado e schema de envelope IR como `0.x`.
3. Definir perfis Econômico, Equilibrado e Intensivo como configuração experimental.
4. Criar apenas fixtures sintéticas e testes de integridade/determinismo/cancelamento.
5. Criar interfaces mínimas exigidas por TK-01 e TK-02.
6. Validar que TK-03 pode consumir IR investigativa já existente por referência, sem exigir TK-04.
7. Registrar checkpoint e solicitar revisão antes de qualquer módulo conversor.

## Critérios específicos

TK-00 estará apto a revisão somente se cumprir TK-AC-01, 02, 03 quando aplicável, 05, 09, 10, 11, 12, 13, 14 e 15. Não autoriza uso de fontes originais, criação de workspace ilustrativo, Docker, VM ou acesso a materiais privados.
