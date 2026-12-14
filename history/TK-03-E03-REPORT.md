# TK-03-E03 — Receitas e fabricação

**Estado:** `PARTIAL / PRIVATE_STRUCTURAL_RECIPE_EXTRACTION_AND_CONVERSION_VALIDATED`.

Este relatório sanitizado registra uma execução privada autorizada. Não contém
registros originais, nomes, bytes, IRs privadas, caches ou caminhos pessoais.

## Fonte, isolamento e estrutura

- fonte exata: `elements.data`, SHA-256
  `e5f294ed6ce90191687c73a2875cc336f9138f71b4e93f76c08a40b040d4ec6b`;
- tamanho: `16.649.938 B`; versão: `0x30000007`; numeração lógica zero-based;
- hash confirmado antes e depois da operação; o destino foi armazenamento
  privado atômico, fora do Git;
- evidências estruturais: LAB-005D PW-T08 e
  `Lab005DD08ElementsDeepSample.java`.

| Lista | Categoria | Cabeçalho / início / fim | Registros × tamanho |
|---:|---|---:|---:|
| 67 | `recipe_major_type` | `14407118 / 14407122 / 14408210` | `16 × 68 B` |
| 68 | `recipe_sub_type` | `14408210 / 14408214 / 14411954` | `55 × 68 B` |
| 69 | `recipe_essence` | `14411954 / 14411958 / 15163558` | `1.879 × 400 B` |

Todas as listas passaram checagem de versão, cabeçalho, limites, alinhamento e
ausência de sobreposição. A quantidade histórica de `1.879` receitas foi
reobservada no arquivo autorizado; não valida comportamento de fabricação.

## Resultado privado e preservação

O piloto processou dez receitas e os catálogos de tipo indispensáveis. Duas
passagens tiveram resultados idênticos. A expansão condicionada converteu
`16` tipos principais, `55` subtipos e `1.879` receitas, totalizando `1.950`
registros estruturais privados.

- checkpoint privado: `80e6bf0f0547d1c0152e33745e692af613c2e5b740cf288dedafd52d690cc525`;
- manifesto de expansão da lista 69:
  `c94e8c8075d80bd9d4a85e5f4259ac3309455c627fa9bd690982da03e423d5c3`;
- conversão da expansão da lista 69:
  `edf8c19f48e7b13e1b6f30b49b5ec3509ab3e5ea2a1b0ef68a6dc0f951d4716a`.

Para cada receita, o contrato preserva ID/índice, tipos principal/secundário,
nível e referência de profissão, quatro slots de produto, 32 slots de
ingrediente, custo armazenado, duração, experiência, pontos, valores de
probabilidade e referência privada ao registro opaco. Valores zero continuam
representados; não significam automaticamente ausência. A expansão preservou
`7.516` slots de produto e `60.128` slots de ingrediente. Os campos de ponto,
unidade, categoria de destino, NPC e semântica dos valores continuam limitados
ao que as evidências estruturais demonstram.

## Referências e validação

As IRs privadas E01 de armas, armaduras e acessórios foram lidas somente para
verificar a disponibilidade de categorias/IDs e seus hashes permaneceram
inalterados. Nenhum campo de receita prova uma categoria ou namespace de
destino para produto/ingrediente; portanto não houve junção por igualdade
numérica. A classificação privada correta é `NOT_DECODED`, com zero
resoluções promovidas.

V01 e V02 são `PASS`. V03 é `NOT_APPLICABLE` para o recurso isolado, mas a
resolução real é explicitamente `NOT_DECODED`; V04 e V06–V09 são
`NOT_TESTED`; V05 é `NOT_TESTED`, pois uma contagem de registros não é fórmula
de fabricação; V10 é `NOT_APPLICABLE` para a fonte privada individual. Os
valores flutuantes diretos foram verificados como finitos, sem afirmar uma
regra de soma ou sucesso/falha.

As 32 verificações direcionadas de TK-03/TK-04 foram executadas: 29 passaram
e três skips de fixtures de link/reparse foram justificados pela ausência do
privilégio Windows necessário; as novas fixtures de receitas passaram. A
validação R1 confirmou que as três falhas iniciais eram uma corrida de teste:
sob o Job Object do perfil Econômico, o subprocesso pode levar cerca de 14,4 s
para inicializar, enquanto os testes aguardavam apenas 10 s antes da limpeza
do workspace temporário. A limpeza prematura produzia o erro secundário
`cache_entries` ausente. O teste agora aguarda até 30 s e afirma que a thread
terminou antes da limpeza; os limites de CPU/RAM e as asserções funcionais não
foram reduzidos. A suíte integral recuperada executou 80 testes: 75 aprovados,
zero falhas e cinco skips justificados.

## Subdivisões E03

| Bloco | Estado efetivo |
|---|---|
| E03-01 evidências históricas | `VALIDATED` estruturalmente |
| E03-02 autorização e isolamento | `VALIDATED` |
| E03-03 validação estrutural | `VALIDATED` |
| E03-04 expansão TK-04 | `VALIDATED` |
| E03-05 schema especializado | `VALIDATED` estruturalmente |
| E03-06 identificadores e índices | `VALIDATED` |
| E03-07 produtos resultantes | `PARTIAL` — slots/valores, sem namespace |
| E03-08 ingredientes e quantidades | `PARTIAL` — slots/valores, sem namespace |
| E03-09 requisitos e profissões | `PARTIAL` — valores diretos, destino pendente |
| E03-10 custos e demais campos | `PARTIAL` — valores diretos, sem unidade/regra |
| E03-11 preservação dos desconhecidos | `VALIDATED` |
| E03-12 referências progressivas | `NOT_DECODED` para dados privados; estados sintéticos validados |
| E03-13 validação sintética | `VALIDATED` |
| E03-14 piloto privado | `VALIDATED` |
| E03-15 expansão automática | `VALIDATED` no escopo autorizado |
| E03-16 V01–V10 | `PARTIAL` conforme aplicabilidade declarada |
| E03-17 determinismo e regressão | `VALIDATED` — 75/80 aprovações e cinco skips justificados |
| E03-18 integração | `PARTIAL` — controles privados diretos e TK-01/TK-02 sintéticos |
| E03-19 documentação | `VALIDATED` localmente |
| E03-20 plano E04 | `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` |

## Limitações e próximo ponto de decisão

Não foi extraído material, consumível, profissão, NPC, criatura, loja ou outra
lista. Não foi iniciado executável, VM, Docker, PW Reference ou REA. Esta
execução não prova fabricação funcional, economia, autoridade do servidor,
probabilidades, requisitos, destinos ou fidelidade ao original. A próxima
ação é revisão deste lote local; o plano E04 permanece informativo e não
autoriza leitura de criaturas.
