# SIM-RECOVERY-BALANCE-001 — Laboratório independente de recuperação

**Classificação:** RECONSTRUCTED_PARTIAL  
**Decisão relacionada:** DEC-017 (`PENDING`); fórmulas e estados observados permanecem `EXPERIMENTAL`.  
**Fonte de observação:** SRC-005, Lote 4B.  
**Implementação local:** [lot04-recovery-lab.html](lot04-recovery-lab.html) e [lot04-recovery-lab.js](lot04-recovery-lab.js).

## Escopo recuperado

O laboratório reúne três relações explicitamente visíveis na proposta de DEC-017:

- perda de experiência limitada ao nível atual e desgaste contextual;
- janela de incapacitação com vitalidade e retorno decrescente;
- custo de reparação proporcional ao desgaste.

Também apresenta os perfis de recuperação de HP/EP renderizados na tabela original. O estado inicial de derrota reproduz o painel observado: nível 100, 45% de progresso, combate contra criaturas, 90% de durabilidade, sem assistência, aproximadamente 3.991 XP perdidos e 85% de durabilidade restante.

## Limites da reconstrução

- não é código recuperado da conversa original nem implementação do jogo;
- limites, passos e persistência dos controles originais não foram recuperados; os controles deste arquivo usam faixas locais para inspeção;
- o parâmetro `K` da janela de incapacitação é uma configuração local explícita, pois não foi exibido;
- o desconto profissional estava visível no Repair Lab, mas sua regra não foi exibida; nesta reconstrução ele é aplicado de forma transparente como multiplicador local;
- DEC-017 não está aprovada. O laboratório não transforma percentuais, perfis ou exemplos em regra de produção.

Consulte [LOT-04B](../history/recovery_batches/LOT-04B.md) para a evidência, [FORMULA_CATALOG.md](../mathematics/FORMULA_CATALOG.md) para FML-071–FML-078 e [RECOVERY_GAPS.md](../history/RECOVERY_GAPS.md) para as lacunas.
