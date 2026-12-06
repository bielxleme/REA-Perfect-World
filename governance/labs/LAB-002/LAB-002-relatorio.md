# LAB-002 — Relatório final e continuidade

Data: 04/12/2026. Estado: **CONCLUÍDO** com o executável de teste próprio. Nenhum arquivo do Perfect World foi analisado. Sem commit/push. Histórico do plano e das verificações: `LAB-002-plano.md`.

## Versões
- REA `rea-agents` 7.0.0 (tgz SHA-256 `a416261db3116c5c2b8c6696562d12477afd76dc0ff33fb75a5a46284355d5ea`; assinaturas npm e atestados SLSA/publicação verificados)
- Ghidra 12.2 (zip SHA-256 `2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67`)
- Na imagem: JDK 25.0.5.1, Node 26.14.0, Ubuntu 24.04. Docker Engine 29.9.2.
- Bases oficiais: `eclipse-temurin@sha256:e1a6ad3d4280bd8c0e501c240b51c85534caf2322a2ae9156fc64ed263f3892f`, `node@sha256:c54438ba7af5c051f986abcbd084d07111a0c442343f3c27941806a4dddcb57c`
- Imagem local `rea-lab:7.0.0-ghidra12.2`, id `sha256:5ece80e15d2df67c7563a3ac9ca36619680640efefb98b9ad8d777c23d39d162`, 2,54 GB. Volume `rea-lab-data` (~1,4 MB).

Nada de REA/Ghidra foi instalado no Windows.

## Arquivos
- `D:\REA-Lab\container\Dockerfile`. Reconstruir: `docker build --network none -t rea-lab:7.0.0-ghidra12.2 -f D:\REA-Lab\container\Dockerfile D:\REA-Lab\downloads` (as bases precisam já estar baixadas).
- `D:\REA-Lab\fixtures\mathfix.c|exe|map`; `D:\REA-Lab\out\evidence\` (cópia das evidências e `SHA256SUMS.txt`).
- MCP: escopo **local** de `D:\REA-Lab\work` (`claude mcp get rea` = Connected; de `D:\REA-Lab` não aparece). Remover, nesse diretório: `claude mcp remove rea -s local`.
- Backup anterior ao registro: `C:\Users\bielx\.claude.json.bak-lab002` (pode conter credenciais; não compartilhar; apagar só com autorização).

## Isolamento
Execução: `--network none --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges --memory 2500m --pids-limit 512`, uid 10001.
Conferido por dentro: CapEff 0, NoNewPrivs 1, seccomp ativo, só interface `lo`, sem docker.sock, sem `/mnt/c`; único arquivo do host montado: `mathfix.exe`, somente leitura. A imagem foi construída com `--network none`.

## cross-spawn 7.0.6
- GHSA-ghv9-86vm-4v8m / CVE-2026-137199 (crítica) e GHSA-m6qr-m48x-3xhh / CVE-2026-137198 (alta); corrigidas em 7.1.0.
- Ambas são do Windows (`cmd.exe`, `.bat`/`.cmd`). **Não afetam** o fluxo no contêiner Linux. Não instalar este pacote nativamente no Windows.

## Testes
| Teste | Resultado |
|---|---|
| `doctor --provider ghidra` | saudável (`environment_healthy:false` por provedores opcionais ausentes e skill não instalada) |
| Inventário de funções (PE x86) | 650 entradas; primeira análise em ~27 s |
| Descompilação do gabarito | 5/5 funções nos endereços do mapa; lógica de add, factorial, gcd, sum_squares e chamadas de main corretas |
| Busca de string | `%d %u %d %d` em 0x415180 |
| Exportar / importar Evidence | bundle com 4 registros, importado em contêiner novo |
| Releitura com snapshot (sem checkpoint) | 0,8 s |
| MCP (cliente próprio) | 274 ferramentas; abrir, analisar, renomear, exportar |
| Persistência | `set_address_name` 0x401045 = `lab_gcd`; contêiner encerrado e removido; **outro contêiner mostrou `lab_gcd`** (checkpoint) |

## Limitações
- O descompilador mostrou `gcd` como `void` (o retorno real é `int`). Revisar pseudocódigo sempre.
- Nomes originais não aparecem: funções saem como `FUN_<endereço>`.
- Após uma edição, `close_binary` com `snapshot_path` falha (`evidence_integrity_mismatch`). Usar `export_evidence_bundle` e depois `close_binary` sem snapshot. No teste, a edição persistiu mesmo após a recusa, quando o cliente encerrou o servidor; não depender disso, fechar sempre normalmente.
- Checkpoint não retoma análise inicial interrompida.
- Pico de memória da análise **não foi medido** (a amostragem falhou). Antes: 2,06 GB livres no Windows, 3,0 GB disponíveis na VM (teto de 4 GB do `.wslconfig`, não alterado). Sem falhas por memória.
- Revisão do código do REA é parcial. Contêiner não é fronteira equivalente a máquina separada.
- Foi testado o reinício do contêiner, não o do Docker Desktop nem o do Windows.
- Respostas do REA vão ao provedor do modelo.
- Pelo Claude Code só houve teste de conexão; as chamadas de ferramenta foram feitas por cliente próprio.
- WSL2 direto como alternativa: não necessário.

## Efeitos colaterais
Ao iniciar o Docker Desktop, contêineres Supabase de `portal-clientes` religaram sozinhos. Não foram alterados. O Docker Desktop ficou ligado.

## Antes de usar nos materiais do Perfect World (próxima etapa, requer autorização)
1. Resolver procedência/licença (`UNVERIFIED` desde o LAB-001) e atualizar o PROJECT_STATUS oficial.
2. Reavaliar o isolamento para binário desconhecido.
3. Montar apenas o binário alvo, somente leitura, com registro MCP e volume separados.
4. O alvo de ~5 MB exigirá mais tempo e memória que o teste de 117 KB; medir o pico.
5. Decidir sobre o envio de trechos descompilados ao provedor do modelo.
