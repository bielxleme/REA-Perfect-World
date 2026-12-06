# LAB-002 — Verificação prévia e plano de instalação

Data: 04/12/2026. Estado: **AGUARDANDO APROVAÇÃO**. Nada instalado ou configurado.

## Atualização: aprovação com condições e verificação sem execução
Plano aprovado com condições (verificar antes de executar; isolamento efetivo ou alternativa antes de rodar). **Nenhum código do REA foi executado; nada instalado; MCP não registrado.**

- Assinaturas do registro npm: válidas.
- Atestado SLSA: **verificado com sigstore** (identidade `morluto/rea`, `release.yml@refs/heads/main`), hash do pacote confere. Isto substitui a ressalva "não verificada" abaixo.
- Atestado de publicação npm: não verificado (erro no script de verificação, não é resultado sobre o pacote).
- Tarball sem links nem travessia de caminho; sem hooks de instalação. 145 pacotes embutidos conferidos contra o registro (a comparação cobre o conteúdo, exceto `package.json`).
- Addon nativo com o hash do manifesto (prova coerência, não segurança).
- Avisos: `cross-spawn` 7.0.6 com um alerta crítico (GHSA-ghv9-86vm-4v8m) e um alto (GHSA-m6qr-m48x-3xhh), faixa `<7.1.0`. No código próprio, o import aparece só nos módulos de atualização (UpdateRuntime / UpdateCommandRunner); não rodar `rea update`. Cópias dentro de dependências não foram rastreadas.
- Código de inicialização: revisão **parcial** (início de `scripts/rea.mjs`; busca por padrões). Há consulta ao registro npm em `dist/cli/updateNotice.js`, ainda não revisada. `prepareCliProcessEnvironment` e `dist/mcp/main.js` não revisados.
- Memória livre: ~2 GB (insuficiente com folga para Ghidra; liberar antes dos testes).

### Isolamento
- Windows nativo: não há isolamento adequado (sem Windows Sandbox nem Hyper-V; o REA rodaria com o usuário e acesso a certificados e arquivos). **Não executar nativamente.**
- Alternativa proposta (requer aprovação): contêiner Docker Linux com `--network none`, sem montar pastas pessoais (só a pasta do executável de teste em leitura e uma de saída), usuário sem privilégios, sem socket do Docker, limite de memória. Ghidra no Linux não tem as restrições experimentais do Windows. Exige iniciar o Docker Desktop (parado) e baixar uma imagem base com JDK 25 e Node compatível.
- `.wslconfig` atual: 4 GB, rede espelhada com `hostAddressLoopback=true`; a imagem deve ser montada antes e a execução feita sem rede.
- WSL2 puro não é recomendado como isolamento: monta os discos do Windows por padrão.

### Pendente
Concluir a revisão do código; aprovar a alternativa; compilar o executável de teste x86; instalar no contêiner; diagnósticos, análise, exportação e recuperação; registrar MCP em escopo restrito.

## Atualização 2 (04/12/2026)
- Atestado de publicação npm: **verificado** (o erro anterior era do script). SLSA reverificado.
- `scripts/rea.mjs` (início) e `cli-process-environment.mjs`: nada de rede ou coleta no trecho lido. `updateNotice.js`: consulta de versão ao registro npm, usada pela CLI (`discovery.js`, `runCliCommand.js`); desligar com `NO_UPDATE_NOTIFIER=1`. `dist/mcp/main.js` foi lido só no começo: a revisão do código **continua parcial**, não é auditoria.
- Executável de teste compilado em `D:\REA-Lab\fixtures` (MSVC x86, `/O1 /Ob0`), PE machine 0x14c, saída `12 120 6 55` (conferida):
  - `mathfix.c` SHA-256 `5878a0c55b30cc7f406a6326ed7103c47440056bb4629d49e0ec1c9878ca8fa5`
  - `mathfix.exe` SHA-256 `0cd21a6f08c4febeb520965ba3c5b4209fd2847f808fb9349cf5abb97807f5dc`
  - Gabarito (mapa): add_values 0x401029, factorial 0x401032, gcd 0x401045, main 0x40105d, sum_squares 0x4010cd.
- Memória livre: 3,5 GB.
- Estado: aguardando aprovação do contêiner isolado.

## Máquina
- RAM 23,7 GB, ~2,5 GB livres. D: 63,4 GB livres (após downloads). C: ~27,7 GB livres.
- Node 26.12.1 (requisito do pacote: `^22.23.4 || ^24.22.1 || >=26.12.1`): atende no limite mínimo da linha 26.
- JDK 25.0.1 em `C:\Program Files\Java\jdk-25` (Ghidra 12.2 pede 25 ou superior): atende.
- Compilador x86: MSVC 14.44.35207 (VS 2022 Build Tools).
- Smart App Control: desligado (valor 0), sem alteração nossa.

## Pacotes obtidos (em `D:\REA-Lab\downloads`)
| Pacote | Bytes | SHA-256 | Conferência |
|---|---|---|---|
| `ghidra_12.2_PUBLIC_20261016.zip` (release `Ghidra_12.2_build`, 22/10/2026) | 569.712.708 | `2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67` | igual ao digest do release oficial NSA |
| `rea-agents-7.0.0.tgz` (npm, 30/11/2026) | 49.411.442 | `a416261db3116c5c2b8c6696562d12477afd76dc0ff33fb75a5a46284355d5ea` | SRI sha512 igual ao registro npm e ao atestado SLSA |

- Atestado SLSA aponta `github.com/morluto/rea`, `.github/workflows/release.yml`, commit `fc6867c5145d81031fe7637a56b75e4b720f20c9`, igual ao da tag `rea-agents-7.0.0`. A **assinatura criptográfica do atestado ainda não foi verificada**.
- Sem scripts preinstall/install/postinstall no pacote. As 44 dependências vêm embutidas; há 1 opcional (`frida`), que não será instalada.
- Addon nativo Windows: manifesto 7.0.0, SHA-256 `a07cefc9e818b7fa356c1b0634d0c7ffdf24e3292e99e0131378f1bf03c49007`.

## Pontos de atenção sobre procedência do REA
- Mantenedor único (`morluto`), repositório criado em abril/2026, versão maior 7 publicada há 4 dias.
- A API do GitHub informou ~489 mil estrelas e ~118 mil forks, número desproporcional à idade. Não sei explicar; não tratar popularidade como sinal de confiança.
- Integridade conferida não significa código auditado: o REA rodará com os privilégios do usuário.

## Plano
1. Extrair Ghidra em `D:\REA-Lab\tools\ghidra_12.2_PUBLIC`.
2. `npm install --prefix D:\REA-Lab\tools\rea D:\REA-Lab\downloads\rea-agents-7.0.0.tgz --ignore-scripts --omit=optional` (sem instalação global); depois `npm audit signatures` e conferência do hash do addon.
3. Criar `D:\REA-Lab\work`, `fixtures`, `tmp`, `evidence`.
4. Não executar `rea setup` (gravaria registro global e skill).
5. Copiar `~/.claude.json` para backup e, a partir de `D:\REA-Lab\work`: `claude mcp add --scope local rea` com `node.exe` + `scripts\rea.mjs mcp` e variáveis `REA_ANALYSIS_PROVIDER=ghidra`, `GHIDRA_INSTALL_DIR`, `JAVA_HOME`, `GHIDRA_HEADLESS_MAXMEM=1G`, `TMP`/`TEMP=D:\REA-Lab\tmp`. Nenhuma variável de ambiente do sistema.
6. `rea doctor --json` e `rea providers --json`.
7. Compilar com MSVC x86 um programa próprio com funções matemáticas, guardando fonte, mapa e hash.
8. Analisar somente esse executável: funções, descompilação, exportação de evidências.
9. Em novo processo, recuperar o snapshot/Evidence salvos.
10. Registrar limitações; avaliar WSL2 apenas se algo necessário falhar.

Reversão: `claude mcp remove --scope local rea` (em `D:\REA-Lab\work`) e apagar `D:\REA-Lab`. O REA também pode criar cache/estado no perfil do usuário; os caminhos serão registrados.

## Limitações já documentadas para Windows
- Suporte Ghidra experimental e somente leitura: sem renomear, anotar ou definir tipos.
- Sem checkpoints do programa Ghidra nem reaproveitamento de projeto existente: reanálise a cada sessão. Persistência possível só por snapshot de consultas e Evidence (a validar).
- O guia diz que PE x86 está no `main` e que npm até 5.0.0 só admitia x64; a 7.0.0 deve incluir x86, a confirmar no teste.
- Os controles do REA não são sandbox para o motor do Ghidra.
