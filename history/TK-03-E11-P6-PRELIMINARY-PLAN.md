# TK-03-E11-P6 — Plano preliminar de integrações

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`

## 1. O que está comprovado

`city_region::InitRegionData` carrega os dois arquivos. Os símbolos `GetDomainID`, `IsInSanctuary`, `GetRegionTransport` e `GetCityPos` indicam consumidores, mas o corpo deles não foi inspecionado.

## 2. Hipóteses a verificar

1. `domain_id` dos recintos se relaciona com `domain.sev`/`domain.data` (recuperados, ainda não decodificados).
2. `instance_id` das caixas de transporte corresponde a instâncias de mapa da configuração do servidor.
3. Vértices compartilham o referencial de coordenadas de `npcgen` e `path.sev`.

## 3. Passos possíveis

1. Inspecionar estaticamente os consumidores e registrar como cada campo é usado.
2. Decodificar `domain.sev` em etapa própria, antes de qualquer cruzamento.
3. Cruzar apenas fontes do mesmo mapa e medir valores resolvidos, ausentes e sem uso.
4. Propor referências aditivas e versionadas, sem alterar os valores brutos.

## 4. Fora deste plano

Testes de ponto em polígono, regras de santuário, PK ou transporte e qualquer implementação.

## Adendo LOTE-032

`domain.data` e `domain.sev` foram decodificados estruturalmente no [TK-03-E12](TK-03-E12-REPORT.md) (layout empírico, sem carregador em `gs`). O passo 2 está atendido apenas estruturalmente; nenhuma relação foi verificada e o plano segue não autorizado.
