# Checkpoint local — TK-03-E03

**Estado:** `PARTIAL / PRIVATE_STRUCTURAL_RECIPE_EXTRACTION_AND_CONVERSION_VALIDATED`.

- base: `v0.1.26-lot018` / `5c4908219bdf5278e8453c592be7ec3205465e36`;
- fonte autorizada preservada por SHA-256:
  `e5f294ed6ce90191687c73a2875cc336f9138f71b4e93f76c08a40b040d4ec6b`;
- listas exclusivas: `67`, `68` e `69`; `16 + 55 + 1.879 = 1.950` registros
  privados estruturais;
- piloto A/B: dez receitas, determinístico; expansão condicional concluída;
- checkpoint privado sanitizado por hash:
  `80e6bf0f0547d1c0152e33745e692af613c2e5b740cf288dedafd52d690cc525`;
- produtos/ingredientes permanecem referências estruturais `NOT_DECODED` até
  que origem, representação e namespace sejam comprovados;
- V05 de fabricação continua `NOT_TESTED`; não houve regra funcional inferida;
- R1 recuperou os três controles ativos TK-01: o timeout de espera dos testes
  foi elevado de 10 s para 30 s e agora verifica término da thread antes da
  limpeza, sem alterar limites ou asserções;
- suíte integral: `80` testes, `75` aprovados, `0` falhas e `5` skips
  justificados; consulte `history/TK-03-E03-R1-VALIDATION.md`;
- próximo ponto de decisão: revisão local e autorização documental separada.
