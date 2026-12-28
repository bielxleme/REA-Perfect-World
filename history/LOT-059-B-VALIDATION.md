# Validação direcionada — LOTE059-B

## Encerramento posterior (`SRC-143`)

CI integral economic reproduzível `20261228T221952Z-0cdcc8f6`: `PASSED 167/167`, `cached=0`, `ran=167`, `reused=0`, `leftovers=0`, `elapsed_s=2345.3`, `cpu_s=1683.72`, `min_free_mib=2788`, `max_job_mib=393.7`, `max_sup_mib=32.4`, `reproducible=true`, `selective=false`. Manifesto e resumo recuperados confirmam `git_head_status=VERIFIED`, motivo vazio e HEAD completo `3291c79b4a389dd51d30ba48889b3bfba53127da`, igual ao Git local. O formatador compacto apresenta os primeiros 12 caracteres `head=3291c79b4a38`; não foi localizada captura independente da linha histórica do terminal.

`source_tree_hash=f48efc301cf8208e2b6a50736ea9adc2e51c322d931c4d538c0e7e3e77d6d70d` no manifesto coincide com o cálculo atual por `compute_source_tree_hash`. Ele identifica fontes locais abrangidas em `game` e `toolkit`, incluindo alterações locais, e não é hash de commit. Aceite técnico registrado sem teste humano de interface, pois Core e Godot não mudaram. A associação histórica do HEAD do LOTE058-B permanece `UNVERIFIED`; seu valor `ref: refs/he` não é alterado. Desvio de alias Python e testes direcionados abaixo preservados. LOTE059-A não autorizado.

Fonte `SRC-142`. Base `3291c79b4a389dd51d30ba48889b3bfba53127da`, publicação de SRC-141 conferida. Estado `IMPLEMENTED_LOCAL / TARGETED_TESTS_PASSED / FULL_CI_PENDING / NOT_COMMITTED`.

Resolução nativa e relatórios em `ci_resume.py`; regressões em `test_ci_resume.py`. Testes usam repositórios e estados sintéticos temporários fora do repositório, sem acessar ou modificar evidências históricas.

A suíte final `test_ci_resume.py` passou 15/15 testes, incluindo quatro testes de identidade com status JSON, manifesto preservado e relatórios escritos. `test_ci_selective.py` passou 27/27 testes de retomada, fingerprints, corrupção e reuso. Validação documental passou 1153 checks; JSON, unicidade de fontes, privacidade dos novos registros e `git diff --check` passaram. Git real foi testado em repositórios temporários nas formas normal, packed-refs e detached HEAD. As falhas de executável, timeout e saída inválida foram simuladas.

Desvio operacional: o alias Python da área restrita falhou antes de iniciar testes; execução autorizada com o Python instalado permitiu os autotestes. Sem nova dependência ou instalação. CI integral permanece pendente. LOTE059-A segue proposto e não autorizado.
