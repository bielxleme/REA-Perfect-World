# Política preliminar de execução, cache, validação e procedência

## Processamento incremental

O processamento futuro será determinístico quando aplicável e indexará hashes de fonte, configuração, dependências, versão do conversor, schema e resultado. A invalidação será seletiva; resultados incompletos, corrompidos ou escritos parcialmente não são cache válido.

Perfis propostos, sujeitos a teste: Econômico (25% CPU, 512 MB/worker, 1 tarefa, 15 min), Equilibrado (50%, 2 GB, 2 tarefas, 30 min) e Intensivo (80%, 4 GB, 4 tarefas, 60 min). A limpeza limita-se a caches descartáveis explicitamente autorizados.

### Perfil Econômico formalizado (LOTE-034-R2, `APPROVED` pelo proprietário)

| Limite | Valor |
|---|---|
| CPU | 25% do host, agregada no Job Object |
| Memória total do job | 512 MiB (agregada, não por worker) |
| Tempo | 900 s por tarefa |
| Tarefas simultâneas | 1 |
| Processos | teto de 8, usado somente quando justificado; a onda recebe um por worker |
| RAM livre no host | mínimo de 2.048 MiB para iniciar e 1.024 MiB para continuar |
| Contenção | nenhum worker fora do Job Object; contenção não comprovada bloqueia a execução |

A partir do LOTE-034-R3, os tetos de CPU e memória valem para coordenador e workers somados (o job da onda é filho do job do coordenador), e uma falha na consulta de RAM interrompe a execução.

Abaixo do piso de partida a tarefa fica `BLOCKED`; abaixo do piso de execução o worker é encerrado e o resultado incompleto é rejeitado. A frase anterior, sobre perfis propostos, é preservada: Equilibrado e Intensivo continuam propostos, sem pisos de RAM.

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
