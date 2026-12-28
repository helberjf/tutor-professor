# 08. SQL: comandos, junções e agregação
@ 1 SQL: DDL, DML, DQL e DCL; seleção, filtragem, agregação, junções, subconsultas, CTEs, operações de conjunto e funções.

## Famílias
• DDL: CREATE, ALTER, DROP, TRUNCATE. DML: INSERT, UPDATE, DELETE. DQL: SELECT. DCL: GRANT, REVOKE. Transação: COMMIT, ROLLBACK.

Ordem lógica: FROM, WHERE, GROUP BY, HAVING, SELECT, ORDER BY. WHERE filtra linhas. HAVING filtra grupos.

## Nulos
NULL não é igual a nada: use IS NULL. COUNT(*) conta linhas. COUNT(coluna) ignora nulos. AVG também ignora.

Se a lista de um NOT IN tiver NULL, o resultado vem vazio. Use NOT EXISTS.

## Junções e conjuntos
• INNER: só os pares. LEFT: tudo da esquerda. FULL: tudo dos dois lados.
• Filtro da tabela da direita no WHERE transforma LEFT em INNER. Coloque-o no ON.
• UNION remove repetidos. UNION ALL mantém. INTERSECT: comuns. EXCEPT: diferença.

CTE dá nome a uma consulta:

```sql
WITH tot AS (
  SELECT inst, SUM(valor) AS v
  FROM op GROUP BY inst)
SELECT inst FROM tot WHERE v > 100;
```

## Questões
Q: A tabela INST tem 3 linhas (1, 2, 3). A tabela OP tem 3 linhas, com inst 1, 1 e 2. O número de linhas de\nSELECT * FROM INST i LEFT JOIN OP o ON o.inst = i.id\né
- 9. :: Seria o produto cartesiano.
- 6. :: Somou as linhas das duas tabelas.
+ 4. :: Instituição 1 aparece duas vezes, 2 aparece uma, e 3 aparece com nulos.
- 3. :: Seria o resultado do INNER JOIN.
- 2. :: Contou só as instituições com operação.
E: LEFT preserva quem não tem par, e repete quem tem vários.

Q: A tabela T tem a coluna x com os valores 10, 20, NULL e 30. O resultado de\nSELECT COUNT(*), COUNT(x), AVG(x) FROM T\né
- 4, 4 e 15. :: Tratou o nulo como zero.
- 4, 3 e 15. :: AVG ignora o nulo no divisor.
- 3, 3 e 20. :: COUNT(*) conta também a linha com nulo.
+ 4, 3 e 20. :: A média usa só os três valores não nulos.
- 3, 4 e 20. :: As contagens estão trocadas.
E: NULL não é zero.

Q: Deseja-se listar as instituições com mais de 100 operações em 2026. A combinação correta de filtros é
- ORDER BY para o ano e HAVING para COUNT(*) > 100. :: ORDER BY ordena, e não filtra.
- HAVING para o ano e WHERE para COUNT(*) > 100. :: WHERE não aceita função de agregação.
- WHERE para o ano e WHERE para COUNT(*) > 100. :: A contagem só existe depois do agrupamento.
- GROUP BY para o ano e ORDER BY para COUNT(*) > 100. :: ORDER BY não elimina grupos.
+ WHERE para o ano e HAVING para COUNT(*) > 100. :: O ano filtra linhas, e a contagem filtra grupos.
E: Linha: WHERE. Grupo: HAVING.

Q: Considere:\nSELECT i.id, o.valor FROM INST i LEFT JOIN OP o ON o.inst = i.id WHERE o.ano = 2026\nO analista queria manter as instituições sem operação em 2026, mas elas não aparecem. A correção é
- acrescentar ORDER BY pela coluna do ano. :: Só muda a ordem.
+ mover o filtro do ano para a cláusula ON. :: O WHERE elimina as linhas em que o.ano é nulo.
- trocar o LEFT JOIN por um INNER JOIN. :: O INNER também eliminaria essas instituições.
- trocar a cláusula WHERE por HAVING. :: Não há agrupamento, e o filtro continuaria.
- acrescentar DISTINCT à lista de colunas. :: Remove repetidas, sem recuperar as ausentes.
E: Condição da tabela opcional fica no ON.

Q: A consulta\nSELECT id FROM INST WHERE id NOT IN (SELECT inst FROM OP)\nnão devolve linhas, embora existam instituições sem operação. A causa provável é que
+ a subconsulta devolve algum nulo. :: Comparar com NULL dá desconhecido, e nenhuma linha passa.
- a tabela INST não tem chave primária. :: A chave não muda a lógica da consulta.
- o NOT IN só pode ser usado com textos. :: Funciona com qualquer tipo comparável.
- o comando exige GROUP BY na subconsulta. :: Não há agregação.
- a subconsulta devolve valores repetidos. :: Repetição não altera o NOT IN.
E: Prefira NOT EXISTS, que não sofre com nulos.

Q: Duas consultas devolvem listas de CNPJ, com 100 e 80 linhas, sem repetição dentro de cada uma. Há 30 CNPJ comuns. UNION e UNION ALL devolvem, respectivamente,
- 70 e 180 linhas. :: 70 seria o resultado do EXCEPT.
- 180 e 150 linhas. :: Os operadores estão trocados.
+ 150 e 180 linhas. :: UNION remove as 30 repetições.
- 30 e 180 linhas. :: 30 seria o resultado do INTERSECT.
- 150 e 210 linhas. :: UNION ALL só empilha: 100 + 80.
E: ALL mantém tudo e evita o custo de remover repetidos.

Q: Um programador recebeu, por engano, permissão para alterar a tabela TARIFA. O comando para retirar só essa permissão é
- DROP TABLE TARIFA CASCADE. :: Exclui a tabela.
- GRANT SELECT ON TARIFA TO prog. :: Concede leitura e não retira nada.
- DELETE UPDATE FROM TARIFA. :: DELETE remove linhas, e a sintaxe não existe.
- ROLLBACK UPDATE ON TARIFA. :: ROLLBACK desfaz transação, e não permissão.
+ REVOKE UPDATE ON TARIFA FROM prog. :: Retira o privilégio concedido.
E: GRANT dá, REVOKE tira.

Q: Sobre comandos SQL, avalie as afirmativas a seguir.\nI. DELETE sem WHERE remove todas as linhas, mas mantém a tabela.\nII. ALTER TABLE é um comando da família DML.\nIII. EXISTS verifica se a subconsulta devolve ao menos uma linha.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: ALTER TABLE é DDL.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: A estrutura permanece, e EXISTS testa existência.
- II e III, apenas. :: A II é falsa.
E: DDL mexe na estrutura. DML mexe nos dados.

## Flashcards
F: WHERE ou HAVING?
V: WHERE filtra linhas antes do grupo. HAVING filtra grupos.
F: COUNT(*) ou COUNT(coluna)?
V: Todas as linhas; só as não nulas.
F: Por que NOT IN pode vir vazio?
V: Porque a lista tem NULL. Use NOT EXISTS.
F: UNION ou UNION ALL?
V: UNION remove repetidos. ALL mantém.
F: DDL, DML e DCL?
V: Estrutura; dados; permissões.
