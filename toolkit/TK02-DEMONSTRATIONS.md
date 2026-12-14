# TK-02 — Demonstrações sintéticas

As 20 demonstrações obrigatórias são cobertas individualmente em `tests/test_tk02.py`, com fixtures geradas em memória e workspaces temporários: integridade/corrupção; estrutura válida/inválida; referências ausente/inválida; semântica positiva/negativa; matemática exata/divergente/tolerância; preservação de desconhecido; evidência contraditória; validador obrigatório indisponível; bloqueio experimental; alerta não crítico; `NOT_APPLICABLE`; contratos V06–V09; regressão; invalidação por versão e integração com Batch Processor/cache.

`validation-demo` é uma execução CLI sintética compacta. `resource_validate` demonstra execução no worker do TK-01 e cache pela mesma entrada. O relatório de promoção permanece `BLOCKED` para a demonstração porque a evidência é `EXPERIMENTAL` e os níveis especializados obrigatórios não foram executados; isso é o comportamento esperado, não uma falha encoberta.
