# Interface operacional e integração de executores

## Interface humana

O Toolkit poderá expor CLI primeiro e evoluir para painel web local, API local, MCP, atalho desktop e documentação operacional. Todas as superfícies compartilham o núcleo; fechar um painel não encerra o núcleo. O painel proposto prevê Visão geral, Fontes, Módulos, Conversões, Pipelines, Fila, Recursos, Validação, Cache, Checkpoints, Executores e Configurações, com modos Simples, Avançado e Especialista.

Controles propostos: iniciar, pausar, continuar, cancelar, STOP, reprocessar, validar, alterar perfil, exportar relatório e simular execução. `STOP` exige autorização explícita para retomada. O coordenador LAB-004 pode ser avaliado para reaproveitamento, sem integração assumida.

`docs/instructions` permanece exclusivamente para tutoriais humanos de procedimentos realmente implementados e validados. Relatórios técnicos, scripts investigativos, evidências e orientação para IAs permanecem em seus registros técnicos.

## Executores e IA

Operações determinísticas priorizam ferramentas convencionais. Quando autorizado, a prioridade contextual é Claude → ChatGPT/Codex → Gemini/Antigravity → alternativas gratuitas/locais, sujeita a disponibilidade, permissões, custos, limites, recursos e checkpoint seguro. A ordem interna de alternativas gratuitas pode mudar somente por testes documentados.

Pacotes de transferência devem conter objetivo, escopo, estado, arquivos, decisões, evidências, testes, pendências, checkpoint e próxima ação. Paralelismo não pode criar concorrência de escrita, alteração concorrente de contratos ou violação de dependências.

O MCP não interativo Codex→REA continua `BLOCKED`; adaptadores não comprovados permanecem `UNVERIFIED`. O Toolkit deve funcionar sem IA generativa e sem coordenador externo. Alteração de requisitos/arquitetura, VMs, custo adicional, publicação e gates requerem aprovação humana.
