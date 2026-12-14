# TK-04 inicial — Extração estruturada mínima para TK-03-E01

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

TK-04 não converte dados e não substitui o Data Converter. Sua primeira capacidade proposta é produzir uma IR privada seletiva de registros individuais de armas, armaduras e acessórios, que TK-03-E01 poderá converter.

## Evidência reutilizável e limites

- `elements.ir.json` atual tem metadados/estruturas conhecidas de experiência e classes, mas não registros individuais de equipamentos.
- LAB-005C/005D e L07-02 preservam parsers e evidências históricas; eles devem ser avaliados antes de qualquer novo parser.
- O arquivo original `elements.data` não foi aberto nesta preparação. Seu caminho, hash histórico e listas exatas devem ser confirmados por manifesto/registros autorizados antes da implementação.

## Módulos mínimos

1. leitor somente leitura e allow-list individual da fonte;
2. identificador de versão/estrutura e manifesto de procedência;
3. localizador seletivo de listas de armas, armaduras e acessórios, com offsets/checkpoints;
4. leitor de registros que preserve bytes/campos desconhecidos sem interpretação;
5. emissor de IR privada compatível com `item_common`, `weapon`, `armor` e `accessory`;
6. validação TK-02 e execução TK-01 no perfil Econômico.

Extração de contêineres PCK é responsabilidade distinta e não é pré-requisito se `elements.data` autorizado já estiver acessível. TK-04 só deve ler listas adicionais quando indispensáveis para localizar offsets; isso exige autorização explícita e não autoriza exportação/interpretação dessas categorias.

## Ordem recomendada

1. confirmar fonte, hash, parser reutilizável e listas necessárias em registros existentes;
2. implementar fundação/leitura seletiva sintética;
3. autorizar uma fonte privada específica e extrair piloto de até dez registros por categoria;
4. retomar TK-03-E01; addons/atributos e receitas permanecem expansões posteriores.

## Decisões humanas pendentes

- fonte `elements.data` exata e hash/versão autorizados;
- listas/offsets cuja leitura estrutural é permitida;
- política de retenção privada de bytes desconhecidos e IRs;
- critérios V04–V09 do piloto de equipamentos.
