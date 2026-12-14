# TK-04 — Extração estruturada seletiva inicial

**Estado:** `PARTIAL / PRIVATE_SELECTIVE_EXTRACTION_AND_CONVERSION_VALIDATED`.

TK-04 implementa uma única variante estruturada de `elements.data`, mediante
allow-list de arquivo exato, hash SHA-256, leitura por descritor, rejeição de
links/reparse points e destino privado atômico. Não é extrator de PCK, não
interpreta outros formatos e não converte os dados: a normalização posterior
permanece responsabilidade de TK-03.

## Alcance comprovado

| Categoria | Lista lógica zero-based | Registros | Tamanho | Campos conhecidos |
|---|---:|---:|---:|---|
| arma | 3 | 1.489 | 1.404 B | ID e nome UTF-16LE já comprovados |
| armadura | 6 | 1.036 | 1.104 B | ID e nome UTF-16LE já comprovados |
| acessório | 9 | 561 | 1.156 B | ID |

A lista 0 (`EQUIPMENT_ADDON`, 1.649 × 84 B) é apenas uma estrutura auxiliar
identificada. Não foi autorizada nem extraída. Todos os bytes sem semântica
comprovada são preservados exclusivamente em registros privados opacos,
referenciados por hash, offset, lista, índice e tamanho.

## Contrato

O manifesto sanitizado segue
[`elements-extraction-0.1.json`](schemas/elements-extraction-0.1.json). Ele
contém somente metadados, hashes e referências privadas relativas; não inclui
bytes brutos, nomes de caminhos pessoais ou conteúdo da fonte.

## Limitações

- requisitos, atributos, ataque, defesa, durabilidade, economia, addons e
  referências externas não foram interpretados;
- V04 (semântica), V06–V09 e a integração operacional de fonte privada pelo
  worker TK-01 permanecem pendentes;
- sucesso estrutural não demonstra fidelidade funcional, visual ou comparativa
  ao Perfect World original;
- PCK, contêineres, outras versões e outras categorias permanecem fora do
  escopo.

## Adendo TK-03-E02

A capacidade existente recebeu uma única expansão autorizada: lista lógica 0
`equipment_addon`, com `1.649 × 84 B`. Ela reutiliza o mesmo extrator,
allow-list de arquivo e destino privado atômico; não criou um segundo
extrator, não abriu outra lista e não implementou PCK. Os três valores em
`+0x48..+0x50` são preservados como palavras `uint32` sem inferir tipo ou
efeito. Consulte `history/TK-03-E02-REPORT.md`.

## Adendo TK-03-E03

O mesmo extrator recebeu três especificações fixas adicionais, habilitadas
somente por allow-list explícita: listas lógicas `67` e `68` (`68 B`) e `69`
(`400 B`). A execução privada autorizada confirmou respectivamente `16`, `55`
e `1.879` registros, preservando registros completos como opacos privados e
emitindo apenas campos de offsets estruturalmente comprovados. Nenhuma lista
de materiais, NPCs, profissões ou outras categorias foi aberta.

## Adendo TK-03-E04

O extrator recebeu listas fixas 37 (`MONSTER_TYPE`, `99 × 196 B`) e 38
(`MONSTER_ESSENCE`, `2.550 × 1.500 B`), ativadas exclusivamente por allow-list.
Cabeçalhos, offsets, limites e hash foram revalidados; os registros permanecem
opacos fora do repositório. Campos observados pelo cliente não autorizam
inferir combate, IA, drops, spawn, modelos ou relação entre tabelas.
