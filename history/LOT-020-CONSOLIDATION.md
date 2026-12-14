# LOTE-020 — Extração e conversão privada seletiva de criaturas

**Estado:** `READY_FOR_MANUAL_PUSH`.

TK-03-E04 consolida as decisões E04-A a E04-E, todas opção `D`: extração de
tipos/definições, schemas relacionados, valores preservados, referências
progressivas e piloto determinístico com expansão condicionada.

| Lista | Categoria | Registros | Tamanho | Resultado |
|---:|---|---:|---:|---|
| 37 | `MONSTER_TYPE` | 99 | 196 B | estrutural privado convertido |
| 38 | `MONSTER_ESSENCE` | 2.550 | 1.500 B | estrutural privado convertido |

O piloto A/B processou 20 registros e foi determinístico. A expansão contém
2.649 registros; o inventário acumulado é 9.492. O SHA-256 de `elements.data`
permaneceu `e5f294ed6ce90191687c73a2875cc336f9138f71b4e93f76c08a40b040d4ec6b`.
O checkpoint privado é `EF252F2BDBC29F686FFA5F14B3169C65150C023427D251701CE1FBE3E30CEA80`.

As 20 subdivisões, 25 demonstrações e 15 critérios foram reconciliados na
matriz E04. Relação tipo-definição: `NOT_DECODED`, sem igualdade de ID. IRs de
equipamentos não foram necessárias nem consultadas. Referências de equipamento,
IA, habilidades, drops, NPCGen, modelos, animações, GFX e recursos externos
permanecem pendentes.

V01/V02: `PASS`; V03: `PARTIAL`; V04–V09: `NOT_TESTED`; V10: `PASS` apenas
como regressão de implementação. As 111 fórmulas oficiais, nove expressões
`EXPERIMENTAL`, dez dimensões de fidelidade e lacunas históricas permanecem.

Validações: 85 testes, 81 `PASS`, zero falhas e quatro skips justificados;
700 checks documentais; 63 asserções matemáticas; 10 JSON/schemas; compilação
de quatro módulos; `git diff --check`. O quinto skip de LOTE-019 era a fixture
junction de TK-03; ela agora executou e passou. Nenhum teste foi removido,
substituído ou afrouxado.

E05 continua `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`. O plano preserva
`gshop.data` como evidência histórica de 64 registros e oito categorias, sem
abrir a fonte ou assumir cobertura total. Nenhum push foi executado.
