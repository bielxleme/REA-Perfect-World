# LAB-004D — Painel localhost

## Iniciar

```powershell
cd 'D:\Claude\Perfect World\Para o REA_registros\LAB-004D'
python dashboard.py --port 8764
```

Acesse `http://127.0.0.1:8764`. O serviço só escuta `127.0.0.1`. Pare com `Ctrl+C` na janela que o iniciou. Se iniciado em segundo plano, encerre somente o PID exibido pelo seu launcher.

O painel expõe estado persistente, executores, tarefas, recursos, checkpoints e eventos. Os botões chamam o coordenador existente: pausa/continua/parada não invocam um provedor por conta própria.

`pipeline.py` é uma única validação limitada e não deve ser executado novamente sem nova autorização: ele solicita ao Codex que use exclusivamente o MCP REA no executável de teste.
