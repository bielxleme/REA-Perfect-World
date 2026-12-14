# Checkpoint local — TK-02

**Estado:** `VALIDATED / SYNTHETIC_ONLY`.

Retome pelo Python 3.13.17 já validado, sem alterar PATH ou instalar dependências. Execute `python -m unittest discover -s toolkit/tests -v` na raiz do repositório e use `python -m toolkit.interfaces.cli validation-demo` para uma demonstração curta. Fontes aceitas nesta etapa: fixtures sintéticas, dados artificiais dos testes e workspaces privados; o módulo rejeita os demais escopos.

Artefatos centrais: `toolkit/validation/resource_validator.py`, `toolkit/schemas/resource-validation-0.1.json`, `toolkit/tests/test_tk02.py`, `toolkit/TK02-IMPLEMENTATION.md`, `toolkit/TK02-DEMONSTRATIONS.md` e `toolkit/TK02-ACCEPTANCE-MATRIX.md`.

Pendências: tolerâncias de fidelidade por categoria/conversor; validadores especializados V06–V09; fontes não sintéticas; validação contra PW Reference. Nenhuma pendência autoriza promoção automática, GATE ou início de TK-03.
