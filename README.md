# REA Perfect World — base documental recuperada

Esta área é uma base documental inicial do projeto REA Perfect World. Ela preserva o corpus acessível sem declarar uma consolidação integral da conversa de planejamento.

## Comece aqui

1. Leia [PROJECT_STATUS.md](PROJECT_STATUS.md) para entender a recuperação autenticada, os limites restantes e o estado do repositório.
2. Navegue pelo [DOCUMENTATION_INDEX.md](DOCUMENTATION_INDEX.md).
3. Use o [Knowledge Center local](knowledge-center/index.html) para consulta offline.
4. Antes de acrescentar conteúdo, siga [AGENTS.md](AGENTS.md) e registre a fonte.

## Conteúdo disponível

- documento mestre preservado e decisões DEC-001–DEC-023 extraídas mecanicamente; escolhas e respostas formais de aprovação de DEC-001–DEC-016 recuperadas visualmente em SRC-005 e DEC-017–DEC-026 recuperadas na exportação oficial SRC-006; o estado pendente observado no Lote 4B é preservado como etapa anterior à aprovação posterior;
- conteúdo primário de DEC-024, DEC-025 e DEC-026 consultado em sessão autenticada, com registros conservadores e rastreáveis;
- catálogo de cento e quatro expressões matemáticas recuperadas, todas classificadas como EXPERIMENTAL;
- uma tabela de dados de gráfico, quarenta e três componentes/estados interativos observados e dez laboratórios documentais independentes, preservados sem alegar posse dos arquivos/código originais;
- governança, templates, lacunas, rastreabilidade e validação local.

## Não disponível ainda

A exportação oficial permitiu recuperar localmente a sequência cronológica sanitizada da conversa REA. Arquivos-fonte independentes de gráficos, simuladores, protótipos, diagramas, referências visuais e resultados de pesquisa continuam incompletos. Consulte [history/RECOVERY_GAPS.md](history/RECOVERY_GAPS.md).

## Validação

```text
node tools/documentation/build-recovered-index.mjs
node tools/documentation/test-formulas.mjs
node tools/documentation/validate-docs.mjs
```

Esses comandos não implementam o jogo nem aprovam decisões; eles validam somente a consistência desta base documental.
