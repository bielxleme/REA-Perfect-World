# SIM-LOT-002 — Especificações de laboratórios de autonomia e release

**Estado:** SPECIFICATION_ONLY / EXPERIMENTAL
**Fonte:** SRC-007.
**Classificação:** especificação documental; não é protótipo recuperado, software implementado nem resultado de benchmark.

## Autonomia e recursos

- **AI Workload Lab:** 100 tarefas ilustrativas, distribuídas em 40% scripts, 20% IA local, 30% IA externa comum e 10% IA externa avançada.
- **AI Routing Lab:** modelo de seleção por qualidade, disponibilidade, eficiência e compatibilidade, sujeito a filtros eliminatórios.
- **Resource Budget Lab:** perfis Normal (30% CPU/6 GB/1 agente), Noturno (65%/12 GB/2 agentes) e Máximo (85%/16 GB/3 agentes); valores são propostas, não medições.
- **Autonomy Control Lab / AI Control Center:** atividade, executor, limites verificáveis, troca segura em checkpoint, pausa e STOP persistentes.

## Atualização e simulação de longo prazo

- **Update Size Lab:** tamanho completo/patch, economia e tempo de download com unidades decimais; sem compressão ou overhead.
- **Long-term Simulation Lab:** cenários de 1, 7, 30, 365, 3650 e 36500 dias; exemplo de 365 dias, 500 bots e aceleração hipotética 100x.
- **Launcher e Release Manager:** instalação, reparo, seleção de edição/tema, atualização, restauração, canais, integridade, backup, migração isolada e rollback separado.

## Lacuna

Os protótipos originais, diagramas, fluxos de migração, 16 critérios de aceite e resultados de execução não foram fornecidos. Esta página preserva somente a especificação disponível e não recria interfaces ou código.
