# Catálogo de Ferramentas REA

**Fonte:** `SRC-108`, catálogo fornecido pelo proprietário em 26/12/2026.
**Regra:** classificação técnica não autoriza instalação, execução, download, integração ou redistribuição. Todo item externo listado está `NOT_VALIDATED / NOT_AUTHORIZED_TO_INTEGRATE`, salvo solução própria já existente.

O catálogo estruturado canônico é [TOOL-CATALOG.json](TOOL-CATALOG.json). Licenças, versões, RAM/VRAM, compatibilidade e direitos de outputs ausentes na fonte são `UNVERIFIED`; não foram inferidos. Reutilizar primeiro soluções próprias, Godot, .NET, Python, CI retomável/seletiva e geração determinística local.

| Categoria | Registros | PRIMARY | COMPLEMENTARY | POC_REQUIRED | RESERVE | REFERENCE_ONLY |
|---|---:|---:|---:|---:|---:|---:|
| Terreno/arquitetura | 9 | 2 | 3 | 1 | 3 | 0 |
| Modelagem/animação | 14 | 4 | 1 | 6 | 3 | 1 |
| Materiais/VFX/assets | 13 | 2 | 5 | 4 | 1 | 1 |
| Áudio | 13 | 4 | 2 | 4 | 3 | 0 |
| UI/conteúdo/localização | 6 | 2 | 0 | 2 | 0 | 1 |
| Engenharia/desempenho | 10 | 1 | 1 | 6 | 2 | 0 |
| Distribuição/conformidade | 6 | 2 | 0 | 2 | 2 | 0 |

**Totais:** 71 registros; PRIMARY 17, COMPLEMENTARY 12, POC_REQUIRED 25, RESERVE 14, REFERENCE_ONLY 2, pendente de classificação explícita 1 (`Atrium`, normalizado como `POC_REQUIRED`).

As referências de IA/modelos e outputs exigem licença separada. Material de bibliotecas externas não pode ser redistribuído no repositório público sem autorização e verificação de licença. O LOTE054 usa este catálogo antes de propor dependências; a UI Foundation própria é a escolha inicial.

## Revisão 04 — Godot, acessibilidade e produção 3D

Foram adicionados 19 registros/capacidades sem duplicar Godot ou Blender: Godot Shaders e Decimate (`COMPLEMENTARY`); Shader Language, Mesh LOD, SpringBoneSimulator3D, Screen Reader Integration, GUI Navigation, Camera3D e SubViewport (`PRIMARY`, nativos); demonstrações, AccessKit e minimapa 3D (`REFERENCE_ONLY`); água, lip-sync, shape keys e ferramentas de minimapa/ossos conforme `TOOL-CATALOG.json`.

As propostas de níveis de qualidade de água, LOD automático, pré-geração de lip-sync, simulação secundária por ossos, acessibilidade configurável e minimapa híbrido permanecem conceituais. Clique no mundo, minimapa e mapa mundial permanecem vinculados à decisão de navegação existente e requerem validação autoritativa do Game Core; não estão autorizados aqui.

## Revisão 05 — VFX híbrido e referências técnicas

**Fontes:** `SRC-122` (diretriz do proprietário) e `SRC-123` (documentação pública oficial consultada). A informação de suporte é documental; não é validação na máquina, no renderer ou no projeto REA.

| ID | Ferramenta / capacidade | Classe / prioridade | Estado | Procedência e limites |
|---|---|---|---|---|
| `effekseer` | Effekseer | `POC_REQUIRED / HIGH_PRIORITY` | `NOT_VALIDATED / NOT_AUTHORIZED_TO_INTEGRATE` | Editor/runtime candidato; licença, versão, consumo e Compatibility prático `UNVERIFIED`. |
| `effekseer-for-godot4` | EffekseerForGodot4 | `POC_REQUIRED / HIGH_PRIORITY` | `NOT_VALIDATED / NOT_AUTHORIZED_TO_INTEGRATE` | Plugin Godot 4; a documentação pública não valida Godot 4.7.2 Compatibility no REA. |
| `effekseer-vfx-skill` | KanaWorks effekseer-vfx-skill | `POC_REQUIRED / HIGH_PRIORITY` | `NOT_VALIDATED / NOT_AUTHORIZED_TO_INTEGRATE` | Repositório reporta MIT, Claude Code, Codex, Windows 11 e Godot 4.7.2; render descrito para Forward+. Dependências e componentes de terceiros exigem revisão própria. |
| capacidade associada | `vfx-review` | Parte do registro anterior | `NOT_VALIDATED / NOT_AUTHORIZED_TO_INTEGRATE` | Revisor independente no mesmo repositório; não cria dependência duplicada. |

Nenhuma referência foi instalada, executada, baixada ou integrada. Uma POC futura deve ser isolada e reversível, usar apenas material original/licenciado, medir recursos e confirmar o renderer Compatibility, sem acoplar Core, saves, supervisor ou CI funcional.

## Revisão 06 — produção de SFX candidata

**Fonte:** `SRC-126`, página pública do fornecedor consultada; alegações não são validação independente.

| ID | Ferramenta | Classe / prioridade | Estado | Limites |
|---|---|---|---|---|
| `sfx-designer` | SFX Designer | `POC_REQUIRED / HIGH_PRIORITY` | `NOT_VALIDATED / NOT_AUTHORIZED_TO_INTEGRATE` | Fornecedor descreve skill de Claude Code, camadas, outputs, stems, receitas e relatórios. Licença, direitos de output, procedência de gravações, contas, downloads, dependências, Python/ffmpeg, recursos e compatibilidade REA permanecem `UNVERIFIED`. |

Não foi confirmada a correspondência exata com o comando `/sfx-designer` visto nos vídeos. Nenhum download, instalação, asset, conta externa ou integração é autorizado.
