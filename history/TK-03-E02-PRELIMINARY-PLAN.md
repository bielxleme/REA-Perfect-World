# TK-03-E02 — Plano preliminar: addons e atributos adicionais

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

Este plano decorre de evidência estrutural já registrada, sem reabrir
`elements.data`, IRs privadas ou qualquer outra fonte original. Não autoriza
extração, conversão, interpretação ou publicação de addons.

## Base conhecida e limites

- a lista lógica zero-based 0 foi historicamente identificada como
  `EQUIPMENT_ADDON`, com 1.649 registros fixos de 84 B;
- campos estruturalmente conhecidos: ID, nome UTF-16LE, tipo, número de
  parâmetros e parâmetros iniciais; o significado de parâmetros e relações
  com equipamentos permanece parcial;
- equipamentos convertidos preservam referências/bytes opacos sem resolver
  addons, conjuntos ou atributos;
- lista 35/pedras, lista 90/conjuntos e outras estruturas são dependências
  distintas e não foram autorizadas neste escopo.

## Autorização mínima futura

1. autorizar explicitamente a lista 0 da mesma fonte exata e seu hash;
2. permitir piloto limitado e armazenamento privado de registros opacos;
3. definir schema `equipment_addon` que separe campos comprovados,
   referências pendentes e bytes desconhecidos;
4. definir quais validações referenciais/semânticas são obrigatórias antes de
   expansão; V04 permanece necessária para promover significado de parâmetros.

## Sequência proposta

1. reconfirmar hash, versão, cabeçalho, offset, contagem, tamanho e limites;
2. extrair piloto determinístico somente da lista 0;
3. validar integridade, referências preservadas, desconhecidos e rejeições;
4. converter somente após aprovação do piloto;
5. avaliar separadamente relações com armas/armaduras/acessórios, listas de
   conjuntos e outras fontes, sem assumir equivalência de identificadores;
6. expandir apenas sob aprovação explícita e mantendo V04/V06–V09 pendentes
   quando não houver evidência suficiente.

## Critério de parada

Qualquer divergência de hash, offset, tamanho, categoria, sobreposição,
referência ou limite bloqueia somente a atividade afetada. O resultado não
pode alegar fidelidade de combate, economia ou servidor sem evidência própria.
