import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const thisFile = fileURLToPath(import.meta.url);
const root = path.resolve(path.dirname(thisFile), '..', '..');
const sourcePath = path.join(root, 'REA_PERFECT_WORLD.md');
const decisionsDir = path.join(root, 'decisions');
const manifestPath = path.join(root, 'MANIFEST.json');

// The master document remains the preservation source for DEC-001–DEC-023.
// These addenda record only the additional elements that were directly visible
// in the authenticated original conversation during Lots 1, 2, 3, 4A and 4B. They do not
// turn the generated records into a raw transcript.
const primaryRecoveryAddenda = {
  'DEC-001': {
    lot: 'LOT-01',
    selectedOption: 'C — Liberdade com afinidades',
    evidencePath: 'history/recovery_batches/LOT-01.md',
    summary: 'A mensagem de escolha do responsável e a resposta de aprovação ficaram visíveis na conversa original autenticada.',
  },
  'DEC-002': {
    lot: 'LOT-01',
    selectedOption: 'D — Sistema híbrido',
    evidencePath: 'history/recovery_batches/LOT-01.md',
    summary: 'A mensagem de escolha, a resposta de aprovação e o simulador de evolução das espécies ficaram visíveis na conversa original autenticada.',
  },
  'DEC-003': {
    lot: 'LOT-01',
    selectedOption: 'B — Três arquétipos com nomes e identidades originais',
    evidencePath: 'history/recovery_batches/LOT-01.md',
    summary: 'A mensagem de escolha e a resposta de aprovação, incluindo as propostas de espécies e a decisão seguinte, ficaram visíveis na conversa original autenticada.',
  },
  'DEC-004': {
    lot: 'LOT-01',
    selectedOption: 'C — Seis classes iniciais com expansão planejada',
    evidencePath: 'history/recovery_batches/LOT-01.md',
    summary: 'A mensagem de escolha, a resposta de aprovação e o simulador de expansão de classes ficaram visíveis na conversa original autenticada.',
  },
  'DEC-005': {
    lot: 'LOT-01',
    selectedOption: 'D — Sistema híbrido extensível',
    evidencePath: 'history/recovery_batches/LOT-01.md',
    summary: 'A mensagem de escolha e a resposta de aprovação ficaram visíveis na conversa original autenticada; a continuação introduz a proposta EXPERIMENTAL de DEC-006.',
  },
  'DEC-006': {
    lot: 'LOT-02',
    selectedOption: 'D — Sistema híbrido adaptável e configurável de progressão infinita',
    evidencePath: 'history/recovery_batches/LOT-02.md',
    summary: 'A mensagem de escolha e a resposta de aprovação, incluindo o escopo de progressão e laboratórios renderizados, ficaram visíveis na conversa original autenticada.',
  },
  'DEC-007': {
    lot: 'LOT-02',
    selectedOption: 'D — Combate híbrido modular e configurável',
    evidencePath: 'history/recovery_batches/LOT-02.md',
    summary: 'A mensagem de escolha e a resposta de aprovação ficaram visíveis na conversa original autenticada; as fórmulas permanecem EXPERIMENTAL.',
  },
  'DEC-008': {
    lot: 'LOT-02',
    selectedOption: 'D — Sistema híbrido de itemização',
    evidencePath: 'history/recovery_batches/LOT-02.md',
    summary: 'A mensagem de escolha, a resposta de aprovação e os estados visíveis do Equipment Balance Lab ficaram acessíveis na conversa original autenticada.',
  },
  'DEC-009': {
    lot: 'LOT-02',
    selectedOption: 'D — Sistema híbrido modular de habilidades',
    evidencePath: 'history/recovery_batches/LOT-02.md',
    summary: 'A mensagem de escolha, a resposta de aprovação e o estado visível do Skill Balance Lab ficaram acessíveis na conversa original autenticada.',
  },
  'DEC-010': {
    lot: 'LOT-03',
    selectedOption: 'A — Sistema clássico de HP, EP e IP',
    evidencePath: 'history/recovery_batches/LOT-03.md',
    formalApprovalObserved: true,
    summary: 'A escolha A foi recuperada no Lote 2 e a resposta formal “Aprovada — Opção A” ficou visível diretamente na conversa original durante o Lote 3. O lote atual preserva a correção sem apagar o registro histórico de que a resposta ainda não estava visível no Lote 2.',
  },
  'DEC-011': {
    lot: 'LOT-03',
    selectedOption: 'D — Sistema híbrido de autonomia e simulação adaptativa',
    evidencePath: 'history/recovery_batches/LOT-03.md',
    summary: 'A escolha e a resposta formal de aprovação, incluindo estados do Agent Performance Lab e de perfis, decisões e persistência de agentes, ficaram visíveis na conversa original autenticada.',
  },
  'DEC-012': {
    lot: 'LOT-03',
    selectedOption: 'D — Mundo híbrido expansível',
    evidencePath: 'history/recovery_batches/LOT-03.md',
    summary: 'A escolha e a resposta formal de aprovação, incluindo estados do World Difficulty Lab e do World Streaming Lab, ficaram visíveis na conversa original autenticada.',
  },
  'DEC-013': {
    lot: 'LOT-03',
    selectedOption: 'D — Sistema híbrido modular de inimigos e chefes',
    evidencePath: 'history/recovery_batches/LOT-03.md',
    summary: 'A escolha e a resposta formal de aprovação, incluindo estados de balanceamento de criatura, ecossistema e mockups conceituais, ficaram visíveis na conversa original autenticada.',
  },
  'DEC-014': {
    lot: 'LOT-03',
    selectedOption: 'D — Sistema híbrido modular de missões e eventos',
    evidencePath: 'history/recovery_batches/LOT-03.md',
    summary: 'A escolha e a resposta formal de aprovação, incluindo estados de missões dinâmicas, diário, balanceamento e estúdio conceitual, ficaram visíveis na conversa original autenticada.',
  },
  'DEC-015': {
    lot: 'LOT-03',
    selectedOption: 'D — Economia híbrida modular autorregulada',
    evidencePath: 'history/recovery_batches/LOT-03.md',
    summary: 'A escolha e a resposta formal de aprovação, incluindo estados de mercado, estabilidade monetária, negociação e hubs conceituais, ficaram visíveis na conversa original autenticada.',
  },
  'DEC-016': {
    lot: 'LOT-04A',
    selectedOption: 'D — Sistema híbrido modular de profissões e fabricação',
    evidencePath: 'history/recovery_batches/LOT-04A.md',
    summary: 'A escolha e a resposta formal de aprovação, incluindo fórmulas e estados visíveis de Crafting Balance Lab, Profession Profit Lab, Professional Mastery Lab, Central de Profissões e Profession Studio, ficaram visíveis na conversa original autenticada.',
  },
  'DEC-017': {
    lot: 'LOT-EXPORT-01',
    source: 'SRC-006',
    evidencePath: 'history/recovery_batches/LOT-EXPORT-01.md',
    selectedOption: 'D — Sistema híbrido modular de derrota e recuperação',
    formalApprovalObserved: true,
    primaryDecisionState: 'APPROVED',
    formalApprovalState: 'RECOVERED_ORIGINAL',
    recoveryClassification: 'RECOVERED_ORIGINAL',
    sourceConflict: 'O painel de SRC-005 era anterior à escolha. A exportação oficial preserva a escolha D do responsável (ordem 44) e a resposta formal “Aprovada — Opção D” (ordem 45), resolvendo a divergência temporal sem apagar o checkpoint anterior.',
    summary: 'A exportação oficial recuperou a escolha D e a resposta formal de aprovação, além da proposta, fórmulas e componentes de morte e recuperação.',
  },
  'DEC-018': {
    lot: 'LOT-EXPORT-01', source: 'SRC-006', evidencePath: 'history/recovery_batches/LOT-EXPORT-01.md', selectedOption: 'D — Sistema social híbrido modular', formalApprovalObserved: true, primaryDecisionState: 'APPROVED', formalApprovalState: 'RECOVERED_ORIGINAL', recoveryClassification: 'RECOVERED_ORIGINAL',
    sourceConflict: 'O painel de SRC-005 era anterior à escolha. A exportação oficial preserva a escolha D (ordem 46) e a aprovação formal D (ordem 47).',
    summary: 'A exportação oficial recuperou a escolha D e a resposta formal de aprovação de grupos e guildas.',
  },
  'DEC-019': {
    lot: 'LOT-EXPORT-01', source: 'SRC-006', evidencePath: 'history/recovery_batches/LOT-EXPORT-01.md', selectedOption: 'D — Sistema híbrido modular de PvE e PvP', formalApprovalObserved: true, primaryDecisionState: 'APPROVED', formalApprovalState: 'RECOVERED_ORIGINAL', recoveryClassification: 'RECOVERED_ORIGINAL',
    sourceConflict: 'O painel de SRC-005 era anterior à escolha. A exportação oficial preserva a escolha D (ordem 48) e a aprovação formal D (ordem 49).',
    summary: 'A exportação oficial recuperou a escolha D e a resposta formal de aprovação de PvE e PvP.',
  },
  'DEC-020': {
    lot: 'LOT-EXPORT-01', source: 'SRC-006', evidencePath: 'history/recovery_batches/LOT-EXPORT-01.md', selectedOption: 'D — Sistema híbrido modular de transporte', formalApprovalObserved: true, primaryDecisionState: 'APPROVED', formalApprovalState: 'RECOVERED_ORIGINAL', recoveryClassification: 'RECOVERED_ORIGINAL',
    sourceConflict: 'O painel de SRC-005 era anterior à escolha. A exportação oficial preserva a escolha D (ordem 50) e a aprovação formal D (ordem 51).',
    summary: 'A exportação oficial recuperou a escolha D e a resposta formal de aprovação de montarias, voo e transporte.',
  },
  'DEC-021': {
    lot: 'LOT-EXPORT-01', source: 'SRC-006', evidencePath: 'history/recovery_batches/LOT-EXPORT-01.md', selectedOption: 'E — Direção artística personalizada de temas intercambiáveis', formalApprovalObserved: true, primaryDecisionState: 'APPROVED', formalApprovalState: 'RECOVERED_ORIGINAL', recoveryClassification: 'RECOVERED_ORIGINAL',
    summary: 'A exportação oficial recuperou a escolha E personalizada e a resposta formal de aprovação (ordens 52–53).',
  },
  'DEC-022': {
    lot: 'LOT-EXPORT-01', source: 'SRC-006', evidencePath: 'history/recovery_batches/LOT-EXPORT-01.md', selectedOption: 'D — Universo híbrido secular e expansível', formalApprovalObserved: true, primaryDecisionState: 'APPROVED', formalApprovalState: 'RECOVERED_ORIGINAL', recoveryClassification: 'RECOVERED_ORIGINAL',
    summary: 'A exportação oficial recuperou a escolha D e a resposta formal de aprovação (ordens 54–55).',
  },
  'DEC-023': {
    lot: 'LOT-EXPORT-01', source: 'SRC-006', evidencePath: 'history/recovery_batches/LOT-EXPORT-01.md', selectedOption: 'D — Interface híbrida modular, personalizável e intercambiável', formalApprovalObserved: true, primaryDecisionState: 'APPROVED', formalApprovalState: 'RECOVERED_ORIGINAL', recoveryClassification: 'RECOVERED_ORIGINAL',
    summary: 'A exportação oficial recuperou a escolha D e a resposta formal de aprovação (ordens 56–57).',
  },
};

const source = await readFile(sourcePath, 'utf8');
const matches = [...source.matchAll(/^### (DEC-\d{3}) — (.+)$/gm)];

if (matches.length !== 23) {
  throw new Error(`Expected 23 recovered decision headings, found ${matches.length}. Refusing to generate a partial index.`);
}

await mkdir(decisionsDir, { recursive: true });
const decisions = [];

for (let index = 0; index < matches.length; index += 1) {
  const match = matches[index];
  const id = match[1];
  const title = match[2].trim();
  const start = match.index;
  const end = index + 1 < matches.length ? matches[index + 1].index : source.length;
  const excerpt = source.slice(start, end).trim();
  const primaryRecovery = primaryRecoveryAddenda[id];
  const selectionObserved = primaryRecovery?.selectionObserved !== false;
  const formalApprovalObserved = primaryRecovery?.formalApprovalObserved !== false;
  const primaryDecisionState = primaryRecovery?.primaryDecisionState;
  const directEvidenceDescription = selectionObserved && formalApprovalObserved
    ? `seleção e aprovação diretamente observadas; estado decisório ${primaryDecisionState ?? 'APPROVED'}`
    : primaryDecisionState
      ? `proposta e estado decisório ${primaryDecisionState} diretamente observados; seleção e resposta formal de aprovação não observadas`
      : formalApprovalObserved
      ? 'seleção e aprovação diretamente observadas'
      : 'seleção diretamente observada; resposta formal de aprovação ainda não recuperada';
  const provenance = primaryRecovery
    ? [
        `**Estado do registro:** PARTIAL — texto mecânico preservado; ${directEvidenceDescription} em fonte primária interativa.`,
        '**Fonte de base:** SRC-001 — `REA_PERFECT_WORLD.md`.',
        `**Evidência primária complementar:** ${primaryRecovery.source ?? 'SRC-005'} — recuperação do ${primaryRecovery.lot} em 04/12/2026.`,
      ]
    : [
        '**Estado do registro:** PARTIAL — extração mecânica do documento mestre recuperado.',
        '**Fonte:** SRC-001 — `REA_PERFECT_WORLD.md`.',
      ];
  const output = [
    `# ${id} — ${title}`,
    '',
    ...provenance,
    '',
    '## Proveniência e limite de interpretação',
    '',
    'O texto abaixo foi extraído sem alteração substantiva da seção correspondente do documento mestre disponível. Ele não substitui uma exportação cronológica da conversa; alternativas, mensagens, artefatos e correções que não ficaram visíveis permanecem lacunas de recuperação.',
    ...(primaryRecovery ? [
      '',
      '## Evidência primária complementar',
      '',
      `- **Classificação do elemento observado:** ${primaryRecovery.recoveryClassification ?? 'RECOVERED_ORIGINAL'} (${selectionObserved && formalApprovalObserved ? 'seleção e resposta de aprovação preservadas na fonte primária' : primaryDecisionState ? 'proposta e estado visíveis na interface autenticada' : formalApprovalObserved ? 'seleção e resposta de aprovação visíveis na interface autenticada' : 'seleção visível na interface autenticada; resposta formal PENDING_EXPORT'}).`,
      ...(selectionObserved ? [`- **Seleção observada:** opção ${primaryRecovery.selectedOption}.`] : []),
      ...(primaryDecisionState ? [`- **Estado decisório no SRC-005:** ${primaryDecisionState}.`] : []),
      ...(primaryRecovery.sourceConflict ? [`- **Reconciliação de fontes:** ${primaryRecovery.sourceConflict}`] : []),
      `- **Registro do lote:** [${primaryRecovery.lot}](../${primaryRecovery.evidencePath}).`,
      `- **Escopo observado:** ${primaryRecovery.summary}`,
      `- **Limite:** a mensagem bruta integral, seus identificadores, eventuais anexos e o código dos componentes não foram exportados para este diretório.`,
    ] : []),
    '',
    '## Texto recuperado do documento mestre',
    '',
    excerpt,
    '',
    '## Lacunas relacionadas',
    '',
    'Consulte [RECOVERY_GAPS.md](../history/RECOVERY_GAPS.md) e [TRACEABILITY_MATRIX.md](../history/TRACEABILITY_MATRIX.md).',
    '',
  ].join('\n');
  await writeFile(path.join(decisionsDir, `${id}.md`), output, 'utf8');
  decisions.push({
    id,
    title,
    source: primaryRecovery?.source ?? (primaryRecovery ? 'SRC-005' : 'SRC-001'),
    secondarySources: primaryRecovery ? ['SRC-001'] : [],
    recordState: 'PARTIAL',
    recoveryClassification: primaryRecovery?.recoveryClassification ?? (primaryRecovery ? 'RECOVERED_ORIGINAL' : 'PARTIAL'),
    evidencePath: primaryRecovery?.evidencePath,
    ...(id === 'DEC-010' ? { formalApprovalState: formalApprovalObserved ? 'RECOVERED_ORIGINAL' : 'PENDING_EXPORT' } : {}),
    ...(primaryRecovery?.primaryDecisionState ? { decisionState: primaryRecovery.primaryDecisionState } : {}),
    ...(primaryRecovery?.formalApprovalState ? { formalApprovalState: primaryRecovery.formalApprovalState } : {}),
    path: `decisions/${id}.md`,
  });
}

const sourceHash = createHash('sha256').update(source).digest('hex');
decisions.push(
  {
    id: 'DEC-024',
    title: 'Arquitetura do REA Game Studio',
    source: 'SRC-006',
    secondarySources: ['SRC-005', 'SRC-002'],
    recordState: 'PARTIAL',
    recoveryClassification: 'RECOVERED_ORIGINAL',
    formalApprovalState: 'RECOVERED_ORIGINAL',
    decisionState: 'APPROVED',
    evidencePath: 'history/recovery_batches/LOT-EXPORT-01.md',
    path: 'decisions/DEC-024.md',
  },
  {
    id: 'DEC-025',
    title: 'Arquitetura tecnológica',
    source: 'SRC-006',
    secondarySources: ['SRC-005', 'SRC-002'],
    recordState: 'PARTIAL',
    recoveryClassification: 'RECOVERED_ORIGINAL',
    formalApprovalState: 'RECOVERED_ORIGINAL',
    decisionState: 'APPROVED',
    evidencePath: 'history/recovery_batches/LOT-EXPORT-01.md',
    path: 'decisions/DEC-025.md',
  },
  {
    id: 'DEC-026',
    title: 'Engenharia reversa e investigação de referências',
    source: 'SRC-006',
    secondarySources: ['SRC-005', 'SRC-002'],
    recordState: 'PARTIAL',
    recoveryClassification: 'RECOVERED_ORIGINAL',
    formalApprovalState: 'RECOVERED_ORIGINAL',
    decisionState: 'APPROVED',
    evidencePath: 'history/recovery_batches/LOT-EXPORT-01.md',
    path: 'decisions/DEC-026.md',
  },
);

const manifest = {
  schemaVersion: 1,
  documentationVersion: '0.1.9-export01',
  status: 'PARTIAL_CORPUS',
  sources: [
    {
      id: 'SRC-001',
      path: 'REA_PERFECT_WORLD.md',
      accessibility: 'AVAILABLE',
      sha256: sourceHash,
    },
    {
      id: 'SRC-002',
      kind: 'task-specification',
      accessibility: 'AVAILABLE_IN_CONVERSATION',
    },
    {
      id: 'SRC-003',
      kind: 'repository-availability-check',
      accessibility: 'POINT_IN_TIME_ONLY',
    },
    {
      id: 'SRC-004',
      url: 'https://chatgpt.com/share/6b10abaf-03f8-83e8-93ec-24b0e0eb0b45?no_universal_links=1',
      accessibility: 'AVAILABLE_RELATED_ONLY',
      attemptedOn: '2026-12-03',
      result: 'The shared page became readable in an authenticated session, but exposed a related consolidation/instructions conversation rather than the chronological REA planning conversation. No primary DEC messages, assets, or source files were recovered from it.',
      auditPath: 'history/SHARED_LINK_ACCESS_AUDIT.md',
    },
    {
      id: 'SRC-005',
      kind: 'authenticated-original-conversation-review',
      accessibility: 'AVAILABLE_INTERACTIVE_SESSION',
      reviewedOn: '2026-12-03',
      result: 'Original conversation visually reviewed through virtualized chronological windows. Lot 1 directly recovered the initial messages and DEC-001–DEC-005 selections/approvals; Lot 2 directly recovered DEC-006–DEC-009 selections/approvals and the DEC-010 selection; Lot 3 directly recovered the DEC-010 formal approval and DEC-011–DEC-015 selections/approvals; Lot 4A directly recovered the DEC-016 selection/approval; Lot 4B directly recovered the DEC-017 proposal and confirmed its visible source state as PENDING, not approved. No raw export or attachments persisted.',
      auditPath: 'history/AUTHENTICATED_HISTORY_AUDIT.md',
    },
    {
      id: 'SRC-006',
      kind: 'official-chatgpt-export',
      accessibility: 'AVAILABLE_LOCAL_SANITIZED',
      reviewedOn: '2026-12-04',
      result: 'The official export was read locally from an archive outside the repository. One canonical REA conversation was identified with 82 messages; a sanitized, local-only evidence set preserves chronological order, authors, and message identifiers. Raw export files are not incorporated.',
      auditPath: 'history/recovery_batches/LOT-EXPORT-01.md',
    },
  ],
  provenance: {
    sourceId: 'SRC-001',
    sourcePath: 'REA_PERFECT_WORLD.md',
    sha256: sourceHash,
    decisionExtraction: 'mechanical-heading-split for DEC-001–DEC-023; SRC-005 primary addenda for DEC-001–DEC-016; SRC-006 official-export addenda for DEC-017–DEC-023; source-reviewed manual records supplemented by SRC-006 for DEC-024–DEC-026',
    limitations: 'The original planning conversation was reviewed interactively in an authenticated session, but no complete transcript, attachment set, source code, or asset archive was exported to this workspace.',
  },
  recoveryBatches: [
    {
      id: 'LOT-01',
      scope: 'Mensagens iniciais, documento mestre e DEC-001–DEC-005',
      source: 'SRC-005',
      status: 'PARTIAL',
      evidencePath: 'history/recovery_batches/LOT-01.md',
      checkpointPath: 'history/RECOVERY_CHECKPOINTS.md',
    },
    {
      id: 'LOT-02',
      scope: 'DEC-006–DEC-010, fórmulas e laboratórios de progressão, equipamento, habilidades e recursos',
      source: 'SRC-005',
      status: 'PARTIAL',
      evidencePath: 'history/recovery_batches/LOT-02.md',
      checkpointPath: 'history/RECOVERY_CHECKPOINTS.md',
    },
    {
      id: 'LOT-03',
      scope: 'Correção da aprovação formal de DEC-010; DEC-011–DEC-015, fórmulas e estados visíveis de agentes, mundo, criaturas, missões e economia',
      source: 'SRC-005',
      status: 'PARTIAL',
      evidencePath: 'history/recovery_batches/LOT-03.md',
      checkpointPath: 'history/RECOVERY_CHECKPOINTS.md',
    },
    {
      id: 'LOT-04A',
      scope: 'DEC-016, fórmulas e estados visíveis de profissões e fabricação; DEC-017 observado apenas como proposta, sem resposta formal recuperada',
      source: 'SRC-005',
      status: 'PARTIAL',
      evidencePath: 'history/recovery_batches/LOT-04A.md',
      checkpointPath: 'history/RECOVERY_CHECKPOINTS.md',
    },
    {
      id: 'LOT-04B',
      scope: 'DEC-017 — proposta, estado PENDING, fórmulas e estados visíveis de derrota e recuperação; reconciliação com a afirmação não confirmada de aprovação em SRC-001',
      source: 'SRC-005',
      status: 'PARTIAL',
      evidencePath: 'history/recovery_batches/LOT-04B.md',
      checkpointPath: 'history/RECOVERY_CHECKPOINTS.md',
    },
    {
      id: 'LOT-EXPORT-01',
      scope: 'Exportação oficial: escolhas e aprovações DEC-017–DEC-026, GOV-001/GOV-002, fórmulas e inventário de artefatos disponíveis',
      source: 'SRC-006',
      status: 'PARTIAL',
      evidencePath: 'history/recovery_batches/LOT-EXPORT-01.md',
      checkpointPath: 'history/RECOVERY_CHECKPOINTS.md',
    },
  ],
  decisions,
  blockedRecords: [],
  partialRecords: decisions.map((decision) => decision.id),
  pendingRecords: ['DEC-027', 'DEC-028', 'DEC-029', 'DEC-030'],
};

await writeFile(manifestPath, `${JSON.stringify(manifest, null, 2)}\n`, 'utf8');
console.log(`Generated ${matches.length} mechanically extracted records, ${Object.keys(primaryRecoveryAddenda).length} primary-source addenda, and ${decisions.length - matches.length} source-reviewed decision records in MANIFEST.json.`);
