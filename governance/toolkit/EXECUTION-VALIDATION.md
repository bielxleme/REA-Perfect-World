# Política preliminar de execução, cache, validação e procedência

## Processamento incremental

O processamento futuro será determinístico quando aplicável e indexará hashes de fonte, configuração, dependências, versão do conversor, schema e resultado. A invalidação será seletiva; resultados incompletos, corrompidos ou escritos parcialmente não são cache válido.

Perfis propostos, sujeitos a teste: Econômico (25% CPU, 512 MB/worker, 1 tarefa, 15 min), Equilibrado (50%, 2 GB, 2 tarefas, 30 min) e Intensivo (80%, 4 GB, 4 tarefas, 60 min). A limpeza limita-se a caches descartáveis explicitamente autorizados.

Checkpoints futuros devem permitir pausa, cancelamento explícito, retomada e recuperação após reinicialização, protegendo fontes, evidências e resultados ativos. Essa política reutiliza princípios validados do runner investigativo, sem declarar que o runner é o Toolkit definitivo.

## Níveis de validação

| Nível | Finalidade |
|---|---|
| V01 | integridade |
| V02 | estrutural |
| V03 | referencial |
| V04 | semântica |
| V05 | matemática |
| V06 | funcional |
| V07 | visual |
| V08 | dinâmica |
| V09 | comparativa |
| V10 | regressão |

Os níveis são aplicados conforme categoria e evidência disponível. Eles não substituem as dez dimensões de fidelidade do LOTE-009: matemática, funcional, visual, espacial, movimentação, temporal, animações, comportamental, econômica e interface.

Cada resultado deverá reter cadeia de procedência: fonte e localização privada autorizada, hashes, extrator, schema, conversor, configuração, transformação, validações, limitações, conflitos históricos e resultado parcial quando aplicável. Intervenção humana é reservada a avaliações indispensáveis, alterações intencionais e aprovações.
