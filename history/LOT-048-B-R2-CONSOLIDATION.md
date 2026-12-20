# LOTE-048-B-R2 — Chão persistente, sem perda de recompensas

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `211b42a` (`lot 048-b r1`). Tag `v0.1.72-lot048b` **não movida**; nenhuma tag nova. Sem push.
**Fonte:** `SRC-070`, autorização do proprietário (20/12/2026), alternativa A da proposta técnica.
**Parâmetros e valores:** `EXPERIMENTAL`.
**Decisões:** [LOTE-048-B-R2](../decisions/LOT-048-B-R2-DECISIONS.md).

## Escopo e resultado

| Pedido | Resultado |
|---|---|
| Teto de 10.000 drops persistentes | `loot.capacity` no cenário (1 a 10.000); o Vale usa 10.000. Sustentável nas medições abaixo |
| Pausa de ressurgimento | cada criatura viva reserva vaga para o que pode deixar; sem vaga, a derrotada espera e volta sozinha quando há coleta |
| Agrupamento | até 2 m, com caminho reto (obstáculo e desnível impedem), mesmo item, respeitando o limite da pilha; equipamentos nunca se juntam |
| Transmissão | os 128 mais próximos até 40 m e o item que está sendo buscado; o resto continua no estado e responde às mesmas regras |
| Sem perdas | nada é descartado, coletado à força, expirado antes do prazo nem guardado em depósito |
| Avisos | a 80% da capacidade, na suspensão e na retomada; o HUD mostra a situação enquanto durar |
| Integridade | determinismo, identidades e lugares preservados; migração explícita com cópia de segurança |

- **Contratos novos:** cenário, resultado e protocolo do cliente `0.11.0`; save `0.10.0`. O `0.10.0` e anteriores dão os mesmos resultados de referência e mantêm o teto de 256 do R1.
- **Protocolo:** o estado ganha `ground` (`total`, `capacity`, `held`); o resultado e o save levam o chão inteiro.
- **Cliente:** `region.tscn` usa `client/region-world-scenario.json`; slot `world`; F7 migra o `drops` e, se ele não existir, o `loot` e o `items`, com cópia `pre-world`.

## Regras

1. Uma criatura só ressurge se `drops no chão + reservado aos vivos + o que ela pode deixar ≤ capacidade`. O que ela pode deixar é o pior caso da tabela (Ouro, se houver, e um por item).
2. Como a vaga é reservada antes, uma criatura viva sempre tem onde deixar a recompensa: não há caminho de perda.
3. O cenário é recusado se a capacidade for menor que a soma do que todas as criaturas podem deixar (`INVALID_DEFINITION` em `/loot/capacity`); no Vale, 11.
4. A suspensão é derivada do estado (criaturas com o prazo vencido e sem vaga); não há campo novo nas criaturas.
5. A migração que não cabe é recusada (`SAVE_GROUND_FULL`) sem escrever nada.

## Medições

Dados sintéticos, desta máquina, fora do job do CI: 9.989 drops (mais as 11 vagas reservadas), 9.789 sob o personagem.

| Medida | Valor |
|---|---|
| Carregar o save recém-semeado | 0,4 s |
| Resposta do host | 46,5 KiB |
| Pedido de 8 ticks parado, média / p95 | 2,6 a 3,1 ms / 7 a 9 ms |
| Pedido de 8 ticks coletando sobre a pilha, média / p95 | 4,0 a 4,4 ms / 6 a 7 ms |
| Segmento cheio (10.400 comandos): salvar / carregar | 0,5 a 1,6 s / 0,7 a 1,8 s |
| Tamanho do documento do save | 2,7 MiB (limite de 8 MiB) |
| Banco de saves | 5,1 MiB |
| Pico de memória do host: jogando / carregando | 121 a 128 MiB / 75 MiB |
| Cliente sem janela: redesenho do chão, mediana / máximo | 0,3 ms / 0,5 ms |

**Ajuste feito por causa da medição.** Na primeira tentativa, um segmento inteiro (27.000 ticks) com o chão cheio levava **10,1 s para salvar e 6,5 s para carregar**. Sem mudar a arquitetura, o segmento passou a fechar a cada `27.000.000 / drops` ticks (2.700 no teto); jogando os mesmos 27.000 ticks depois disso, salvar levou 1,1 s e carregar 1,8 s.

**Margem do save.** Um segmento aceita no máximo 32.768 comandos. Somando os piores casos de chão, comandos e eventos, a estimativa fica abaixo de 7 MiB, dentro do limite de 8 MiB. É cálculo, não medição.

## GateGuard e governança

Os arquivos-fonte foram alterados somente pelas ferramentas de edição, com o GateGuard ativo. Schemas, cenários, fixtures e o arquivo de referência saíram dos geradores do projeto e do `Rea.Headless`.

## GOV-005

Nenhuma ferramenta, biblioteca ou material novo: estado, saves, navegação e formas já existentes cobrem o necessário. Nada foi baixado ou instalado.

## Validação

| Item autorizado | Onde |
|---|---|
| Conservação de recompensas | `LootTests.World`, `test_world.py` (jornada e carga), replay independente |
| Agrupamento (2 m, parede, desnível, pilha) | `LootTests.World` |
| Coleta, inclusive de drop não transmitido | `test_world.py` (proximidade), Godot `world` |
| Expiração configurada | `LootTests.World`, arquivo de referência `world-fight` |
| Capacidade reservada e retomada | `LootTests.World`, arquivo de referência `world-fight`, `test_world.py` (chão mínimo e sessões aleatórias), Godot `world` |
| Persistência e migração | `DropSaveTests.World`, `test_world.py` |
| Desempenho sob carga | `test_world.py` (10.000), Godot `world` |
| Integridade | validador independente; 4 adulterações do arquivo de referência |
| Regressões | CI completa; a suíte `drops` passa a pedir o cenário `0.10.0` explicitamente |

## Limitações conhecidas

1. Aceite humano pendente; nenhum resultado humano é presumido.
2. Com o chão no teto, o histórico reproduzível de um save cobre no máximo cerca de 90 s; o estado é sempre completo.
3. Se o jogador não coletar, as criaturas deixam de ressurgir. É o efeito pretendido da proteção, e fica para avaliação depois de jogar.
4. A tela mostra no máximo 128 drops; os demais aparecem à medida que o personagem se aproxima e os mais próximos são coletados.
5. A reserva usa o pior caso, então a suspensão pode começar um pouco antes de o chão estar de fato cheio.
6. 10.000 drops foram medidos com três criaturas e um personagem; mais entidades, um mundo maior ou uma máquina mais fraca pedem nova medição. O particionamento regional fica registrado, sem implementação.
7. No cliente, a medição é sem janela; não mede a GPU sob carga.
8. A migração zera o relógio da sessão, como as anteriores.

## Roteiro de aceitação humana

Execução: `godot --path game/client res://region.tscn` (com `REA_DOTNET` definido e a solução compilada em Release, como em `game/README.md`).

| ID | Verificação | Esperado |
|---|---|---|
| PW01 | Com um save do 048-B-R1, apertar F7 | Migra para o slot `world`; os drops continuam nos mesmos lugares; o save antigo continua lá |
| PW02 | Apertar F7 de novo | Mensagem clara de que o destino já tem save; nada muda |
| PW03 | Derrotar criaturas várias vezes sem coletar | Os drops se acumulam, materiais e Ouro próximos se juntam, nada some |
| PW04 | Coletar com clique, `Z` e `V` | Como no R1 |
| PW05 | Afastar-se e voltar | Os itens continuam onde caíram |
| PW06 | F5, fechar, reabrir e F9 | O chão volta igual |
| PW07 | Chão cheio (ver abaixo): olhar o HUD ao carregar | Aviso de chão quase cheio com os números; só os itens próximos desenhados |
| PW08 | Chão cheio: derrotar o `slime-b` e esperar | Aviso de ressurgimento suspenso; ele não volta e nada desaparece |
| PW09 | Chão cheio: coletar alguns itens | Ele volta sozinho, com aviso de retomada |
| PW10 | Avaliação geral | A pausa de ressurgimento incomoda? Os avisos são claros? O agrupamento ajuda? |

**Para PW07 a PW09** (10.000 drops são impraticáveis de produzir jogando): `python -B game/tools/test_world.py <dotnet> <pasta> load` gera `<pasta>/world-gui.db`. Abrir o jogo com `-- --slot full --saves <pasta>/world-gui.db` e apertar F9. Esse arquivo é separado e não toca nos saves do jogador.

## Fechamento da validação

`python -B game/tools/ci.py --reproducible` (SDK 10.0.405, Godot 4.7.2, perfil Econômico): **PASS**, 105 etapas, sem processos remanescentes, compilação idêntica em dois diretórios e sem avisos.

Foram duas execuções: a primeira foi encerrada pelo ambiente por falta de memória do sistema, sem falha de teste (já passara pelas etapas do .NET e dos saves); a segunda, completa, é a registrada.

| Verificação | Resultado | No R1 |
|---|---|---|
| Testes do Core / Persistência / SimLab | 490 / 139 / 53, sem falhas | 467 / 134 / 53 |
| Validador independente de contratos | 1.525/1.525 | 1.403/1.403 |
| Testes do validador / do contentor | 29 / 48 | 27 / 48 |
| `test_world.py` (novo) | jornada, determinismo, saves, migração, proximidade, sessões aleatórias e 10.000 drops: todas as conferências passaram | — |
| `test_drops.py` / `test_loot.py` / `test_items.py` / `test_abilities.py` / `test_combat.py` / `test_behaviour.py` | 16.945 / 5.245 / 3.385 / 4.469 / 4.017 / 2.227 | iguais |
| Protocolos cliente / espaço / terreno / região | 1.256 / 855 / 528 / 1.578 | iguais |
| Godot `world` (nova) | 58 | — |
| Godot `drops` / `drops-crowd` | 93 / 116 | iguais |
| Godot `loot` / `items` / `abilities` / `combat` / `behaviour` | 72 / 110 / 103 / 70 / 56 | iguais |
| Godot `region` / `humanoid` / `creatures` / `region-persistence` | 2.147 / 156 / 327 / 44 | iguais |
| Godot `terrain` / `terrain-persistence` / `robustness` / `movement` | 3.341 / 83 / 506 / 2.399 | iguais |
| Simulation Lab: ponta a ponta / validador | 72/72 / 644/644 | iguais |

Dentro do perfil Econômico (CI), com 9.989 drops: carga de 0,35 s, resposta de 46,5 KiB, pedido médio de 2,9 ms (parado) e 3,8 ms (coletando), salvar 1,6 s e carregar 1,8 s um segmento cheio, documento de 2,7 MiB, host até 133 MiB. No cliente sem janela, redesenho de 0,27 ms (mediana), 128 drops desenhados, 667 nós, memória estática de 60 MiB e job de até 190 MiB.

**Recursos:** menor memória livre 3.553 MiB (piso de 2.048); maior pico de uma etapa 395 MiB.

**Verificação visual:** a suíte `world` rodou em janela, fora do job (o supervisor bloqueou a captura da janela por tamanho de saída; a execução direta imprime 416 bytes), com 58 conferências sem divergência e capturas do chão cheio e do aviso de suspensão. Os avisos aparecem e são legíveis; o texto do HUD passa por cima dos nomes dos drops no mundo, o que é só sobreposição de desenho. Isso não substitui o aceite humano.

**Defeitos encontrados e corrigidos neste lote:** uma expectativa de teste ignorava que o Ouro de duas criaturas próximas se junta (comportamento correto); o aviso de 80% do HUD usava o estado da resposta anterior; e a suspensão só conta depois do prazo de ressurgir, o que a primeira versão da suíte do cliente não esperava.

## Encerramento documental — aceite humano

O parecer humano geral sobre o R2 foi satisfatório, com evidências visuais apresentadas pelo proprietário. O aceite é registrado como `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. É uma avaliação geral: **nenhum resultado individual é inferido para `PW01`–`PW10`**. Evidências automatizadas, limitações, a ocorrência do GateGuard e as interrupções da CI por memória permanecem inalteradas; o teto de 10.000, o raio de 40 m, os 128 transmitidos e a reserva pelo pior caso continuam `EXPERIMENTAL`. Medições e estimativas estão distinguidas no [encerramento](../decisions/LOT-048-B-CLOSURE-DECISIONS.md).

## Controles

- Nada foi baixado, instalado ou publicado; sem push.
- Comércio, refinamento, raridade avançada, monetização e visual de equipamentos não foram implementados; LOTE-048-C não iniciado.
- Toolkit, Frente A, gates e pendências anteriores inalterados.
