# LOTE-019 — Extração e conversão privada seletiva de receitas

**Estado:** `READY_FOR_MANUAL_PUSH`.

O LOTE-019 consolida o TK-03-E03 e o R1 de validação sem publicar fontes
privadas. As decisões E03-A a E03-D permanecem opção `D`; a extração foi
estrutural e seletiva, o catálogo é independente, referências avançam apenas
quando comprovadas e o piloto determinístico liberou a expansão autorizada.

| Lista zero-based | Função comprovada | Registros | Tamanho |
|---:|---|---:|---:|
| 67 | catálogo de tipos principais de receita | 16 | 68 B |
| 68 | catálogo de subtipos de receita | 55 | 68 B |
| 69 | registros estruturais `recipe_essence` | 1.879 | 400 B |

O total é `1.950` registros estruturais relacionados a fabricação, não 1.950
receitas individuais: as listas 67 e 68 são catálogos auxiliares. O piloto de
dez receitas foi executado duas vezes sem ser somado novamente à expansão.
Produtos e ingredientes permanecem por slot, incluindo zero, sem inferência
de ausência, categoria ou destino.

| Validação | Estado |
|---|---|
| V01 / V02 | `PASS` |
| V03 | `NOT_APPLICABLE` no recurso isolado; resolução privada `NOT_DECODED` |
| V04 | `NOT_TESTED` |
| V05 de fabricação | `NOT_TESTED` |
| V06–V09 | `NOT_TESTED` |
| V10 | `NOT_APPLICABLE` — sem comparação de fidelidade aplicável |

O inventário acumulado é: experiência `150`, classes `8`, armas `1.489`,
armaduras `1.036`, acessórios `561`, addons `1.649` e registros estruturais de
fabricação `1.950`, totalizando `6.843` registros e valores. Isso não declara
todos os recursos funcionalmente validados.

O R1 recuperou a regressão de subprocessos: 80 testes, 75 aprovados, zero
falhas e cinco skips individualmente justificados. As 111 fórmulas oficiais,
nove expressões `EXPERIMENTAL`, dez dimensões de fidelidade e lacunas do
LAB-007 permanecem inalteradas. E04 continua `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

## Publicação condicionada

As verificações locais foram aprovadas. A conectividade externa foi confirmada
manualmente pelo proprietário no PowerShell normal do Windows: resolução DNS,
HTTPS na porta 443 e `git ls-remote` para `HEAD`, `main` e a tag alvo foram
aprovados. O remoto observado permaneceu em
`5c4908219bdf5278e8453c592be7ec3205465e36` para `HEAD` e `main`, e a tag
`v0.1.27-lot019` estava disponível. O ambiente Codex permanece sem acesso de
rede; por isso este lote é preparado localmente como `READY_FOR_MANUAL_PUSH`.
Nenhum push é executado pelo Codex nesta etapa.
