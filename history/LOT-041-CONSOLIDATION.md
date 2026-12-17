# LOTE-041 — B5: cliente gráfico experimental `0.0.1-E`

**Estado:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS`, somente com dados sintéticos. Aceite da demonstração jogável pelo proprietário: `PENDING`.
**Versão documental:** `v0.1.54-lot041` (base: `v0.1.53-lot040`, `3d3fd8d`).
**Fonte:** SRC-046 (autorização do proprietário, 17/12/2026; execução local).

## 1. Decisões do proprietário

| ID | Decisão `APPROVED` | Cumprimento |
|---|---|---|
| D41-01 | Autorizar o B5 sobre `v0.1.53-lot040` | seções 3–6 |
| D41-02 | Consultar decisões, roadmap, critérios e contratos; avaliar Godot, .NET, alternativas, dependências, segurança e licenças antes da adoção | seção 2 |
| D41-03 | Cenário 3D sintético, personagem, criaturas, câmera, movimento, seleção de alvos, combate visual e HUD de vida, energia, XP e nível com o estado do Core | seção 3 |
| D41-04 | Core como única autoridade das regras; aparência separada de atributos e mecânicas, sem monetização; recursos próprios, sintéticos ou licenciados; nada do PW | seções 3 e 6 |
| D41-05 | Validar integração, determinismo, sincronização visual, entradas inválidas, regressões e desempenho; perfil Econômico sem flexibilização (`BLOCKED` se não couber) | seção 5 |
| D41-06 | Complemento operacional da DEC-029 | [DEC-029](../decisions/DEC-029.md#atualização-lote-041-src-046--complemento-operacional) |
| D41-07 | Registrar a falha inicial do Toolkit no LOTE-040 e a necessidade de `verify` | [adendo do LOTE-040](LOT-040-CONSOLIDATION.md#adendo-do-lote-041) |
| D41-08 | Preservar contratos, Toolkit, Frente A e gates; sem B6, P6 ou integração real; commit e tag anotada, sem push | seção 7 |

## 2. GOV-005

Verificação local e uma busca pública em 17/12/2026; nada foi baixado nem instalado.

| Candidato | Compatibilidade | Segurança, procedência e licença | Resultado |
|---|---|---|---|
| Godot `4.7.2` padrão (já instalado) + GDScript + processo .NET | Sem C# no editor padrão; `OS.execute_with_pipe` conferido neste host | MIT; instalado por WinGet; Authenticode válido (`Prehensile Tales B.V.`); SHA-256 `ab1824f85bfd8e0e4128182c000c4003a3e042245b2967848d089b2a04b22424` | **adotado**: nenhuma dependência nova |
| Godot `4.7.2` edição .NET | Core no mesmo processo; exige `Godot.NET.Sdk`/`GodotSharp` (NuGet) | MIT (não conferido nesta busca) | não adotado: download e pacotes novos não autorizados |
| Stride, MonoGame, raylib-cs | .NET; exigem pacotes novos e mais código próprio | não auditados neste lote | não adotados |
| Unity, Unreal | Não instalados | EULA proprietária | não adotados |

O processo separado também garante por construção a D41-04: o GDScript não tem acesso ao Core nem às fórmulas. A escolha não impede a edição .NET depois.

## 3. Implementação

| Peça | Papel |
|---|---|
| `game/src/Rea.ClientHost` | processo .NET: `rea.client 0.1.0`, uma linha JSON por requisição (`state`, `command`, `result`, `restart`, `quit`); aplica `Battle.Step`; só referencia `Rea.Contracts` |
| `game/client/` | projeto Godot: cenário 3D em grade, formas primitivas, câmera que segue, teclado e clique, anel de alvo, números de dano e cura, HUD |
| `game/client/appearance.json` | forma, cor e escala por tipo ou id; só o cliente lê; nunca chega ao Core |
| `game/client/demo-scenario.json` | `rea.scenario 0.2.0` sintético: 1 personagem, 3 criaturas, grade 10×10 |
| `game/contracts/client-response-0.1.schema.json` | contrato novo das respostas; os anteriores não mudam |
| `ScenarioCodecV2.ParseCommand` | único acréscimo em código existente: um método público para ler um comando avulso |

- **Estado real:** vida, energia, XP, nível, máximos e proporções vêm de `Battle.Derive` e das fórmulas do Core. Valores chegam como texto; o GDScript não calcula.
- **Comando recusado:** `Step` não altera o estado; o cliente mostra o código e continua.
- **Política das criaturas** (sintética, `EXPERIMENTAL`, no host, não é regra do jogo): após cada ação do personagem, cada criatura viva o mira e ataca; se o Core recusar por distância, vagueia. Escolher alvo não passa a vez. Criaturas não aceitam comandos do cliente.
- **Reprodução:** `result` devolve os comandos aceitos e o `rea.result 0.2.0`; o mesmo cenário com esses comandos no `Rea.Headless` dá o mesmo documento byte a byte. A sessão é limitada a `1000` comandos para caber no contrato.
- Versão dos assemblies: `0.0.1-e.1` (o `LabVersion` do Simulation Lab permanece `0.0.1-d.1`: o laboratório não mudou).

## 4. Falhas e achados

- **Contenção (preexistente, vale para LOTE-039 e LOTE-040):** um programa que não é Python, iniciado pelo Python da Microsoft Store dentro do job, **sai do Job Object** (conferido com `IsProcessInJob`; pico medido de `10,6` MiB para um Godot que usa ~70). Os `dotnet` filhos das etapas em Python (interrupção, Simulation Lab, protocolo do cliente) tiveram só os limites de tempo e os pisos de RAM, **não** os tetos de CPU, memória e processos. As etapas lançadas direto pelo supervisor não são afetadas. Por isso a CI executa o Godot direto (host conferido dentro do job). Corrigir as demais etapas exige decisão própria.
- A primeira CI do lote falhou num teste que fixa a versão dos assemblies (`0.0.1-d.1`); o valor foi atualizado.
- Várias execuções foram bloqueadas pelo piso de 2.048 MiB livres (código `75`), sem exceção ao piso.
- Toolkit (código inalterado): uma execução com a RAM caindo a `1.537` MiB teve `26` falhas e `2` erros, pois os testes recusam iniciar abaixo do piso; com folga, `218` testes, `4` SKIP, `0` falhas ([resumo](lot041/toolkit-summary.txt)).

## 5. Evidências

CI `--reproducible`, SDK `10.0.405`: `PASS`. Medidas por etapa em [`lot041/ci-summary.json`](lot041/ci-summary.json).

| Verificação | Resultado |
|---|---|
| Auditoria NuGet dos 11 projetos; build | nenhum pacote vulnerável; nenhuma dependência nova; `0` avisos |
| Testes C# | Core `147`, persistência `38`, Simulation Lab `53`; `0` falhas, `0` SKIP |
| Protocolo do cliente | `1.113` verificações: schema em toda resposta, 24 entradas inválidas sem efeito no estado, dois processos idênticos, reinício, replay no `Rea.Headless`, teto de 1.000 |
| Godot headless (2 execuções) | `670` verificações cada, `0` divergências entre tela e Core (posição, visibilidade, rótulos, barras, textos, nível) |
| Aparência × mecânica | com outra aparência, o resultado do Core é idêntico byte a byte |
| Comportamentos | mover, alvo (Tab e clique), dano (ataque e habilidade), cura, equipar, consumir, XP e nível 3, por eventos de entrada sintéticos |
| Contratos, validador independente | `154/154` |
| Regressão B1–B4 | supervisor, validador, interrupção `58`, Simulation Lab `72/72` e `644/644` |
| Build reproduzível | assemblies idênticos em outra pasta |
| Desempenho, janela (GL Compatibility, RTX 4050) | 60 FPS; quadro médio `16,73` ms, p95 `16,67`, máximo `27,4`; pico do job `269,9` MiB (execuções anteriores até `334`) + supervisor `17,9`, dentro de 512 MiB; CPU limitada a 25% ([relatório](lot041/client-window-report.json)) |

![Cliente sintético em execução](lot041/client-screenshot.png)

Captura própria do cliente deste lote (formas primitivas e fonte padrão do Godot); não contém recurso do PW.

| Assembly | SHA-256 |
|---|---|
| `Rea.Core.dll` | `cd2bf1be3c2b5f5939a817527ed0a586c474457173cf591ec3b17884b230f3dc` |
| `Rea.Contracts.dll` | `722d7a0f9aa194ddd114985e495ca2de45f0378e220f11720d55c0f8c8d1d067` |
| `Rea.Headless.dll` | `e87881eb4009c40828eae1f39d083e94ccd2b87adedc24527da40da45e30c5c2` |
| `Rea.Persistence.dll` | `326bc306579b49389c4276bd6d711813e9f6997b3b94a214c4a503c45770f9bc` |
| `Rea.SaveTool.dll` | `d47fc517e4625960d4f641845451ded9a49fdda2ada426b9efc9d6a83eceeaba` |
| `Rea.SimLab.dll` | `04d6d1f283eb4014fff31ffdeab309c7cba6977cc2995bd1be74d55bb02b48a6` |
| `Rea.SimTool.dll` | `dfc0ce70ac46b5c95e482cbf14b6108fba4457f4553fc47192f3e91cdeec81b3` |
| `Rea.ClientHost.dll` | `c2e567f98129125f3934ae63d748c89425bf7fd8377842c732e33c80c7bf411a` |

### Segurança

- Sem rede: o cliente só abre o `dotnet` indicado, com o host e o cenário. `--dotnet`, `--host`, `--scenario`, `--appearance`, `--report` e `--screenshot` vêm de quem executa; não há entrada remota.
- Requisição até `4.096` bytes (excesso descartado sem ir à memória), profundidade `4`, chaves duplicadas e campos extras recusados; comandos validados pelo mesmo leitor do contrato `0.2.0`.

## 6. Reprodução

Ver [`game/README.md`](../game/README.md#cliente-gráfico-b5).

## 7. Limitações e preservado

- Demonstração mínima: um personagem, formas sem animação esquelética, sem áudio, sem salvar/carregar pela tela (o roadmap citava B3 como dependência; o cliente ainda não usa a persistência).
- A leitura do pipe é bloqueante: um host travado congela a janela. Sem tempo limite no cliente.
- Teclado e mouse testados por eventos sintéticos, não por uma pessoa. A jogabilidade é aceite do proprietário.
- Os 60 FPS são o teto configurado, não capacidade máxima. Um host Windows x64 e uma GPU.
- `contained.py` encerra o jogo após `900` s; sem ele, o perfil Econômico não se aplica.
- Sem exportação de binário do Godot (não há modelos de exportação instalados nem autorização).

Preservados: contratos `0.1.0`/`0.2.0`, `rea.save 0.1.0`, `rea.simlab` `0.1.0`, código do Toolkit (`git diff` vazio em `toolkit/`), perfil Econômico, `GATE-001/002/003`, Frente A, inventário `60.354`, `111` fórmulas. Nenhum dado do PW, B6, P6, monetização ou push. B6 continua `PROPOSED`.

## Adendo do LOTE-041-R1

Registrado em 17/12/2026 (SRC-047); o texto acima é preservado. A causa do achado da seção 4 foi identificada (política de app desktop do Python da Store) e corrigida; o `client-end-to-end` e a regressão do Toolkit foram revalidados com a árvore contida. As 26 falhas e 2 erros do Toolkit foram classificados como bloqueio pelo piso de RAM. [Registro](LOT-041-R1-CONSOLIDATION.md).
