# LOTE-034-R1 — Plano corretivo da validação de schemas

**Estado:** `IMPLEMENTED / VERIFIED_WITH_CAVEATS` em 16/12/2026, com autorização do proprietário (D01 = C, D03 = C); ver [registro](../../history/LOT-034-R1-CONSOLIDATION.md). Estado anterior: `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`; o texto abaixo é o plano original, preservado. Origem: [LOTE-034](../../history/LOT-034-CONSOLIDATION.md). "Comprovada" = confirmada por leitura do código ou pelo resultado dos casos; "hipótese" = não verificada.

## 1. Mecanismo central

Promover o interpretador `_check` de `toolkit/extraction/extradrops.py` (já reutilizado por paths, territories e domains) para um módulo único em `toolkit/validation/`, só com a biblioteca padrão. Ampliar para `additionalProperties: false`, `allOf`, `minLength` e `boolean`, falhando em palavra-chave desconhecida. aipolicy, npcgen e tasks passam a chamá-lo e mantêm **apenas** os invariantes próprios do formato (um único envelope, `layout_version`, referências `NOT_DECODED`, registros não vazios). Invariantes binários (tamanho, hash, `EOF`, reconstrução) ficam nos extratores. `jsonschema` continua só como oráculo de teste. Conforme a [GOV-005](../GOV-005.md), reutiliza-se o código existente; a pesquisa externa está na [matriz](TK-03-TOOL-MATRIX.md).

## 2. Achados

### D01 — `EXPERIMENTAL` em quatro schemas
- **Evidência:** saída real do conversor rejeitada por `equipment-addon`, `monster-type`, `monster-essence`, `recipe-essence` (só dados sintéticos).
- **Causa (comprovada):** `data_converter.py` repassa a classificação da entrada (10 valores); o enum dos schemas admite `PARTIAL`, `UNVERIFIED`, `BLOCKED`.
- **Impacto:** contrato e produtor incompatíveis; efeito nas saídas privadas não verificado.
- **Correção:** decisão do proprietário entre ampliar o enum (altera schemas) ou restringir o conversor nessas categorias. Nunca reclassificar automaticamente.
- **Arquivos:** 4 schemas ou `toolkit/conversion/data_converter.py`; testes.
- **Aceite:** toda saída do conversor valida ou é recusada antes de ser emitida; classificação de origem preservada.

### D02 — 57 aceitações indevidas
- **Evidência:** aipolicy 28, tasks 28, npcgen 1: `segment_index` ausente, negativo ou de tipo errado; `segment_sha256` fora do padrão; `classification` vazia ou não textual; item de `limitations` de tipo errado.
- **Causa (comprovada):** `validate_*_schema` reimplementa parte das regras à mão e não lê as do schema.
- **Impacto:** documento fora do contrato é aceito.
- **Correção:** mecanismo central antes dos invariantes próprios.
- **Arquivos:** `aipolicy.py`, `tasks.py`, `npcgen.py`, módulo central, testes.
- **Aceite:** os 57 casos rejeitados com erro de domínio; documentos válidos existentes seguem aceitos.

### D03 — `1.0` como inteiro
- **Evidência:** 79 sondas em 9 catálogos.
- **Causa (comprovada):** `isinstance(..., int)` no interpretador e nas checagens; JSON Schema considera `1.0` inteiro.
- **Impacto:** REA mais estrito que o contrato publicado; hashes canônicos distinguem `1` de `1.0`.
- **Correção:** decisão do proprietário. Proposta: manter a rejeição e documentá-la como restrição do REA.
- **Arquivos:** módulo central, documentação do contrato.
- **Aceite:** regra escrita e coberta por teste; nenhuma conversão silenciosa.

### D04 — Booleano no lugar de número
- **Evidência:** `false`/`true` aceitos onde o `const` é 0/1 (aipolicy, extra-drops, path).
- **Causa (comprovada):** igualdade do Python (`False == 0`) em campos sem `type`.
- **Impacto:** valor de tipo errado aceito.
- **Correção:** comparar tipo JSON e valor em `const`/`enum`.
- **Arquivos:** módulo central, `aipolicy.py`, testes.
- **Aceite:** 3 casos rejeitados, incluindo variantes em `enum`.

### D05 — `pattern` e ECMA-262
- **Evidência:** quebra de linha final aceita pela biblioteca e pelo interpretador; rejeitada pelas checagens com `fullmatch`.
- **Causa (comprovada):** no `re` do Python, `$` casa antes de `\n` final.
- **Impacto:** identificadores e hashes com caractere extra podem passar.
- **Correção:** no módulo central, tratar o `$` final como fim absoluto; não alterar a biblioteca e registrar a divergência conhecida do oráculo. Demais diferenças ECMA-262 não foram testadas.
- **Arquivos:** módulo central, testes.
- **Aceite:** sondas rejeitadas pelo REA para todos os padrões em uso.

### D06 — `NaN` e infinito
- **Evidência:** 204 sondas; aceitos em campos `number` de extra-drops, path, precinct e region; aceitos pelo REA em inteiros de aipolicy e tasks.
- **Causa:** comprovada: `canonical` usa `json.dumps` sem `allow_nan=False`; comparações de limite com `NaN` são falsas. Hipótese: as demais leituras `json.loads` aceitam as constantes (inventariar).
- **Impacto:** saída que não é JSON válido.
- **Correção:** rejeitar na leitura (`parse_constant`), na validação e na serialização.
- **Arquivos:** `toolkit/core/foundation.py`, pontos de leitura JSON, módulo central.
- **Aceite:** rejeição em todas as fronteiras; hashes de documentos válidos inalterados.

### D07 — Dez schemas sem consumidor
- **Evidência:** nenhum código carrega os dez schemas listados no LOTE-034.
- **Causa (hipótese):** escritos como contrato documental e nunca ligados ao produtor.
- **Impacto:** divergências como D01 passam sem detecção.
- **Correção:** para cada um, ligar a um teste de conformidade do produtor ou registrar, com aprovação, como apenas documental.
- **Arquivos:** testes; módulos produtores.
- **Aceite:** dez decisões registradas; os ligados têm teste com saída real.

### D08 — Isolamento, telemetria e checkpoint
- **Evidência:** processo do venv fora do job do runner (pico de 3,9 MiB apesar de alocação de 30 MiB); primeira instalação, criação do venv e análises sem teto efetivo.
- **Causa:** hipótese: o redirecionador cria o interpretador antes da atribuição ao job ou fora dele. A correção no harness foi o próprio processo se atribuir (`guard.py`).
- **Impacto:** limites e telemetria podem não refletir o trabalho real. Os jobs admitem `max_processes=8`, embora o perfil Econômico preveja 1 tarefa. O efeito nos workers do TK-01 não foi testado (hipótese).
- **Dependências fora dos 14 hashes:** `WindowsJob` e testes do repositório (fixados pelo commit base) e o runner do TK-03-E12, cujo SHA-256 medido na consolidação é `d531e0b0985e6a8125cab91cd67337394543359a15830454e2fc4c9a70f58560`; não foi registrado na execução.
- **Correção:** atribuição ao job dentro do processo, com verificação e telemetria do job efetivo; declarar o limite de processos; checkpoint com todas as dependências.
- **Arquivos:** `toolkit/batch/processor.py` (se confirmado), harness e runner privados.
- **Aceite:** teste prova que o filho está no job e que o teto de memória atua; checkpoint autossuficiente.

## 3. Ordem, pendências de verificação e aceite final

1. Decisões do proprietário: D01 e D03.
2. Módulo central (D02, D04, D05); depois D06; depois D07; D08 pode correr à parte.
3. Fechar as lacunas do harness: exercer as duas sobreposições internas (`fields`) dentro de um documento e refazer os 9 casos "zero ramo" de texto.
4. Aceite: mesmas versões fixadas; 19/19 no metaschema; 11/11 sobreposições no documento inteiro; nenhuma divergência sem registro; testes do toolkit sem falhas; hashes de saídas válidas inalterados.

Alterar schemas, código ou executar exige autorização própria.
