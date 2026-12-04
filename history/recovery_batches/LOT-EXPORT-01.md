# LOT-EXPORT-01 — Recuperação pela exportação oficial

**Checkpoint:** `CP-EXPORT-01-2026-12-04`  
**Estado:** PARTIAL — a sequência canônica, escolhas e respostas formais foram recuperadas como texto sanitizado; arquivos binários, imagens licenciadas, anexos e código-fonte independente de componentes não foram recuperados.  
**Fonte primária:** SRC-006 — exportação oficial do ChatGPT, lida localmente fora do repositório em 04/12/2026.  
**Material bruto:** o ZIP da conta permanece fora desta área. Os derivados sanitizados e as evidências por decisão são locais e ignorados para versionamento/distribuição.

## Integridade e método

O script local `tools/recovery/inspect-chatgpt-export.ps1` encontrou uma única conversa candidata, **REA - Perfect World**, com 82 mensagens canônicas (44 do assistente e 38 do responsável), 83 nós de mapeamento e nenhum anexo referenciado nos metadados da conversa. O transcript sanitizado preserva ordem, papel, data e identificadores de mensagem apenas na área local de auditoria. O índice de análise registra seu digest SHA-256.

Nenhuma conversa não relacionada foi incorporada. E-mails, tokens e links de ChatGPT/OpenAI foram redigidos antes da análise; consultas de imagens foram catalogadas como metadados, sem baixar ou redistribuir ativos.

## Decisões recuperadas diretamente

| Decisão | Escolha do responsável | Resposta formal | Ordens canônicas | Classificação |
|---|---|---|---:|---|
| DEC-017 — morte e recuperação | D | Aprovada — D | 44–45 | RECOVERED_ORIGINAL |
| DEC-018 — grupos e guildas | D | Aprovada — D | 46–47 | RECOVERED_ORIGINAL |
| DEC-019 — PvE e PvP | D | Aprovada — D | 48–49 | RECOVERED_ORIGINAL |
| DEC-020 — montarias, voo e transporte | D | Aprovada — D | 50–51 | RECOVERED_ORIGINAL |
| DEC-021 — identidade visual e direção artística | E personalizada | Aprovada — E personalizada | 52–53 | RECOVERED_ORIGINAL |
| DEC-022 — universo, história e identidade narrativa | D | Aprovada — D | 54–55 | RECOVERED_ORIGINAL |
| DEC-023 — interface e experiência do usuário | D | Aprovada — D | 56–57 | RECOVERED_ORIGINAL |
| DEC-024 — arquitetura do REA Game Studio | D | Aprovada — D | 58–59 | RECOVERED_ORIGINAL |
| DEC-025 — arquitetura tecnológica | D, explicitada nas observações à opção E | Aprovada — D | 60–61 | RECOVERED_ORIGINAL |
| DEC-026 — engenharia reversa e investigação | D | Aprovada — D | 70–73 | RECOVERED_ORIGINAL |

Na DEC-025, a mensagem do responsável começou pela opção E para discutir documentação, mas declarou expressamente que a decisão oficial era D; a resposta formal confirmou D. O registro preserva esta observação para não confundir a escolha de discussão com a decisão.

## Governança recuperada diretamente

| Registro | Escolha | Resposta formal | Ordens canônicas | Classificação |
|---|---|---|---:|---|
| GOV-001 — governança documental | A | Aprovada — A | 62–63 | RECOVERED_ORIGINAL |
| GOV-002 — sincronização documental | C | Aprovada — C | 68–69 | RECOVERED_ORIGINAL |

## Reconciliação com o Lote 4B

O painel consultado no Lote 4B mostrava DEC-017 em discussão e DEC-018–020 pendentes. A exportação estabelece que aquele estado era anterior às mensagens de escolha e aprovação posteriores. Esse checkpoint histórico não é removido: sua conclusão de `PENDING` era correta para a janela visual observada. Este lote acrescenta a evidência cronológica posterior e atualiza o estado consolidado para `APPROVED`.

## Artefatos identificados no texto exportado

O catálogo determinístico de SRC-006 identificou:

- 56 candidatos de fórmula textual;
- 6 definições de gráfico em markup;
- 25 ocorrências de markup de diagrama;
- 34 ocorrências de lógica interativa e 34 de controles interativos;
- 187 títulos de componentes interativos e 450 consultas de referência visual.

Essas contagens representam conteúdo renderizado/markup da conversa, não arquivos independentes de produção. Fórmulas explícitas de DEC-018–DEC-020 entram no catálogo matemático como `EXPERIMENTAL`; os demais candidatos exigem deduplicação e classificação antes de serem promovidos a fórmulas documentadas. Não havia anexo de conversa vinculado por metadados nesta exportação.

## Limites preservados

1. Não há arquivos de imagem, licença, autoria ou autorização de redistribuição das 450 referências visuais.
2. O markup interativo não constitui código-fonte de jogo ou arquivo-fonte autônomo; é `RECOVERED_ORIGINAL` apenas como conteúdo da conversa.
3. Gráficos e diagramas requerem extração/deduplicação adicional de dados e não são automaticamente reproduzidos por este checkpoint.
4. O conteúdo bruto e os arquivos `.dat` da exportação permanecem fora do repositório e não serão enviados ao GitHub.

**Próxima etapa:** reconciliar decisões, fórmulas e matrizes contra SRC-006, executar auditoria final de cobertura e gerar um único pacote documental consolidado, excluindo a área local de evidências.
