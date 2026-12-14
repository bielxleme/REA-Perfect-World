# TK-03 — Preparação do Data Converter

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

Esta preparação é documental. Não lê nem processa fontes não sintéticas, não cria conversor e não muda as classificações investigativas existentes.

## Papel e ordem recomendada

TK-03 converterá representações intermediárias já autorizadas para contratos especializados versionados. Ele poderá consumir IRs investigativas antes de TK-04 somente com autorização específica de fonte, procedência completa, classificação preservada e validação TK-02 aplicável. Não extrai archives nem substitui o futuro PW Reference por adaptações do REA.

1. Definir fonte autorizada e fixture representativa por conjunto.
2. Fixar schema especializado, ID original, campos desconhecidos, referências e classificação.
3. Implementar conversão incremental determinística para um conjunto de dados estruturados autorizado.
4. Executar TK-02 por categoria e preservar divergências/limitações.
5. Somente depois avaliar os demais conjuntos independentes.

## Categorias e evidência conhecida (somente referência documental)

| Conjunto | Estado investigativo herdado | Condição para TK-03 |
|---|---|---|
| `elements.data` | IR parcial; 119 listas e 23.429 registros historicamente catalogados | schema/campos e fonte específica autorizados |
| `tasks.data` | IR parcial; 7.992 nós catalogados | hierarquia, diálogos e referências preservados |
| `gshop.data` | IR parcial; 64 itens e 8 categorias catalogados | consumo/formato e relações revalidados |
| `npcgen.data` | fonte histórica recuperada privadamente; IR parcial | autorização de uso e estrutura comprovada |
| `aipolicy.data` | IR parcial; 293 políticas catalogadas | condições/ações não interpretadas permanecem desconhecidas |
| Configurações complementares | heterogêneas/variáveis | fonte, contrato e prioridade aprovados |

As contagens não representam compreensão semântica integral e não autorizam acesso aos materiais privados.

## Contratos e segurança

TK-03 deverá usar contratos TK-00, execução TK-01 e política TK-02; preservar SHA-256, ID original, dependências, campos/conteúdos desconhecidos, evidencia histórica, limitações, versão de schema/configuração e resultado de validação. Cache deve ser invalidado por fonte, conversor, contrato/schema, configuração, dependências, política e referência aplicável.

São proibidos nesta preparação: bancos reais, credenciais, dados de usuários, binários, VMDKs, logs/caches privados e qualquer fonte não sintética. PW Reference e adaptações futuras do REA devem permanecer universos documentais separados.

## Decisões humanas pendentes

1. Autorizar, por conjunto, a fonte privada não sintética e o workspace isolado de processamento.
2. Escolher o primeiro conjunto e o contrato especializado de saída.
3. Definir limiares/aceite por categoria para V04–V09 quando houver evidência suficiente.
4. Aprovar qualquer transformação que não preserve literalmente campo desconhecido, ID ou relacionamento.

## Prontidão

Os contratos, Batch Processor e Resource Validator sintético estão disponíveis. A implementação permanece bloqueada até autorização específica de fontes e escopo; essa autorização não é inferida deste plano.
