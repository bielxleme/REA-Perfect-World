# Política de avaliação e integração de ferramentas

1. Consultar `TOOL-CATALOG.json` antes de pesquisar ou propor dependência, asset, biblioteca, modelo ou gerador.
2. Priorizar solução própria existente, Godot 4.7.2/Compatibility, .NET e Python já usados; depois procedimento determinístico/local; por fim alternativa externa sem redundância.
3. Registrar fonte oficial, versão, licença de código/assets/modelo/output, compatibilidade Windows/.NET/Python/Godot, RAM/VRAM, riscos, manutenção, alternativa sem dependência e benefício esperado sem inventar métricas.
4. Fluxo obrigatório: pesquisa → avaliação documental → autorização do proprietário → POC isolada/reversível → validação técnica e visual → integração controlada → documentação/aceite.
5. Nenhuma classificação permite instalação ou incorporação. Itens externos iniciam `NOT_VALIDATED / NOT_AUTHORIZED_TO_INTEGRATE`.
6. POC respeita 24 GB RAM, RTX 4050 Laptop (~6 GB VRAM), renderer Compatibility e limites de CI; produção de assets fica fora da execução do jogo quando possível.
7. Só material original ou licenciado; uso comercial não significa direito de redistribuição pública. Não copiar ativos proprietários.

8. Para água, LOD, lip-sync, ossos, acessibilidade e minimapa, a POC deve validar renderer Compatibility, entradas acessíveis, custos de RAM/VRAM e ausência de efeitos no Game Core. Navegação por clique/mapas nunca contorna a validação autoritativa.
9. Evidência de Forward+ não valida Compatibility. Ferramentas de VFX, editores visuais, skills de agente, modelos de IA e revisores independentes precisam de POC isolada, inventário de downloads/cache/dependências e checagem de licença de código, assets e outputs antes de integração. Suítes artísticas pesadas permanecem separadas da CI funcional, salvo autorização e desenho explícitos.
