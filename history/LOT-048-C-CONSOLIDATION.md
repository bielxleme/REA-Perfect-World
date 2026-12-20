# LOTE-048-C — Equipamentos visíveis, ataques coerentes e painel do alvo

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS` (encerramento documental sobre `1f1544a`, `SRC-074`; ver "Encerramento")
**Base:** `1fba047` (tag `v0.1.72-lot048b`). Tag nova: `v0.1.73-lot048c` (anotada, local). Sem push.
**Fonte:** `SRC-073`, autorização do proprietário (20/12/2026).
**Parâmetros e valores:** `EXPERIMENTAL`.
**Decisões:** [LOTE-048-C](../decisions/LOT-048-C-DECISIONS.md).

## Escopo e resultado

| Pedido | Resultado |
|---|---|
| Modelos originais e procedurais dos equipamentos do catálogo | um para cada: `short-blade`, `long-blade`, `training-staff`, `padded-vest`, `lucky-charm`, mais uma forma provisória por tipo de slot |
| Reutilizar os pontos de associação do LOTE-046-A | armas em `hand_r`, acessórios em `hip_l`/`hip_r`, armadura em `chest`, `spine` e ombros |
| Atualizar ao equipar, trocar, retirar, reiniciar e carregar | o desenho é refeito só quando muda o que o Core informa estar vestido |
| Aparência separada das regras; substituição futura | tudo em `client/equipment-looks.json` e `client/equipment_visuals.gd`; o Core, os itens e os saves não mudaram |
| Animações adaptadas às armas | empunhadura `none`/`blade`/`staff` muda a pose do golpe e do tiro |
| Feixe do peito (`BACKLOG-047A-RANGED-VISUAL-001`) | o tiro sai da ponta do cajado ou da mão que aponta, no quadro do impacto do Core |
| Painel do inimigo | `client/target_panel.gd`: nome, vida atual/máxima e barra, categoria, comportamento, estado e efeitos; sem nível, por não haver nível autoral |
| Preservar ataques desarmados e alternativas provisórias | desarmado atira da mão; visual sem entrada usa a forma do tipo; sem ponto de emissão (criaturas), a origem provisória no tronco |

**Não alterado:** alcance, dano, atributos, habilidades, cadência e compatibilidade de armas; vinculação mecânica entre armas e perfis de combate (não autorizada); contratos (`0.11.0`, save `0.10.0`); movimentação, câmera, combate, habilidades, inventário, coleta e drops persistentes.

## Arquivos

| Arquivo | Papel |
|---|---|
| `client/equipment-looks.json` | aparência por `visual` do catálogo (formas, cores, ponto, empunhadura, ponta), `fallback` por tipo de slot |
| `client/equipment_visuals.gd` | monta e desmonta os equipamentos num modelo; só lê o estado |
| `client/humanoid.gd` | pontos opcionais: `adopt`, `release`, `set_equipment`, `emitter_point`; pose de tiro e de golpe com cajado |
| `client/target_panel.gd` | painel do alvo, somente leitura |
| `client/region.gd` | integra: monta equipamentos por quadro, origem do tiro, painel a cada quadro |
| `client/gear_autoplay.gd` | suíte Godot `gear` (138 verificações) |
| `tools/ci.py` | passo `godot-gear` |

## Validação

| Verificação | Resultado |
|---|---|
| Suíte `gear` | 138 verificações, 0 divergências, 14 ações |
| Equipar, trocar, retirar | lâmina → cajado sem sobras; armadura no tronco e nos ombros; nenhum suporte ou material esquecido ao retirar |
| Salvar, carregar, reiniciar | o desenho refeito a partir do Core; reiniciar limpa mãos, corpo e empunhadura |
| Transparência | com a câmera encostada o alfa do personagem vai a 0,12 e todos os equipamentos acompanham; ao afastar voltam opacos; o realce de dano alcança os equipamentos |
| Origem do tiro | desarmado: mão que aponta; cajado: ponta exata; lâmina: mão que aponta; em todos a ≥ 0,3 m do peito e à frente dele |
| Golpe | a ponta da lâmina percorre ≈ 0,9 m na altura durante o golpe |
| Painel | título, vida, categoria, estado iguais ao Core; vida e barra caem após o acerto; some com o alvo derrotado (derrota real na suíte); Tab e troca de alvo; sem nível |
| Orçamento | humanoide desarmado 2.100 triângulos (limite 2.500); vestido com lâmina e colete 2.664 |
| Cenários anteriores | suítes `combat`, `abilities`, `items` sem divergência após as mudanças; CI completo: ver o fim do registro |

## CI reproduzível

Resultado final: **PASS**, 106 passos (incluindo `godot-gear`), com build reproduzível a partir de dois diretórios. Perfil Econômico preservado, sem reduzir nenhum limite. Tentativas anteriores no mesmo dia: **BLOCKED por disponibilidade de memória** (1.882, 2.041, 2.043 e 2.042 MiB livres contra o piso de 2.048 MiB; uma delas após 82 passos aprovados), com aplicativos externos ocupando a memória. Foram bloqueios do ambiente, **não falhas de teste**. O CI completo foi retomado após o proprietário liberar memória.

## R1 — empunhadura do cajado (sobre `3c656b1`)

Parecer humano do 048-C: satisfatório quanto a equipamentos, armas e ataque à distância, com ressalva visual no cajado. Ajuste exclusivo em `client/equipment-looks.json`: cajado mais curto (ponta a 0,98 do cabo), mão sobre o cabo e inclinação de 22° para a frente e 16° para fora, afastando-o do corpo e da cabeça em repouso e movimento; o gesto de apontar e a ponta como origem do feixe ficam como antes. Teste direcionado: suíte `gear` (138 verificações, 0 divergências, incluindo a origem exata do feixe na ponta e o afastamento do peito) e imagens conferidas; validação documental. Sem alteração de Core, atributos, contratos, saves ou combate; tag não movida; aceite humano do R1 **pendente**. Limitação: o ajuste foi conferido por medidas e imagens, não por revisão artística; a pose em repouso deve ser confirmada pelo proprietário.

## Limitações

Ver [as limitações das decisões](../decisions/LOT-048-C-DECISIONS.md#limitações-conhecidas): modelos provisórios; `lucky-charm` (nível 2) e `long-blade` (nível 3) só verificados num manequim; dois acessórios iguais podem se cruzar; o humanoide vestido passa do limite do modelo nu; o tiro das criaturas segue provisório; a pose da arma foi ajustada por imagens e medidas, não por revisão artística.

## Procedência

Implementação própria com primitivas do motor; **nada baixado, instalado ou importado**; GOV-005 reaproveitada; nenhuma ferramenta nova. Imagens de conferência (`--shots`) são geradas localmente e não são versionadas.

## Aceite humano

Roteiro (EQ01–EQ06, AT01–AT04, TP01–TP05) em [decisões](../decisions/LOT-048-C-DECISIONS.md#roteiro-de-aceite-humano-cliente-com-janela). Resultado: **pendente**.

## Encerramento (sobre `1f1544a`, `SRC-074`)

`HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`. Parecer humano geral: representação visual dos equipamentos satisfatória; ataque à distância aprovado; empunhadura inicial do cajado considerada estranha; empunhadura corrigida no R1 considerada natural; evidências visuais apresentadas pelo proprietário. **Nenhum resultado individual** de EQ01–EQ06, AT01–AT04 e TP01–TP05 foi inferido. Distinção preservada: a CI reproduzível completa do 048-C (106 etapas aprovadas) não cobre o R1, validado por testes direcionados (138 verificações, zero divergências) e validação documental. Preservados: limitações, parâmetros `EXPERIMENTAL` e as ocorrências ambientais anteriores (`BLOCKED` por memória). Só documentação; sem push.

## Backlog

`BACKLOG-047A-RANGED-VISUAL-001` (origem do feixe e mãos do ataque à distância): **tratado visualmente** neste lote (`EXPERIMENTAL`); permanece aberto para o tiro das criaturas, quando houver ataque à distância no catálogo, e para a vinculação mecânica entre armas e perfis, que não está autorizada.
