# TK-04 inicial — Extração estruturada mínima para TK-03-E01

**Estado:** `PARTIAL / PRIVATE_SELECTIVE_EXTRACTION_AND_CONVERSION_VALIDATED` (validação local TK-04-R1; não publicada).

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

## Implementação local TK-04-R1

- A fonte exata `elements.data` foi verificada por tamanho, hash, versão e
  cabeçalhos antes e depois do processamento privado. Nenhum dado original ou
  resultado privado foi incluído neste repositório.
- A extração estrutural seletiva validou as listas históricas zero-based `3`
  (1.489 armas de 1.404 B), `6` (1.036 armaduras de 1.104 B) e `9` (561
  acessórios de 1.156 B). A lista `0` (`EQUIPMENT_ADDON`) permanece apenas
  como estrutura auxiliar identificada, não extraída.
- Foram preservados privadamente registros opacos completos, procedência,
  hashes e referências verificáveis. Apenas identificador, categoria, índice,
  offset, tamanho e os nomes já comprovados para armas/armaduras são expostos
  como campos conhecidos. Não há interpretação de atributos, combate,
  economia, requisitos, durabilidade ou addons.
- O piloto de 10 registros por categoria passou duas execuções independentes
  e determinísticas; a expansão autorizada para as três categorias e a
  conversão TK-03-E01 foram executadas no armazenamento privado. Isso não
  comprova fidelidade funcional nem encerra V04/V06–V09.

## Decisões humanas pendentes

- fonte `elements.data` exata e hash/versão autorizados;
- listas/offsets cuja leitura estrutural é permitida;
- política de retenção privada de bytes desconhecidos e IRs;
- critérios V04–V09 do piloto de equipamentos.
