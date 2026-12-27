# LOTE054 — fundação compartilhada de UI/UX

**Fonte:** `SRC-108` (autorização de implementação do proprietário), 26/12/2026, sobre `v0.1.80-lot053` (`90f6263cf36f3f5c3058d67b7ed166c00236b4c6`).
**Estado:** `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / HUMAN_ACCEPTANCE_PENDING / NOT_COMMITTED`.

A autorização permite implementar o recorte abaixo de U02, U03 e U04 (`SRC-107`), que naquele registro estavam `PROPOSED`. O restante de U01–U06 não muda de estado: HUD editável, filtros, busca, ordenação, favoritos e arraste de itens continuam fora.

## Escopo implementado

| Item | Estado |
|---|---|
| Tema global com componentes nativos do Godot, cores por função, tamanhos e molduras num só lugar (`game/client/ui_theme.gd`) | Implementado; aparência `EXPERIMENTAL` |
| Janela com moldura, título, arraste, restauração, fechamento e área rolável (`game/client/ui_window.gd`) | Implementado |
| Gerenciador de janelas: foco, ordem, limites, posição na sessão, prioridade de modal e campos de texto (`game/client/ui_windows.gd`) | Implementado |
| Loja, dentro da janela da conversa, e inventário sobre a fundação | Implementado, sem mudar pedidos nem regras |
| Confirmação de reinício como janela modal | Implementado; ver interpretação 3 |
| Contraste mínimo de 4,5:1 nos textos do tema | Verificado pela suíte `ui-foundation` |

Core, contratos, schemas, regras econômicas, saves, cenários e fixtures não foram alterados. A posição das janelas vive só na memória do cliente.

## Encerramento documental (`SRC-110`)

`LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / REPRODUCIBLE_CI_PASSED / VERIFIED_WITH_CAVEATS / NOT_COMMITTED`.

A execução reproduzível informada pelo proprietário foi `20261226T135215Z-a892ad53`, `PASSED 144/144`, `git_head=90f6263cf36f`, perfil `economic`, `cached=0`, `ran=144`, `reused=0`, `2165.0s`, `cpu_s=1784.3`, `min_free=5532MiB`, `max_job=400.0MiB`, `max_sup=33.3MiB` e `leftovers=0`. A etapa `godot-ui-foundation` declara `godot-ui-foundation.json` e `ui-gui.db`, sem `seeded_inputs`, e alimenta a validação independente.

Aceite humano geral registrado: inventário excelente; loja funcional e visualmente melhorada, ainda sujeita a refinamento; demais interfaces evoluem progressivamente. Não há aceite individual atribuído a casos não comprovados. Catálogo de ferramentas revisões 03/04 preserva classificações e autorização separadas; externos seguem `NOT_VALIDATED / NOT_AUTHORIZED_TO_INTEGRATE`.

## Publicação (`SRC-111`, anexo de 26/12/2026)

Os estados acima com `NOT_COMMITTED` são o registro anterior à publicação e ficam preservados. O `LOTE054` foi publicado no commit `9754b6e86b6ef7b8f56a8d54fbc50e9812ee61f4`, tag anotada `v0.1.81-lot054`, confirmados em `origin` (`main` e a tag). A tag não foi alterada.

## Interpretações desta implementação (`PROPOSED`)

1. A loja continua dentro da conversa: a janela que se arrasta é a da conversa, com o nome do NPC no título.
2. `Esc` fecha primeiro o que foi aberto ou clicado por último; só depois encerra a conversa ou sai.
3. A confirmação de reinício foi migrada para exercitar a prioridade de modais. Enquanto aberta, outras teclas e cliques não chegam ao jogo.
4. Se a tela encolhe, a janela é contida, mas o lugar escolhido é lembrado e volta quando couber.
5. Diário, rastreador e aviso de NPC não foram migrados: o redesenho completo do HUD está fora do escopo.
6. A fonte continua a padrão do Godot. Cinzel e Inter foram pesquisadas, mas nada foi baixado: as fontes consultadas indicam licença OFL 1.1; a conferência do arquivo e dos caracteres fica `PENDING`.

## Registros conceituais (sem implementação)

| ID | Registro | Estado |
|---|---|---|
| UI/UX 07 | Comparação automática e inteligente de equipamentos, com descrições determinísticas | `APPROVED / NOT_IMPLEMENTED`, conceitual |
| UI/UX 07-B | Assistente de builds com perfis de objetivos | `APPROVED / NOT_IMPLEMENTED`, conceitual |
| UI/UX 08 | Notificações contextuais e registros filtráveis; exemplos visuais candidatos aprovados | `APPROVED / NOT_IMPLEMENTED`, conceitual |
| UI/UX 09 | Acessibilidade e personalização; exemplo visual de configurações candidato aprovado | `APPROVED / NOT_IMPLEMENTED`, conceitual |
| UI/UX 10 | Interface limpa para jogadores e painel técnico opcional separado | `APPROVED / NOT_IMPLEMENTED`, conceitual |
| Ferramentas externas | Avaliar reutilização e economia de tokens; instalação ou uso só com autorização (GOV-005) | `PENDING` |

`UI/UX 07-B` é um rótulo local para separar os dois assuntos; o proprietário não lhe deu número. Os exemplos visuais citados não foram anexados ao repositório.

## Relato a conferir

O proprietário relatou que clicar no terreno não movimenta o personagem no cenário atual. Fica `PENDING` uma conferência de compatibilidade com EVO-17 e com a navegação por clique no minimapa e no mapa mundial. Nenhuma causa foi presumida e nada foi corrigido neste lote.

## Pendências

- refinamento visual da loja, diálogos e modais; migração progressiva das demais interfaces;
- fontes, escala, acessibilidade e persistência de layout;
- comparação inteligente, assistente de builds, clique no terreno/minimapa/mapa mundial e POCs externas;
- recorrência `remoting_desktop.exe` do supervisor, `PENDING`;
- persistência de layout, encaixe e perfis de janelas, e tela de configurações: trabalhos futuros, sem autorização.
