# TK-00 — Implementação local da fundação

**Estado:** `VALIDATED / FOUNDATION_COMPLETE` (TK-00-R1, 12/12/2026)

## Subdivisões

| Item | Resultado |
|---|---|
| TK-00-01 a 08 | Estrutura, configuração, contratos 0.x, registro, schemas, IR, hashes e procedência implementados com biblioteca padrão |
| TK-00-09 | Estados, transições, cancelamento e checkpoint implementados como contratos mínimos |
| TK-00-10 | Perfis Econômico/Equilibrado/Intensivo declarados; `enforced=false` em TK-00 |
| TK-00-11 | CLI mínima implementada |
| TK-00-12 | Fixtures sintéticas válidas/inválidas implementadas |
| TK-00-13 | Suíte `unittest` final: 8 aprovada; 1 pulada por privilégio de symlink indisponível |
| TK-00-14 | README, matriz de aceite, checkpoint e tutorial humano validado atualizados |

## Ambiente e testes

- `py -0p` não localizou instalações, mas isso não caracterizou ausência de runtime. Os registros privados L07-01-R1/R2 apontaram para um executável absoluto local de Python 3.13.17; o caminho pessoal não é incorporado ao repositório.
- O executável existe, executa e reporta `Python 3.13.17` (`MSC v.1944`, AMD64). Foram importados com êxito `json`, `hashlib`, `pathlib`, `unittest` e `dataclasses`.
- A suíte `unittest` final executou 9 testes: 8 aprovados e 1 pulado. O teste pulado exige privilégio Windows para criar uma ligação simbólica de diretório; a implementação preserva a resolução canônica, mas a evidência prática de redirecionamento permanece `UNVERIFIED` nesta sessão. Foram usadas somente fixtures sintéticas.
- Duas execuções independentes de `toolkit.interfaces.cli demo` foram byte-a-byte equivalentes após normalização da saída. SHA-256 da saída: `65910984699bfe8b5cebaef4f7c8c303add9098bc54bbb9e2174599785c9a8dd`.
- Todos os comandos CLI previstos retornaram êxito: `version`, `modules`, `environment`, `config`, `validate-manifest` (válido) e `integrity`. A fixture inválida foi rejeitada com JSON estruturado e saída `2`.
- A revisão final acrescentou rejeição de entrada relativa e travessia de diretório, auto-dependência/ciclo inicial, hashes não hexadecimais e corrupção divergente de arquivo.
- Nenhuma instalação, alteração de `PATH`, Docker, VM, fonte privada ou serviço foi iniciado nesta retomada.

## Correção R1

O comando `validate-manifest` já recusava a fixture inválida, mas apresentava traceback de Python. A CLI passou a capturar `OSError`, `JSONDecodeError` e `ValueError`, emitir erro JSON sanitizado e retornar `2`. Um sétimo teste confirma esse contrato. Critérios, fixture inválida e resultado esperado não foram reduzidos ou alterados.

## Aceite e limites

Consulte [TK00-ACCEPTANCE-MATRIX.md](TK00-ACCEPTANCE-MATRIX.md). TK-00 fornece a fundação mínima para avaliação de TK-01, mas não implementa Batch Processor, Resource Validator definitivo, limites efetivos, filas, recuperação de lote, processamento incremental, conversão de fontes ou quaisquer módulos TK-01 a TK-13.

## Limites e próxima ação

O próximo passo possível é revisão humana e autorização específica de TK-01. A disponibilidade de contratos não autoriza fontes originais, conversores, containers, VM, PW Reference ou REA.
