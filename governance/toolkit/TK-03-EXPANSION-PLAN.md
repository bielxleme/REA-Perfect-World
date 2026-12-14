# Expansão planejada do TK-03 — itens, equipamentos, atributos e receitas

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

**E01:** schemas sintéticos de itens/equipamentos foram validados; a IR `elements` autorizada não forneceu registros individuais, portanto a conversão real continua bloqueada sem nova fonte/IR autorizada.

## Escopo recomendado

A próxima expansão deve começar por um subconjunto autorizado e versionado de itens/equipamentos em IR investigativa, seguido por addons/atributos e receitas. Não presume exportação individual integral de `elements.data` nem compreensão semântica completa.

1. Inventariar, sem nova engenharia reversa, estruturas e parsers documentados em LAB-005C/005D e L07-02.
2. Autorizar individualmente a fonte/IR, hash, seleção e workspace privado.
3. Criar schema de item/equipamento que preserve ID, tipo, requisitos, atributos conhecidos, addons, referências e bloco desconhecido.
4. Converter um piloto de itens/equipamentos antes de receitas; validar referências contra os subconjuntos permitidos.
5. Acrescentar receitas somente após modelo de dependência entre item, material e resultado ser comprovado.

## Dependências e lacunas

| Área | Estado | Dependência |
|---|---|---|
| Estruturas de itens/equipamentos | `PARTIAL` investigativo | fonte autorizada e schema especializado |
| Addons/atributos | `PARTIAL` investigativo | classificação de campos desconhecidos |
| Receitas/fabricação | `PARTIAL` investigativo | relações item/material e autoridade de servidor |
| IR L07-02 | cobertura parcial | autorização de subconjunto; não autoriza IR ampla |
| Archive Extractor TK-04 | `NOT_REQUIRED` para IR já disponível; pode tornar-se necessário para fonte ainda não exportada |

## Decisões humanas pendentes

1. Primeiro subconjunto e fonte privada autorizada.
2. Limites de V04–V09 e referência de regressão por categoria.
3. Qualquer conversão de campo parcialmente conhecido ou transformação irreversível.

Nenhuma dependência exige implementar TK-04 antecipadamente quando a IR autorizada já contiver o subconjunto necessário. TK-04 torna-se dependência se o piloto exigir dados ausentes ou formato ainda não extraído.
