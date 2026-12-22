# LOTE-050-A — Regeneração natural, derrota e volta ao ponto seguro

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS`
**Base:** `b9c74ea` (tag `v0.1.74-lot049a`, publicada e confirmada no remoto pelo proprietário). **Encerramento documental:** sobre `94439326dcdaa6f71615f535442b44201f61633b` (`SRC-088`, 22/12/2026). Tag local anotada atualizada: `v0.1.75-lot050a` (ausência no remoto `origin` confirmada antes da atualização). Sem push.
**Fonte:** `SRC-079`, autorização do proprietário (21/12/2026). O LOTE-050 consolida a primeira região jogável:
- **050-A**, este lote: regeneração e derrota.
- **050-B**, que une o 050-B e o 050-C propostos: **não iniciado**.

**Parâmetros e valores:** `EXPERIMENTAL`.
**Decisões:** [LOTE-050-A](../decisions/LOT-050-A-DECISIONS.md) · [Encerramento, GD9–GD29 e prioridade de CI retomável](../decisions/LOT-050-A-CLOSURE-DECISIONS.md).

## Escopo e resultado

| Pedido | Resultado |
|---|---|
| Volta por pontos seguros desbloqueados; nesta etapa um ponto perto da Ilda, sem checkpoints | catálogo `vitality.havens` (1–16 pontos, `unlocked`) e lista por personagem `vitals.havens` no save; no Vale, *Acampamento da Ilda*; sem desbloqueio durante o jogo |
| Volta com 50% da vida máxima, sem recuperar a energia | `revival.life = 500` (por mil, ROUND_HALF_UP, mínimo 1); energia intocada |
| Recargas, missões, XP, nível, itens e Ouro preservados; derrota sem recuperar recursos nem tirar penalidades | recargas continuam correndo; reforços e enfraquecimentos continuam até expirar; XP, nível, itens, Ouro, diário e coleta automática intocados; só os danos contínuos terminam, como antes |
| Regeneração com a mesma taxa dentro e fora do combate, modificável por efeitos específicos | pulso fixo (`interval`, `life`, `energy`) para todo personagem de pé; novo atributo de efeito `recovery`, aceito só no `0.13.0` |
| Contratos anteriores preservados e migração segura | contratos `0.13.0` e save `0.12.0`; os anteriores aceitos como antes; `MigrateToVitality` do `0.11.0`, numa cópia com backup `pre-vitality` |

**Não alterado:** combate, habilidades, itens, drops, chão persistente, NPCs, diálogos e missões, além das regras dos contratos `0.1.0`–`0.12.0` e dos saves `0.1.0`–`0.11.0`. As criaturas continuam caindo e ressurgindo pelas regras do LOTE-046-C. Nada do 050-B foi feito: rastreador, kit, salvamento automático, confirmação do `R` e `journey`.

## Arquivos

| Arquivo | Papel |
|---|---|
| `src/Rea.Core/Spatial/Vitality.cs` | regras, carga e validação dos pontos, fase de regeneração e volta no fim do tick |
| `src/Rea.Core/Rpg/{Model,Effects}.cs` | `Vitals` por personagem, evento `Revived`, atributo de efeito `Recovery` |
| `src/Rea.Core/Spatial/{Field,Combat,Abilities,Model}.cs` | ligação da fase ao tick; o caído com vitalidade mantém recargas e efeitos |
| `src/Rea.Contracts/{ScenarioCodecV3,ResultCodecV2,ResultCodecV3,SaveCodecV2,SpatialMigration}.cs` | contratos `0.13.0`, save `0.12.0`, migração das missões |
| `src/Rea.Persistence/SaveStore.cs` | `MigrateToVitality` (backup `pre-vitality`) |
| `src/Rea.ClientHost/{Program,SpatialHost}.cs` | evento `revived`; `vitals` por entidade; estado `vitality`; F7 e `SAVE_NEEDS_MIGRATION` |
| `contracts/{scenario,result,client-response}-0.13.schema.json`, `contracts/save-0.12.schema.json` | esquemas novos, derivados por `tools/derive_contracts_0_13.py` |
| `client/region.gd`, `client/prediction.gd`, `client/vitality_autoplay.gd` | slot `vitality`, contagem até a volta, avisos, salto da vista; a previsão aceita o salto da volta; suíte Godot `vitality` |
| `client/region-vitality-scenario.json`, `tools/make_region.py` | cenário padrão da região com o ponto seguro |
| `tools/make_fixtures.py`, `fixtures/` | fixture `vitality-fight` com golden; 12 inválidas; índice |
| `tools/validate_vitality.py`, `tools/validate_contracts.py`, `tools/validate_loot.py`, `tools/test_validate_contracts.py` | replay independente do `0.13.0` e testes de adulteração |
| `tools/test_vitality.py`, `tools/ci.py` | ponta a ponta com o host real; etapas `vitality-end-to-end`, `godot-vitality` e `headless-vitality-fight`; `godot-quests` passa a pedir o cenário `0.12.0` |
| `tests/Rea.Core.Tests/{VitalityTests,TerrainTests}.cs`, `tests/Rea.Persistence.Tests/VitalitySaveTests.cs` e o `.csproj` | testes do Core, dos saves e do golden |

## Validação

| Verificação | Resultado |
|---|---|
| Core (`Rea.Core.Tests`) | 564 testes, 0 falhas. `VitalityTests` (12) cobre:<br>- versões e pontos iniciais;<br>- mesma taxa em combate e fora dele, sem passar do máximo;<br>- o modificador `recovery` (reforço, enfraquecimento, anulação; ataque e defesa não contam) e a recusa dele sem o bloco;<br>- derrota e volta da fixture: hora marcada, recusa enquanto caído, energia, recargas, reforço, XP, Ouro, itens e diário iguais, 50% da vida, alvos limpos e replay;<br>- enfraquecimento mantido e dano contínuo encerrado;<br>- espera com o ponto ocupado;<br>- ponto mais próximo e desempate pelo id;<br>- pontos inválidos; ponto sobre bloco.<br>Mais o golden `vitality-fight` em `TerrainTests` |
| Persistência (`Rea.Persistence.Tests`) | 146 testes, 0 falhas. `VitalitySaveTests` (4) cobre:<br>- salvar caído e carregar, com segmento novo, dando a mesma volta;<br>- seis adulterações recusadas (hora impossível, ponto repetido, fora de ordem, desconhecido, lista vazia, vitalidade numa criatura);<br>- migração das missões com backup e conflito;<br>- recusas `SAVE_OTHER_SCENARIO`, `SAVE_ALREADY_VITALITY` e `SCHEMA` |
| Fixtures | `vitality-fight` válida com golden: o herói cai no tick 34, volta no 94 com 625 de 1.250 e regenera em dobro sob o *Fôlego*. 12 inválidas, cada uma com o código e o caminho esperados, conferidos no Headless:<br>- 7 de esquema, 2 delas do `0.12.0` com `recovery` ou com o bloco;<br>- 4 de definição;<br>- 1 de regra (`ENTITY_DEFEATED`) |
| Validador independente | replay em Python do golden (424/424 verificações). 8 adulterações detectadas: volta com vida cheia, volta antes da hora, energia recuperada, recarga apagada, ponto trancado usado, regeneração maior, modificador ignorado, ponto esquecido. `test_validate_contracts.py`: 33 testes, 0 falhas |
| Ponta a ponta (`tools/test_vitality.py`) | Jornada no Vale pelo host real:<br>- missão aceita;<br>- o golem derruba o herói parado (tick 644);<br>- recusa enquanto caído;<br>- volta no tick 794, no acampamento, com 55 de 110;<br>- energia, Ouro, XP, nível, itens e missões iguais;<br>- três pulsos de regeneração em repouso.<br>Também: três processos iguais, replay no Headless, saves em combate, caído e depois da volta, e migração com backup e diário mantido. Validação independente dos artefatos: 500/500 |
| Suíte Godot `vitality` | 41 verificações, 0 divergências. Confere:<br>- contrato, slot e migração;<br>- ponto seguro vindo do Core;<br>- o golem derruba o herói parado;<br>- contagem e nome do ponto no título e no painel; herói fora da tela;<br>- volta: o herói está no acampamento, a vista também, sem deslizar; uma queda, uma volta, um salto;<br>- metade da vida e a mesma energia;<br>- previsão sem divergência na volta e ao andar depois;<br>- salvar, reiniciar e carregar.<br>A suíte `quests`, agora com o cenário `0.12.0` explícito: 155 verificações, 0 divergências |
| CI reproduzível | **PASS**, 121 etapas (ver abaixo) |

## CI reproduzível e linha de base

| Execução | Resultado |
|---|---|
| Linha de base `b9c74ea` (cópia limpa por `git archive`, fora do repositório) | primeira tentativa recusada (`BLOCKED`, 1.304 MiB livres); depois que o proprietário liberou memória, **PASS**, 114 etapas, build reproduzível |
| Lote, 1ª execução | interrompida pelo Claude Code por pouca memória no sistema, na etapa `loot-end-to-end`; as 82 etapas anteriores tinham passado. Não foi falha da CI |
| Lote, 2ª execução | **PASS**, 121 etapas. O relatório da suíte `vitality` mostrou **uma divergência** da previsão em 523 comparações, que a suíte não conferia: no tick da volta, a previsão do cliente ainda tinha o herói no lugar da queda |
| Correção | `client/prediction.gd` passa a tratar o salto da volta como já tratava a queda: posição do Core, contada à parte (`returns`), sem divergência. A suíte `vitality` passou a exigir zero divergências na volta e ao andar depois |
| Lote, 3ª execução, sobre a correção | **PASS**, 121 etapas, entre elas `vitality-end-to-end`, `godot-vitality`, `godot-quests` e `headless-vitality-fight`. Build reproduzível a partir de dois diretórios. Validação independente: 1.809/1.809, cobrindo goldens, saves, migrações e bancos da interface |

Perfil Econômico preservado, sem reduzir nenhum limite. Na execução final, a menor memória livre foi de 4.502 MiB.

## Procedência

Implementação própria; **nada baixado, instalado ou importado**. GOV-005: o Core, os validadores, as suítes, o cliente e os geradores existentes foram estendidos, e nenhum extrator, editor ou conversor foi desenvolvido. Nomes e textos são originais.

## Limitações

Ver [as limitações das decisões](../decisions/LOT-050-A-DECISIONS.md#limitações-conhecidas):
- cair com menos de 50% devolve 50%, ponto aberto para o proprietário;
- pontos só do catálogo;
- espera sem limite com o ponto ocupado;
- estado do primeiro personagem;
- regeneração sem atributos, classes ou equipamentos;
- R1 acrescenta queda visual e corpo no chão; ainda não há animação própria de volta;
- nome `recovery` partilhado com a habilidade de cura.

## Aceite humano

Roteiro NV01–NV10 em [decisões](../decisions/LOT-050-A-DECISIONS.md#roteiro-de-aceite-humano-cliente-com-janela). Resultado histórico inicial do 050-A base: **pendente**; encerrado documentalmente em `SRC-088` com aceite humano geral de `050-A`, `R1` e `R2` (`HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`), sem inferir resultados individuais para `NV01`–`NV10` (ver seção de encerramento abaixo).

## R1 — derrota visual

**Estado:** `IMPLEMENTED / AUTOMATED_VALIDATION_PASSED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. Autorização posterior do proprietário sobre a base local `fe69770` (`v0.1.75-lot050a`), sem alterar a tag nem iniciar o 050-B.

- Reutiliza o humanoide articulado: ao evento autoritativo `defeated`, o modelo que já está desenhado — inclusive aparência, equipamentos e transparência — é separado só para apresentação, cai e permanece no ponto da derrota durante a contagem já decidida pelo Core.
- A entidade lógica continua invisível enquanto está derrotada. No evento autoritativo `revived`, o corpo visual é removido e o humanoide é recriado no ponto seguro a partir do estado atual do Core; equipamentos voltam a ser lidos normalmente.
- Não altera vida, energia, recargas, efeitos, regras de derrota, contagem, ponto seguro, contratos, save, previsão, autoridade do Core ou determinismo.

**Validação direcionada:** suíte Godot `vitality`, 46 verificações, 0 divergências; uma queda e uma volta confirmadas. O proprietário aprovou o R1, sem inferir medições ou resultados individuais adicionais. A CI reproduzível completa permanece pendente de execução manual do proprietário.

## R2 — aproximação para habilidades dependentes de alvo

**Estado:** `IMPLEMENTED / INTEGRATED_VALIDATION_PASSED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS / REPRODUCIBLE_CI_PENDING`. Fontes: `SRC-079`, adendos `SRC-080`, `SRC-081`, `SRC-082` e `SRC-083`. Autorização posterior do proprietário sobre a base local `fe69770` (`v0.1.75-lot050a`), sem alterar a tag nem iniciar o 050-B.

- Reutiliza a ordem e a navegação determinística do ataque básico. Uma habilidade dependente de alvo, pedida fora de alcance ou sem linha de visão, permanece pendente sem custo enquanto o Core busca posição válida e recalcula a rota conforme o alvo se move.
- Se alcance ou visada se perderem durante a conjuração, o impacto é registrado como falho, sem custo nem recarga, e a mesma intenção volta à navegação. Alvo derrotado, inválido, inalcançável ou ressurgido segue a liberação/cancelamento já autoritativa; movimento manual ou `X` continuam cancelando a ordem.
- Habilidades autocentradas não entram nessa rota. Não houve mudança de contrato, save, parâmetros, autoridade do Core, obstáculos, determinismo, custo ou regras de impacto.

### Refinamento — Onda de Impacto híbrida

- A configuração atual já distingue a Onda de Impacto: `target: self`, raio não nulo e efeito nocivo. Essa combinação é agora híbrida, sem novo campo de contrato: sem alvo selecionado, a onda é conjurada no local atual; com inimigo válido selecionado, ele serve somente de guia para a aproximação.
- O alcance usado para chegar é o raio da onda; rota, obstáculos, linha de visão, alcance e recálculo por deslocamento continuam os de `Combat.Pursue`. No impacto, a área permanece centrada no personagem — nunca no inimigo-guia.
- Cura, fortificação e toda habilidade autocentrada sem área nociva permanecem no comportamento atual. Movimento manual e `X` cancelam; a ordem não cobra energia nem cria recarga até o impacto aceito.

**Validação inicial — substituída para este defeito:** a alegação anterior de aprovação dos testes direcionados não comprovava o binário efetivamente carregado pelo Godot; o aceite humano posterior recusou o comportamento com alvo distante. A evidência preservada não é usada como aprovação do fluxo integrado. A CI reproduzível completa permanece pendente de execução manual do proprietário.

### Correção posterior à rejeição humana

O proprietário relatou que, com `Slime A` selecionado e distante, a tecla `3` ainda conjurava no local. A investigação confirmou duas causas distintas:

- **causa principal comprovada:** o Godot carregava `Rea.Core.dll` compilado antes do refinamento híbrido. A comparação de datas dos artefatos mostrou o binário anterior às fontes R2; o host `Rea.ClientHost` e suas dependências foram recompilados localmente com o SDK validado `10.0.405`.
- **inconsistência adicional corrigida:** a previsão visual em `region.gd` usava `range` (zero) para qualquer habilidade configurada como `self`, enquanto o Core usa o `radius` quando a ordem híbrida tem um inimigo-guia. A previsão agora espelha esse alcance de aproximação; não decide dano, custo, recarga ou impacto.
- **configuração corrigida:** a inferência anterior promovia toda área nociva autocentrada ao modo híbrido, alterando indevidamente habilidades como `nova`. O campo opcional e `EXPERIMENTAL` `approachSelectedTarget` passa a declarar a opção por habilidade; só `shock-wave` a usa no cenário de vitalidade. A regra exige alvo próprio, raio não nulo e efeito nocivo. Não há mudança de save.

O roteiro Godot `vitality` ganhou uma verificação integrada: seleciona `slime-a` por clique do cliente, confirma a seleção autoritativa, aciona a tecla `3`, observa a ordem `shock-wave` com esse alvo, a aproximação antes do dano e o impacto único. A execução headless passou com **65 verificações, 0 divergências, 0 recusas, 0 mensagens perdidas** e host recompilado. Ela preserva a execução sem alvo e as autocentradas não ofensivas; não é uma nova CI completa nem substitui o aceite humano.

O proprietário também registrou duas falhas da CI manual na etapa `build`, ambas `CS8602` na antiga desreferência da ordem pendente, com memória suficiente. A correção final substituiu a supressão por uma guarda explícita da invariante antes do uso. O comando oficial de build da CI (`Rea.slnx`, `Release`, sem restore, sem incremental, nó único e compilação compartilhada desligada) passou com **0 avisos e 0 erros**. `AbilityTests` passou com **27/27**, e a integração Godot foi repetida depois desse build: **65 verificações, 0 divergências, 0 recusas e 0 mensagens perdidas**. A CI reproduzível completa permanece pendente.

### Correção após as ressalvas do novo aceite humano

O novo aceite registrou dois comportamentos: ciclos de preparação/reinício contra um `slime` em movimento e `ALVO_INVALIDO` quando a Onda era usada sem alvo visível. A reprodução integrada Godot → host recompilado → Core confirmou e cobre os dois modos pela tecla `3`:

- `approachMargin` é um campo opcional e `EXPERIMENTAL`, em unidades do Core, permitido somente na área autocentrada híbrida. A Onda de Impacto declara **1 m** de margem: diante de movimento, a navegação entra nessa margem antes da conjuração; o raio real, colisão, visada, custo, recarga e impacto não mudam. A margem reduziu os reinícios de conjuração da reprodução a zero.
- uma seleção existente mas já inelegível (por exemplo, alvo que deixou de existir, caiu ou deixou de ser inimigo) passa a ser ausência de guia ao receber uma nova Onda autocentrada. Assim, ela conjura no local sem `ALVO_INVALIDO`. Isto não altera o cancelamento autoritativo de uma ordem já pendente cujo alvo morra, ressurgir ou fique inalcançável.

A suíte `vitality` repetida no host atualizado passou com **71 verificações, 0 divergências, 0 recusas e 0 mensagens perdidas**, incluindo a Onda sem seleção, a seleção de `Slime A` em movimento, aproximação com impacto único e ausência de reinício por falha. O build oficial repetido passou com **0 avisos e 0 erros** e `AbilityTests` permaneceu em **27/27**. A CI reproduzível completa e o novo aceite humano continuam pendentes; não houve tag movida, push nem início do 050-B.

**Aceite humano geral:** o proprietário aprovou o resultado final do R2 e considerou o comportamento satisfatório. O aceite não infere resultados individuais de testes. A margem de aproximação de **1 m** permanece `EXPERIMENTAL`; evidências automatizadas e ocorrências anteriores permanecem preservadas. A CI reproduzível completa continua `PENDING`. Não houve tag movida, push, contrato, save nem início do 050-B.

### Regressão da CI manual após o aceite

**Estado:** `CORRECTED / DIRECTED_VALIDATION_PASSED / REPRODUCIBLE_CI_PENDING`. Fonte: `SRC-085`. A CI manual sobre `cf94657` compilou sem avisos nem erros, mas `Rea.Core.Tests` reportou duas falhas no golden `abilities-fight`: `Terrain_fixtures_match_the_committed_golden_results` e `Fixture_has_the_declared_verdict`, ambas terminando em `LEVEL_TOO_LOW` em `/commands/23/ability`.

- A comparação somente de execução com a base validada `fe69770` localizou a primeira divergência no tick `169`, não no comando `23`: `rime`, solicitada enquanto `power-strike` ainda era conjurada, era substituída por um ataque básico antes de iniciar. A perda de dano e XP acumulada tornou `lasting-wound` inelegível no comando posterior.
- **Causa comprovada:** ao aterrar uma habilidade, `Abilities.Land` apagava incondicionalmente a habilidade pendente da ordem. Assim, uma ordem posterior válida, que substituía a habilidade em conjuração, era descartada. A correção só consome a ordem cujo id acabou de impactar e preserva a ordem substituta para o tick seguinte.
- Nenhuma fixture antiga, requisito, recompensa, custo, nível, contrato, save, margem `EXPERIMENTAL` de 1 m nem comportamento de aproximação R2 foi alterado para aprovar testes.

**Validação dirigida após a correção:** build oficial `Release` com **0 avisos / 0 erros**; `Rea.Core.Tests` **565/565**; `AbilityTests` **27/27**; `Rea.Persistence.Tests` **146/146**; integração headless Godot → host recompilado → Core, suíte `vitality`, **71 verificações**, **0 divergências**, **0 recusas**, **0 mensagens perdidas** e **0 atrasadas**. A CI reproduzível completa não foi executada e permanece `PENDING`; sem tag movida, push ou início do 050-B.

### Revisão retomada de migração e validadores

**Estado:** `CHECKPOINTED / DIRECTED_VALIDATION_PASSED / REPRODUCIBLE_CI_PENDING`. Fonte: `SRC-086`. Após interrupção externa, as sete alterações não consolidadas foram preservadas no checkpoint Git local `refs/checkpoints/lot-050-a-r2-migration-validator` (`126ac46f9736fe1d104c115e0acf22fd7abdea13`), sem mudar branch ou tag.

- A migração de definição de `0.13.0` para contratos anteriores remove exclusivamente `approachSelectedTarget` e `approachMargin`, campos aditivos que não existem nas versões antigas; todas as demais entradas e definições permanecem inalteradas. `VitalitySaveTests` passou **4/4**.
- `validate_abilities.py` e `validate_combat.py` foram reconciliados com o Core: seleção-guia híbrida explícita, alcance pelo raio, margem configurada, retorno a busca após perda transitória de alcance/visada, preservação de ordem substituta e área ainda centrada no usuário. `test_validate_contracts.py` passou **34/34** e a validação independente dos contratos passou **424/424**, incluindo cenários anteriores.
- A cópia temporária do gerador `derive_contracts_0_13.py` reproduziu byte a byte os quatro schemas versionados (`scenario`, `result`, `save` e `client-response`). O proprietário já havia executado `make_region.py --check` com sucesso para este mesmo estado; essa execução foi reaproveitada, sem repetição.

Build oficial repetido: **0 avisos / 0 erros**. A CI reproduzível completa não foi executada; a tag `v0.1.75-lot050a` não foi movida, não houve push e o LOTE-050-B continua não iniciado.

### Divergência `godot-humanoid` da CI reproduzível

**Estado:** `CORRECTED / DIRECTED_VALIDATION_PASSED / REPRODUCIBLE_CI_PENDING`. Fonte: `SRC-087`. A CI reproduzível sobre `cdf1e6e` passou pelas 101 etapas anteriores e parou na suíte `godot-humanoid`: 157 verificações e uma divergência, `o percurso passou por defeat`.

- **Causa comprovada:** o R1 acrescentou o estado exclusivamente visual `defeat` a `Humanoid.STATES`, mas a verificação de transições ainda exigia que o percurso normal de locomoção passasse por todos os estados. Esse percurso cobre repouso, caminhada, corrida, salto e queda; ele não recebe um evento autoritativo de vitalidade e, portanto, não pode entrar legitimamente em derrota. Não houve regressão do Core, das regras de derrota, do balanceamento ou da rota do cenário.
- **Correção:** a suíte preserva integralmente o percurso original e adiciona uma verificação isolada do mesmo contrato público do modelo: com `defeated: true`, o humanoide alcança `defeat`, concentra o peso desse estado e cai visualmente. A validação de integração de vitalidade permanece separada e continua sendo a evidência da apresentação durante a contagem e da remoção no ressurgimento.
- **Ocorrência operacional:** quatro processos `godot.exe --headless --suite vitality` antigos (21/12/2026) foram reconfirmados pelo proprietário e encerrados exclusivamente após autorização. Duas tentativas iniciais não produziram relatório porque a invocação local usava `--path game`; a CI usa `--path game/client`. O erro operacional foi corrigido sem alterar produto ou teste. A execução exata com o caminho da CI passou com **159 verificações**, **0 divergências**, **0 recusas**, **0 mensagens perdidas** e **0 atrasadas**; 3.001 ticks aleatórios compararam 781 estados sem divergência.

O checkpoint local anterior à investigação adicional foi preservado em `refs/checkpoints/lot-050-a-godot-humanoid-defeat-coverage` (`0c1d3442539976b8b8aec9a89732d330b5f2ebe3`). A CI reproduzível completa não foi repetida naquele passo, a tag `v0.1.75-lot050a` não foi movida, não houve push e o LOTE-050-B continua não iniciado.

## Encerramento documental do LOTE-050-A, R1 e R2 (`SRC-088`)

**Estado final do lote:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS`.
**Fonte:** `SRC-088` (22/12/2026), sobre o commit `94439326dcdaa6f71615f535442b44201f61633b`.
**Registro decisório completo:** [decisions/LOT-050-A-CLOSURE-DECISIONS.md](../decisions/LOT-050-A-CLOSURE-DECISIONS.md).

- **CI reproduzível completa manual (sobre `94439326dcdaa6f71615f535442b44201f61633b`):** executada manualmente pelo proprietário com **PASS em 121 etapas** — Core `565/565`, Persistência `146/146`, SimLab `53/53`, validação independente `1.809/1.809`, SimLab independente `644/644`, Godot Vitality `71` verificações e `0` divergências, build reproduzível com `0` avisos e `0` erros, tempo acumulado das etapas `1.794,7 s`, memória livre mínima reportada `3.292 MiB`, pico por job `398,9 MiB`, `0` processos remanescentes e `0` pacotes vulneráveis detectados.
- **Aceite humano geral e preservação histórica:** registrado o aceite humano geral do `050-A`, `R1` e `R2` sem inferir resultados individuais de `NV01`–`NV10`. Permanecem integralmente preservados o histórico das falhas e correções (`SRC-079`–`SRC-087`), os checkpoints locais `126ac46f9736fe1d104c115e0acf22fd7abdea13` e `0c1d3442539976b8b8aec9a89732d330b5f2ebe3`, os registros de troca de executores multi-IA e o encerramento autorizado dos quatro processos `godot.exe` órfãos de 21/12/2026.
- **Parâmetros `EXPERIMENTAL` e pendências mantidas:** preservados todos os parâmetros `EXPERIMENTAL` (incluindo `approachSelectedTarget`, `approachMargin` de `1 m`, taxas de regeneração e `revival.life = 500`), a questão em aberto da queda com menos de `50%` de vida devolvendo `50%` (`PENDING`), a proposta `P4` do GateGuard (`PROPOSED`) e o estado **não iniciado** do `LOTE-050-B`.
- **Decisões conceituais e prioridades operacionais:** consolidadas as decisões `GD9`–`GD29` como `APPROVED / NOT_IMPLEMENTED` (com verificação de compatibilidade e seis pontos de atenção `PA-GD10`, `PA-GD12`, `PA-GD13`, `PA-GD23`, `PA-GD27` e `PA-GD29` reportados sem resolução unilateral), registrada a proposta técnica de CI manual retomável como próxima prioridade (`PROPOSED`) e documentadas recomendações operacionais de economia de cotas e prevenção de retrabalho multi-IA (`PROPOSED`, distintas das regras `P1`–`P3` `APPROVED`).
- **Tag local e escopo estritamente documental:** nenhum código funcional, contrato, schema, fixture ou teste foi modificado neste encerramento. Confirmada a ausência da tag `v0.1.75-lot050a` no remoto `origin` antes da atualização da tag anotada local `v0.1.75-lot050a`. Sem push.

### Relatório pré-commit de ferramentas por arquivo (`AGENTS.md` Regra 27 / `GateGuard` P2)

| Ferramenta utilizada | Arquivos criados ou alterados no encerramento documental |
|---|---|
| Ferramentas de edição de arquivo (`write_file` / `edit_file`) | `decisions/LOT-050-A-CLOSURE-DECISIONS.md` (novo), `history/LOT-050-A-CONSOLIDATION.md`, `decisions/LOT-050-A-DECISIONS.md`, `decisions/README.md`, `PROJECT_STATUS.md`, `CHANGELOG.md`, `DOCUMENTATION_INDEX.md`, `SOURCE_INVENTORY.md`, `MANIFEST.json` |
| Gerador autorizado do projeto (`tools/`) | Nenhum |
| Shell (`run_command`) | Nenhum arquivo gravado no repositório (`0` gravações pelo shell) |
