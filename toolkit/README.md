# REA Conversion Toolkit — TK-00 Foundation

**State:** `VALIDATED / FOUNDATION_COMPLETE` — runtime validado em `12/12/2026` com Python `3.13.17`; limites reais continuam fora do escopo de TK-00.

TK-00 implements only a standard-library Python foundation: configurable protected paths, contracts 0.x, IR envelope, SHA-256 integrity, synthetic registry, operational states, declared resource profiles, CLI, schemas, fixtures, and tests. It neither reads nor converts Perfect World sources.

## Runtime

Python `>=3.13`, sem dependências de terceiros. O runtime privado validado historicamente e nesta retomada foi Python `3.13.17`; use o caminho absoluto local registrado na instrução operacional privada, sem depender do launcher nem alterar o `PATH`:

```powershell
$python = '<caminho-absoluto-local-do-python-3.13.17>'
& $python -m unittest discover -s toolkit/tests -v
& $python -m toolkit.interfaces.cli version
& $python -m toolkit.interfaces.cli demo
```

O launcher `py` e o `PATH` podem permanecer indisponíveis; não são pré-requisitos quando o executável absoluto local existe. Consulte [a matriz de aceite](TK00-ACCEPTANCE-MATRIX.md) e [o checkpoint](../history/TK-00-LOCAL-CHECKPOINT.md) para o escopo efetivamente validado.

TK-00 é executado diretamente da árvore de fontes; distribuição por wheel/pacote não faz parte deste escopo.

O [manifesto R1](TK00-R1-MANIFEST.json) preserva hashes de código, schemas, fixtures, testes e resultados determinísticos sanitizados.

## Batch Processor — TK-01

O Batch Processor está restrito a workspaces privados e fixtures sintéticas nesta etapa. Consulte a [implementação](TK01-IMPLEMENTATION.md), as [demonstrações](TK01-DEMONSTRATIONS.md), a [matriz de aceite](TK01-ACCEPTANCE-MATRIX.md) e o checkpoint local.

`config.example.json` is shareable. Local paths/configuration, caches, checkpoints, logs, converted data, IR payloads and original sources must remain outside Git.

Resource profiles are declared only; actual CPU/RAM/timeout enforcement, queues, recovery and incremental processing remain TK-01 scope.

## Resource Validator — TK-02

O Resource Validator está validado localmente apenas com fixtures sintéticas. Ele aplica V01–V10 segundo políticas versionadas das 16 categorias, sem alegar fidelidade ao PW original. Consulte a [implementação](TK02-IMPLEMENTATION.md) e a [matriz de aceite](TK02-ACCEPTANCE-MATRIX.md). As validações especializadas V06–V09 permanecem contratos extensíveis; elas não são renderizadores, simuladores ou validações do jogo.
