# LOTE-044-R1 — Fluidez e resposta direcional do movimento

**Estado:** `IMPLEMENTED / TESTS_BLOCKED (RAM do host abaixo do piso do perfil Econômico)` · nova aceitação humana `PENDING`
**Base:** `v0.1.62-lot044` (tag existente, não movida), commit `ada0046`. Sem push.
**Fonte:** `SRC-055`, autorização do proprietário (18/12/2026), após as validações MH01–MH09.

## Validação humana registrada

MH01–MH09 **aprovadas**, com ressalva: movimento visual entrecortado, pequenos saltos e baixa responsividade em mudanças rápidas de direção. O estado "aprovado" das nove etapas não é alterado; a ressalva é o objeto deste lote.

## Causa (análise do código, não medição em tela)

Combinação de três fatores, nenhum deles na grade em si:

1. **Velocidade visual maior que a cadência.** Passo ortogonal a cada 180 ms = 5,6 células/s, mas o herói andava a 7,5 células/s: chegava ao destino em ~133 ms e ficava parado ~47 ms a cada passo (para-e-anda). Na diagonal (destino a √2, custo √2 × 180 ms) a folga era maior.
2. **Latência do IPC somada à cadência.** O passo seguinte só era pedido com o canal livre e com o tempo do passo anterior esgotado; a ida e volta pelo host chegava depois do destino anterior ser alcançado, ampliando a pausa.
3. **Preço por direção.** O tempo acumulado era comparado ao custo da *nova* direção; ao trocar de ortogonal para diagonal o próximo passo esperava até 41 % a mais.

## Mudança (somente `game/client`; Core, contratos, `rea.client 0.2.0` e `Rea.ClientHost` inalterados)

- **Velocidade visual derivada da cadência** (`cells_per_second()`): velocidade constante em linha reta, sem folga; o diagonal percorre √2 na mesma velocidade, igual ao custo. `visual_speed` saiu de `controls.json`. `follow()` acelera de leve só quando o atraso passa de uma célula e nunca ultrapassa o destino.
- **Pedido com antecedência** (`lead_ms`): a latência é medida (média móvel) e o passo é pedido essa fração antes (máx. `max_lead` = 35 % do passo) para o destino seguinte chegar antes de o anterior ser alcançado. Continua um pedido por vez, sem fila.
- **Dívida de tempo** em vez de preço por direção: o custo é cobrado no passo enviado; trocar de direção não reprecifica. A média continua 1 passo por `step_ms` (diagonal √2): não se resolveu aumentando velocidade ou frequência. Soltar a tecla não perdoa a dívida, então toques ou trocas rápidas não vencem a cadência.
- **Rumo a coordenadas livres:** o seguidor visual já trabalha em `Vector3` por velocidade; a célula do Core é apenas o destino atual. Terreno e colisão podem fornecer outros destinos sem tocar na cadência. Nenhuma alteração estrutural do Core foi necessária, logo não há proposta pendente.

## Testes

- Suíte `movement` ampliada: toque rápido não vence a cadência; simulação de IPC (10, 40 e 70 ms) a 60 FPS com troca de direção a cada 2 s, exigindo ≤ 6 % de quadros parado, resposta a troca ≤ 1,5 passo e seguidor que nunca ultrapassa o destino.
- **Não executados.** O perfil Econômico exige 2.048 MiB livres para começar; o host tinha 0,7–1,0 GiB (navegador, WebView e VM). Foram feitas 12 tentativas em ~6 min, todas `BLOCKED` (exit 75), sem flexibilizar a contenção. Resultados, contagem de verificações e CI completa: `PENDING` até haver RAM livre.
- A análise acima vem da leitura do código e não de medição; a confirmação é a nova validação humana.

## Para testar de novo

Comando de execução em `game/README.md`; segurar D, depois alternar D/S/A rapidamente (diagonais incluídas) e girar a câmera.
