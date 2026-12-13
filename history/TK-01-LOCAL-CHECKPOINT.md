# Checkpoint local — TK-01

**Estado:** `VALIDATED / SYNTHETIC_ONLY`.

TK-01 implementa Batch Processor privado com SQLite/WAL, fila, dependências, scheduler, workers, cache, invalidação, checkpoints, recuperação explícita, escrita atômica, exclusividade por workspace e CLI. CPU, memória, concorrência e timeout são aplicados por Job Object agregado no Windows; indisponibilidade bloqueia a onda afetada.

Foram preservadas as restrições: zero fonte original, Docker, VM, S2/S3, PW Reference, GATE-001 ou REA. Toda demonstração usa workspace temporário e valores sintéticos.

Validação LOTE-013: 24 testes, 22 aprovados, 2 skips por privilégios de link/reparse point; 20 demonstrações rastreadas. STOP persiste entre reaberturas, cancelamento ativo preserva checkpoint, e uma segunda instância é bloqueada pelo lock atômico do workspace.

Retomada: executar a suíte local, revisar `TK01-DEMONSTRATIONS.md`, e solicitar revisão humana antes de qualquer publicação ou de TK-02. Links/reparse points reais seguem `UNVERIFIED` quando a criação da fixture exige privilégio Windows.
