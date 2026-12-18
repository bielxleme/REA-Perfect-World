import { access, readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const failures = [];
let checks = 0;

const expectFile = async (relativePath) => {
  checks += 1;
  try {
    await access(path.join(root, relativePath));
  } catch {
    failures.push(`Missing required file: ${relativePath}`);
  }
};

const required = [
  'README.md', 'AGENTS.md', 'CHANGELOG.md', 'MANIFEST.json', 'REA_PERFECT_WORLD.md',
  'PROJECT_STATUS.md', 'DOCUMENTATION_INDEX.md', 'SOURCE_INVENTORY.md', 'GLOSSARY.md',
  'history/RECOVERY_GAPS.md', 'history/TRACEABILITY_MATRIX.md', 'history/RECOVERY_CHECKPOINTS.md', 'history/COVERAGE_RECONCILIATION.md', 'history/SHARED_LINK_ACCESS_AUDIT.md', 'history/AUTHENTICATED_HISTORY_AUDIT.md', 'history/recovery_batches/LOT-01.md', 'history/recovery_batches/LOT-02.md', 'history/recovery_batches/LOT-03.md', 'history/recovery_batches/LOT-04A.md', 'history/recovery_batches/LOT-04B.md', 'history/recovery_batches/LOT-EXPORT-01.md', 'history/recovery_batches/LOT-007.md', 'history/recovery_batches/LOT-008.md', 'history/recovery_batches/LOT-008-RECONFIRMATION.md', 'history/source_extracts/README.md', 'history/source_extracts/LOTE-007/LOTE-007-CANONICAL-MESSAGES.sanitized.json', 'history/source_extracts/LOTE-007/LOTE-007-36-SUBDIVISION-TRACEABILITY.json', 'history/source_extracts/LOTE-007/LOTE-007-36-SUBDIVISION-TRACEABILITY.md', 'history/source_extracts/LOTE-007/LOTE-007-COMPONENTS-RECOVERY.json', 'history/source_extracts/LOTE-008/LOTE-008-CANONICAL-MESSAGES.sanitized.json', 'history/source_extracts/LOTE-008/LOTE-008-18-SUBDIVISION-TRACEABILITY.json', 'history/source_extracts/LOTE-008/LOTE-008-18-SUBDIVISION-TRACEABILITY.md', 'history/source_extracts/LOTE-008/LOTE-008-COMPONENTS-RECOVERY.json', 'history/source_extracts/LOTE-008/LOTE-008-COMPLEMENT-01-PROVENANCE.json', 'history/source_extracts/LOTE-008/LOTE-008-COMPLEMENT-01-MATRIX.json', 'history/source_extracts/LOTE-008/LOTE-008-COMPLEMENT-01-MATRIX.md', 'history/source_extracts/LOTE-008/LOTE-008-COMPLEMENT-01-MESSAGES.sanitized.json', 'history/source_extracts/LOTE-008/LOTE-008-COMPLEMENT-01-COMPONENTS.json', 'history/source_extracts/LOTE-008/LOTE-008-COMPLEMENT-01-HASHES.json',
  'audit/COVERAGE_REPORT.md', 'audit/FINAL_REPORT.md',
  'governance/GOV-001.md', 'governance/GOV-002.md', 'governance/GOV-003.md', 'governance/labs/README.md', 'governance/labs/LAB_MANIFEST.json',
  'governance/labs/LAB-005A/LAB-005A-relatorio.md', 'governance/labs/LAB-005B/LAB-005B-relatorio.md', 'governance/labs/LAB-005C/LAB-005C-relatorio.md',
  'governance/labs/LAB-005D/LAB-005D-relatorio.md', 'governance/labs/LAB-005D/PW126-CATALOGO-FORMULAS.md',
  'governance/labs/LAB-005E/LAB-005E-relatorio.md', 'governance/labs/LAB-005E/PW126-CATALOGO-GRAFICO.md',
  'governance/labs/LAB-005F/LAB-005F-relatorio.md', 'governance/labs/LAB-005F/PW126-CATALOGO-UNIFICADO.md',
  'governance/labs/LAB-005G/LAB-005G-relatorio.md',
  'governance/labs/LAB-006/LAB-006-CONSOLIDATION-CATALOG.md', 'governance/labs/LAB-006/LAB-006-MANIFEST.json',
  'decisions/REQ-LOTE006-SPECIALIZATIONS-AND-CONTRACTS.md', 'decisions/REQ-LOTE006-REA-BOT-LEARNING.md',
  'decisions/REQ-LOTE006-CUSTOM-TITLES.md', 'decisions/BACKLOG-FUTURE-DISCUSSIONS.md', 'decisions/REQ-LOTE007-DAILY-REWARDS.md', 'decisions/REQ-LOTE007-WORLD-MAP.md', 'decisions/REQ-LOTE007-NPC-INTELLIGENCE.md', 'decisions/REQ-LOTE008-CHARACTER-CREATION.md', 'decisions/REQ-LOTE008-ITEM-CRAFTING.md',
  'mathematics/FORMULA_CATALOG.md',
  'charts/GRAPH-PROG-001.md', 'charts/GRAPH-PROG-001.csv', 'simulations/SIM-PROG-001.md', 'simulations/SIM-CLASS-EXPANSION-001.md', 'simulations/class-expansion-lab.html', 'simulations/class-expansion-lab.js', 'simulations/SIM-EQUIPMENT-BALANCE-001.md', 'simulations/SIM-SKILL-BALANCE-001.md', 'simulations/SIM-RESOURCE-BALANCE-001.md', 'simulations/lot02-balance-labs.html', 'simulations/lot02-balance-labs.js', 'simulations/SIM-AGENT-PERFORMANCE-001.md', 'simulations/SIM-WORLD-STREAMING-001.md', 'simulations/SIM-ECOSYSTEM-001.md', 'simulations/SIM-ECONOMY-STABILITY-001.md', 'simulations/lot03-observation-labs.html', 'simulations/lot03-observation-labs.js', 'simulations/SIM-CRAFTING-BALANCE-001.md', 'simulations/lot04-crafting-lab.html', 'simulations/lot04-crafting-lab.js', 'simulations/SIM-RECOVERY-BALANCE-001.md', 'simulations/lot04-recovery-lab.html', 'simulations/lot04-recovery-lab.js', 'simulations/SIM-LOT-002.md', 'visual_references/RECOVERY_REGISTER.md',
  'knowledge-center/index.html', 'knowledge-center/app.js', 'knowledge-center/styles.css',
];
for (const relativePath of required) await expectFile(relativePath);

const manifest = JSON.parse(await readFile(path.join(root, 'MANIFEST.json'), 'utf8'));
checks += 1;
if (manifest.decisions?.length !== 32) failures.push(`MANIFEST.json must list 32 decision records, found ${manifest.decisions?.length ?? 0}.`);
checks += 1;
if (manifest.documentationVersion !== '0.1.59-lot041-p06') failures.push(`Unexpected documentation version: ${manifest.documentationVersion ?? 'missing'}.`);
checks += 1;
if (!manifest.sources?.some((source) => source.id === 'SRC-004' && source.accessibility === 'AVAILABLE_RELATED_ONLY')) failures.push('MANIFEST.json must distinguish the shared related conversation as SRC-004.');
checks += 1;
if (!manifest.sources?.some((source) => source.id === 'SRC-005' && source.accessibility === 'AVAILABLE_INTERACTIVE_SESSION')) failures.push('MANIFEST.json must record the authenticated-history source as SRC-005.');
checks += 1;
if (!manifest.sources?.some((source) => source.id === 'SRC-006' && source.accessibility === 'AVAILABLE_LOCAL_SANITIZED')) failures.push('MANIFEST.json must record the sanitized official export as SRC-006.');
checks += 1;
if (!manifest.sources?.some((source) => source.id === 'SRC-007' && source.accessibility === 'AVAILABLE_IN_CONVERSATION')) failures.push('MANIFEST.json must record the LOTE-002 source as SRC-007.');
checks += 1;
if (!manifest.sources?.some((source) => source.id === 'SRC-008' && source.accessibility === 'AVAILABLE_LOCAL_SANITIZED')) failures.push('MANIFEST.json must record sanitized laboratory records as SRC-008.');
checks += 1;
if (!manifest.sources?.some((source) => source.id === 'SRC-009' && source.accessibility === 'AVAILABLE_LOCAL_SANITIZED')) failures.push('MANIFEST.json must record LOTE-004 reverse engineering and planning records as SRC-009.');
checks += 1;
if (!manifest.sources?.some((source) => source.id === 'SRC-010' && source.accessibility === 'AVAILABLE_LOCAL_SANITIZED')) failures.push('MANIFEST.json must record LOTE-005 prototype validation and DEC-032 approval as SRC-010.');
checks += 1;
if (!manifest.sources?.some((source) => source.id === 'SRC-011' && source.accessibility === 'AVAILABLE_LOCAL_SANITIZED')) failures.push('MANIFEST.json must record LOTE-006 sanitized LAB-006A..E-S1 consolidation as SRC-011.');
checks += 1;
if (!manifest.sources?.some((source) => source.id === 'SRC-012' && source.accessibility === 'AVAILABLE_LOCAL_SANITIZED')) failures.push('MANIFEST.json must record LOTE-007 sanitized official-export recovery as SRC-012.');
checks += 1;
if (!manifest.sources?.some((source) => source.id === 'SRC-013' && source.accessibility === 'AVAILABLE_LOCAL_SANITIZED')) failures.push('MANIFEST.json must record LOTE-008 alternate-branch sanitized recovery as SRC-013.');
checks += 1;
if (!manifest.sources?.some((source) => source.id === 'SRC-014' && source.accessibility === 'AVAILABLE_IN_CONVERSATION')) failures.push('MANIFEST.json must record LOTE-008 owner reconfirmation as SRC-014.');
checks += 1;
if (!manifest.recoveryBatches?.some((batch) => batch.id === 'LOT-01' && batch.status === 'PARTIAL')) failures.push('MANIFEST.json must record the PARTIAL LOT-01 recovery batch.');
checks += 1;
if (!manifest.recoveryBatches?.some((batch) => batch.id === 'LOT-02' && batch.status === 'PARTIAL')) failures.push('MANIFEST.json must record the PARTIAL LOT-02 recovery batch.');
checks += 1;
if (!manifest.recoveryBatches?.some((batch) => batch.id === 'LOT-03' && batch.status === 'PARTIAL')) failures.push('MANIFEST.json must record the PARTIAL LOT-03 recovery batch.');
checks += 1;
if (!manifest.recoveryBatches?.some((batch) => batch.id === 'LOT-04A' && batch.status === 'PARTIAL')) failures.push('MANIFEST.json must record the PARTIAL LOT-04A recovery batch.');
checks += 1;
if (!manifest.recoveryBatches?.some((batch) => batch.id === 'LOT-04B' && batch.status === 'PARTIAL')) failures.push('MANIFEST.json must record the PARTIAL LOT-04B recovery batch.');
checks += 1;
if (!manifest.recoveryBatches?.some((batch) => batch.id === 'LOT-EXPORT-01' && batch.status === 'PARTIAL')) failures.push('MANIFEST.json must record the PARTIAL official-export recovery batch.');
checks += 1;
if (!manifest.recoveryBatches?.some((batch) => batch.id === 'LOT-007' && batch.status === 'RECOVERED_ORIGINAL')) failures.push('MANIFEST.json must record the RECOVERED_ORIGINAL LOTE-007 batch.');
checks += 1;
if (!manifest.recoveryBatches?.some((batch) => batch.id === 'LOT-008' && batch.status === 'PARTIAL')) failures.push('MANIFEST.json must record the PARTIAL LOTE-008 batch.');

for (const id of ['DEC-001', 'DEC-002', 'DEC-003', 'DEC-004', 'DEC-005', 'DEC-006', 'DEC-007', 'DEC-008', 'DEC-009', 'DEC-010', 'DEC-011', 'DEC-012', 'DEC-013', 'DEC-014', 'DEC-015', 'DEC-016']) {
  checks += 1;
  const decision = manifest.decisions?.find((record) => record.id === id);
  if (decision?.source !== 'SRC-005' || decision?.recoveryClassification !== 'RECOVERED_ORIGINAL') {
    failures.push(`${id} must retain SRC-005 primary evidence with RECOVERED_ORIGINAL classification.`);
  }
}

checks += 1;
if (manifest.decisions?.find((record) => record.id === 'DEC-010')?.formalApprovalState !== 'RECOVERED_ORIGINAL') {
  failures.push('DEC-010 must record RECOVERED_ORIGINAL after the formal approval was directly observed in LOT-03.');
}

for (const id of ['DEC-017', 'DEC-018', 'DEC-019', 'DEC-020', 'DEC-021', 'DEC-022', 'DEC-023', 'DEC-024', 'DEC-025', 'DEC-026']) {
  checks += 1;
  const decision = manifest.decisions?.find((record) => record.id === id);
  if (decision?.source !== 'SRC-006' || decision?.decisionState !== 'APPROVED' || decision?.formalApprovalState !== 'RECOVERED_ORIGINAL') {
    failures.push(`${id} must retain official-export approval evidence from SRC-006.`);
  }
}

for (const id of ['DEC-027', 'DEC-028', 'DEC-029', 'DEC-030']) {
  checks += 1;
  const decision = manifest.decisions?.find((record) => record.id === id);
  if (decision?.source !== 'SRC-007' || decision?.decisionState !== 'APPROVED' || decision?.recordState !== 'PARTIAL') {
    failures.push(`${id} must retain the approved PARTIAL LOTE-002 record from SRC-007.`);
  }
}

checks += 1;
{
  const dec31 = manifest.decisions?.find((record) => record.id === 'DEC-031');
  if (dec31?.source !== 'SRC-009' || dec31?.decisionState !== 'APPROVED' || dec31?.recordState !== 'PARTIAL' || dec31?.recoveryClassification !== 'AWAITING_PRIMARY_SOURCE') {
    failures.push('DEC-031 must record APPROVED conceptual status with PARTIAL / AWAITING_PRIMARY_SOURCE from SRC-009.');
  }
}

checks += 1;
{
  const dec32 = manifest.decisions?.find((record) => record.id === 'DEC-032');
  if (dec32?.source !== 'SRC-010' || dec32?.decisionState !== 'APPROVED' || dec32?.formalApprovalState !== 'EXPLICIT_USER_APPROVAL' || dec32?.recordState !== 'PARTIAL' || dec32?.recoveryClassification !== 'AWAITING_PRIMARY_SOURCE') {
    failures.push('DEC-032 must record explicit LOTE-005 approval with PARTIAL / AWAITING_PRIMARY_SOURCE record state from SRC-010.');
  }
}

for (const decision of manifest.decisions ?? []) {
  await expectFile(decision.path);
  checks += 1;
  const text = await readFile(path.join(root, decision.path), 'utf8');
  if (!text.startsWith(`# ${decision.id} —`)) failures.push(`Decision heading mismatch: ${decision.path}`);
}

for (const id of ['DEC-024', 'DEC-025', 'DEC-026']) await expectFile(`decisions/${id}.md`);

const catalogue = await readFile(path.join(root, 'mathematics/FORMULA_CATALOG.md'), 'utf8');
checks += 1;
if ((catalogue.match(/^## FML-\d{3}/gm) ?? []).length !== 111) failures.push('Formula catalog must contain exactly one hundred and eleven catalogued formulas.');

const localMarkdownFiles = [
  'README.md', 'DOCUMENTATION_INDEX.md', 'PROJECT_STATUS.md', 'SOURCE_INVENTORY.md', 'GLOSSARY.md',
  'history/RECOVERY_GAPS.md', 'history/TRACEABILITY_MATRIX.md', 'history/RECOVERY_CHECKPOINTS.md', 'history/COVERAGE_RECONCILIATION.md', 'history/SHARED_LINK_ACCESS_AUDIT.md', 'history/AUTHENTICATED_HISTORY_AUDIT.md', 'history/recovery_batches/LOT-01.md', 'history/recovery_batches/LOT-02.md', 'history/recovery_batches/LOT-03.md', 'history/recovery_batches/LOT-04A.md', 'history/recovery_batches/LOT-04B.md', 'history/recovery_batches/LOT-EXPORT-01.md', 'history/recovery_batches/LOT-007.md', 'history/recovery_batches/LOT-008.md', 'history/recovery_batches/LOT-008-RECONFIRMATION.md', 'history/source_extracts/README.md', 'history/source_extracts/LOTE-007/LOTE-007-36-SUBDIVISION-TRACEABILITY.md', 'history/source_extracts/LOTE-008/LOTE-008-18-SUBDIVISION-TRACEABILITY.md', 'history/source_extracts/LOTE-008/LOTE-008-COMPLEMENT-01-MATRIX.md',
  'audit/COVERAGE_REPORT.md', 'audit/FINAL_REPORT.md',
  'governance/GOV-001.md', 'governance/GOV-002.md', 'governance/GOV-003.md', 'governance/labs/README.md', 'governance/labs/PROTOTYPE_VALIDATION_CATALOG.md', 'decisions/README.md', 'decisions/DEC-001.md', 'decisions/DEC-002.md', 'decisions/DEC-003.md', 'decisions/DEC-004.md', 'decisions/DEC-005.md', 'decisions/DEC-006.md', 'decisions/DEC-007.md', 'decisions/DEC-008.md', 'decisions/DEC-009.md', 'decisions/DEC-010.md', 'decisions/DEC-011.md', 'decisions/DEC-012.md', 'decisions/DEC-013.md', 'decisions/DEC-014.md', 'decisions/DEC-015.md', 'decisions/DEC-016.md', 'decisions/DEC-017.md', 'decisions/DEC-018.md', 'decisions/DEC-019.md', 'decisions/DEC-020.md', 'decisions/DEC-024.md',
  'decisions/DEC-025.md', 'decisions/DEC-025-TECHNICAL-RECOMMENDATION.md', 'decisions/DEC-026.md', 'decisions/DEC-027.md', 'decisions/DEC-028.md', 'decisions/DEC-029.md', 'decisions/DEC-030.md', 'decisions/DEC-031.md', 'decisions/DEC-032.md', 'decisions/REQ-LOTE006-SPECIALIZATIONS-AND-CONTRACTS.md', 'decisions/REQ-LOTE006-REA-BOT-LEARNING.md', 'decisions/REQ-LOTE006-CUSTOM-TITLES.md', 'decisions/BACKLOG-FUTURE-DISCUSSIONS.md', 'decisions/REQ-LOTE007-DAILY-REWARDS.md', 'decisions/REQ-LOTE007-WORLD-MAP.md', 'decisions/REQ-LOTE007-NPC-INTELLIGENCE.md', 'decisions/REQ-LOTE008-CHARACTER-CREATION.md', 'decisions/REQ-LOTE008-ITEM-CRAFTING.md', 'mathematics/FORMULA_CATALOG.md',
  'governance/labs/LAB-006/LAB-006-CONSOLIDATION-CATALOG.md',
  'governance/labs/LAB-005A/LAB-005A-relatorio.md', 'governance/labs/LAB-005B/LAB-005B-relatorio.md', 'governance/labs/LAB-005C/LAB-005C-relatorio.md',
  'governance/labs/LAB-005D/LAB-005D-relatorio.md', 'governance/labs/LAB-005D/PW126-CATALOGO-FORMULAS.md',
  'governance/labs/LAB-005E/LAB-005E-relatorio.md', 'governance/labs/LAB-005E/PW126-CATALOGO-GRAFICO.md',
  'governance/labs/LAB-005F/LAB-005F-relatorio.md', 'governance/labs/LAB-005F/PW126-CATALOGO-UNIFICADO.md',
  'governance/labs/LAB-005G/LAB-005G-relatorio.md',
  'governance/labs/LAB-006/LAB-006-CONSOLIDATION-CATALOG.md', 'governance/labs/LAB-006/LAB-006-MANIFEST.json',
  'decisions/REQ-LOTE006-SPECIALIZATIONS-AND-CONTRACTS.md', 'decisions/REQ-LOTE006-REA-BOT-LEARNING.md',
  'decisions/REQ-LOTE006-CUSTOM-TITLES.md', 'decisions/BACKLOG-FUTURE-DISCUSSIONS.md',
  'charts/GRAPH-PROG-001.md', 'simulations/SIM-PROG-001.md', 'simulations/SIM-CLASS-EXPANSION-001.md', 'simulations/SIM-EQUIPMENT-BALANCE-001.md', 'simulations/SIM-SKILL-BALANCE-001.md', 'simulations/SIM-RESOURCE-BALANCE-001.md', 'simulations/SIM-AGENT-PERFORMANCE-001.md', 'simulations/SIM-WORLD-STREAMING-001.md', 'simulations/SIM-ECOSYSTEM-001.md', 'simulations/SIM-ECONOMY-STABILITY-001.md', 'simulations/SIM-CRAFTING-BALANCE-001.md', 'simulations/SIM-RECOVERY-BALANCE-001.md', 'simulations/SIM-LOT-002.md', 'visual_references/RECOVERY_REGISTER.md',
];

const markdownLink = /\[[^\]]*\]\(([^)]+)\)/g;
for (const relativeFile of localMarkdownFiles) {
  const fullFile = path.join(root, relativeFile);
  const text = await readFile(fullFile, 'utf8');
  for (const match of text.matchAll(markdownLink)) {
    const target = match[1].split('#')[0];
    if (!target || /^(https?:|mailto:)/i.test(target)) continue;
    checks += 1;
    try {
      await access(path.resolve(path.dirname(fullFile), target));
    } catch {
      failures.push(`Broken local link in ${relativeFile}: ${match[1]}`);
    }
  }
}

if (failures.length) {
  console.error(`Documentation validation failed (${failures.length}/${checks} checks):`);
  for (const failure of failures) console.error(`- ${failure}`);
  process.exitCode = 1;
} else {
  console.log(`Documentation validation passed (${checks} checks).`);
}
