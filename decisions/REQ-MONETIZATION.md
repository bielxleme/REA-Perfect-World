# Requisitos de monetização e arquitetura offline-first — LOTE-042

**Estado:** `APPROVED_IN_CONTEXT / CONTEXTUAL_RECOVERY / DOCUMENTATION_ONLY / NOT_AUTHORIZED_TO_IMPLEMENT`
**Fonte:** `SRC-052` — pacote revisado de monetização fornecido pelo proprietário, SHA-256 `C4857452B5BAB127EDA7002AD8A5E15E63101A79FA9EFD6F7BD14CBAB8DD04A9`.
**Limite de evidência:** as dez etapas foram consolidadas tematicamente a partir de recuperação contextual; não constituem transcrição literal das mensagens históricas nem autorizam implementação, contratação, pagamento, multiplayer ou alteração de gates.

## Estados e precedência

`APPROVED` ou `APPROVED_WITH_*` abaixo significa decisão aprovada no contexto recuperado. Todo requisito também permanece `NOT_AUTHORIZED_TO_IMPLEMENT` até autorização específica. DEC-015, DEC-024, DEC-025, DEC-027, GOV-001–003, o roadmap e os gates continuam preservados; este registro os complementa sem substituir seus textos históricos, fórmulas, contratos ou estados.

| ID | Estado contextual | Requisito formalizado |
|---|---|---|
| REQ-MON-001 | APPROVED | Modelo Free-to-Play sustentável, sem Pay-to-Win nem obstáculos artificiais para induzir pagamento. |
| REQ-MON-002 | APPROVED | Economia tradicional e cosmética separadas; no máximo duas moedas principais, sem conversão direta/indireta ou resgate monetário por jogadores. |
| REQ-MON-003 | APPROVED | Ouro por jogo/comércio legítimo; moeda cosmética por compra confirmada ou recompensas selecionadas; sem moedas próprias de eventos, refinamento, temporadas ou reciclagem. |
| REQ-MON-004 | APPROVED | Sem venda de XP, equipamento de combate, Ouro ou materiais de refinamento; comércio legítimo de bens conquistados continua permitido. |
| REQ-MON-005 | APPROVED | Cosméticos, raridade e evolução exclusivamente visuais, sem poder, vantagem econômica ou perda de legibilidade. |
| REQ-MON-006 | APPROVED_WITH_CONDITIONS | Compra direta, caixas gratuitas e tratamento de duplicatas; caixa paga só após avaliação jurídica/etária/consumerista e autorização específica. |
| REQ-MON-007 | APPROVED | Assinatura opcional de apoiador, plano único inicial e benefícios cosméticos, sem dependência para jogar. |
| REQ-MON-008 | APPROVED | Passes gratuito/premium cosméticos, progresso separado da XP, recuperação de progresso e passes adquiridos sem expiração. |
| REQ-MON-009 | APPROVED_WITH_CONDITIONS | QoL essencial gratuita; conveniência com possível impacto econômico/competitivo exige avaliação individual e alternativa gratuita adequada. |
| REQ-MON-010 | APPROVED_WITH_CONDITIONS | Festival anual, criação comunitária permanente, voto gratuito e futuro Studio cosmético, sem execução de conteúdo não validado. |
| REQ-MON-011 | APPROVED_WITH_CONDITIONS | Reconhecimento e prêmios cosméticos para autoria; remuneração e divisão de receita dependem de regras, contratos e aprovação futura. |
| REQ-MON-012 | APPROVED | Sustentabilidade: operação, reinvestimento, reserva, crescimento proporcional e lucro legítimo, sem práticas manipulativas ou P2W. |
| REQ-MON-013 | APPROVED | Offline-first: jogo individual, progressão e saves locais sem conta/rede obrigatória; direitos permanentes previamente validados funcionam desconectados. |
| REQ-MON-014 | APPROVED_WITH_LIMITATIONS | Serviços comerciais futuros com registro centralizado, idempotência, direitos assinados, restauração, estornos e comunicação protegida; migração offline não automática. |

## Dez etapas consolidadas

### 1. Modelo comercial e economias

O modelo é F2P híbrido sustentável e sem P2W. As duas economias têm fronteira rígida: Ouro é obtido por jogabilidade e comércio legítimo; o nome `REA Cash` é provisório para a moeda cosmética. Não haverá conversão, por troca, revenda ou cadeia indireta, de compra cosmética em Ouro, equipamento, material de refinamento, XP ou vantagem de progressão. Materiais e chaves podem existir apenas quando tiverem função própria de jogo, não como moeda disfarçada. Nomes definitivos, preços, catálogo e parâmetros econômicos continuam `PENDING`.

### 2. Cosméticos, raridade e evolução

Vestimentas, acessórios, aparência, efeitos, montarias, voo, mascotes, transformações, habitação, UI, clãs, emotes e animações são categorias de direção, não catálogo comercial fechado. Raridade/evolução é visual: não altera atributos, dano, cura, velocidade, alcance, área, conjuração, recarga, movimento, rendimento ou competição. Conquistas cosméticas obtidas por jogo permanecem exclusivas. Nomes, estágios, custos e critérios continuam pendentes; exemplos de raridade não são escala aprovada.

### 3. Caixas cosméticas e duplicatas

Compras diretas e caixas gratuitas são a direção aprovada. Caixas não contêm XP, Ouro, combate, refinamento ou vantagem econômica. Caixas pagas não estão autorizadas: dependem de avaliação jurídica, etária e consumerista, transparência, alternativas diretas, proteção contra pressão artificial e autorização própria. Duplicatas podem receber proteção, reaproveitamento/evolução cosmética e comércio cosmético separado, sem moeda de reciclagem e sem promessa de valor econômico. Probabilidades, limites e regras de coleção permanecem pendentes.

### 4. Assinatura de apoiador

Haverá, se futuramente implementada, assinatura opcional única com benefícios cosméticos: moeda cosmética, cosmético, título/moldura, emotes, temas, guarda-roupa, presets, descontos cosméticos e participação em temas. São vedados bônus de XP, atributo, drop, refinamento, rendimento, taxa ou competição. Cancelamento preserva aquisições permanentes, moeda adquirida e conquistas; benefícios temporários dependem de validade ainda indefinida. Nome, preço, cobrança e quantidades são `PENDING`.

### 5. Passes flexíveis

Passes gratuito e premium são exclusivamente cosméticos, progridem por jogo em indicador distinto da XP e oferecem recuperação sem compra de níveis. Um passe adquirido não expira e temporadas anteriores podem ser retomadas, com uma temporada ativa por vez. Não há assinatura obrigatória, moeda nova, renovação obrigatória ou benefício de progressão/economia. Preço, duração, catálogo, recuperação e nova compra de temporadas antigas continuam pendentes.

### 6. Conveniências e QoL

Organização/busca de inventário, comparação de equipamentos, atalhos, acessibilidade, informação de atributos e automação permitida pelas mesmas regras para todos são QoL essencial gratuita. Presets e personalização são direção cosmética. Inventário, armazenamento, teleporte, transferência, alteração de classe e redistribuição de atributos são condicionais: cada caso requer avaliação de tempo, esforço, acesso, rendimento e impacto competitivo/econômico, além de alternativa gratuita adequada. Automação exclusiva paga, reparo/coleta privilegiados, velocidade paga, redução de refinamento/taxas e aumento de rendimento são proibidos.

### 7. Comunidade, festival e Studio

O festival anual e submissões permanentes preveem participação e voto gratuitos, triagem técnica/artística/segurança/propriedade intelectual, seleção comunitária e técnica, reconhecimento de autoria e prêmios cosméticos. Remuneração e participação em receita dependem de contratos, tributos, direitos e viabilidade. O Studio cosmético futuro poderá criar, importar, visualizar, validar, empacotar e submeter conteúdo; conteúdo comunitário não validado não executará no cliente oficial. Não amplia B6 automaticamente.

### 8. Sustentabilidade

Receita pode financiar operação, reinvestimento, reserva, expansão proporcional à demanda e lucro legítimo. Transparência cobre roadmap, serviços, regras comerciais, probabilidades e resultados comunitários, sem publicar dados financeiros pessoais. Métricas, percentuais, cenários e projeções são ilustrativos/pendentes; não são orçamento, previsão, meta ou autorização de telemetria obrigatória.

### 9. Offline-first, segurança e migração

Jogo individual, personagens, combate, mundo, progressão, saves e direitos permanentes previamente validados funcionam localmente sem conta ou rede obrigatória. Catálogo pode ser consultado em cache; compras, confirmação de saldo remoto e transações exigem conexão. Serviços comerciais futuros ficam fora do Game Core: conta comercial, catálogo, pagamento, carteira oficial, compra, direitos, restauração, estornos e sincronização. Exigem confirmação pelo serviço/provedor autorizado, idempotência, comunicação protegida e direitos assinados; dados de cartão não são armazenados diretamente. Não se presume proteção absoluta contra adulteração local.

Direitos comerciais verificados podem ser avaliados para portabilidade. Personagem, XP, níveis, itens, Ouro, recompensas locais, progresso de passe e caixas gratuitas não migram automaticamente ao multiplayer; dependem de política explícita de confiança, conflito e sincronização. Multiplayer, infraestrutura, provedores, chaves, expiração, revogação e custos permanecem `PENDING`.

### 10. Limites de implementação e validação futura

Esta consolidação não autoriza serviço, compra, integração de pagamento, conta, telemetria, migração, multiplayer, alteração de save/contrato, B6 ou mudança de gate. Futuras validações devem cobrir não-conversão em poder/Ouro/XP, igualdade mecânica entre aparências, duplicatas, direitos offline, repetição/estorno/reconexão, integridade de direitos e separação entre direitos comerciais e progresso local. Simulation Lab poderá apoiar avaliações quando houver modelo suficiente; não recebe fórmula, meta ou parâmetro novo por este registro.

## Pendências preservadas

Permanecem `PENDING`: nomes, preços, catálogo, probabilidades, limites, validade de benefícios temporários, política de duplicatas, comércio cosmético, critérios de equivalência gratuita, regras comunitárias, contratos/remuneração, provedores, protocolos, segurança operacional, migração, sincronização, infraestrutura e critérios de aceite de multiplayer. As 111 fórmulas oficiais e as expressões `EXPERIMENTAL` não foram modificadas.
