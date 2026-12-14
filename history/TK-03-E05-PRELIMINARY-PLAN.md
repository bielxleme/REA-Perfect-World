# TK-03-E05 — Plano preliminar: lojas

**Estado:** `PLANNED / NOT_AUTHORIZED_TO_IMPLEMENT`.

Baseado somente em registros técnicos: `gshop.data` foi catalogado
historicamente com 64 registros individuais e oito categorias. A fonte não foi
aberta. Uma autorização futura deverá fixar arquivo, hash, caminho, versão,
estruturas, destino privado e finalidade. O contrato deverá preservar categoria,
ordem, slots, IDs de produto, preço, moeda, quantidade, condições e bytes
opacos apenas se os offsets forem comprovados. Igualdade numérica de ID não
autoriza resolver produto, NPC, moeda ou item.

Dependências previstas: itens somente para destinos comprovados; estruturas de
NPC sob autorização própria; preço, estoque, regra de servidor e economia
dependem de evidência independente. Separar lojas NPC de lojas pessoais,
leilões e outras modalidades. Antes de extrair: schemas, fixtures sintéticas,
allow-list e testes de limites/truncamento. Este plano não autoriza abrir
`gshop.data`, extrair lojas ou implementar E05.
