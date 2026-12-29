# Evidências direcionadas — LOTE060-A

## Encerramento técnico (`SRC-151`)

Estado `LOCAL_CONSOLIDATED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`. Aceite técnico do núcleo registrado nesta consolidação; aceite humano da oficina permanece para o LOTE060-B, ainda não autorizado. Estados anteriores de CI pendente são históricos.

Manifesto e resumo locais confirmam `20261229T115312Z-49536916`, `PASSED 175/175`, `cached=0`, `ran=175`, `reused=0`, `leftovers=0`, `reproducible=true`, `selective=false`, perfil `economic`, `elapsed_s=2203.2`, `cpu_s=1516.17`, `min_free_mib=4393`, `max_job_mib=394.3`, `max_sup_mib=32.6`. `git_head_status=VERIFIED`, motivo vazio e `git_head=3e7dc46a326a78677815f6ec7f15dec9bb1a9f1f`, igual ao HEAD Git e identificado como commit-base, não como as alterações locais testadas. O `source_tree_hash` do manifesto, `73f050855128f4872d840721e7c4f174d23726a06d1c703b938aad209884dcbf`, coincide com o cálculo atual pelo método da CI para fontes abrangidas em `game` e `toolkit`.

As autorizações e D60-01–06 aprovadas constam em `SRC-148`–`SRC-150`. Preservam-se os testes dirigidos relatados de Core 808/808, persistência 188/188 e validador 53/53, a migração de personagem caído e as medições da correção de anti-arbitragem abaixo. Contratos de cenário, resultado e cliente `0.18.0`, save `0.17.0` e compatibilidade histórica seguem conforme a decisão. A revisão independente anterior foi de leitura e não reproduziu os testes; a revisão pontual da correção também foi de leitura, sem snapshot independente anterior para comparar todo o escopo. Nenhuma conclusão universal de desempenho decorre das medições em uma máquina e uma execução por caso. Preservam-se as limitações de cobertura e as pendências históricas, inclusive migrações antigas de personagens caídos, LOTE058-B e memória do LOTE059-A.

Fonte `SRC-148`. Base `3e7dc46a326a78677815f6ec7f15dec9bb1a9f1f` (`v0.1.89-lot059a`). Estado: `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / NOT_COMMITTED`. [Decisões](../decisions/LOT-060-A-DECISIONS.md).

## Resultados (29/12/2026, sob `tools/contained.py`)

| Verificação | Resultado | Duração | Pico do job |
| --- | --- | ---: | ---: |
| Build `Release` completo, sem incremental | 0 avisos, 0 erros | 23,4 s | 211,2 MiB |
| `Rea.Core.Tests` | 801/801 | 8,9 s | 143,7 MiB |
| `Rea.Persistence.Tests` | 187/187 | 10,1 s | 127,5 MiB |
| `Rea.SimLab.Tests` | 53/53 | 3,7 s | 27,7 MiB |
| `test_validate_contracts.py` | 49/49 | 7,4 s | 28,4 MiB |
| `test_ci_resume.py` | 15/15 | 13,8 s nos testes | não transcrito |
| `test_ci_selective.py` | 27/27 | 28,0 s | 70,6 MiB |
| `test_crafting.py` (processos reais) | todas as checagens | 5,7 s | 46,0 MiB |
| Validador independente com as saídas da fabricação | 685/685 | 10,5 s | 31,1 MiB |
| Validador independente com as saídas das regressões e da fabricação | 1056/1056 | 23,7 s | 32,3 MiB |
| `make_region.py --check` | arquivos idênticos, geometria ok | 1,1 s | 14,1 MiB |

Regressões de ponta a ponta aprovadas: `trainer` (41,4 s; 208,8 MiB), `merchant` (22,3 s; 97,4 MiB), `travel` (16,9 s; 56,1 MiB), `long_travel` (16,7 s; 60,5 MiB), `quests` (8,3 s; 60,0 MiB), `vitality` (11,5 s; 90,9 MiB) e `world` (87,3 s; 149,9 MiB). Sem processos residuais; o menor mínimo livre observado nos resumos foi 2125 MiB, acima do piso de 2048 MiB, sem bloqueio nem exceção.

Replays históricos: 21 dos 22 goldens reexecutados no `Rea.Headless` saíram byte a byte. `field.result.json` difere só pela quebra de linha final do arquivo versionado (preexistente, do LOTE045-A); o JSON é igual. Nenhum schema ou fixture publicado mudou; `fixtures/index.json` só ganhou entradas.

## Verificações adicionais (`SRC-149`, 29/12/2026)

**Migração com personagem caído:** `A_fallen_hero_migrates_with_the_time_left_to_return_and_the_original_and_backup_stay` passa. Save `0.16.0` com o herói caído e 50 ticks por esperar → `0.17.0` no tick 0 com os mesmos 50; volta depois do mesmo número de ticks, com a mesma vida e posição que o original recarregado; payload do original e do backup `pre-crafting` idênticos ao anterior. `Rea.Persistence.Tests` 188/188 (15,9 s; pico 130,3 MiB). A primeira execução falhou por uma premissa do próprio teste (exigia tick atual maior que o prazo restante), corrigida no teste.

A espera de memória: a primeira tentativa de build foi recusada pelo supervisor (1264 MiB livres, piso 2048), sem exceção pedida; as verificações rodaram depois, com 3346–3860 MiB livres no início.

**Desempenho com catálogos sintéticos:** `game/tools/measure_crafting.py` (fora da CI), 64 receitas, até 4 materiais de 999 unidades, um só material comprado, nada fabricado à venda; 20 s por caso, sob o supervisor (86,5 s; pico do job 76,7 MiB). Profundidade é o número de receitas encadeadas. O tempo do Core inclui a partida do `Rea.Headless`.

| Catálogo | Profundidade | Python `economy` | Core |
| --- | ---: | ---: | ---: |
| Plano, sem cadeia | 1 | 0,001 s | 0,53 s |
| Cadeia de 1 material | 64 | 0,017 s | 0,27 s |
| Compartilhada de 4, rende 1 | 12 | 1,4 s | 0,29 s |
| Compartilhada de 4, rende 1 | 16 | > 20 s | 0,30 s |
| Compartilhada de 4, rende 1 | 64 | não medido (estouro em 16) | 0,29 s |
| Compartilhada de 4, rende 999 | 14 | 6,0 s | 0,45 s |
| Compartilhada de 4, rende 999 | 16 | > 20 s | 0,98 s |
| Compartilhada de 4, rende 999 | 18 | não medido | 4,3 s |
| Compartilhada de 4, rende 999 | 20 | não medido | > 20 s |

A validação do schema ficou abaixo de 0,1 s em todos os casos medidos.

**Defeitos encontrados (`OPEN`, não corrigidos):**

1. `validate_crafting.economy` recalcula o custo de cada item a cada uso: tempo exponencial em cadeias compartilhadas.
2. `Crafting.Economy` (Core) soma frações em `BigInteger` sem reduzi-las; com produto maior que 1 por execução, o denominador cresce exponencialmente com a profundidade. O cenário é válido pelo schema e pelas regras, e a carga não termina em tempo útil a partir de 20 receitas encadeadas (medido com 999; rendimentos menores apenas adiam, por inferência não medida). Por leitura de código, carregar um save lê e inicia o cenário embutido antes de compará-lo, então um save adulterado alcançaria o mesmo caminho.

Os catálogos atuais (2 receitas no pátio, 1 no Vale) não são afetados. Correção `PROPOSED`, local e sem mudança de arquitetura ou contrato: reduzir as frações pelo máximo divisor comum no Core, guardar o custo por item no validador e acrescentar um teste com cadeia compartilhada.

**Limitações da medição:** uma execução por caso, numa máquina; só a forma de cadeia acima; não foram medidos o replay completo do validador com esses catálogos, o pico de memória por caso nem os tetos de condições, ofertas e itens ao mesmo tempo.

## Correção de desempenho (`SRC-150`, 29/12/2026)

Os dois defeitos `OPEN` acima passam a `VALIDATED` como corrigidos no recorte medido; o registro anterior fica como histórico.

- **Core:** `Crafting.Economy` reduz cada fração exata pelo máximo divisor comum, depois de cada soma e divisão. Sem ponto flutuante.
- **Python:** `validate_crafting.economy` guarda o custo por item dentro da chamada (um catálogo); item que passa por volta não é guardado.
- Regras econômicas, contratos, saves, limites do supervisor e escopo inalterados.

**Antes e depois** (mesma máquina e mesmo script; o antes repete a medição anterior e acrescenta os casos perto do teto; 20 s por caso). Uma série para no primeiro estouro, por isso há casos não medidos.

| Catálogo (4 materiais) | Encadeadas | Python antes | Python depois | Core antes | Core depois |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rende 1 | 16 | 17,8 s | 0,001 s | 0,35 s | 0,34 s |
| Rende 1 | 18 | > 20 s | 0,002 s | 0,36 s | 0,31 s |
| Rende 1 | 64 | não medido | 0,002 s | 0,35 s | 0,33 s |
| Rende 999 | 14 | 6,7 s | 0,001 s | 0,43 s | 0,33 s |
| Rende 999 | 18 | não medido | 0,001 s | 3,4 s | 0,37 s |
| Rende 999 | 20 | não medido | 0,001 s | > 20 s | 0,33 s |
| Rende 999 | 64 | não medido | 0,003 s | não medido | 0,33 s |
| Usa 1, rende 997 | 32 | > 20 s | 0,001 s | > 20 s | 0,31 s |
| Usa 991, rende 997 | 64 | não medido | 0,004 s | não medido | 0,36 s |
| Fechada em volta (recusado) | 64 | 0,006 s | 0,005 s | 0,31 s | 0,33 s |

Depois da correção, todos os casos terminaram (53,5 s no total, contra 194,5 s; pico do job 39,4 MiB, contra 82,2).

**Regressões novas:** cadeias compartilhadas de 64 receitas com rendimentos altos e primos, empate de revenda e uma moeda abaixo no fim da cadeia, volta, custo fracionário em ramos que compartilham material e validade do custo guardado por catálogo.

**Testes dirigidos:** build limpo sem avisos (35,7 s; 212,3 MiB); Core 808/808; persistência 188/188; `test_validate_contracts` 53/53; `test_crafting` passa; validador independente 685/685 sobre as saídas de fabricação. Conferência temporária, fora do repositório: em 5000 catálogos pequenos sorteados (1881 recusados), o validador antes e depois deu as mesmas mensagens; em 250 deles, Core e validador deram o mesmo veredito.

**Limitações:** uma execução por caso, numa máquina; a forma de cadeia medida não prova o pior caso. Os denominadores reduzidos ainda podem crescer com rendimentos sem fator comum, limitados a 64 receitas; a medição perto do teto ficou na mesma faixa dos demais casos. Não rodaram CI integral, Godot nem as demais suítes de ponta a ponta.

## O que os testes cobrem

- **Positivos:** produto empilhável completa a pilha; cada equipamento ganha UID novo e o consumido não volta; lucro sobre material de esforço.
- **Recusas sem mutação:** sem conversa, fora de alcance, receita desconhecida ou de outro NPC, nível, condição, falta de material, material reservado, item no corpo, inventário cheio depois do consumo, pedido repetido ou adiantado.
- **Economia:** revenda com lucro e com empate, cadeia com custo fracionário, voltas entre receitas, conferidas no Core e no replay independente.
- **Determinismo:** mesmos bytes entre execuções, lotes de tamanhos diferentes, host e headless; golden `crafting-fight`.
- **Persistência e migração:** contagem e UIDs voltam do save; pedido antigo continua recusado; contagem adulterada recusada; `0.16.0` → `0.17.0` com backup `pre-crafting`, outro slot, original e cenário antigo intactos, segunda migração recusada; save migrado no Vale.

## Impacto na CI

167 → 175 etapas: 2 headless (`crafting-fight`), 5 recusas `v18-*` e `crafting-end-to-end`; a validação independente passa a receber três saídas a mais. As etapas existentes `validator-tests`, `tests` e `persistence-tests` incluem os testes novos. O mapa da CI seletiva já cobre os nomes pelos padrões existentes. Como contratos, Core, host, persistência e ferramentas mudaram, a próxima CI integral não deve reaproveitar resultados dessas áreas.

## Não executado

CI integral; suítes Godot (o cliente não mudou e não carrega o `0.18.0`); ponta a ponta de `client`, `field`, `terrain`, `region`, `behaviour`, `combat`, `abilities`, `items`, `loot` e `drops`; validação independente do SimLab.

## Ressalvas

- O `0.18.0` não tem interface: a oficina é do LOTE060-B, e o cliente Godot continua no `0.17.0`.
- A qualidade variável de `PCR-04` não existe.
- A visão `crafting` descreve o primeiro personagem, como as de mercador e instrutor; no pátio de testes, o ponta a ponta retira o `friend`.
- **Observação preexistente, por leitura de código, não testada nem corrigida:** `ToTrainer`, `ToMerchant` e `ToTravel` voltam o tick a 0 sem deslocar `Vitals.Revive`, que é um tick absoluto; um personagem caído num save migrado por elas pode esperar mais que o previsto. `ToLongTravel` e `ToCrafting` deslocam.
- As ressalvas dos lotes anteriores permanecem, inclusive o pico de 486,8 MiB do LOTE059-A e a associação de HEAD `UNVERIFIED` do LOTE058-B.

## Arquivos e como foram gravados

- **Ferramentas de edição de arquivo:** fontes C# (`Spatial/Crafting.cs` novo; `Quests.cs`, `Journal.cs`, `Model.cs`, `Field.cs`, codecs, `SpatialMigration.cs`, `SaveStore.cs`, `SpatialHost.cs`), testes C# e `.csproj`, ferramentas Python (inclusive `validate_crafting.py`, `test_crafting.py` e `derive_contracts_0_18.py`) e a documentação.
- **Geradores do projeto:** `derive_contracts_0_18.py` (quatro schemas), `make_fixtures.py` (fixtures, `index.json` e o golden `crafting-fight.result.json`) e `make_region.py` (`region-crafting-scenario.json`; os demais saíram idênticos).
- **Shell:** nenhuma gravação direta em arquivo versionado; só logs e saídas de teste em pastas temporárias fora do repositório.
