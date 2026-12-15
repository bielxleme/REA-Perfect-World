# TK-03-E05 — Matriz de aceite V01–V10

| Critério | Estado | Evidência sanitizada |
|---|---|---|
| V01 integridade | PASS | hash e tamanho autorizados; hash pré/pós igual |
| V02 estrutura | PASS | 64 × 1.288 B; oito slots; EOF coberto |
| V03 proveniência | PASS | allow-list de arquivo absoluto e SHA-256 |
| V04 preservação | PASS | 73 regiões privadas; reconstrução byte a byte |
| V05 matemática | PASS | preço bruto e decimal exato preservados, sem regra econômica inferida |
| V06 referências | PARTIAL | produto `NOT_DECODED`, por desenho seguro |
| V07 determinismo | PASS | piloto independente com hashes iguais |
| V08 robustez | PASS | testes de tamanho, contagem, categoria, hash e slots inválidos |
| V09 recursos | PASS | Windows Job 25% CPU/512 MB/1 processo; prazo 15 min |
| V10 segurança | PASS | fonte/saídas privadas; sem dados proprietários no Git |
