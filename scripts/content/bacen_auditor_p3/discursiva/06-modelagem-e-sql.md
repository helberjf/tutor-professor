# 06. Proposta 5: modelagem dimensional e SQL
@ 1 e 3 Bancos de dados, modelagem dimensional, SQL e integração.

## Proposta
Escreva até 30 linhas, à mão, antes de abrir a resposta.

Uma área de supervisão quer analisar reclamações contra instituições financeiras por mês, produto, UF e segmento da instituição. As instituições mudam de segmento ao longo do tempo, e os relatórios antigos devem manter o segmento da época. Cada reclamação tem situação (procedente ou não) e prazo de resposta em dias.

a) Defina o grão e apresente a tabela fato e as dimensões do esquema estrela. (7 pontos)

b) Indique e explique o tratamento de mudança lenta adequado para o segmento. (5 pontos)

c) Escreva uma consulta SQL que mostre, por segmento, em 2026, o total de reclamações e o percentual de procedentes, só para segmentos com mais de 100 reclamações. (8 pontos)

## Resposta modelo
a) O grão é uma linha por reclamação registrada. A tabela FATO_RECLAMACAO tem as chaves sk_data, sk_instituicao, sk_produto e sk_local, e as medidas procedente (1 ou 0) e dias_resposta. As dimensões são DIM_DATA (dia, mês, ano), DIM_INSTITUICAO (CNPJ, nome, segmento, início e fim de vigência), DIM_PRODUTO (nome, categoria) e DIM_LOCAL (UF, região). O fato fica no centro, ligado a cada dimensão em relação de muitos para um.

b) O tratamento é o tipo 2. A cada mudança de segmento, encerra-se a vigência da linha atual e insere-se nova linha da instituição, com nova chave substituta. Cada reclamação aponta para a versão válida na sua data, e o histórico é preservado. O tipo 1, que sobrescreve, mudaria os relatórios antigos.

c) A consulta está na próxima seção. O ano é filtrado no WHERE, antes do agrupamento, e a quantidade, no HAVING, depois dele. A média de uma coluna com 1 e 0 é a proporção de procedentes.

## Consulta e grade
Sugestão de grade, feita para estudo. A banca publica a sua própria.

• a) Grão (2). Fato com chaves e medidas (3). Dimensões (2).
• b) Tipo 2 (2). Nova linha, chave e vigência (2). Motivo (1).
• c) Junções (2). Filtro do ano (1). Agregações (3). Agrupamento e HAVING (2).

```sql
SELECT i.segmento,
  COUNT(*) AS total,
  100.0 * AVG(f.procedente) AS pct
FROM fato_reclamacao f
JOIN dim_instituicao i
  ON i.sk_instituicao = f.sk_instituicao
JOIN dim_data d ON d.sk_data = f.sk_data
WHERE d.ano = 2026
GROUP BY i.segmento
HAVING COUNT(*) > 100;
```

## Questões
Q: Um candidato definiu o grão como “uma linha por instituição e mês”. Para as análises pedidas, o problema é que esse grão
- cria linhas demais, uma para cada reclamação. :: Esse grão é mais resumido.
+ perde o detalhe de produto e UF de cada reclamação. :: Sem eles, não há como analisar por essas dimensões.
- impede o uso de uma dimensão de instituições. :: A instituição faz parte do grão.
- obriga a retirar o segmento da dimensão. :: O segmento pode continuar.
- só funciona em bancos de dados em grafos. :: Não há essa restrição.
E: O grão deve permitir todas as análises pedidas.

Q: Se a condição COUNT(*) > 100 fosse escrita no WHERE, a consulta
- daria o mesmo resultado, com maior velocidade. :: Ela não seria aceita.
- filtraria as reclamações com mais de 100 dias. :: A condição não trata de dias.
- mostraria todos os segmentos, sem filtro algum. :: O banco devolve erro.
- filtraria os anos com mais de 100 registros. :: Não é o efeito.
+ daria erro, pois a agregação ocorre depois do WHERE. :: Filtro de grupo vai no HAVING.
E: WHERE vê linhas. HAVING vê grupos.

Q: Na junção do fato com a dimensão do tipo 2, foi usado o CNPJ em vez da chave substituta. Uma instituição com três versões terá as suas reclamações
- contadas uma única vez, com o segmento atual. :: Cada versão tem o mesmo CNPJ.
- retiradas do resultado, por falta de par. :: Há três pares.
+ contadas três vezes, uma para cada versão. :: A junção casa cada reclamação com as três linhas.
- contadas só no segmento da primeira versão. :: Todas as versões casam.
- somadas às de outras instituições do segmento. :: O CNPJ não se confunde.
E: Tipo 2: junte pela chave substituta.

Q: A coluna procedente é inteira, com 1 e 0. Em bancos que fazem média inteira para colunas inteiras, AVG pode devolver 0. A forma segura é
+ converter para decimal antes de calcular a média. :: Evita a perda da parte fracionária.
- retirar as linhas em que a coluna vale zero. :: O percentual passaria a 100%.
- trocar a média pela soma das linhas com 1. :: Daria a quantidade, e não o percentual.
- usar DISTINCT na coluna antes da média. :: Mudaria a proporção.
- mover o cálculo para a cláusula ORDER BY. :: Não altera o tipo do dado.
E: Exemplo: AVG(CAST(f.procedente AS DECIMAL(5,2))).

Q: O gestor pede o prazo médio de resposta por segmento e quer calculá-lo com a média das médias mensais. O problema é que
- o prazo em dias não aceita o cálculo de média. :: É uma medida numérica.
- a média mensal só existe no esquema floco de neve. :: O esquema não limita o cálculo.
- o prazo deveria ficar na dimensão de datas. :: É medida do fato.
+ meses com poucas reclamações teriam peso igual. :: O correto é somar os dias e dividir pelo total.
- a média das médias é sempre maior que a correta. :: Pode ser maior ou menor.
E: Média se refaz a partir da soma e da contagem.

Q: Para carregar o fato todos os dias sem duplicar reclamações quando a carga é repetida, a resposta mais completa é
- apagar toda a tabela e recarregar dez anos por dia. :: Funciona, mas o custo é desproporcional.
- inserir tudo de novo e retirar os repetidos no painel. :: O erro permanece na base.
- desligar a carga quando houver falha no dia anterior. :: Deixa os dados desatualizados.
- pedir à origem que não envie dados repetidos. :: A repetição é da própria carga.
+ usar MERGE pelo número da reclamação. :: A chave torna a carga idempotente.
E: Chave de negócio mais MERGE: repetir não duplica.

## Flashcards
F: Primeira decisão do modelo dimensional?
V: O grão: o que cada linha do fato representa.
F: Como obter o percentual com uma coluna 1 e 0?
V: Pela média da coluna, convertida para decimal.
F: Junção com dimensão do tipo 2 usa que chave?
V: A substituta.
F: Filtro por COUNT vai onde?
V: No HAVING.
