# LAB-001 — Inventário inicial do laboratório

Data: 04/12/2026 (relógio da máquina). Método: leitura estática. Nenhum material do laboratório foi executado, instalado, inicializado ou enviado.
Ressalva: os 4 instaladores do PW.zip foram extraídos temporariamente para a pasta de rascunho da sessão, só para ler a assinatura Authenticode; as cópias foram apagadas.
Hashes SHA-256 completos (disco e entradas dos ZIPs): `hashes-sha256.csv`, nesta pasta (colunas Origem, Caminho, Bytes, SHA256).

## 1. Inventário

Raiz: `D:\Claude\Perfect World\Para o REA` — antes destes registros: 4.424 arquivos, 239 pastas, ~54,1 GB.

| Item | Tamanho (bytes) | SHA-256 |
|---|---|---|
| `backup dos arquivos do jogo + cliente.zip` | 26.314.330.035 | no CSV (`4d92ab1b…`) |
| `PW.zip` | 5.785.338.084 | no CSV (`7666b2f8…`) |
| `PWLug-Clássico\` (4.420 arquivos) | ~21,9 GB | por arquivo no CSV |
| 2 documentos `.md` | 13,4 KB | no CSV |

### PW.zip (1.625 arquivos, ~6,07 GB descompactado)
- `classico.ova` — 3.280.600.064 bytes, SHA-256 `182acb3598aa2aa166f96adf5b892aad5bc5f725cb0b3589e77c917f5db4f835`.
- `PW 126 CLIENTE\` — 1.619 arquivos, ~2,6 GB (inclui `element\data\backup_elements\*.7z`, `backup_gshop\*.7z`, `userdata\server\serverlist.txt`, `pw-dev.txt`, `elementclient.bat`).
- `programas utilizados\` — Notepad++ 8.7.7, PuTTY 0.83, VirtualBox 7.2.2, WinSCP 6.5.3. Authenticode válido nos 4, com os fabricantes esperados.
- `links e usuarios.txt` — 276 bytes. Não aberto: o nome indica possíveis credenciais.

### classico.ova (lidos apenas o descritor OVF e o cabeçalho tar seguinte; VM não importada)
- Convidado Debian 64 bits; 2 vCPU; 4.096 MB RAM; VirtualBox (formato de máquina 1.19-windows).
- Disco `classico-disk001.vmdk`: 30.342.352.000 bytes dentro do OVA; capacidade virtual 33.792.966.656 bytes.
- Rede declarada `Bridged`; adaptador 82540EM com `promiscuousModePolicy=AllowAll`.
- Conteúdo do disco desconhecido (provável servidor do jogo: hipótese não verificada).

### PWLug-Clássico
- `launcher.txt`: Nome=PWLug, Versao=1, Servidor=https://launcher.pwlug.com.br/launcher/ (não acessado).
- `element\ElementClient.exe`: x64, data de linkedição no cabeçalho 24/09/2026, sem assinatura.
- `PWLauncher.exe`: x64, sem assinatura, seção `.CLR_UEF` (indício de .NET empacotado). `launcher.dll`: x86, data de linkedição implausível (2087), sem assinatura.
- Atualizador: geração 49; o SHA-256 de `applied-manifest.json` confere com o registrado. A assinatura `.sig` não foi verificada.

### Cliente 1.2.6 (dentro do PW.zip)
- `element\elementclient.exe`: x86, linkedição 03/08/2007, 5.226.496 bytes. Seções: .text, .rdata, .data, .tls, .data1, .rsrc (nenhum nome comum de packer; não prova ausência de proteção).
- A versão "1.2.6" vem do nome da pasta; não foi confirmada por evidência interna.

### Duplicatas e versões
- `PWLug-Clássico\` solto = cópia no ZIP de backup: 4.420/4.420 hashes idênticos.
- `PW.zip` solto = `PW.zip` aninhado no backup: hash idêntico.
- O backup é redundante em conteúdo (~26 GB), mas está no mesmo disco: não protege contra falha de disco. Nada foi apagado.
- 924 dos 1.619 arquivos do cliente 1.2.6 têm conteúdo idêntico a algum arquivo do PWLug.
- PWLug não é o mesmo cliente 1.2.6 (arquitetura e época dos binários diferentes). Sua versão de jogo é desconhecida.
- Nenhum material identificado como 1.3.6, exigido pelo documento de requisitos.

### Dependências observadas (por nome/metadados; imports PE não analisados)
- PWLug: runtimes VC++ 14.x e 2005, DirectX 9, PhysX 2.8.4, CUDA 3.0.9, SpeedTree, zlib, IFC (force feedback), Discord presence.
- 1.2.6: speedtreert, ifc22, ftdriver, immwrapper, zlibwapi, unicows, elementskill.

## 2. Ferramentas disponíveis
- JDK 25.0.1 (com javac); Node.js 26.12.1; Python 3.13.17; Miniconda (Python 3.14.7); .NET; Rust.
- Visual Studio 2022 Build Tools e Windows SDK 10.1.26100 (`cl`/`dumpbin` fora do PATH).
- Git, Docker Desktop, WSL2 (Ubuntu, docker-desktop, OpenClawGateway; todas paradas).
- Claude Code, OpenCode, Cline, OpenClaw Companion; Ollama (qwen2.5vl:7b, gemma3:4b, qwen3:4b, qwen3-embedding:4b).
- Notepad++, WinMerge.

## 3. Ferramentas faltantes
Não encontradas no PATH, na lista de programas instalados nem nas pastas usuais (não é varredura completa):
Ghidra, REA (`rea-agents`), IDA, x64dbg, radare2/rizin, WinDbg/cdb, Detect It Easy, Sysinternals (sigcheck/strings), 7-Zip, Wireshark, VirtualBox (só o instalador no PW.zip), VMware, qemu-img.

## 4. Documentação existente
- Laboratório: `REQUISITOS_PROJETO_PERFECT_WORLD.md` e `Prompt de continuidade para qualquer IA.md`.
- O prompt de continuidade manda ler PROJECT_STATE.md, MASTER_PLAN.md, AI_HANDOFF.md, IMPLEMENTATION_STATUS.md e NEXT_STEPS.md: não existem no laboratório nem apareceram na listagem de `.md` do projeto oficial. O mesmo vale para os demais da seção 9 dos requisitos, exceto CHANGELOG.md (existe no oficial).
- Projeto oficial `D:\Claude\REA-Perfect-World`: AGENTS.md, PROJECT_STATUS.md, DEC-001..030, GOV, fontes e lacunas.
- `D:\Claude\Perfect World\docs`: cópia antiga do corpus, sem Git (96 arquivos iguais ao oficial, 20 diferentes, 14 só nela, entre eles `private_evidence\`). `CHATGPT Export.zip` (94,5 MB) ao lado: não aberto.

### Divergências a reconciliar
1. Requisitos falam em implementação "baseada" em 1.2.6/1.3.6 e cliente "desenvolvido ou adaptado" conforme direitos; DEC-026 exige produto original e independente, sem copiar código ou assets proprietários.
2. Requisitos pedem 1.2.6 e 1.3.6; DEC-026/027 priorizam 1.2.6; não há material 1.3.6.
3. PROJECT_STATUS.md ainda registra que não há autorização para acessar os materiais. Este inventário se apoia no pedido LAB-001; o projeto oficial não foi alterado.

## 5. Recursos computacionais
- Windows 11 Home (build 26300); i5-13420H (8 núcleos/12 threads); 23,7 GB RAM (~2 GB livres no momento da leitura); RTX 4050 Laptop + Intel UHD.
- C: 476 GB, 23–28 GB livres. D: 466 GB, ~64 GB livres. SSDs NVMe.
- Hipervisor do Windows ativo; VirtualBox rodaria sobre ele, possivelmente mais lento.

## 6. Riscos e impedimentos
### Procedência e licença
- Não encontrei documento de origem, licença ou autorização para o cliente 1.2.6, o PWLug ou o OVA. Estado: `UNVERIFIED`.
- Cliente e dados são, pelos indícios, propriedade da Perfect World (`logiccheck.dll` do PWLug é assinada por ela); PWLug e a VM parecem material de terceiros/servidor privado. Há risco de violar direitos autorais e termos de uso; avaliar antes de analisar e nunca versionar ou redistribuir.
- Há fontes tipográficas de terceiros (SimSun, MS Gothic, Verdana, Times etc.) em `element\data`.

### Segurança
- `ElementClient.exe`, `ElementSkill.dll`, `PWLauncher.exe` e `launcher.dll` do PWLug não são assinados. No 1.2.6 as assinaturas não foram testadas. Não houve varredura antimalware.
- PWLauncher aponta para servidor remoto: executá-lo pode baixar e trocar binários.
- OVA em rede bridged/promíscua exporia a VM à rede local; presumir senhas fracas ou conhecidas.
- A máquina tem Citrix, FortiClient, Netskope, SonicWall, Sophos, certificado digital e software bancário/fiscal, indício de uso sensível ou de trabalho. Não é bom ambiente para executar binários desconhecidos.
- `links e usuarios.txt` pode conter credenciais; `CHATGPT Export.zip` e `private_evidence` podem conter dados pessoais.
- Há três antivírus registrados (Norton 360, FortiClient, Defender); o estado efetivo de proteção não foi validado.

### Impedimentos
- Ghidra e REA não instalados.
- Espaço: a VM exige dezenas de GB (disco virtual de até ~34 GB), além da extração do PW.zip (~6 GB).
- RAM livre baixa para VM (4 GB) + Ghidra + modelos locais ao mesmo tempo.

## 7. Recomendações para REA e Ghidra (nada aplicado)
Fonte sobre o REA: documentação pública de https://github.com/morluto/rea, lida por subagente em 04/12/2026; a página de instalação foi lida parcialmente e parte veio resumida por modelo. Confirmar antes de instalar.
- REA: servidor MCP + CLI (`rea-agents` no npm), código próprio MIT. Aceita Node 26.12.1+.
- Backend Ghidra 12.2 ou superior (12.1 não aceito), com JDK 25. Definir `GHIDRA_INSTALL_DIR` e `JAVA_HOME` (hoje vazio).
- Windows x64 com Ghidra é descrito como experimental e somente leitura, em volumes NTFS/ReFS locais. Ler o guia Windows antes. Alternativa: Ghidra direto, sem REA.
- A análise é local, mas os resultados vão para o provedor do modelo (trechos descompilados, strings). Decidir isso explicitamente antes de apontar o Claude para os binários.

Ordem sugerida:
1. Registrar procedência e decidir licença/escopo autorizado; atualizar o projeto oficial.
2. Copiar o backup para mídia externa.
3. Preparar ambiente isolado (VM dedicada ou outra máquina), longe das ferramentas de trabalho.
4. Baixar Ghidra e REA só das fontes oficiais e conferir hashes; configurar o MCP em escopo local (`claude mcp add --scope local ...`) em vez do setup global `npx rea-agents setup`.
5. Criar área de trabalho fora do repositório oficial; extrair só os binários necessários e conferir contra o CSV.
6. Primeiro alvo, quando autorizado: `elementclient.exe` 1.2.6 (x86, 5 MB), não o PWLug.
7. Deixar a VM para depois: rede host-only/interna, modo promíscuo desligado, snapshot antes do primeiro boot.

## 8. Não verificado
Conteúdo do disco da VM, dos `.pck/.pkx/.7z`, de `links e usuarios.txt` e do export do ChatGPT; assinaturas dos binários do cliente 1.2.6; varredura antimalware; legitimidade do PWLug; OVAs ou ferramentas fora das pastas pesquisadas.
