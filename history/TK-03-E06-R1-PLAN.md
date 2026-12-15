# TK-03-E06-R1 — Recuperação de evidências estruturais

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

## Compatibilidade da nomenclatura

O sufixo `-R1` é compatível com a prática já registrada no toolkit (por
exemplo, `TK-03-E03-R1`). Ele designa uma retomada limitada de E06, não uma
nova etapa E07 nem a autorização de P3–P5.

## Objetivo e ponto de partida

E06 comprovou somente o cabeçalho v10 e seus quatro agregados. O objetivo de
R1 é localizar **evidência independente, reproduzível e sanitizável** que
delimite regiões, conjuntos e registros individuais sem deduzi-los de
contagens, IDs ou valores coincidentes. Até isso ocorrer, todos os bytes após
o cabeçalho continuam opacos.

## Evidência documental já conhecida

| Tema | Evidência reutilizável | Estado / limite |
|---|---|---|
| Identidade | LAB-005F F06 e L07-02-R2 registram tamanho, hash, versão e cabeçalho de cinco `uint32` little-endian | `PROVEN` apenas para 20 B |
| Carregamento/execução | catálogos LAB-005F registram `SRV12_base_spawner_Heartbeat`, `SRV12_npc_gen_TriggerSpawn` e a hierarquia de spawners | nomes/endereços de investigação; não documentam desserialização do arquivo |
| Agregados | L07-02, L07-02-R2 e L07-08 preservam 12.972/2.237/1.157/455 | não delimitam conjuntos, filhos ou padding |
| Relações | L07-08 separa dados de spawn de catálogos de NPCs/criaturas | associações individuais, mapas, instâncias e referências seguem `NOT_DECODED` |
| Extração | L07-02-R2 comprova a recuperação de uma cópia idêntica sob acesso estático controlado | não é parser nem especificação do formato |

Não foi localizado, neste levantamento documental, um layout comprovado de
registros variáveis/fixos, strings, alinhamento, padding, condições de EOF ou
hierarquia interna para a variante v10.

## Alternativas avaliadas

| Alternativa | Evidência disponível | Necessidade adicional | Perfil, risco e interrupção | Aceite |
|---|---|---|---|---|
| A — recuperar evidências existentes | relatórios sanitizados, nomes de funções, cabeçalho e manifests já existentes | autorização documental específica, sem nova fonte | Econômico; baixo risco. Interromper se não houver pseudocódigo/traço sanitizado que prove limites | mapa de evidências que identifica ao menos uma regra de delimitação independente |
| B — investigação estática futura do carregador | nomes de funções e componentes de spawner registrados; sem rotina de desserialização confirmada | autorização para um binário/biblioteca e projeto privado de análise estática | Econômico, 15 min por consulta; risco de escopo. Interromper se a função não puder ser ligada ao fluxo de arquivo | sequência de leitura, tamanhos e ramificações reproduzíveis, com procedência |
| C — especificação/implementação de referência | nenhuma referência externa foi comprovada compatível | autorização para fonte externa, licença e prova de compatibilidade v10 | baixo processamento, risco alto de procedência/variante. Interromper se versão/proveniência divergir | layout comparável corroborado por evidência independente local |
| D — dinâmica isolada, último recurso | nenhuma telemetria de parser autorizada | autorização explícita para ambiente isolado e coleta diagnóstica somente leitura | recurso e risco maiores; interromper diante de instabilidade ou coleta não minimizada | traço de leituras que demonstre limites e cardinalidades, sem dados excessivos |

**Recomendação:** A, antes de qualquer nova fonte. Ela pode reunir somente
evidência sanitizada já existente e determinar objetivamente se B é necessária.
Não é uma autorização para iniciar R1.

## Autorização mínima proposta para A

- **Finalidade:** indexar documentos sanitizados existentes de LAB-005F,
  LAB-007, L07-02, L07-02-R2 e L07-08, exclusivamente para regras explícitas
  de leitura/delimitação de NPCGen.
- **Permitido:** leitura documental, hashes de documentos, correlação de
  procedência, geração de matriz sanitizada e testes sintéticos.
- **Proibido:** abrir `npcgen.data`, VMDK, VM, executáveis, bibliotecas,
  clientes, servidores, bancos, backups, IR privada ou fonte externa.
- **Destino:** novo checkpoint privado/documentação sanitizada; nenhum byte,
  caminho pessoal ou log bruto em Git.
- **Recursos:** uma tarefa, alvo 25% CPU, 512 MB, timeout de 15 min e
  checkpoint atômico.
- **Interrupção:** ausência de evidência de limites individuais, qualquer
  necessidade de fonte não autorizada, inconsistência de variante ou perda de
  procedência.

## Evidência mínima para retomar E06

1. Uma regra de segmentação derivada de leitura/desserialização comprovada, não
   de divisão aritmética dos agregados;
2. limites de cada região, inclusive bytes opacos, que cubram toda a fonte sem
   gaps ou overlaps;
3. regra verificável para contadores, hierarquia e término/EOF;
4. amostra piloto com limites individuais comprovados e reprodução independente;
5. revalidação de identidade P2 (arquivo regular, tamanho, hash e versão) sob
   autorização específica;
6. nova autorização explícita antes de P3, P4 ou P5.

Mesmo a satisfação desses critérios não retoma automaticamente E06.
