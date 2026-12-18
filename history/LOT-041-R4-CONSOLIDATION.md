# LOTE-041-R4 — Comunicação cliente/host sem bloqueio (P04) e persistência pela interface (P05)

**Estado:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS`. Integração gráfica automatizada (Godot headless) aprovada; a aceitação humana da interação continua pendente (P06, seção 8). *Adendo de 18/12/2026: a aceitação humana foi registrada, com ressalvas, em [LOT-041-P06-ACCEPTANCE](LOT-041-P06-ACCEPTANCE.md); o texto original deste registro é preservado.*
**Versão documental:** `v0.1.58-lot041-r4` — finalização gráfica do LOTE-041. Base: `35437c88be2d408c5c9489b5ed17cc3515cd1aee` (`v0.1.57-lot041-r3`).
**Fonte:** SRC-050 — autorização do proprietário (17/12/2026), após a revisão independente do R3 com parecer `CONTINUE_WITH_CAVEATS`, sem impedimento crítico ou alto. A revisão está fora do repositório (SHA-256 `e9bd06aca61e0a3759cc4064f98f91c5587da289d86a41249c67e67da6c56779`); dela se usou só a seção “Cliente gráfico: P04/P05”. Fora do escopo: P06 (só roteiro), contenção, B6 e monetização.

## 1. Decisões do proprietário

| ID | Decisão `APPROVED` | Cumprimento |
|---|---|---|
| D41R4-01 | P04: interface sem bloqueio durante IPC; fila limitada, prazo e controle de pendências; respostas tardias, falhas, encerramento e indisponibilidade tratados; nada de resultado incerto é reenviado; determinismo, autoridade do Core e contenção preservados | seção 2 |
| D41R4-02 | P05: salvar e carregar pela interface reutilizando a B3; persistência no host, sem SQLite no Godot; integridade, revisões, recuperação explícita, compatibilidade dos saves; falha não substitui dados válidos; contratos preservados ou estendidos com versionamento | seções 3 e 4 |
| D41R4-03 | Validar comportamentos novos, regressões afetadas e integração gráfica automatizada; roteiro curto para P06 sem declarar aprovação humana | seções 5 e 8 |
| D41R4-04 | Não reabrir a contenção sem impedimento relevante; preservar Toolkit, Frente A, fórmulas, gates e decisões; sem monetização ou B6 | seção 6 |
| D41R4-05 | Ferramentas existentes, perfil Econômico, CPython convencional; respeitar os bloqueios de recursos | seções 5 e 6 |
| D41R4-06 | Checkpoint local consolidado, preservando commits e tags; tag `v0.1.58-lot041-r4`, sem push | seção 9 |

GOV-005: nenhuma ferramenta, pacote ou serviço novo. Alternativas avaliadas para P04: pipe não bloqueante do Godot (`execute_with_pipe(..., false)`; rejeitado: leitura sem delimitação de linha e fim de processo indistinguível de “sem dados”), soquete local (rejeitado: rede e firewall do host) e **thread por conexão com as classes nativas `Thread`, `Mutex` e `Semaphore` do Godot** (adotado). P05 reutiliza `Rea.Persistence` sem alteração; `Microsoft.Data.Sqlite 10.0.16`, já auditado na B3, passa a ser dependência transitiva do `Rea.ClientHost` (lock atualizado, auditoria de vulnerabilidades da CI sem alertas).

## 2. P04 — comunicação cliente/host (`game/client/bridge.gd`)

| Requisito | Implementação |
|---|---|
| sem bloqueio | uma thread por conexão escreve a linha e espera a resposta; o quadro só consulta filas (`poll`) a cada `_process` |
| fila limitada | uma requisição em voo por vez, na ordem; até `MAX_QUEUE = 4` à espera; além disso o pedido é recusado e anotado na tela |
| prazo | 5 s por requisição (20 s para salvar/carregar, que inclui o `busy_timeout` de 5 s do SQLite); configurável (`--timeout-ms`) |
| pendências | o cliente sabe o `seq` esperado (o host numera as linhas recebidas): resposta fora de sequência é falha de protocolo |
| resultado incerto | prazo vencido: a requisição fica **incerta**, a fila é descartada **sem envio**, novos pedidos são recusados; **nada é reenviado** |
| resposta tardia | chegando dentro da tolerância (10 s, `--grace-ms`), é aplicada: o Core é a autoridade e o estado devolvido é completo |
| falhas | fim do processo, resposta parcial, linha fora do protocolo, cenário recusado na partida ou tolerância esgotada: host encerrado, estado **indisponível**; a tela mantém o último estado confirmado |
| encerramento | processo encerrado sem esperar a thread (coletada depois); na saída do jogo, `quit` se o host está livre (até 0,5 s) e espera da thread limitada a 2 s |
| isolamento | cada conexão tem seu canal: resposta de um host antigo nunca chega a uma sessão nova |
| reconexão | F2 cria um host novo no estado inicial; não há retomada automática (F9 recarrega um save) |

Falhas do host simuladas para os testes por `REA_CLIENT_FAULT=<tipo>@<seq>[:<ms>]` (`delay`, `hang`, `exit`, `partial`, `garbage`, `exit-after`), lida só na partida do `Rea.ClientHost`, no padrão do `REA_CRASH_AT` do `Rea.SaveTool` (B3). Especificação inválida encerra o host com `64`.

## 3. P05 — persistência pela interface

O host recebe o banco como segundo argumento (`Rea.ClientHost <cenário> [<saves.db>]`) e o abre com `SaveStore` a cada operação. O Godot só envia pedidos e mostra a resposta.

| Operação | Comportamento |
|---|---|
| `save` (F5) | grava a **reprodução pelo Core** do cenário com os comandos aceitos e confere que ela dá exatamente o estado da sessão (`SAVE_REPLAY_MISMATCH` se não); exige a última revisão que a sessão conhece (nenhuma = slot novo): outra revisão → `SAVE_CONFLICT`, nada gravado |
| `save` + `replace` (Shift+F5) | troca explícita pedida pelo jogador; acrescenta revisão (as anteriores seguem a regra de retenção da B3: 3 íntegras) |
| `load` (F9) | última revisão; estragada → `SAVE_CORRUPTED`, sessão intacta; banco inexistente → `SAVE_NOT_FOUND` sem criar arquivo |
| `recover` (F8) | pedido explícito: revisão íntegra mais nova; devolve as estragadas (`damaged`), que ficam como evidência; a próxima gravação vai por cima da mais nova |
| adoção | só saves do mesmo cenário (`SAVE_OTHER_SCENARIO`), sem comandos por executar (`SAVE_PENDING_COMMANDS`) e cuja reprodução dá o estado gravado (`SAVE_REPLAY_MISMATCH`, que pega adulteração com hash recalculado) |
| arquivos alheios | `SAVE_NOT_A_SAVE_FILE`, `SAVE_INCOMPATIBLE` (esquema mais novo), `SAVE_BUSY`, `SAVE_IO`: nada escrito |

Compatibilidade: `rea.save 0.1.0`, esquema SQLite `2` e `Rea.Persistence` inalterados. Um save do cliente é retomado pelo `Rea.SaveTool` com o mesmo resultado; um save do `Rea.SaveTool` feito com o cenário do cliente é adotado; saves de outros cenários ou parciais são recusados sem escrita e continuam legíveis pelo SaveTool.

## 4. Contrato

`rea.client 0.2.0` (`game/contracts/client-response-0.2.schema.json`): extensão **aditiva** da `0.1.0`, que é preservada sem alteração. Novos pedidos `save`, `load`, `recover`; nova resposta `stored` (`save: {slot, revision}`) e `save` opcional no instantâneo (`damaged` na recuperação). Pedidos e respostas da `0.1.0` não mudaram de forma; só `version`. Cliente e host são versionados juntos: o cliente recusa resposta de outra versão.

## 5. Validação

CI `--reproducible` com o CPython convencional (`REA_PYTHON`), `REA_DOTNET` e `REA_GODOT`, perfil Econômico, RAM livre de 4.192 a 4.914 MiB (piso 2.048 respeitado; nada encerrado): **`PASS`** ([resumo](lot041-r4/ci-summary.json), [relatórios do Godot](lot041-r4/godot-reports.json)).

| Etapa | Resultado |
|---|---|
| restore travado, auditoria (11 projetos), build | sem vulnerabilidades; build limpo |
| C# (regressão) | `147` + `38` + `53`, 0 falhas |
| supervisor e validador (regressão) | `48` e `8` testes, OK (contenção inalterada) |
| interrupção da persistência (regressão B3) | `58` verificações |
| `client-end-to-end` (protocolo, P05 e falhas do host) | `1.256` verificações (`1.113` no R3): conflito, troca explícita, estrago e recuperação, adulteração com hash válido, arquivo alheio, outro app SQLite, esquema mais novo, banco ocupado (`SAVE_BUSY`), saves do SaveTool, retomada pelo SaveTool, 6 tipos de falha e 7 especificações inválidas |
| `godot-first` / `godot-second` (regressão da demonstração) | `705` + `705` verificações, 0 divergências, mesmas 34 ações; resultado do Core idêntico entre as execuções e reproduzido no `Rea.Headless`; IPC sem recusa, descarte ou atraso |
| `godot-robustness` (novo) | `506` verificações, 0 divergências, 43 ações; P05 pela interface (conflito, estragado, recuperação, salvar, carregar, slot novo, reinício, troca explícita) e P04 (tardia, travado com fila 4 + 2 recusadas, fim do processo, parcial, lixo, encerramento ocioso, F2, saída com pedido pendente) |
| quadros durante as esperas | resposta tardia: 182 quadros, máximo 16,7 ms; host travado (≈ 5,5 s): 331 quadros, máximo 16,7 ms; falhas imediatas: 2–3 quadros, máximo 16,7 ms; saída com pedido pendente: 6 ms. Pior quadro da execução: 50 ms (critério de bloqueio: 250 ms) |
| `client-godot-check` | `23` verificações: relatórios, schemas, revisões do banco da interface (`quick` 1–3 com a 2 estragada preservada; `fresh` 1–2) e retomada pelo SaveTool |
| validação independente, SimLab (regressão) | `154/154`; `72/72` e `644/644` |
| build reproduzível | assemblies idênticos em duas pastas |

Durante o desenvolvimento, a primeira execução da `robustness` acusou 3 divergências: o critério de “≥ 20 quadros” valia também para falhas detectadas em 2 quadros. O critério foi separado (esperas temporizadas ≥ 20 quadros; falhas imediatas ≥ 1), sem relaxar o limite de 250 ms.

## 6. Preservado

Contenção (`contained.py`, `test_contained.py`) sem alteração e não reaberta; Game Core, fórmulas, `Rea.Persistence`, `Rea.SaveTool`, SimLab, contratos anteriores (inclusive `client-response-0.1`), fixtures, Toolkit, Frente A, `GATE-001/002/003`, decisões e todas as tags. Sem monetização, B6, dados do PW ou push. O Toolkit não foi reexecutado: nenhum arquivo dele, do supervisor ou do Core mudou.

## 7. Limitações

- Validação gráfica em modo headless, com eventos sintéticos; o modo janela não foi reexecutado neste lote e eventos sintéticos não são aceite de jogabilidade (P06).
- Resposta além da tolerância é perdida com o host; a sessão em memória também. Recuperar é explícito: F2 e F9.
- Salvar sem resposta no prazo fica incerto: a revisão pode ter sido gravada. A interface não repete; carregar mostra o que ficou.
- A saída do jogo com pedido pendente pode esperar até 2,5 s; o stderr do host não é lido (ele só escreve em erro fatal).
- `REA_CLIENT_FAULT` existe no host entregue, inofensivo sem a variável; destina-se a testes.
- Os achados baixos da revisão do R3 (pinagem por hash das raízes; teste de falha de `_packaged()` após o registro) seguem pendentes, fora deste escopo.

## 8. Roteiro curto para P06 (aceitação humana — **não executado, não aprovado**)

Executar com `python -B game/tools/contained.py <godot.exe> --path game/client` (janela, perfil Econômico) e registrar data, operador, resultado e observações por item; um item sem registro não conta como aprovado.

1. Teclado: mover (WASD e setas), Tab, Espaço, 1–3, F, G, C, R; cada ação muda a tela de acordo com o Core.
2. Mouse: clique em criatura escolhe alvo; roda aproxima e afasta; clique fora não faz nada.
3. Foco: alternar para outra janela e voltar; teclas não se perdem nem se repetem.
4. Redimensionar e maximizar: HUD legível, câmera correta.
5. Salvar/carregar: F5, jogar, F9 volta ao salvo; Shift+F5 após conflito; F8 depois de um save estragado (preparado pelo `test_client.py`).
6. Falha do host: encerrar o `dotnet` do host pelo Gerenciador de Tarefas durante o jogo; a interface continua respondendo, mostra indisponível; F2 reconecta e F9 recupera.
7. Esc fecha em até 3 s sem processo `dotnet` restante.
8. Parecer do operador: aceito, aceito com ressalvas ou recusado, com os motivos.

## 9. Checkpoint

Commit local único deste lote, tag anotada `v0.1.58-lot041-r4` (finalização gráfica do LOTE-041), sem push; commits e tags anteriores preservados.

Arquivos: `game/src/Rea.ClientHost/` (`Program.cs`, `.csproj`, `packages.lock.json`), `game/client/` (`bridge.gd`, `main.gd`, `autoplay.gd`), `game/contracts/client-response-0.2.schema.json` (novo), `game/tools/` (`test_client.py`, `ci.py`), `game/README.md`, este registro, `history/lot041-r4/`, `CHANGELOG.md`, `DOCUMENTATION_INDEX.md`, `MANIFEST.json`, `PROJECT_STATUS.md`, `SOURCE_INVENTORY.md`, `tools/documentation/validate-docs.mjs` (versão esperada).
