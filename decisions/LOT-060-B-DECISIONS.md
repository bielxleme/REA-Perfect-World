# LOTE060-B — oficina no cliente

**Publicação (`SRC-170`, 29/12/2026):** **`PUBLISHED / VERIFIED_WITH_CAVEATS`**. Commit `1a1dcc1edbb7380c827548ea2264007728dbe111`, tag anotada `v0.1.91-lot060b` (objeto `0c8084db4f1d643664aeb176b75ef1c4ea4eb226`), `main` local e remota e a tag remota no mesmo commit, árvore limpa e `source_tree_hash` igual ao da CI (`8d487f0a20455e8813068a04b6700559953d5a513e8e9a01b25d9e5db90474c9`), conferidos por leitura. A publicação foi feita pelo proprietário. Os "não publicado" e `NOT_COMMITTED` abaixo são históricos; as ressalvas permanecem.

**Estado anterior:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED` (29/12/2026, `SRC-169`; antes, `IMPLEMENTED_LOCAL / FULL_CI_PENDING`, e antes `HUMAN_ACCEPTANCE_PARTIAL / STABILITY_NOT_APPROVED`). [Evidências e roteiro de aceite](../history/LOT-060-B-VALIDATION.md).

**Fonte `SRC-169`:** CI reproduzível `20261229T224241Z-e4e9e37c` `PASSED 176/176`, `leftovers=0`, `HEAD` `0e4f10e` verificado, conferida contra a árvore local; 58 registros do supervisor classificados (55 recusas esperadas, 3 falhas simuladas, nenhuma contenção inesperada). Os "CI pendente" abaixo são históricos; as ressalvas permanecem. [Conferência](../history/LOT-060-B-VALIDATION.md#encerramento-técnico-e-ci-reproduzível-src-169-29122026).

**Fonte `SRC-168`:** o proprietário **aprovou D60-07 a D60-12** para o escopo do LOTE060-B e **confirmou o aceite humano geral** e a estabilidade satisfatória do perfil interativo de 1024 MiB nas condições avaliadas. Os `PROPOSED` e "aguarda aprovação" abaixo, sobre essas escolhas, são históricos. [Aprovação, ressalvas e pendências](#aprovação-final-pré-ci-src-168-29122026).

**Fonte `SRC-167`:** o proprietário **aprovou o aceite humano geral** com o perfil interativo de 1024 MiB e, sem evidência contrária, autorizou esse valor como **padrão experimental** do perfil. A aprovação geral substitui a "estabilidade geral não aprovada" de `SRC-155` **para o perfil interativo de 1024 MiB**; em 480 MiB o cliente com janela continua sem margem. D60-07 a D60-12 **seguem `PROPOSED`**. [Decisão e ressalvas](#aceite-humano-geral-e-padrão-de-1024-mib-src-167-29122026).

**Fonte `SRC-155`:** no aceite humano, o proprietário confirmou o funcionamento visual e a fabricação e registrou a estabilidade geral como **não aprovada** (travamentos e encerramentos intermitentes). Pediu diagnóstico de causa raiz antes de qualquer correção, sem alterar código de produção, limites ou supervisor.

**Fonte `SRC-156`:** seis execuções comparativas em janela autorizadas, com os limites atuais. Comprovado: o limite de 480 MiB nega alocações do cliente com janela, na base e na atual, com queda do Godot ou do Core em parte dos casos. A preservação de logs no bloqueio é `PROPOSED` e não foi implementada. Nenhuma correção, limite, CI integral ou publicação autorizados. [Diagnóstico](../history/LOT-060-B-VALIDATION.md#diagnóstico-de-causa-raiz-src-156-29122026).

**Fonte `SRC-157`:** autorizada e implementada a preservação de logs e evidências de falhas em `contained.py`, com testes dirigidos, sem mudar a contenção; o estado `PROPOSED` acima é histórico. O perfil interativo foi pedido apenas como proposta. Limites, renderizador, Core e funcionalidades do cliente inalterados; sem CI integral nem publicação. [Evidências e ressalvas](../history/LOT-060-B-VALIDATION.md#preservação-de-logs-e-evidências-src-157-29122026).

**Fonte `SRC-158`:** repetição de `test_ci_selective` sob o supervisor autorizada e feita; a falha não se reproduziu e não tem causa atribuída. Perfil interativo de 768 MiB `APPROVED` no conceito, sem autorização de implementação. [Resultados](../history/LOT-060-B-VALIDATION.md#repetição-do-seletivo-e-conferência-das-evidências-src-158-29122026).

**Fonte `SRC-159`:** autorizadas e aplicadas duas mudanças: o teste seletivo mostra o motivo da recusa e os novos registros do supervisor trocam o e-mail do Git por um marcador. Reaproveitamento, limites e critérios da CI inalterados; perfil interativo não implementado. [Resultados e limitações](../history/LOT-060-B-VALIDATION.md#motivo-da-recusa-no-teste-e-e-mail-do-git-src-159-29122026).

**Fonte `SRC-152`:** autorização expressa do proprietário para implementar exclusivamente o LOTE060-B sobre `ece22f0a6e3de87a126e95778288ff1730c6a20f`, tag `v0.1.90-lot060a`, conforme o planejamento apresentado e aprovado. O texto desse planejamento não está no repositório; este registro se baseia na mensagem de autorização.

**Publicação do LOTE060-A, conferida antes da implementação:** árvore limpa, `HEAD` = `origin/main` = `ece22f0a6e3de87a126e95778288ff1730c6a20f`, tag anotada `v0.1.90-lot060a` presente no remoto e apontando para esse commit. Os estados `NOT_COMMITTED` e "060-B não autorizado" dos registros do LOTE060-A são históricos.

## Requisitos aprovados pelo proprietário (`APPROVED`)

1. Oficina funcional do Artesão Caio, sobre a fundação de interface, janelas e tema existentes.
2. Receita, produto e materiais guardados, reservados e disponíveis.
3. Fabricação direta, individual e sem janela adicional; cada pedido validado pelo Core.
4. Sem cliques repetidos enquanto houver pedido pendente; sucesso só com evidência autoritativa; pedido na fila, enviado e respondido diferenciados.
5. Em estouro de prazo, sem reenvio automático; reconciliação após resposta tardia ou reconexão.
6. Segurança em pausa, perda de foco, fechamento da oficina e afastamento do NPC.
7. Cenário `0.18.0`, slots próprios e migração explícita, com backup e original preservado.
8. Viagem longa, minimapa, mapa regional, execução em segundo plano e cenários históricos mantidos.
9. Só a receita do tônico no Vale; o colete sintético continua nos testes.
10. `godot-crafting` na CI, com dependências, `seed_sources` e validação independente.
11. Medir latência, atualização da interface e memória, dentro dos limites do supervisor.

Não alterar Core, host, contratos, saves publicados ou supervisor sem aprovação específica. Sem CI integral, commit, tag, push ou reset.

## Como ficou

- **Cliente:** `client/workshop_panel.gd` (a oficina, dentro da janela da conversa), `client/craft_order.gd` (o pedido em andamento), ligações em `quest_layer.gd` e `region.gd`. Core, host, contratos, persistência, cenários e supervisor não mudaram.
- **Cenário padrão:** `region-crafting-scenario.json` (`0.18.0`), sem alteração no arquivo. Os cenários anteriores continuam com `--scenario`.
- **Pedido:** `craft` com o número que o Core publica em `crafting.next`, um por clique ou `Enter`. Estados: na fila, enviado, incerto, confirmado, recusado, não enviado, sem confirmação.
- **Confirmação:** só o evento `itemcrafted` do próprio personagem e receita na resposta que levou o pedido. Recusa: o código do Core (`rejected` ou erro). Sem uma coisa nem outra, "sem confirmação".
- **Saves:** slot `crafting`, automático `crafting-autosave`, F7 converte o `long-travel` (sem ele, o `long-travel-autosave`), só `0.17.0`.

## Escolhas de implementação (`APPROVED` para o escopo do LOTE060-B, `SRC-168`; antes, `PROPOSED`)

| ID | Escolha |
| --- | --- |
| D60-07 | A oficina é uma seção da janela da conversa, como a loja, e não uma janela nova; os números escolhem a receita e `Enter` fabrica |
| D60-08 | O pedido é acompanhado na cena, não na janela: fechar, afastar-se, pausar ou perder o foco não o esquece |
| D60-09 | Com motivo de recusa publicado, o botão continua ligado (quem recusa é o Core); só um pedido pendente o desliga |
| D60-10 | Uma resposta libera o botão: um segundo clique depois dela fabrica outra unidade |
| D60-11 | Depois de reconectar, o aviso "sem confirmação" fica à vista até o primeiro estado de outra origem (carregar ou reiniciar) |
| D60-12 | Em janela baixa, o título "Oficina" da seção sai para o conteúdo caber sem rolar; o nome do artesão está no título da janela |

## Perfil interativo (`PROPOSED`, `SRC-157`)

**Investigação (`SRC-165`, 29/12/2026):** itens 1 a 3 executados sem negativa: a memória volta sozinha cerca de 3 s após redimensionar, a um patamar, sem crescimento em 5 ciclos; o pico (até 865 MiB no cliente) também ocorre em cena vazia, sem atribuição ao driver. Isso corrige a leitura de retorno de `SRC-164`. **O padrão continua 768 MiB** e a escolha do valor segue `PENDING`. [Resultados](../history/LOT-060-B-VALIDATION.md#ciclos-restauração-sem-minimizar-e-cena-vazia-src-165-29122026).

**Medição (`SRC-164`, 29/12/2026):** com 1024 MiB, sem negativa, a demanda no redimensionamento foi de 815 a 828 MiB, com retorno parcial. **O padrão continua 768 MiB** por decisão do proprietário. A escolha do valor e a investigação do renderizador estão `PENDING`. [Resultados](../history/LOT-060-B-VALIDATION.md#medição-com-1024-mib-src-164-29122026).

**Situação (`SRC-163`, 29/12/2026):** as escolhas operacionais abaixo estão `APPROVED`. As seis execuções em janela foram feitas: sem queda e com os saves íntegros, mas com **alocação negada em 6 de 6** no redimensionamento. O **critério 3 não foi cumprido** e a meta de 80% não foi atingida. O padrão segue 768 MiB, `EXPERIMENTAL`, sem aumento automático; rever o valor é decisão `PENDING`. [Resultados](../history/LOT-060-B-VALIDATION.md#execuções-em-janela-no-perfil-interativo-src-163-29122026).

**Situação (`SRC-162`, 29/12/2026):** implementação do perfil **autorizada** e feita: `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / WINDOW_RUNS_PENDING / NOT_COMMITTED`, `EXPERIMENTAL`. Valores adotados: 768 MiB, 3600 s e 2304 MiB livres para iniciar; o Econômico não muda. O que esta seção diz abaixo sobre não estar implementado é histórico. As seis execuções em janela aguardam a disponibilidade do proprietário, e os critérios 3, 4 e 6 seguem `PENDING`. [Resultados](../history/LOT-060-B-VALIDATION.md#perfil-interativo-experimental-src-162-29122026).

Escolhas da implementação (`PROPOSED` em `SRC-162`, `APPROVED` em `SRC-163`):

- a ativação explícita é executar `game/tools/play.py`, sem opção adicional;
- o perfil só inicia o executável de `REA_GODOT` (recorte de "só para jogar e aceitar"; não é barreira de segurança, porque a variável define o executável);
- em `contained.py` mudou uma mensagem: a recusa por memória de um perfil que não é o Econômico deixa de chamá-lo de "Economic";
- os testes ficam em `test_play.py`, fora da CI, para que nenhum módulo dela referencie o perfil; em troca, a CI não detecta regressões nele.

**Situação (`SRC-158`, 29/12/2026):** a proposta do perfil de 768 MiB está `APPROVED` no conceito. A implementação **não está autorizada** (`PENDING`), e os números seguem sendo hipóteses até medição. O `PROPOSED` do título é o estado em que foi apresentada.

Perfil só para jogar e aceitar no cliente, separado do Econômico da CI. Nada disto está implementado, e os números são hipóteses: a demanda de memória sem o limite nunca foi medida.

| Parâmetro | Econômico (CI, não muda) | Interativo: padrão proposto | Faixa aceita |
| --- | --- | --- | --- |
| Memória do job | 480 MiB | 768 MiB | 640 a 1024 |
| Total com o supervisor | 512 MiB | job + 64 | derivado |
| Duração | 900 s | 3600 s | 300 a 7200 |
| Livre para iniciar | 2048 MiB | job + 1536 (2304 no padrão) | derivado |
| Livre em execução | 1024 MiB | 1024 MiB | fixo |
| CPU, processos, saída | 25%, 8, 8 MiB | iguais | fixo |

**Segurança:** entrada própria (por exemplo `tools/play.py`), que os módulos da CI não importam; orçamento e duração só por argumento, nunca por variável de ambiente; valor fora da faixa ou memória insuficiente recusados antes de criar processo, sem ajuste silencioso; o mesmo job sem fuga, observador da árvore, encerramento comprovado e registro de falhas; aviso em `stderr` cinco minutos antes do prazo (o jogo não o vê sem mudança no cliente).

**Critérios de aceite:**

1. `ECONOMIC` idêntico e a CI sem referência ao perfil interativo, provado por teste.
2. Fora da faixa e sem memória: recusa antes de qualquer processo.
3. As seis execuções em janela repetidas no perfil: nenhuma alocação negada, queda, morte do Core ou `BLOCKED`, com pico até 80% do orçamento; acima disso, rever o padrão.
4. Sessão manual de 30 minutos ou mais (combate, redimensionamento, árvore, missão, minimapa, minimização) sem queda e sem crescimento contínuo de memória nas amostras.
5. No fim do prazo: mensagem clara, registro gravado e save reaberto com o último estado confirmado.
6. Aceite humano do proprietário.

**Não resolve:** o acesso negado (erro 5) ainda sem causa, que continuaria a bloquear; quedas que não sejam de memória; e o host com menos de 2,3 GiB livres, em que o perfil recusaria iniciar (no dia desta proposta houve de 1,2 a 2,0 GiB).

## Encerramento da investigação de memória (`SRC-166`, 29/12/2026)

O proprietário considera **encerrada a investigação direcionada** de memória, com as limitações de `SRC-163` a `SRC-165` preservadas e a **meta de 80% não atingida**. O padrão do perfil continua 768 MiB até a avaliação do proprietário; a sessão de aceite usa 1024 MiB por argumento explícito. Aceite humano `PENDING`: [roteiro e comandos](../history/LOT-060-B-ACCEPTANCE.md).

### Candidatas a um lote futuro: otimizações gráficas (`PROPOSED`)

Nenhuma está autorizada nem teve o efeito medido.

| ID | Candidata | O que a motiva | O que falta saber |
| --- | --- | --- | --- |
| G60-01 | Conter redimensionamentos em sequência; medir com intervalos maiores que 3 s | A memória só volta cerca de 3 s após o último redimensionamento (`SRC-165`) | A hipótese de acúmulo não foi testada |
| G60-02 | Resolução interna fixa, esticando a imagem na janela | Buffers que acompanham o tamanho da janela | Muda a aparência; o pico também ocorre sem cena 3D, então o ganho pode ser pequeno |
| G60-03 | Comparar outro driver do Godot (por exemplo `opengl3_angle`) | Item 4 da investigação, não autorizado | Se muda o pico, sem atribuir causa antes de medir |
| G60-04 | Medir o custo de cada parte do conteúdo (terreno, objetos, criaturas, sombras, mapas) | `godot.exe` parado: 387 a 406 MiB no cliente contra 210 na cena vazia | Quanto cada parte consome |
| G60-05 | Liberar os buffers retidos depois de maximizar | 14 a 16 MiB a mais nos contadores do motor (`SRC-165`) | Se o motor permite e se vale a pena |
| G60-06 | Avaliar ferramenta existente de análise de memória antes de qualquer instalação | Os contadores do motor não explicam a maior parte do pico | Avaliação conforme GOV-005 |

## Aceite humano geral e padrão de 1024 MiB (`SRC-167`, 29/12/2026)

| Parâmetro do perfil interativo | Antes | Agora (`APPROVED`, perfil `EXPERIMENTAL`) |
| --- | ---: | ---: |
| Memória padrão do job | 768 MiB | 1024 MiB (também o máximo) |
| Faixa aceita | 640 a 1024 | 640 a 1024 |
| Duração padrão | 3600 s | 3600 s |
| Livre para iniciar, no padrão | 2304 MiB | 2560 MiB |
| Limites da CI (Econômico) | 480 MiB, 900 s, 2048 MiB | sem mudança |

Os "padrão 768 MiB" das seções acima são históricos. **Ressalvas que permanecem:** a meta experimental de 80% **não foi atingida** nas medições automatizadas (83,4% e 84,5% de 1024 MiB, `SRC-165`); não há margem acima do padrão, e o arraste manual da borda não tem medição; os critérios 3 e 5 do perfil não foram cumpridos ou executados, e o 4 (30 minutos com amostras) tem 22 min 27 s comprovados. [Evidências](../history/LOT-060-B-VALIDATION.md#aceite-humano-geral-e-conferência-das-evidências-src-167-29122026).

## Aprovação final pré-CI (`SRC-168`, 29/12/2026)

**Aprovado pelo proprietário:**

- **D60-07 a D60-12** (`APPROVED`), só no escopo do LOTE060-B. D60-10 inclui a consequência apresentada: dois cliques separados por mais que o tempo de resposta (cerca de 50 ms no host local) fabricam duas unidades.
- **Aceite humano geral** confirmado e **estabilidade satisfatória** do perfil interativo de 1024 MiB **nas condições avaliadas** (este computador, a sessão registrada), com o lote em `VERIFIED_WITH_CAVEATS`. O perfil continua `EXPERIMENTAL`; em 480 MiB o cliente com janela continua sem margem.

**Aceito como ressalva, não como comprovado:**

- duração comprovada de 22 min 27 s, abaixo dos 30 min pedidos;
- meta experimental de 80% **não atingida**;
- verificações sem registro (minimapa, mapa, redimensionamento, maximização, minimização, segundo plano, pausa, persistência depois de reabrir e as demais das [evidências](../history/LOT-060-B-VALIDATION.md#sessão-de-1024-mib)) continuam **sem aprovação individual**;
- dos critérios do perfil, o 3 não foi cumprido, o 4 não está comprovado por inteiro e o 5 não foi executado em janela.

**Saves reais:** usados nas tentativas fora do roteiro. Por decisão do proprietário, não são modificados, restaurados nem excluídos. [Registro](../history/LOT-060-B-VALIDATION.md#saves-reais-nas-tentativas-fora-do-roteiro-src-168).

### Pendências preservadas

| Área | Pendência |
| --- | --- |
| Interface | O Artesão Caio está sobre um objeto de 0,81 m e a 2,2 m da Mercadora Tessa; usa o visual da treinadora e não tem símbolo de artesão no minimapa e no mapa; o aviso de fim do prazo do perfil só aparece no terminal |
| Interface, sem teste | Minimizar com pedido pendente; indicador externo de janela sem resposta, inconclusivo |
| Cobertura da CI | CI integral do LOTE060-B (depois executada e aprovada, `SRC-169`); `test_play.py` fora da CI; a CI roda o Godot sem janela, então o foco real e o desenho não são cobertos por ela |
| Otimização gráfica | G60-01 a G60-06 `PROPOSED`; arraste manual da borda sem medição; nenhuma margem acima do padrão de 1024 MiB |
| Erros históricos | Acesso negado (erro 5) sem causa, visto de novo em duas tentativas de 480 MiB em 29/12; `KeyError: 'reused'` de `test_ci_selective` sem causa |
| Herdadas do LOTE060-A | Sem a qualidade variável de `PCR-04`; a visão `crafting` descreve o primeiro personagem; observação sobre `Vitals.Revive` em migrações antigas |

Nenhuma melhoria adicional está autorizada. CI integral, commit, tag, push e reset não foram feitos.

## GOV-005

Reutilizados: janela e tema do LOTE054, conversa e loja do `quest_layer.gd`, fila de comandos, previsão e ponte (prazo, resposta tardia, host perdido), slots e migração do `region.gd`, cadeia de suítes Godot e supervisor. Sem dependência, ferramenta externa ou instalação nova.

[Evidências, medições, roteiro de aceite e ressalvas](../history/LOT-060-B-VALIDATION.md).
