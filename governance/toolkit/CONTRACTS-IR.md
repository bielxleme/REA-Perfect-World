# Contratos e representação intermediária preliminares

## Contrato mínimo compartilhado

Todo módulo futuro deverá declarar, em contrato versionado: identificação, versão da implementação, versão de contrato e schema, capacidades, formatos de entrada/saída, dependências, configuração, limites, validações aplicáveis, checkpoints, cancelamento e procedência.

Estados operacionais propostos: `PENDING`, `RUNNING`, `PAUSED`, `COMPLETED`, `PARTIAL`, `FAILED`, `BLOCKED`, `CANCELLED`, `SKIPPED` e `CACHED`. Esses estados não substituem classificação de evidência (`PROVEN`, `HYPOTHESIS` etc.) nem resultado de fidelidade (`EXACT`, `PARTIAL`, `UNKNOWN` etc.).

Chamadas diretas, CLI, arquivos estruturados, API local, MCP e eventos internos são meios compatíveis; a seleção é por necessidade e não constitui obrigação de expor uma API.

## Envelope de IR

```json
{
  "ir_id": "categoria:identificador",
  "ir_version": "0.x",
  "schema_version": "0.x",
  "source": {"private_reference": true, "sha256": "required"},
  "provenance": {"extractor": "id@version", "configuration_hash": "sha256"},
  "integrity": {"payload_hash": "sha256"},
  "coordinates": {"units": "declared", "convention": "declared"},
  "evidence": [],
  "limitations": [],
  "extensions": {},
  "payload": {}
}
```

O exemplo é uma especificação `PROPOSED`, não schema implementado. Especializações por categoria podem usar JSON, SQLite, GLB/glTF, PNG, KTX2, WAV ou binário somente após validação técnica. Dados desconhecidos devem ser mantidos diretamente ou por referência verificável à fonte privada; nunca substituídos silenciosamente por zero.

## Regras de validação JSON (LOTE-034-R1, `APPROVED` D01/D03)

- os schemas são interpretados por `toolkit/validation/schema_check.py`; palavra-chave não suportada falha explicitamente;
- `1.0` é inteiro nesta camada, sem conversão; registros binários continuam exigindo inteiro real;
- booleano não equivale a `0`/`1` em `const` e `enum`; o `$` final de um `pattern` significa fim do texto;
- `NaN`, infinitos e estouros numéricos não são JSON e são rejeitados na leitura, validação e serialização;
- classificação fora do enum do schema é recusada pelo produtor, nunca reescrita.

## Versão de componente e identidade do cache (LOTE-034-R2)

- mudança de comportamento de um extrator, conversor, validador ou coordenador incrementa a versão desse componente; as versões de contrato e schema só mudam quando o formato muda;
- as versões envolvidas fazem parte da identidade do cache: um resultado de outra versão não é reaproveitado;
- artefatos históricos permanecem legíveis e inalterados; a versão e os hashes derivados dela descrevem quem os produziu e não são recalculados.

## Separação obrigatória

A IR de referência do Perfect World preserva procedência, valores e incerteza. Transformações destinadas ao REA são artefatos distintos, exigem autorização e não podem sobrescrever a IR de referência.
