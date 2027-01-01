# Observabilidade do jogo — plano conceitual

Fontes `SRC-189` (pedido de auditoria e plano) e `SRC-190` (aprovação conceitual), 30/12/2026. Estado: **`APPROVED_CONCEPTUALLY / NOT_AUTHORIZED_TO_IMPLEMENT`**.

**Atualização (`SRC-207`, 31/12/2026):** o proprietário autorizou a implementação do recorte no cliente (alternativa B) como [LOTE062-B](LOT-062-B-DECISIONS.md); [evidências](../history/LOT-062-B-VALIDATION.md). OBS-05 (supervisor) e a reprodução de sessões continuam sem autorização. O texto abaixo é o registro original.

**Alcance:** não cria lote numerado, ferramenta, contrato, save nem dependência. É independente do [LOTE062](LOT-062-DECISIONS.md).

## Auditoria do que existe (leitura de código, base `7b0de6a` com as alterações locais do LOTE062)

- Host: `stderr` só para erro de uso ou de leitura; as respostas já trazem `events` e cada pedido tem `seq`.
- Cliente: log em arquivo desligado no projeto; o `stderr` do host não é lido; latência e pedidos recusados, descartados ou tardios ficam só na memória.
- Relatório JSON (quadros, IPC) só nas suítes; o save guarda 3 revisões de estado, não um histórico.
- Supervisor: registra só falhas, com censura de usuário, máquina e e-mail e teto de 8 MiB por fluxo; não foi encontrada rotação da pasta.
- Consequência: a sessão de aceite parcial (`SRC-189`, 1466 s) não deixou registro das ações e dos acontecimentos.

## Alternativas

- A: ligar o log do Godot. Barata, sem estrutura, pode expor caminhos.
- B: JSON Lines gravado pelo cliente, um arquivo por sessão (**escolhida para começar**).
- C: registro no host C#. Cobertura melhor de recusas e persistência; mexe no host.
- D: SQLite ou biblioteca de telemetria. Consultas melhores, mais custo e dependência.

Antes de construir, `GOV-005` pede avaliar o que já existe (o `Logger` do Godot, `Microsoft.Extensions.Logging`, Serilog). Nada foi pesquisado fora do repositório, instalado ou executado.

## Direções aprovadas conceitualmente

- **OBS-01:** começar por B; avaliar C depois.
- **OBS-02:** ligado no perfil interativo; desligado na CI, salvo nos testes dele.
- **OBS-03:** limites iniciais de 5 MiB por sessão, 50 MiB ou 20 sessões, e falhas preservadas à parte até 100 MiB.
- **OBS-04:** comandos que permitiriam reproduzir a sessão.
- **OBS-05:** o supervisor anexar o log à evidência de falha.

## Condições do proprietário (`SRC-190`)

- O registro normal é estruturado e local.
- Há um modo opcional de diagnóstico detalhado, com parâmetros permitidos (lista fechada) e sem captura indiscriminada de entradas.
- A inatividade é registrada por intervalos, distinguindo pausa, perda de foco e ausência de interação.
- Os limites de armazenamento e desempenho são `EXPERIMENTAL`; descartes e truncamentos são indicados explicitamente no registro.
- O cliente observa somente o que recebe; a instrumentação do host deve ser avaliada para cobertura mais completa.
- A reprodução automatizada de sessões segue `EXPERIMENTAL`.
- Qualquer alteração no supervisor depende de autorização específica futura.

## Escopo proposto para o futuro lote

- Registrar: sessão (versões, perfil, resolução), pedido e resultado (`seq`, tique, latência, código de recusa), eventos do Core, incerto e reconexão, salvar e carregar, ações de interface e alertas.
- Desempenho: resumo por minuto (média, p95, máximo, memória).
- Não registrar cada quadro, tique ou passo; o movimento é agregado.
- O histórico mostrado ao jogador (amigável e passageiro) é separado do log técnico (códigos, correlação e retenção).
- Privacidade: só local, fora do repositório, sem rede, caminhos, usuário, e-mail ou texto digitado; com opção de desligar.
- Falhas: descarga imediata nos erros; sessão sem marca de fim é preservada no início seguinte.
- Integração futura: esquema versionado `rea.obs/1`, legível pelo SimLab e pelo REA Studio; leitores e replay ficam fora.

## Testes, riscos e impacto

- Testes: esquema, correlação, rotação e teto, indicação de descartes, censura com dados falsos, processo morto, disco sem escrita sem afetar o jogo, nenhum registro por quadro.
- Orçamento `EXPERIMENTAL`: até 1% do tempo de quadro e 2 MiB de memória, fila limitada; comparar ligado e desligado.
- Riscos: vazamento de dados, disco cheio, custo no perfil de 480 MiB, crescimento de escopo.
- Impacto estimado: médio; módulo novo, ganchos na ponte e no cliente, uma suíte; cerca de 300 a 450 linhas (estimativa grosseira).
