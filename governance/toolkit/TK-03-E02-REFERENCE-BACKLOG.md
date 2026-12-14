# Backlog técnico — referências entre equipamentos e addons

**Estado:** `PENDING / NOT_AUTHORIZED_TO_INVESTIGATE`.

## Lacuna

As IRs E01 preservam somente campos estruturais comprovados e referências
opacas aos registros privados. Não existe nelas um offset/campo de template
comprovado que represente uma referência a addon. O resultado `NOT_DECODED`
não expressa ausência de addons, inválido ou não aplicável.

## Evidências existentes reutilizáveis

- LAB-005D confirmou propriedades de instância em memória `CECIvtrEquip` e
  cabeçalho empacotado `raw_id` com ID de 13 bits, contador de 2 bits e flags;
- LAB-005D confirmou listas estáticas 3, 6 e 9, porém E01 só expôs os campos
  cuja posição estrutural foi comprovada;
- TK-04 preserva registros completos opacos de cada categoria, com hash,
  lista, índice, offset e referência privada;
- TK-03-E02 fornece catálogo estrutural de 1.649 addons, sem efeito semântico.

## Perguntas futuras

1. quais offsets dos templates de arma, armadura e acessório representam
   referências a addon, se houver;
2. se os layouts diferem entre categorias ou entre template estático e
   instância serializada;
3. se a representação é ID direto, cabeçalho empacotado, lista variável ou
   configuração probabilística;
4. qual evidência permite ligar uma referência a um destino único sem usar
   coincidência numérica;
5. quando a autoridade do servidor impede concluir efeito, geração ou ordem de
   aplicação mesmo após resolver uma referência.

## Dependências e autorização mínima

Uma investigação futura exigirá autorização explícita para ler apenas as
regiões privadas necessárias das listas 3/6/9, registros técnicos estáticos e,
se aplicável, binários/dados adicionais. Não basta a autorização E02. Deve
reutilizar o extrator TK-04, os parsers históricos LAB-005C/005D e checkpoints
E01/E02, mas não pode inferir offsets por padrão ou abrir fontes externas sem
nova autorização.

## Critérios de aceite futuros

- campo de origem, representação e limites comprovados por evidência;
- relação preserva categoria, equipamento, offset, valor bruto e destino;
- estados `RESOLVED`, `UNRESOLVED`, `AMBIGUOUS`, `INVALID` e `NOT_DECODED`
  usados sem promoção de efeito funcional;
- V03 somente passa para referências verificáveis; V04 continua separado;
- qualquer teste dinâmico ou material de servidor requer autorização própria.
