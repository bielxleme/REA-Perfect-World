import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const inputPath = process.argv[2] ?? path.join(root, 'history', 'source_extracts', 'SRC-006-REA-Perfect-World.sanitized.json');
const outputPath = process.argv[3] ?? path.join(root, 'history', 'source_extracts', 'SRC-006-REA-ANALYSIS.json');
const reportPath = outputPath.replace(/\.json$/i, '.md');

const transcript = JSON.parse(await readFile(inputPath, 'utf8'));
const decisions = new Map();
const artifacts = new Map();
let formulaBearingMessages = 0;
let attachmentCount = 0;

const ensureDecision = (id) => {
  if (!decisions.has(id)) decisions.set(id, { id, mentions: [], selections: [], approvals: [], sourceStates: [] });
  return decisions.get(id);
};

for (const message of transcript.messages ?? []) {
  const text = message.text_sanitized ?? '';
  attachmentCount += Number(message.attachment_count ?? 0);
  const ids = [...new Set([...text.matchAll(/DEC-(\d{3})/g)].map((match) => `DEC-${match[1]}`))];
  for (const id of ids) ensureDecision(id).mentions.push({ order: message.order, id: message.id, role: message.author_role, create_time: message.create_time });

  for (const match of text.matchAll(/Sobre a decis[aã]o\s+(DEC-\d{3})\s*,?\s*escolho a op[cç][aã]o\s+([A-E])/gi)) {
    ensureDecision(match[1]).selections.push({ order: message.order, id: message.id, option: match[2].toUpperCase(), create_time: message.create_time });
  }
  for (const id of ids) {
    const approval = new RegExp(`${id}[\\s\\S]{0,500}?(?:Aprovad[ao]|Decis[aã]o:\\s*Op[cç][aã]o)\\s*(?:—|-)??\\s*Op[cç][aã]o\\s*([A-E])`, 'i').exec(text);
    if (approval) ensureDecision(id).approvals.push({ order: message.order, id: message.id, option: approval[1]?.toUpperCase() ?? null, create_time: message.create_time });
    const state = new RegExp(`${id}[\\s\\S]{0,240}?(Em discuss[aã]o|Pendente|Aprovad[ao])`, 'i').exec(text);
    if (state) ensureDecision(id).sourceStates.push({ order: message.order, id: message.id, state: state[1], create_time: message.create_time });
  }
  if (/F[oó]rmula|[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9_]*\s*=\s*[^\n]+/u.test(text)) formulaBearingMessages += 1;
  for (const match of text.matchAll(/(?:^|\n)([^\n]{2,90}(?:Lab|Studio|Simulador|Simulator|Mockup)[^\n]{0,50})/gi)) {
    const label = match[1].replace(/\s+/g, ' ').trim();
    artifacts.set(label, (artifacts.get(label) ?? 0) + 1);
  }
}

const orderedDecisions = [...decisions.values()].sort((a, b) => a.id.localeCompare(b.id));
const messageDigest = createHash('sha256').update(JSON.stringify(transcript.messages ?? [])).digest('hex');
const analysis = {
  schema: 'rea-export-analysis-v1',
  source: transcript.source,
  sanitizedTranscriptSha256: messageDigest,
  messageCount: (transcript.messages ?? []).length,
  roleCounts: Object.fromEntries(Object.entries((transcript.messages ?? []).reduce((counts, message) => {
    counts[message.author_role ?? 'unknown'] = (counts[message.author_role ?? 'unknown'] ?? 0) + 1;
    return counts;
  }, {})).sort(([a], [b]) => a.localeCompare(b))),
  attachmentCount,
  formulaBearingMessages,
  decisions: orderedDecisions,
  artifactLabels: [...artifacts.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([label, mentions]) => ({ label, mentions })),
};

await mkdir(path.dirname(outputPath), { recursive: true });
await writeFile(outputPath, `${JSON.stringify(analysis, null, 2)}\n`, 'utf8');

const rows = orderedDecisions.map((decision) => [
  decision.id,
  decision.mentions.length,
  decision.selections.map((item) => item.option).join(', ') || '—',
  decision.approvals.map((item) => item.option ?? '?').join(', ') || '—',
  decision.sourceStates.map((item) => item.state).join(', ') || '—',
].join(' | '));
const report = [
  '# Análise determinística da exportação oficial — SRC-006',
  '',
  `- Conversa sanitizada: ${analysis.source?.title ?? 'sem título'} (${analysis.source?.conversation_id ?? 'id não disponível'})`,
  `- Mensagens canônicas: ${analysis.messageCount}; papéis: ${Object.entries(analysis.roleCounts).map(([role, count]) => `${role}=${count}`).join(', ')}`,
  `- Anexos referenciados por metadados: ${attachmentCount}; mensagens com conteúdo potencialmente matemático: ${formulaBearingMessages}`,
  `- Digest do transcript sanitizado: \`${messageDigest}\``,
  '',
  '## Índice de decisões por evidência textual',
  '',
  '| Decisão | Menções | Escolhas do responsável | Aprovações detectadas | Estados detectados |',
  '|---|---:|---|---|---|',
  ...rows.map((row) => `| ${row} |`),
  '',
  '## Etiquetas de artefatos detectadas',
  '',
  ...analysis.artifactLabels.map((item) => `- ${item.label} (${item.mentions})`),
  '',
  'Este relatório é um índice determinístico do transcript sanitizado. Ele não altera estados decisórios sozinho; a reconciliação documental deve citar mensagens e escopo pertinentes.',
  '',
].join('\n');
await writeFile(reportPath, report, 'utf8');
console.log(`Analyzed ${analysis.messageCount} sanitized messages; wrote ${outputPath} and ${reportPath}.`);
