# 09. SQL: janelas, objetos e otimização
@ 1 Funções de janela; views, tabelas temporárias, procedimentos e funções; planos de execução e otimização.

## Janela
OVER calcula sem juntar as linhas. PARTITION BY separa grupos. ORDER BY define a ordem.

• ROW_NUMBER: 1, 2, 3, 4. RANK: 1, 2, 2, 4. DENSE_RANK: 1, 2, 2, 3.
• LAG: linha anterior. LEAD: próxima.
• SUM com ORDER BY: acumulado.

Janela não pode ir no WHERE. Calcule em uma CTE e filtre fora.

```sql
SELECT inst, mes, valor,
  valor - LAG(valor) OVER (
    PARTITION BY inst ORDER BY mes) AS dif
FROM saldo;
```

## Objetos
• View: consulta guardada, sem dados. Materializada: guarda o resultado e precisa de atualização.
• Temporária: dura a sessão.
• Procedimento: executado com CALL, pode alterar dados. Função: devolve valor e pode ser usada em consulta.
• Trigger: dispara sozinho em INSERT, UPDATE ou DELETE.

## Otimização
Veja o plano com EXPLAIN. Procure leitura completa de tabela grande e estimativa muito diferente do real (estatística velha).

Função na coluna impede o índice comum: troque YEAR(data) = 2026 por um intervalo de datas. LIKE '%x' também impede. Evite SELECT *.

Junções: nested loop (poucas linhas com índice), hash (grandes, igualdade), merge (ordenadas).

## Questões
Q: As notas são 90, 80, 80 e 70. Em ordem decrescente, a nota 70 recebe de ROW_NUMBER, RANK e DENSE_RANK, respectivamente,
- 4, 3 e 4. :: RANK e DENSE_RANK estão trocados.
- 3, 4 e 3. :: ROW_NUMBER numera todas as linhas.
- 3, 3 e 4. :: Nenhuma das três funções dá esse conjunto.
+ 4, 4 e 3. :: RANK pula a posição depois do empate, e DENSE_RANK não pula.
- 4, 4 e 4. :: DENSE_RANK não deixa buraco na numeração.
E: DENSE é denso: sem buracos.

Q: Para obter a operação mais recente de cada instituição, com todas as colunas, uma solução correta é
- usar DISTINCT na instituição e na data de cada operação. :: Mantém todas as datas distintas.
+ numerar por instituição e data, e filtrar o número 1 fora. :: ROW_NUMBER com PARTITION BY em uma CTE.
- agrupar por instituição e escolher MAX de cada coluna em separado. :: Mistura valores de linhas diferentes.
- filtrar ROW_NUMBER() = 1 direto na cláusula WHERE da consulta. :: Janela não é permitida no WHERE.
- ordenar a tabela por data e usar LIMIT 1 no fim da consulta. :: Devolve uma única linha no total.
E: Particione, numere e filtre na consulta de fora.

Q: A tabela tem índice em data_op. A consulta com WHERE EXTRACT(YEAR FROM data_op) = 2026 lê a tabela toda. A reescrita que permite usar o índice é
- EXTRACT(YEAR FROM data_op) + 0 = 2026. :: Acrescenta outra operação.
- CAST(data_op AS TEXT) LIKE '2026%'. :: Continua aplicando função à coluna.
+ data_op >= '2026-01-01' AND data_op < '2027-01-01'. :: A coluna fica livre, e o índice localiza o intervalo.
- data_op LIKE '%2026%'. :: O padrão começa por curinga.
- EXTRACT(YEAR FROM data_op) IN (2026). :: Mantém a função sobre a coluna.
E: Deixe a coluna sozinha de um lado da comparação.

Q: Um relatório pesado é consultado mil vezes por dia, e os dados mudam uma vez à noite. O objeto mais adequado é a
+ visão materializada, atualizada depois da carga noturna. :: Guarda o resultado e evita o recálculo.
- visão comum, que guarda o resultado em disco a cada consulta. :: A visão comum não guarda dados.
- função, que impede novas leituras até a próxima carga. :: Função não tem esse efeito.
- tabela temporária, compartilhada entre todas as sessões do dia. :: Em regra, dura e é vista só na sessão.
- trigger, que executa a consulta a cada leitura da tabela. :: Trigger dispara em alterações, e não em leitura.
E: Muda pouco e se lê muito: materialize.

Q: No plano de execução, o otimizador estimou 10 linhas para uma etapa que produziu 2 milhões e escolheu nested loop. A primeira ação recomendada é
- acrescentar SELECT * à consulta principal. :: Lê mais dados, sem corrigir a estimativa.
- normalizar mais as tabelas da consulta. :: Aumenta o número de junções.
- trocar a consulta por um trigger de leitura. :: Não existe solução desse tipo para o caso.
- retirar todos os índices das tabelas envolvidas. :: Pode piorar outras etapas.
+ atualizar as estatísticas da tabela. :: Estimativa errada leva à escolha errada de junção.
E: Compare o estimado com o real antes de mudar a consulta.

Q: Considere a expressão\nSUM(valor) OVER (PARTITION BY inst ORDER BY mes)\nEla devolve, em cada linha,
- a diferença entre o valor do mês e o do mês anterior. :: Seria o uso de LAG.
- uma única linha para cada instituição, com o total. :: Seria o efeito do GROUP BY.
- o total acumulado de todas as instituições até o mês. :: PARTITION BY separa as instituições.
+ o total acumulado da instituição até aquele mês. :: A ordem cria uma janela que cresce a cada linha.
- o total geral da instituição, igual em todas as linhas. :: Seria sem o ORDER BY.
E: Com ORDER BY, acumula. Sem ORDER BY, total do grupo.

Q: A cada nova linha em PAGAMENTO, o saldo em CONTA deve ser atualizado, sem ação do usuário ou do programa. O recurso do banco usado para isso é
- a visão, associada à consulta de PAGAMENTO. :: Apenas mostra dados.
- o procedimento, chamado pelo usuário com CALL. :: Exige uma chamada.
+ o trigger, associado ao INSERT em PAGAMENTO. :: Dispara sozinho com o evento.
- o índice, criado na chave de PAGAMENTO. :: Acelera o acesso, sem alterar saldo.
- a CTE, declarada antes do comando SELECT. :: Existe só durante a consulta.
E: Automático no evento: trigger.

Q: Sobre desempenho em SQL, avalie as afirmativas a seguir.\nI. LIKE 'Banco%' pode usar um índice B-tree, e LIKE '%Banco', em regra, não.\nII. A junção hash é indicada para comparações de desigualdade.\nIII. Selecionar só as colunas necessárias pode permitir leitura apenas do índice.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Hash serve à igualdade.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Prefixo conhecido usa a árvore, e o índice pode cobrir a consulta.
- II e III, apenas. :: A II é falsa.
E: Sem o começo do texto, a árvore não sabe por onde entrar.

## Flashcards
F: RANK ou DENSE_RANK?
V: Depois do empate, RANK pula posições. DENSE_RANK não pula.
F: Por que YEAR(data) = 2026 é lento?
V: A função na coluna impede o uso do índice comum.
F: View ou materializada?
V: View recalcula. Materializada guarda e precisa de atualização.
F: LAG e LEAD?
V: Valor da linha anterior e da próxima.
F: Onde filtrar uma função de janela?
V: Em uma consulta externa ou CTE, e não no WHERE.
