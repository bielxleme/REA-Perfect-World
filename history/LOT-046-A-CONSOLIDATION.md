# LOTE-046-A — Personagem humanoide animado

**Estado:** `LOCAL_CONSOLIDATED / HUMAN_ACCEPTANCE_RECORDED / VERIFIED_WITH_CAVEATS`
**Base:** `v0.1.65-lot045c` (`e85234cb3418e5c361a3516b16739f6011096daa`). Tag desta entrega: `v0.1.66-lot046a`. Sem push.
**Fonte:** `SRC-061`, autorização do proprietário (19/12/2026).

## Escopo e resultado

Substituir a representação geométrica do protagonista (cápsula com “nariz”) por um humanoide original e animado, reutilizável, **apenas na apresentação**.

- Modelo original `humanoid.gd`: cabeça, tronco, braços e pernas; vestimenta inicial simples (túnica, cinto, calça, botas, cabelo); 1,77 m de altura; ombros dentro do raio de colisão do Core (0,3 m); 2.100 triângulos, 22 nós que desenham.
- Esqueleto: hierarquia reutilizável de 17 juntas `Node3D` (quadril, coluna, peito, pescoço, cabeça, ombros, cotovelos, punhos, quadris, joelhos, tornozelos).
- Pontos de associação para futuras armas, equipamentos e cosméticos: `hand_r`, `hand_l`, `back`, `hip_r`, `hip_l`, `head_top`, `chest_front`, `foot_r`, `foot_l` (acompanham a animação). Nenhum equipamento ou cosmético foi implementado.
- Animações (procedurais, poses sobre a hierarquia misturadas por pesos suaves): repouso (respiração), caminhada, corrida, salto (subida), queda e agachamento de pouso. Transições por pesos com suavização exponencial; o quadril desce para que a sola nunca entre no chão.
- Integração: apenas no Vale dos Primeiros Passos (`res://region.tscn`). `terrain.tscn`, `field.tscn` e `main.tscn` continuam com as formas sintéticas e passam nas mesmas suítes.

## Separação entre visual e regras

| Princípio | Como é garantido |
|---|---|
| Animação segue o estado autoritativo | `region.gd` entrega ao modelo só `grounded` e `vz` (da previsão, que espelha o Core) e a velocidade visual medida do personagem desenhado. |
| Animação não decide nada | `humanoid.gd` não referencia ponte, previsão, comandos, estado ou vistas (o teste lê o código-fonte e falha se aparecerem). Animar 240 quadros com entradas extremas não altera o estado do Core nem a previsão (conferido por comparação). |
| Corrida não é mecânica | Não existe tecla ou comando de corrida. “Corrida” é a pose escolhida quando a velocidade visual atual é alta (limiar de 2,4 a 3,8 m/s). A velocidade do herói no Core não mudou. |
| Substituição do modelo | Contrato pequeno (`build`, `drive`, `attachment`, `set_alpha`, `flash`, `state_name`) documentado em `humanoid.gd`. `region.gd` tem `swap_model(script)`. Um modelo substituto mínimo (no teste) recebe o mesmo contrato; ataque, realce e transparência da câmera funcionam; andar com ele mantém previsão = Core. |
| Ganchos mínimos | `main.gd` ganhou `_dress` (vazio por padrão) e desvios em `_flash`/`_lunge` quando a vista tem modelo; `terrain.gd` repassa a transparência da câmera ao modelo. Sem modelo, o comportamento é idêntico ao anterior. |

Core, contratos, saves, física, Toolkit, Frente A e gates **não foram tocados**. `BACKLOG-045B-CAM-001` não foi implementado.

## GOV-005 — avaliação de reaproveitamento (pesquisa autorizada; nada foi baixado ou instalado)

Pesquisa web em 19/12/2026 (resultados secundários; **a licença deve ser reconfirmada no arquivo oficial no dia de qualquer download**).

| Candidato | Licença (segundo a pesquisa) | Compatibilidade | Avaliação |
|---|---|---|---|
| [Quaternius Universal Base Characters](https://quaternius.com/packs/universalbasecharacters.html) + [Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html) (e [UAL 2](https://quaternius.com/packs/universalanimationlibrary2.html)) | CC0, uso pessoal, educacional e comercial | glTF/FBX; rig humanoide universal compartilhado; listados como compatíveis com Godot; 120+ animações (locomoção, salto, etc.) | **Melhor candidato para uma fase de arte.** Casa com o contrato do modelo e com `Skeleton3D`/`AnimationTree`. Exige download (autorização separada) e um modelo `Skeleton3D` atrás do mesmo contrato. |
| [KayKit Adventurers](https://kaylousberg.itch.io/kaykit-adventurers) + [KayKit Character Animations](https://kaylousberg.itch.io/kaykit-character-animations) | CC0 (a página pede não revender cópias inalteradas nem reivindicar autoria) | Godot 4.1+, personagens com rig e 75 animações | Alternativa de estilo mais “jogo de fantasia”; mesma ressalva de autorização e de reconferir a licença. |
| Mixamo (Adobe) | Termos próprios da Adobe; relatos de fóruns permitem uso em jogos, **sem redistribuir o conteúdo original**; termos atuais não confirmados | FBX; retargeting necessário | **Não recomendado** para versionar assets no repositório (redistribuição restrita; `UNVERIFIED`). |
| MakeHuman e outros geradores | **Não avaliados** (a pesquisa não cobriu o MakeHuman) | — | `UNVERIFIED`; só avaliar se houver interesse. |
| Recursos nativos do Godot (`Skeleton3D`, `AnimationTree`, `BoneMap`/`SkeletonProfileHumanoid`) | MIT (motor já em uso) | Nativo | Usados como referência de arquitetura; a representação atual usa hierarquia `Node3D` por simplicidade e custo zero. |

**Decisão do lote:** construir um humanoide original e procedural (sem dependência, sem licença a rastrear, custo mínimo), com contrato de substituição. **Recomendação ao proprietário (não adotada):** quando a fase de arte começar, adotar o Universal Base Characters + Universal Animation Library da Quaternius (CC0) como modelo importado atrás do contrato, mediante autorização separada para o download e conferência da licença no arquivo oficial.

## Procedência dos recursos

Todo o conteúdo é original: formas primitivas do Godot (caixas, cápsulas, esferas) montadas por código; cores em paleta própria; poses e mistura de animação escritas neste repositório. Sem texturas, modelos, animações, fontes ou sons de terceiros; sem binários novos; sem recriar personagens de terceiros.

## Validação automatizada (perfil Econômico)

- `CI --reproducible`: ver o fechamento no fim deste registro.
- Suíte nova `humanoid` (Godot, no Vale): esqueleto e hierarquia; pontos de associação; proporções contra o raio do Core; orçamento (≤ 2.500 triângulos, ≤ 40 nós); pesos de estado a partir só de velocidade/chão/velocidade vertical; sola no chão em repouso, caminhada e corrida (folga ≥ −0,015 m); transições sem estalo (maior passo entre quadros a 60 FPS ≤ 0,5); isolamento do Core; jogo real (andar → corrida, parar → repouso, saltar → salto, descer → queda, pousar → repouso, com o chão decidido pelo Core); troca de modelo; ticks aleatórios contra o Core com o modelo ativo.
- Suíte `region` repetida com o modelo ativo; as suítes `terrain`, `terrain-persistence` e as anteriores, sem alteração, conferem os cenários preservados.
- Um estalo real foi encontrado e corrigido pelo teste de suavidade: o agachamento do pouso entrava de uma vez (1,18 rad em um quadro) e passou a ter um envelope senoidal.

## Limitações conhecidas

1. Acabamento artístico não definitivo: formas primitivas, sem rosto detalhado, dedos ou roupas modeladas; mãos claras sob sol forte.
2. Hierarquia `Node3D`, não `Skeleton3D`: sem *skinning* nem animações importadas; a troca para um rig importado é feita atrás do contrato.
3. A velocidade visual é medida do deslocamento do personagem desenhado (suavizada); nos testes com ticks manuais ela fica inflada, mas a escolha de estado é a esperada. Em jogo normal o herói anda a ≈ 5,6 m/s e quase sempre aparece correndo; a caminhada surge em velocidades menores (por exemplo, deslizando em paredes).
4. Pés sem cinemática inversa nem sincronia com o chão (há deslizamento do passo); a ponta da bota pode tocar o piso por alguns centímetros em poses extremas.
5. Realce de dano e avanço do ataque aplicam-se ao modelo inteiro (cor e deslocamento), sem animação de ataque; criaturas continuam sintéticas.
6. Sem equipamentos, cosméticos, personalização, novas classes ou criaturas (fora de escopo).
7. Sem medição de GPU na CI; capturas locais de revisão não são versionadas.
8. Copas das árvores continuam sem colisão de câmera (`BACKLOG-045B-CAM-001`).

## Aceitação humana registrada

O proprietário considerou satisfatórias a animação de caminhada (ainda semelhante à movimentação de brinquedos), a movimentação durante colisões e o salto. A aparência e as animações foram aceitas para a fase experimental. Ataques e habilidades ainda exibem deslocamento visual provisório; suas animações permanecem reservadas aos respectivos lotes.

Não foram fornecidos resultados individuais, novas medições ou evidências específicas para HA01–HA11. Este encerramento não atribui aprovação individual ao roteiro, não autoriza refinamentos artísticos adicionais e preserva as limitações técnicas existentes.

## Roteiro de aceitação humana (histórico concluído)

Execução: `godot --path game/client res://region.tscn`.

| ID | Verificação | Esperado |
|---|---|---|
| HA01 | Abrir a região e observar o herói parado | Humanoide com túnica, calça e botas, respirando |
| HA02 | Andar em todas as direções | Corpo gira para onde anda; pernas e braços alternam; nome acima da cabeça |
| HA03 | Soltar as teclas | Volta ao repouso suavemente, sem estalo |
| HA04 | Saltar parado e andando | Pose de salto na subida, de queda na descida, agachamento breve ao pousar |
| HA05 | Cair de uma mesa ou rampa | Pose de queda; pouso sem afundar no chão |
| HA06 | Subir a rampa e andar pelos degraus | Pés sem atravessar o piso de forma visível |
| HA07 | Aproximar a câmera | Personagem fica transparente como no 045-B; sem erro visual |
| HA08 | Combate experimental (Tab, Espaço, 1–3) | Realce de dano e avanço do ataque funcionam; mecânicas inalteradas |
| HA09 | Salvar (F5) e carregar (F9) | Retoma no mesmo ponto, sem pose estranha |
| HA10 | Abrir `res://terrain.tscn` | Cenário anterior intacto, com as formas antigas |
| HA11 | Avaliação visual e de desempenho | Observações livres do proprietário |

O roteiro permanece como referência do aceite realizado, sem resultados individualizados registrados.

## Encaminhamentos preservados

- Refinamentos artísticos ficam para fases posteriores autorizadas.
- Animações específicas de ataque e habilidades ficam reservadas aos lotes que tratem desses sistemas; o deslocamento visual provisório atual não é promovido a animação de combate validada.
- Quaternius permanece o candidato recomendado para uma futura fase de arte, sem download, instalação ou adoção autorizados. A licença deverá ser reconfirmada no arquivo oficial no dia de eventual download autorizado.

## Fechamento da validação

`python -B game/tools/ci.py --reproducible`: **PASS** (builds reproduzíveis entre diretórios; testes C# e de persistência; determinismo duplo do Headless; validador independente 432/432; todas as etapas Godot).

- Suíte `humanoid`: **156 verificações, 0 divergências**; 3.000 ticks aleatórios contra o Core com o modelo ativo, previsão = Core; maior passo entre quadros 0,46 (limite 0,5); pior folga da sola −0,004 m (limite −0,015); 2.100 triângulos, 22 nós; estados vistos no jogo: repouso, caminhada, corrida, salto e queda; troca de modelo 2 vezes.
- Suíte `region` (com o modelo ativo): **2.147 verificações, 0 divergências**; `terrain` 3.341 e `terrain-persistence` 83, sem mudança (cenário anterior preservado após os ganchos em `main.gd` e `terrain.gd`); `test_region.py` 1.578 (protocolo) e verificação cruzada do Godot 18.
- `node tools/documentation/validate-docs.mjs`: aprovado (882 verificações; a versão esperada foi atualizada para `0.1.66-lot046a`).
- Não executado: medição de GPU (não há na CI).
