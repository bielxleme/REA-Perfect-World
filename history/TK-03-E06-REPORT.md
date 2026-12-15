# TK-03-E06 — NPCGen: sonda estrutural controlada

**Estado:** `BLOCKED / INDIVIDUAL_SEGMENTATION_UNVERIFIED`.

## Escopo executado

E06 foi formalizado exclusivamente para `npcgen.data`. A autorização permitiu
uma única leitura por descritor, somente leitura, do arquivo privado
explicitamente identificado por tamanho e SHA-256. Não foram abertos VMDKs,
VMs, cliente, servidor, bancos, backups, outras fontes privadas ou IRs.

P1 entregou o contrato `npcgen_catalog`, schema, extrator estrutural e testes
sintéticos. O contrato recusa gaps, sobreposições, offsets inválidos, entradas
sem índice, perda de regiões opacas, inferência de referências e saída não
determinística. Fixtures são testes de contrato, não evidência do formato
original.

P2 confirmou a identidade autorizada da fonte: `2.217.119` bytes e SHA-256
`4217fc2e3a584dddfa1eedeb66b89ba32bb6d4d16c74176ddf8b5fc7243670c4`.
O cabeçalho little-endian de 20 bytes confirmou versão `10` e os agregados
históricos: 12.972 conjuntos de criaturas, 2.237 de recursos, 1.157 dinâmicos
e 455 controladores/gatilhos.

## Limite comprovado e interrupção segura

Os quatro agregados não delimitam entradas individuais. Apenas o intervalo
`0..19` é estruturalmente comprovado; os `2.217.099` bytes restantes seguem
`OPAQUE_NOT_INDIVIDUALLY_DELIMITED`. Não foi derivado tamanho fixo a partir de
contagens, nem foram usadas coincidências de valores/IDs para criar limites.

Por isso P3 (piloto), P4 (repetição independente) e P5 (expansão) **não foram
iniciados**. Não há registros convertidos por E06, não existe reconstrução de
fonte e o inventário privado acumulado permanece em `9.556` registros/valores,
sem somar os agregados do cabeçalho como se fossem registros convertidos.

Coordenadas, orientação, quantidade, respawn, controladores, associação de
mapa/instância, NPCs, criaturas e referências externas continuam
`NOT_DECODED`. Em especial, `MONSTER_TYPE ↔ MONSTER_ESSENCE` permanece
`NOT_DECODED`, sem resolução por igualdade numérica.

## Recursos e procedência

A sonda foi executada no perfil Econômico por Windows Job: um processo, alvo
de 25% de CPU, 512 MB e timeout de 15 minutos. Terminou em `0,211284 s`, sem
timeout. O checkpoint privado sanitizado tem SHA-256
`f028df3ebed5165c275a67dc0d069f4953a71b6164fb6883a2ffea14b39a19b9`.
Nenhum byte bruto, caminho privado, cache, log, credencial ou artefato
proprietário foi adicionado ao repositório.

## Próximo passo condicionado

Uma futura retomada exige evidência independente e reproduzível da segmentação
do formato, incluindo regiões opacas, sem gaps ou overlaps. Essa retomada não
está autorizada por este resultado; qualquer etapa sucessora permanece
`PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT` até nova autorização.
