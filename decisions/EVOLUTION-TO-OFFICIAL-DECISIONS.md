# Decisões de planejamento — evolução até a versão oficial

**Fonte:** `SRC-104`, síntese autorizada pelo proprietário, recebida em 25/12/2026.
**Estado:** 21 decisões `APPROVED / NOT_IMPLEMENTED`, conceituais e de planejamento.
**Limite:** a fonte não é transcrição literal; alternativas, cronologia, anexos, métricas e critérios executáveis não recebidos permanecem fora deste registro.

## Decisões aprovadas

| ID | Diretriz de planejamento | Limites e dependências preservados |
|---|---|---|
| EVO-01 | Fases: desenvolvimento, protótipo, demonstração técnica, pré-alfa, alfa, beta, RC e oficial. | Offline-first; multiplayer/monetização exigem autorização própria; acelerada fora do escopo atual. Complementa GD99 sem reclassificar registros. |
| EVO-02 | Demonstração técnica: região, povoado, NPCs/serviços, personagens, missões, combate, instrutor, equipamentos, comércio/fabricação básica, criaturas, chefe, masmorra, saves e orientação. | Guerreiro/Arqueiro/Mago são provisórios; não fixa associação racial. Conteúdo e implementação `PENDING`. |
| EVO-03 | Conteúdo representativo níveis 1–10 na demonstração, 1–20 na pré-alfa. | Marcos de conteúdo, não teto; preserva progressão ilimitada GD75. |
| EVO-04 | Humanos na demonstração; Alados/Selvagens na pré-alfa; três raças na alfa; refinamento racial na beta. | Preserva decisões anteriores; associações, detalhes e implementação `PENDING`. |
| EVO-05 | Acabamento visual progressivo, identidade própria e recursos substituíveis/reutilizáveis. | Não adia consolidação funcional; direitos/licenças permanecem obrigatórios. |
| EVO-06 | Sistemas GD01–GD100 entram progressivamente por maturidade, prioridade e gates. | Sistemas secundários não bloqueiam evolução; planejamento não autoriza implementação. |
| EVO-07 | Preservação progressiva de personagens/saves. | Backup, migração, recuperação e comunicação; compatibilidade entre RC/oficial, sem exclusão silenciosa. Formatos `PENDING`. |
| EVO-08 | Transição por maturidade, segurança, estabilidade, desempenho, qualidade, documentação, CI, aceite humano e autorização. | Não há avanço automático por lotes; gates existentes não são alterados. |
| EVO-09 | Projeto inicialmente privado; testes externos e distribuição antecipada opcionais. | Participação externa nunca é requisito; publicação depende do proprietário; sem vantagem permanente a testadores. |
| EVO-10 | Jogabilidade validada por CI, Simulation Lab, jogadores simulados, testes longos e aceite humano. | Testadores externos complementam; simulação não substitui avaliação humana. |
| EVO-11 | Planejamento global e construção regional progressiva, manual/procedural, geografia própria e preparação por setores. | Montarias, voo, teleporte e expansões não são autorizados por esta decisão. |
| EVO-12 | Balanceamento progressivo por dados, simulação e experiência humana. | Parâmetros configuráveis `EXPERIMENTAL`; preserva classes, sem P2W e progressão sustentável. |
| EVO-13 | Otimização contínua e perfis muito baixo–ultra/personalizado. | Monitorar RAM/VRAM/CPU/GPU; requisitos por testes; qualidade não muda combate. |
| EVO-14 | UI familiar ao clássico, própria, moderna, acessível e personalizável. | Atalhos, escala, transparência, posição, fonte e visual configuráveis; detalhes `PENDING`. |
| EVO-15 | Áudio progressivo, recursos licenciados/autorizados ou originais. | Proveniência, licença e atribuição obrigatórias; sem presumir direito sobre PW; substituição não altera Core. |
| EVO-16 | Recursos gráficos licenciados, próprios, procedurais ou por IA, com inventário e arquivos editáveis. | Identidade própria e arquitetura substituível; sem cópia protegida; uso concreto requer licença/procedência. |
| EVO-17 | Combate clássico por alvo; teclado/mouse, WASD e clique, câmera/atalhos/perfis configuráveis. | Aproximação só conforme regras aprovadas; controles adaptativos futuros e toque fora do escopo. |
| EVO-18 | Windows 64 bits prioritário, arquitetura portátil. | Linux/Steam Deck/macOS são futuros opcionais; console, móvel e navegador fora do escopo; não atrasam Windows. |
| EVO-19 | pt-BR e inglês oficiais desde desenvolvimento; demais idiomas futuros. | Catálogos externos, IDs estáveis, fallback, validação e saves independentes de idioma; migração de textos `PENDING`. Delegação a IA é operacional futura, não autorização de ferramenta ou publicação. |
| EVO-20 | Distribuição portátil, instalador e launcher opcional; atualização manual/automática opcional. | Backups, integridade, versões anteriores, offline sem conta/conexão e histórico local. Mecanismos `PENDING`. |
| EVO-21 | Roadmap público separado do interno, com estados lançado/em desenvolvimento/em testes/planejado/em avaliação. | Sem datas, spoilers ou promessa não confirmada; pt-BR/inglês e consulta opcional offline. Não publica roadmap agora. |

## Compatibilidade e ambiguidades

| Tema | Registro |
|---|---|
| GD95, EVO-01 | A modalidade acelerada permanece fora do escopo; compatível. |
| GD75, EVO-03 | Níveis 1–10/20 são referências de conteúdo, não cap de progressão; compatível. |
| GD94 e EVO-04 | Cronograma de raças não define classe, fidelidade ou associação racial; detalhes `PENDING`. |
| GD97–GD100, EVO-06/08/21 | Priorização, maturidade, publicação e roadmap público são camadas distintas; nenhuma reordena gates/lotes ou reclassifica histórico. |
| GD83–GD90, EVO-05/13–16 | Direção visual, áudio, performance e diagnóstico continuam sujeitos a evidência, licença e critérios técnicos. |
| GD82/GD99, EVO-07/20 | Preservação/distribuição complementam decisões existentes; formatos, launcher e atualização não são autorizados. |
| EVO-19 | A intenção de delegar tradução a IAs não define ferramenta, autoridade, custo ou qualidade; avaliação/autorização próprias permanecem necessárias. |

Nenhuma ambiguidade acima foi resolvida unilateralmente. O LOTE052, sua CI e o aceite humano geral permanecem integralmente preservados.
