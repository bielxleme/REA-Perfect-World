# TK-03-E04 — Plano preliminar: criaturas

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

Este plano reutiliza somente evidências técnicas já registradas. Não autoriza
leitura de `elements.data`, extração de criaturas, abertura de binários ou
acesso a fontes adicionais.

## Hipóteses de trabalho a revalidar

- listas candidatas: `MONSTER_TYPE` e `MONSTER_ESSENCE`, conforme LAB-005D e
  L07-08; a numeração, offsets, tamanhos e contagens precisam ser revalidados
  no momento de uma autorização futura;
- dados esperados: categorias, atributos, níveis, referências de modelo,
  habilidades, recompensas e campos ainda opacos;
- dependências: `aipolicy`, `npcgen`, spawns, modelos/GFX, missões e regras do
  servidor; identificadores e campos distintos não devem ser unificados;
- reutilização provável: allow-list e armazenamento privado TK-04, envelope
  TK-03, validação TK-02, runner incremental e esquemas de procedência.

## Pré-requisitos de uma autorização futura

1. fonte exata, hash, listas e finalidade explicitamente autorizados;
2. evidência de layout por lista, inclusive limites e estruturas variáveis;
3. contrato e fixtures sintéticas antes de dados privados;
4. regra explícita para referências a IA, NPC, spawn, habilidades e recursos;
5. decisão sobre quais relações são estruturais e quais exigem validação do
   servidor; nenhuma inferência por igualdade numérica de IDs.

O resultado desejado seria uma conversão estrutural parcial, não a IA nem o
comportamento funcional das criaturas.
