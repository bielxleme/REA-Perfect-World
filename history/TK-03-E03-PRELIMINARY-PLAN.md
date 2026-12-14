# TK-03-E03 — Plano preliminar: receitas e fabricação

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

Este plano reutiliza apenas registros técnicos históricos. Não autoriza abrir `elements.data`, extrair receita, consultar outras fontes privadas ou criar um conversor de fabricação.

## Candidatos históricos

| Lista lógica | Papel histórico | Contagem / tamanho observados | Estado |
|---:|---|---|---|
| 67 | tipo principal de receita | `16 × 68 B` | `PARTIAL` histórico |
| 68 | subtipo de receita | `55 × 68 B` | `PARTIAL` histórico |
| 69 | essência de receita | `1.879 × 400 B` | `PARTIAL` histórico |

As contagens e nomes vêm de LAB-005D e devem ser revalidados por fonte explicitamente autorizada. Não são uma autorização de extração.

## Evidência histórica utilizável, sem promoção

Para a lista 69, LAB-005D registrou `1.879 × 400 B`, `id_skill` em `+0x50`,
taxa em moedas em `+0x80`, tempo em `+0x84`, EXP/SP em `+0x88/+0x8c` e até
32 slots estruturais de pares `(id, quantidade)` a partir de `+0x90`. Foram
observadas receitas com até sete materiais distintos, resultados múltiplos e
probabilidades normalizadas; a relação completa de ingredientes, produtos,
nível de profissão, serviços NPC e categorias de item ainda requer
revalidação de fonte. A configuração do RNG, execução e liquidação são
autoritativas do servidor e não serão inferidas pelo conversor.

E03 pode preparar contrato e fixtures independentemente da lacuna de
referências equipamento→addon. Porém, uma conversão real de receitas só pode
classificar referências a produtos/materiais como `RESOLVED` quando os campos
de origem e os destinos estiverem comprovados; categorias ainda não convertidas
continuam dependências explícitas, não bloqueios implícitos.

## Dependências e contrato futuro

1. fonte individual, hash, listas e destino privado autorizados;
2. estrutura de receita comprovada, inclusive IDs de resultado, materiais, custos, tempo e profissão quando presentes;
3. referências de item/material resolvidas somente por campo e representação comprovados; inexistência de dado não é referência inválida;
4. schema versionado que separe dados armazenados, valores derivados, campos desconhecidos e autoridade do servidor;
5. reutilização do TK-04 para registros fixos somente após validação de offset, tamanho, limites e não sobreposição;
6. validação sintética antes de piloto privado; nenhum resultado de fabricação ou RNG é inferido do cliente.

## Proposta condicionada de piloto e expansão

1. confirmar separadamente versão, hash, offsets, limites e tamanho das listas
   autorizadas;
2. produzir schema de receita que preserve resultados, probabilidades,
   materiais, quantidades, custos, tempo, EXP/SP, profissão e bytes
   desconhecidos somente quando a posição for comprovada;
3. exercitar referências resolvidas, não resolvidas, ambíguas e não decodadas
   em fixtures sintéticas;
4. executar piloto limitado e determinístico; expandir apenas mediante critério
   e autorização expressos, mantendo fontes e IRs fora do Git.

## Decisões futuras necessárias

- escopo de listas e relação com profissões;
- requisitos V03/V04/V05 e critérios de referência;
- retenção de bytes opacos e regra de publicação sanitizada;
- se estruturas variáveis exigem capacidade adicional ao TK-04.
