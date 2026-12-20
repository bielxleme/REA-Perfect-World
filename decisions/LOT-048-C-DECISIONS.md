# LOTE-048-C — Decisões: equipamentos visíveis, ataques e painel do alvo

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_PENDING`
**Base:** `1fba047` (tag `v0.1.72-lot048b`). **Fonte:** `SRC-073`, autorização do proprietário (20/12/2026).
**Parâmetros e valores:** `EXPERIMENTAL`. Nenhuma decisão aprovada foi alterada; nada abaixo muda regra do Game Core.

## O que o proprietário autorizou

Representação visual dos equipamentos; representação visual dos ataques (incluindo `BACKLOG-047A-RANGED-VISUAL-001`); painel de informações do inimigo selecionado; validação e registro das limitações, da procedência e do roteiro de aceite humano. Ficaram fora, por instrução expressa: alterar alcance, dano, atributos, habilidades, cadência ou compatibilidade das armas; vincular mecanicamente armas e perfis de combate; refinamento, raridade avançada, durabilidade, novas classes e monetização.

## Decisões de projeto

| # | Decisão | Estado |
|---|---|---|
| C1 | A aparência dos equipamentos é **só do cliente**: o Core continua informando o que está equipado (`inventory.items[].slot`) e o identificador `visual` do item; o desenho sai de `client/equipment-looks.json`. Nenhum contrato, save ou catálogo mudou (cenário/resultado/protocolo `0.11.0`, save `0.10.0`) | `EXPERIMENTAL` |
| C2 | Modelos **originais e procedurais** (caixas, cápsulas, esferas, cilindros), um para cada equipamento do catálogo: `short-blade`, `long-blade`, `training-staff`, `padded-vest`, `lucky-charm`. Cada tipo de slot tem ainda uma forma provisória (`fallback`) para o que o catálogo trouxer sem modelo | `EXPERIMENTAL` |
| C3 | Os modelos se prendem aos **pontos de associação do LOTE-046-A** (`hand_r`, `hip_l`, `hip_r` ...) e às juntas do humanoide (`chest`, `spine`, `shoulder_l/r`); a armadura segue o tronco e os ombros, a arma segue a mão | `EXPERIMENTAL` |
| C4 | O desenho é refeito **só quando muda** o que o Core diz estar vestido (assinatura por slot): equipar, trocar, retirar, reiniciar, carregar save e trocar de modelo. Não há estado visual guardado em save | `EXPERIMENTAL` |
| C5 | Os materiais dos equipamentos são adotados pelo humanoide: **transparência da câmera e realce de dano** valem para o corpo e para tudo o que ele veste | `EXPERIMENTAL` |
| C6 | Substituição futura: o montador (`equipment_visuals.gd`), o arquivo de aparência (opção `--equipment-looks`) e o modelo (`swap_model`) são trocáveis separadamente (`gear_script` para o montador). Um modelo sem `adopt()`/`emitter_point()` continua funcionando, só sem as ligações opcionais | `EXPERIMENTAL` |
| C7 | O tiro **sai da ponta do cajado empunhado ou da mão que aponta**, nunca do peito, no quadro do impacto que o Core informou. Resolve `BACKLOG-047A-RANGED-VISUAL-001` no que é visual; a origem do tiro das **criaturas** continua provisória (tronco), pois nenhuma criatura tem ataque à distância no catálogo | `EXPERIMENTAL` |
| C8 | As animações se adaptam à **empunhadura** (`none`, `blade`, `staff`): cajado em duas mãos no golpe, cajado apontado no tiro, lâmina que acompanha o braço. A empunhadura é desenho; **não escolhe ataque, alcance, dano ou cadência**. Qualquer arma pode usar o ataque que o Core permitir; combinações ainda sem pose própria usam a pose desarmada | `EXPERIMENTAL` |
| C9 | O painel do alvo é **somente leitura**: nome, vida atual e máxima com barra, categoria, comportamento, estado e efeitos ativos com o tempo restante. Atualiza a cada quadro e some quando o alvo deixa de valer (derrotado, ausente, reinício, save carregado) | `EXPERIMENTAL` |
| C10 | **Nível do inimigo não é exibido**: as criaturas do cenário não trazem nível autoral (o campo `level` do estado é derivado de uma experiência que elas não usam). O painel só mostraria nível se houvesse informação autoritativa, e hoje não há — conforme a instrução do lote | `EXPERIMENTAL` |

## Procedência (GOV-005)

Todo o desenho é implementação própria do projeto, feita com primitivas do motor. **Nada foi baixado, instalado ou importado**: nenhum modelo, textura, som ou ferramenta externa. Nenhuma ferramenta nova foi desenvolvida (extrator, editor ou conversor); a avaliação GOV-005 existente foi reaproveitada. Nenhuma referência visual de terceiros foi usada; formas e cores são genéricas e originais.

## Limitações conhecidas

1. Os modelos são **provisórios e simples**; a qualidade artística final depende de ativos futuros, que entrariam pelo mesmo arquivo de aparência sem tocar nos itens.
2. `lucky-charm` exige nível 2 e `long-blade` nível 3: no nível 1 o Core recusa e, por isso, o desenho nunca aparece. Foram verificados num manequim, não no fluxo do jogador.
3. Dois acessórios do mesmo tipo (`accessory-1`, `accessory-2`) usam os dois quadris; peças grandes podem se cruzar visualmente.
4. O humanoide desarmado continua com 2.100 triângulos (limite do LOTE-046-A: 2.500); **vestido** com lâmina e colete chega a 2.664. O limite do lote anterior vale para o modelo nu.
5. O tiro das criaturas continua saindo do tronco (provisório, sem ataque à distância no catálogo).
6. Criaturas de um cenário sem `mind` aparecem no painel como "sem comportamento".
7. Rotação e pose da arma foram ajustadas por inspeção de imagens e por medidas (curso da ponta, distância ao peito), não por revisão artística.

## Roteiro de aceite humano (cliente com janela)

| ID | Passo | Esperado |
|---|---|---|
| EQ01 | Abrir o inventário (`I`), equipar a Lâmina Curta | lâmina na mão direita; some ao tirar (`G`) |
| EQ02 | Equipar o Colete Acolchoado | colete no tronco e ombreiras nos ombros |
| EQ03 | Trocar a lâmina pelo Cajado de Treino | só o cajado na mão, sem a lâmina |
| EQ04 | Salvar (`F5`), tirar tudo, carregar (`F9`) | tudo volta como estava |
| EQ05 | Reiniciar (`R`) | personagem sem equipamento |
| EQ06 | Aproximar a câmera até encostar no personagem | personagem e equipamentos ficam transparentes juntos |
| AT01 | Selecionar uma criatura e atirar (`Q`) desarmado | feixe sai da mão que aponta, não do peito |
| AT02 | Atirar com o Cajado de Treino | o cajado aponta e o feixe sai da ponta |
| AT03 | Golpear (`Espaço`) com lâmina e com cajado | a arma acompanha o braço; o dano aparece no impacto |
| AT04 | Usar uma habilidade (`1`–`7`) com arma na mão | gesto e efeito como antes |
| TP01 | Selecionar por clique e por `Tab` | painel com nome, vida, categoria, comportamento e estado |
| TP02 | Acertar a criatura | a vida e a barra caem em tempo real |
| TP03 | Aplicar uma habilidade com efeito duradouro (nível 2 ou mais) | efeito e tempo restante no painel |
| TP04 | Derrotar a criatura, reiniciar ou carregar | o painel some |
| TP05 | Conferir se aparece nível | não aparece, por não haver nível autoral |

Resultado do aceite humano: `HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS` (parecer geral, `SRC-074`: equipamentos satisfatórios, ataque à distância aprovado, empunhadura inicial do cajado estranha e a do R1 natural). **Resultados individuais do roteiro não inferidos.**

## Estados preservados

`DEC-027` a `DEC-030` seguem `APPROVED` no escopo conceitual; as diretrizes de gameplay do encerramento do LOTE-048-B e as decisões G2/G4 seguem `APPROVED / NOT_IMPLEMENTED`. Este lote não vincula armas a perfis de combate: essa decisão continua **não autorizada**.
