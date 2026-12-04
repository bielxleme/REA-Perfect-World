import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const inputPath = process.argv[2] ?? path.join(root, 'history', 'source_extracts', 'SRC-006-REA-Perfect-World.sanitized.json');
const outputPath = process.argv[3] ?? path.join(root, 'history', 'source_extracts', 'SRC-006-REA-ARTIFACT-CATALOG.json');
const transcript = JSON.parse(await readFile(inputPath, 'utf8'));

const records = [];
const add = (kind, label, message, extra = {}) => records.push({
  kind,
  label: label.replace(/\s+/g, ' ').trim().slice(0, 240),
  order: message.order,
  role: message.author_role,
  messageId: message.id,
  ...extra,
});

for (const message of transcript.messages ?? []) {
  const text = message.text_sanitized ?? '';
  for (const match of text.matchAll(/<title\s+size="lg">([^<]{2,120})<\/title>/gi)) add('interactive_title', match[1], message);
  for (const match of text.matchAll(/(?:^|\n)#{2,4}\s+([^\n]{2,120}(?:Lab|Studio|Simulador|Simulator|Mockup|Diagrama)[^\n]{0,80})/gim)) add('heading', match[1], message);
  for (const match of text.matchAll(/<AsyncImage\s+query="([^"]{2,240})"/gi)) add('visual_reference_query', match[1], message);
  for (const match of text.matchAll(/<Chart\s+content=\{\{([^}]{2,320})/gi)) add('chart_definition', 'Chart component', message, { signature: createHash('sha256').update(match[1]).digest('hex').slice(0, 16) });
  if (/<(?:input|select|slider|segmented-control|radio|checkbox)\b/i.test(text)) add('interactive_control_markup', 'Interactive control markup', message);
  if (/@body\s+const|DIL\.useState|set[A-Z][A-Za-z0-9]*\(/.test(text)) add('interactive_logic_markup', 'Interactive state/calculation markup', message);
  if (/(?:mermaid|flowchart|graph\s+(?:TD|LR)|<svg\b|<path\b)/i.test(text)) add('diagram_markup', 'Diagram markup', message);

  const lines = text.split(/\r?\n/);
  for (const line of lines) {
    const normalized = line.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
    if (normalized.length < 5 || normalized.length > 260) continue;
    if (/^(?:const|let|var|if|for|return|function)\b/.test(normalized)) continue;
    if (/\b[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9_]*\s*=\s*[^=]/.test(normalized) && !/[{};]/.test(normalized)) add('formula_candidate', normalized, message);
  }
}

const deduped = [...new Map(records.map((record) => [`${record.kind}|${record.label}|${record.order}`, record])).values()];
const counts = Object.fromEntries([...new Set(deduped.map((record) => record.kind))].sort().map((kind) => [kind, deduped.filter((record) => record.kind === kind).length]));
const output = {
  schema: 'rea-export-artifact-catalog-v1',
  source: transcript.source,
  transcriptDigest: createHash('sha256').update(JSON.stringify(transcript.messages ?? [])).digest('hex'),
  counts,
  records: deduped,
};
await mkdir(path.dirname(outputPath), { recursive: true });
await writeFile(outputPath, `${JSON.stringify(output, null, 2)}\n`, 'utf8');

const reportPath = outputPath.replace(/\.json$/i, '.md');
const report = [
  '# Catálogo determinístico de artefatos — SRC-006',
  '',
  `Digest do transcript sanitizado: \`${output.transcriptDigest}\`.`,
  '',
  '## Contagens',
  '',
  ...Object.entries(counts).map(([kind, count]) => `- ${kind}: ${count}`),
  '',
  '## Registros',
  '',
  '| Tipo | Rótulo | Ordem | Papel | Assinatura |',
  '|---|---|---:|---|---|',
  ...deduped.map((record) => `| ${record.kind} | ${record.label.replaceAll('|', '\\|')} | ${record.order} | ${record.role} | ${record.signature ?? '—'} |`),
  '',
  'O catálogo preserva rótulos, ordem e identificadores de mensagem apenas no JSON local. Não baixa imagens, não executa marcação da conversa e não afirma que o código original dos componentes tenha sido recuperado como arquivo independente.',
  '',
].join('\n');
await writeFile(reportPath, report, 'utf8');
console.log(`Cataloged ${deduped.length} artifact records; wrote ${outputPath} and ${reportPath}.`);
