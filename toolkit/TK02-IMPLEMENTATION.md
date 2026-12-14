# TK-02 — Resource Validator

**Estado:** `VALIDATED / SYNTHETIC_ONLY`.

O TK-02 implementa contratos e validação progressiva de recursos sintéticos. Ele não processa arquivos originais, IRs privadas, registros de laboratório, VMDKs, dados de usuários ou credenciais. Um `PASS` é evidência do fixture e da regra executada; não declara fidelidade ao Perfect World original.

## Arquitetura

`toolkit.validation.resource_validator` fornece: solicitação de validação, políticas versionadas; registro/manifesto de validadores; evidências; resultados `PASS`, `FAIL`, `WARNING`, `PARTIAL`, `BLOCKED`, `NOT_TESTED` e `NOT_APPLICABLE`; divergências; procedência e decisão de promoção. O schema compartilhável está em `schemas/resource-validation-0.1.json`.

O módulo rejeita qualquer `source_scope` que não seja `synthetic`. Estados do Batch Processor continuam independentes dos resultados de validação, das classificações históricas, maturidade, fidelidade e promoção.

## Políticas

V01 e V02 são sempre obrigatórios. V03 torna-se obrigatório quando a política/fixture declara referências. V04–V09 são exigidos pela matriz de categoria; V10 é obrigatório apenas quando uma referência anterior aplicável é declarada. `NOT_APPLICABLE` exige justificativa. A política não contém tolerâncias de fidelidade: tolerâncias matemáticas devem ser declaradas pelo vetor executado.

| Categoria | Níveis especializados mínimos |
|---|---|
| Fórmulas | V04, V05, V06, V09 |
| Personagens/atributos | V04, V05, V06, V08, V09 |
| Equipamentos | V04, V05, V06, V09 |
| Modelos 3D; Texturas | V04, V07, V09 |
| Esqueletos | V04, V06, V07, V09 |
| Animações; Terrenos; Efeitos gráficos; Interfaces | V04, V06, V07, V08, V09 |
| Colisões; Criaturas/IA; Economia | V04, V05, V06, V08, V09 |
| Missões; Áudio; Persistência | V04, V06, V08, V09 |

## Níveis e alcance

V01–V05 e V10 possuem demonstrações sintéticas. V06–V09 possuem contratos extensíveis, mas nenhuma validação especializada de jogo, renderizador, simulador ou PW Reference foi criada. A ausência obrigatória bloqueia promoção; ela não impede investigação experimental controlada. Referências de regressão são imutáveis: uma divergência é registrada, nunca sobrescreve a referência.

## Integração

`resource_validate` é uma operação do worker existente do TK-01. Assim, usa a mesma fila SQLite/WAL, Windows Job Object, limites Econômico, checkpoint, cancelamento, publicação atômica, cache e lock de workspace. A chave inclui recurso, política, versões de validador/contrato/schema e referências. Mudanças nessas entradas criam chave distinta; resultados incompletos não são cache válido.

## CLI

```powershell
& $python -m toolkit.interfaces.cli validators
& $python -m toolkit.interfaces.cli validation-levels
& $python -m toolkit.interfaces.cli validation-policy --category formulas
& $python -m toolkit.interfaces.cli validation-demo
& $python -m toolkit.interfaces.cli validate-synthetic --category formulas --fixture <fixture-sintetico.json>
& $python -m toolkit.interfaces.cli validation-eligibility --category formulas --fixture <fixture-sintetico.json>
```

As saídas são JSON sanitizado. Erros retornam código 2; não há comando de promoção automática nem de GATE.

## Limitações preservadas

- fixtures sintéticas não validam fidelidade, comportamento visual/dinâmico ou regras autoritativas originais;
- tolerâncias de fidelidade por conversor/categoria permanecem pendentes;
- links, junctions e reparse points reais continuam `UNVERIFIED` nesta sessão por ausência de privilégio de criação do fixture;
- TK-03 a TK-13 não foram iniciados.
