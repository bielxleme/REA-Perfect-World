# TK-03-E10-P6 — Plano preliminar de integração com `iPathID`

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`

## 1. O que está comprovado

- `CSevBezierMan::Load` indexa cada curva por `object_id`; `path_manager::Init` cria uma rota por chave dessa tabela. Os `227` valores são distintos.
- O IR de `npcgen` preserva `iPathID_raw_i32` como `NOT_DECODED`.

## 2. Hipótese a verificar

`iPathID` seleciona a trajetória cujo `object_id` tem o mesmo valor. O consumidor de `iPathID` no `gs` não foi inspecionado e nenhum valor foi cruzado.

## 3. Passos possíveis

1. Rastrear estaticamente o uso de `iPathID` até `path_manager::GetPath`.
2. Cruzar os IRs já preservados e medir: valores resolvidos, ausentes, zero ou negativos e trajetórias sem uso.
3. Confirmar o escopo por mapa: a fonte é `config/world/path.sev`; cada `npcgen` deve ser cruzado apenas com o `path.sev` do mesmo mapa.
4. Somente com os passos anteriores, propor uma referência aditiva e versionada, sem alterar os valores brutos.

## 4. Fora deste plano

Interpolação, velocidade, amostragem de pontos de rota, comportamento de movimentação e qualquer implementação.
