import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const inputPath = process.argv[2] ?? path.join(root, 'history', 'source_extracts', 'SRC-006-REA-Perfect-World.sanitized.json');
const outputDir = process.argv[3] ?? path.join(root, 'history', 'source_extracts', 'private_evidence');
const transcript = JSON.parse(await readFile(inputPath, 'utf8'));
const ids = [
  ...Array.from({ length: 10 }, (_, index) => `DEC-${String(index + 17).padStart(3, '0')}`),
  'GOV-001', 'GOV-002',
];

await mkdir(outputDir, { recursive: true });
const index = [];
for (const id of ids) {
  const pattern = new RegExp(id.replace('-', '[- ]'), 'i');
  const messages = (transcript.messages ?? []).filter((message) => pattern.test(message.text_sanitized ?? ''));
  const output = {
    schema: 'rea-export-evidence-v1',
    id,
    sourceConversationId: transcript.source?.conversation_id,
    sourceTranscriptSha256: (await import('node:crypto')).createHash('sha256').update(JSON.stringify(transcript.messages ?? [])).digest('hex'),
    messages,
  };
  const destination = path.join(outputDir, `${id}.sanitized.json`);
  await writeFile(destination, `${JSON.stringify(output, null, 2)}\n`, 'utf8');
  index.push({ id, file: path.relative(root, destination).replaceAll('\\', '/'), messageCount: messages.length, messageOrders: messages.map((message) => message.order) });
}
await writeFile(path.join(outputDir, 'INDEX.json'), `${JSON.stringify({ schema: 'rea-export-evidence-index-v1', source: transcript.source, records: index }, null, 2)}\n`, 'utf8');
console.log(`Wrote ${index.length} scoped sanitized evidence files to ${outputDir}.`);
