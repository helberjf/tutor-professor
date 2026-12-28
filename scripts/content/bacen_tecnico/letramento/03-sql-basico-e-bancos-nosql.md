# 03. SQL básico e bancos NoSQL
@ Letramento 1.5, 1.6 e 1.8. Operações de inclusão, consulta, atualização e exclusão; comandos básicos de SQL; diferenças entre bancos relacionais e não relacionais (NoSQL).

## As quatro operações
• Incluir: INSERT INTO setor (cod, nome) VALUES (5, 'Protocolo');
• Consultar: SELECT nome FROM setor;
• Atualizar: UPDATE setor SET nome = 'Arquivo' WHERE cod = 5;
• Excluir: DELETE FROM setor WHERE cod = 5;

UPDATE e DELETE sem WHERE atingem todas as linhas. É a pegadinha mais cobrada.

## Consulta passo a passo
SELECT diz quais colunas. FROM, de qual tabela. WHERE filtra linhas. GROUP BY agrupa. HAVING filtra grupos. ORDER BY ordena, em ordem crescente, salvo DESC.
```
SELECT setor, COUNT(*) AS qtd
FROM bem
WHERE situacao = 'ativo'
GROUP BY setor
HAVING COUNT(*) > 10
ORDER BY qtd DESC;
```

## Detalhes que decidem
• Vazio (NULL) não se compara com o sinal de igual. Use IS NULL.
• LIKE 'Mar%' acha o que começa por Mar. O sinal % vale por qualquer sequência.
• AND é avaliado antes de OR. Use parênteses.
• INNER JOIN traz só o que tem par nas duas tabelas. LEFT JOIN traz tudo da tabela da esquerda.
• DELETE apaga linhas. DROP TABLE apaga a própria tabela.

## Relacional e NoSQL
Relacional: tabelas, esquema definido, SQL e transações com garantia forte. Bom para folha e contabilidade.
NoSQL: esquema flexível e facilidade para distribuir em muitas máquinas. Tipos: documento, chave-valor, colunas e grafo. Bom para grande volume, dados variados e muitas leituras.

NoSQL não quer dizer sem estrutura nem sem segurança. Os dois tipos podem conviver no mesmo órgão.

## Questões
Q: Um técnico quer trocar para “inativo” a situação do bem de código 310 e executa: UPDATE bem SET situacao = 'inativo'; O resultado será
+ a mudança da situação de todos os bens. :: Sem WHERE, o comando atinge todas as linhas.
- a mudança apenas da primeira linha da tabela. :: O comando não para na primeira linha.
- a inclusão de um novo bem inativo. :: Quem inclui é INSERT.
- um erro, pois UPDATE exige WHERE. :: O WHERE é opcional, e por isso o risco.
- a mudança da situação apenas do bem 310. :: O código 310 não aparece no comando.
E: Em UPDATE e DELETE, o WHERE define o alcance.

Q: Considere a tabela NOTA (numero, setor, valor). Para listar os setores cuja soma dos valores passa de 1.000, o comando correto é
- SELECT setor FROM nota WHERE SUM(valor) > 1000 GROUP BY setor; :: WHERE filtra linhas e não aceita a soma do grupo.
+ SELECT setor FROM nota GROUP BY setor HAVING SUM(valor) > 1000; :: HAVING filtra o resultado do agrupamento.
- SELECT setor FROM nota WHERE valor > 1000; :: Traz setores com alguma nota acima de 1.000, e não a soma.
- SELECT setor FROM nota ORDER BY SUM(valor) > 1000; :: ORDER BY ordena, e não filtra.
- SELECT SUM(valor) FROM nota HAVING setor > 1000; :: Não agrupa por setor e compara o campo errado.
E: WHERE filtra linhas antes. HAVING filtra grupos depois.

Q: A tabela CONTATO tem 100 linhas. Em 20, a coluna email está vazia (NULL). A consulta SELECT nome FROM contato WHERE email = NULL; retorna
- 80 linhas, as que têm e-mail preenchido. :: Seria o resultado de WHERE email IS NOT NULL.
+ nenhuma linha, pois NULL não se compara com o sinal de igual. :: O correto é IS NULL.
- 20 linhas, com o nome também vazio. :: A coluna nome não é alterada pela consulta.
- 100 linhas, pois a condição é ignorada. :: A condição é avaliada e não é verdadeira em nenhuma linha.
- 20 linhas, as que estão com o e-mail vazio. :: Seria o resultado de WHERE email IS NULL.
E: NULL é ausência de valor. Teste com IS NULL.

Q: Relacione cada necessidade ao comando SQL adequado: cadastrar um visitante; corrigir o telefone dele; retirar o registro dele; ver a lista de visitantes. Os comandos são, respectivamente,
- INSERT, UPDATE, DROP e SELECT. :: DROP apaga a tabela inteira, e não um registro.
- INSERT, SELECT, DELETE e UPDATE. :: Inverte atualização e consulta.
+ INSERT, UPDATE, DELETE e SELECT. :: Incluir, atualizar, excluir e consultar.
- UPDATE, INSERT, DELETE e SELECT. :: Inverte inclusão e atualização.
- CREATE, UPDATE, DELETE e SELECT. :: CREATE cria tabelas, e não registros.
E: Operações com registros: INSERT, SELECT, UPDATE e DELETE.

Q: Há 5 setores cadastrados, e um deles ainda não tem servidores. Um relatório deve mostrar todos os setores, inclusive esse. Na consulta que parte da tabela SETOR e a liga à tabela SERVIDOR, deve-se usar
- DELETE com LEFT JOIN, para limpar os setores vazios. :: O pedido é listar, e não apagar.
- INNER JOIN, com ORDER BY no nome do setor. :: A ordem não recupera o setor que ficou de fora.
- WHERE com o código do setor igual a NULL. :: A comparação com igual não funciona e não resolve a junção.
+ LEFT JOIN, que mantém os setores sem servidor. :: Traz todas as linhas da tabela da esquerda, SETOR.
- INNER JOIN, que mantém todos os registros das duas tabelas. :: Ele só traz os que têm par.
E: LEFT JOIN preserva a tabela da esquerda.

Q: Um órgão vai guardar registros de sensores de várias marcas, cada uma com campos diferentes, em volume muito alto, com crescimento em vários servidores. Já a folha de pagamento exige transações com consistência rigorosa. A combinação mais adequada é
- planilhas para os dois, pois dispensam SGBD. :: Não atendem volume, acesso simultâneo nem controle.
- relacional para os dois, pois NoSQL não guarda dados estruturados. :: NoSQL guarda dados com estrutura flexível.
+ NoSQL para os sensores e relacional para a folha. :: Esquema flexível e distribuição em um caso, e garantia de transações no outro.
- relacional para os sensores e NoSQL para a folha. :: Inverte os pontos fortes de cada tipo.
- NoSQL para os dois, pois substitui o relacional. :: NoSQL não veio substituir o relacional em todos os usos.
E: Escolha pelo tipo de dado, volume e exigência de consistência.

Q: Observe a condição: WHERE setor = 'Compras' OR setor = 'Arquivo' AND ano = 2026. Serão retornadas as linhas
- de Compras de 2026 e as de Arquivo de qualquer ano. :: O ano está ligado a Arquivo, e não a Compras.
- que sejam de Compras e de Arquivo ao mesmo tempo. :: O OR não exige as duas condições.
- de Compras e de Arquivo, só de 2026. :: Exigiria parênteses em torno do OR.
- de todos os setores, só de 2026. :: Os setores continuam filtrados.
+ de Compras de qualquer ano e as de Arquivo de 2026. :: AND é avaliado antes de OR.
E: Sem parênteses, AND vem antes de OR.

## Flashcards
F: O que acontece com UPDATE sem WHERE?
V: Todas as linhas são alteradas.
F: WHERE ou HAVING?
V: WHERE filtra linhas. HAVING filtra grupos.
F: Como testar valor vazio em SQL?
V: Com IS NULL.
F: DELETE ou DROP?
V: DELETE apaga linhas. DROP apaga a tabela.
F: Cite quatro tipos de banco NoSQL.
V: Documento, chave-valor, colunas e grafo.
