# 09. Noções de estatística, tabelas e gráficos
@ RLM Noções de estatística: média, moda, mediana e desvio padrão. Compreensão de dados apresentados em gráficos e tabelas.

## Medidas
• Média: soma dividida pela quantidade. Sensível a extremos.
• Mediana: valor central com os dados em ordem. Se a quantidade é par, média dos dois centrais.
• Moda: valor mais frequente. Pode haver mais de uma.
• Desvio padrão: raiz da média dos quadrados dos desvios. Mede o espalhamento.

Somar k a todos: a média aumenta k, e o desvio não muda. Multiplicar todos por k: a média é multiplicada por k, e o desvio, pelo módulo de k.

## Ler gráfico e tabela
• Confira o título, a unidade e a base do percentual.
• Eixo que não começa em zero exagera a diferença.
• Percentuais de grupos diferentes não se somam direto: use a média ponderada.
• Em tabela com total oculto, ache primeiro o que tem só uma lacuna na linha ou na coluna.

## Armadilhas
• Mediana sem colocar em ordem dá valor errado.
• Aumento de 48% para 60% são 12 pontos percentuais, e não 12%.
• Parcela maior não significa quantidade maior: o total pode ter caído.

## Questões
Q: As idades de 5 servidores têm média 40. Entrou um sexto servidor, e a média passou a ser 41. A idade do novo servidor é
- 45. :: Somou 5 à média antiga.
- 42. :: Somou 1 à média nova.
- 47. :: Somou 6 à média nova.
- 41. :: Se tivesse 41 anos, a média seria menor que 41.
+ 46. :: Soma nova: 6 x 41 = 246. Soma antiga: 200. Diferença: 46.
E: Trabalhe com as somas, e não com as médias.

Q: Para os valores 8, 3, 11, 1, 7 e 6, é correto afirmar que
- a média é 7,2. :: Dividiu a soma 36 por 5.
- a mediana é igual à média. :: 6,5 é diferente de 6.
- a moda é 11. :: Nenhum valor se repete, e 11 é o máximo.
+ a mediana é maior que a média. :: Em ordem: 1, 3, 6, 7, 8, 11. Mediana 6,5 e média 6.
- a mediana é 7. :: Pegou só um dos dois valores centrais, 6 e 7.
E: Coloque em ordem antes de achar a mediana.

Q: O tempo médio de resposta de um sistema é 200 ms, com desvio padrão de 30 ms. Uma mudança somou 50 ms a todas as respostas. A nova média e o novo desvio padrão são, respectivamente,
+ 250 ms e 30 ms. :: A soma desloca os valores, mas não muda o espalhamento.
- 200 ms e 80 ms. :: A média é que se desloca.
- 250 ms e 80 ms. :: O desvio não recebe a soma.
- 250 ms e 37,5 ms. :: Aplicou ao desvio a variação relativa da média.
- 200 ms e 30 ms. :: A média muda com a soma.
E: Somar desloca. Multiplicar estica.

Q: Em um setor, 40 servidores têm nota média 7 e, em outro, 10 servidores têm nota média 9. A média dos 50 servidores é
- 8,6. :: Inverteu os pesos dos grupos.
- 7,2. :: Subestimou o peso do segundo grupo.
- 7,8. :: Trocou parte dos pesos.
+ 7,4. :: (40 x 7 + 10 x 9) / 50 = 370 / 50.
- 8,0. :: Fez a média simples das duas médias.
E: Grupos de tamanhos diferentes pedem média ponderada.

Q: Uma tabela mostra os pedidos por canal. Site: 120 em janeiro e 150 em fevereiro. Telefone: 80 em janeiro e 60 em fevereiro. Agência: 50 em janeiro e 40 em fevereiro. De janeiro para fevereiro,
- o total não mudou, e a parcela da agência aumentou. :: A agência passou de 20% para 16%.
- o total diminuiu, e a parcela do telefone diminuiu. :: O total ficou em 250.
+ o total não mudou, e a parcela do site aumentou. :: Os totais são 250 e 250. O site passou de 48% para 60%.
- o total aumentou, e a parcela do site aumentou. :: O total ficou em 250.
- o total não mudou, e a parcela do site não mudou. :: O site passou de 48% para 60%.
E: Calcule o total de cada mês antes de comparar parcelas.

Q: Um gráfico de barras tem eixo vertical que começa em 90. A barra do ano 1 marca 92, e a do ano 2, 96. A segunda barra parece três vezes mais alta que a primeira. O aumento real foi de, aproximadamente,
- 6,7%. :: Usou 6 sobre 90.
- 300%. :: É a razão visual das alturas, lida como aumento.
- 200%. :: É a impressão visual: de 2 para 6 unidades acima do corte.
- 4,0%. :: É a diferença em unidades, e não o aumento relativo.
+ 4,3%. :: 4 / 92 = 0,0435.
E: Ignore a altura da barra e faça a conta com os valores.

Q: Os conjuntos X = {4, 5, 6} e Y = {1, 5, 9} têm a mesma média. Sobre os desvios padrão, é correto afirmar que o de Y é
+ quatro vezes o de X. :: Os desvios de Y são -4, 0 e 4, e os de X, -1, 0 e 1.
- dezesseis vezes o de X. :: Essa é a razão das variâncias.
- igual ao de X. :: Médias iguais não garantem o mesmo espalhamento.
- o dobro do de X. :: Os desvios são 4 vezes maiores, e não 2.
- menor que o de X. :: Y é mais espalhado.
E: Desvios multiplicados por k: o desvio padrão é multiplicado por k, e a variância, por k².

Q: Em uma lista com 9 salários diferentes, o maior foi corrigido de R$ 20 mil para R$ 30 mil. Com a correção, avalie as afirmativas a seguir.\nI. A média aumentou.\nII. A mediana aumentou.\nIII. O desvio padrão aumentou.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: O valor central, o quinto, não mudou.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: A soma cresceu, e o maior valor ficou mais distante dos demais.
- II e III, apenas. :: A II é falsa.
E: A mediana só olha a posição central. A média e o desvio olham todos os valores.

## Flashcards
F: Somar 10 a todos os valores muda o desvio padrão?
V: Não. Só a média aumenta 10.
F: Como juntar médias de grupos diferentes?
V: Média ponderada pelos tamanhos.
F: Qual medida resiste a valores extremos?
V: A mediana.
F: Eixo que não começa em zero causa o quê?
V: Exagera visualmente as diferenças.
