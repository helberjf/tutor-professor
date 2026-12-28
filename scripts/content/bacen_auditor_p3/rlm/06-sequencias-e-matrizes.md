# 06. Sequências, padrões e matrizes
@ RLM Raciocínio sequencial, orientação espacial, formação de conceitos. Problemas aritméticos, geométricos e matriciais.

## Sequências
• Aritmética (PA): soma fixa. Termo n: a1 + (n - 1) r. Soma: (primeiro + último) x n / 2.
• Geométrica (PG): multiplicação fixa. Termo n: a1 x q elevado a (n - 1).
• Diferenças que crescem: olhe a sequência das diferenças.
• Periódica: divida a posição pelo tamanho do ciclo. O resto indica o termo. Resto zero é o último do ciclo.

Duas sequências podem estar intercaladas: separe as posições ímpares e as pares.

## Matrizes e tabelas
Elemento da linha i e coluna j: a(i, j). Primeiro a linha, depois a coluna.

Produto de matrizes: linha por coluna. A (m x n) vezes B (n x p) resulta m x p.

Em quadros numéricos, teste somas e produtos por linha, por coluna e com os vizinhos.

## Espaço
Em giros, some os ângulos e retire voltas de 360 graus. Em cubos empilhados, conte por camada, incluindo os escondidos.

## Questões
Q: Na sequência 3, 7, 13, 21, 31, ..., o próximo termo é
- 41. :: Repetiu a última diferença, 10.
- 42. :: Somou 11, fora do padrão das diferenças.
+ 43. :: As diferenças são 4, 6, 8, 10 e 12: 31 + 12 = 43.
- 45. :: Somou 14, pulando uma diferença.
- 47. :: Somou 16, fora do padrão.
E: Se as diferenças não são iguais, estude as diferenças.

Q: As etiquetas de uma fila de lotes repetem, nesta ordem, as cores branca, azul, cinza, verde e preta, e depois recomeçam. A etiqueta na posição 2.028 é
- verde. :: É a quarta cor, do resto 4.
- azul. :: É a segunda cor, do resto 2.
+ cinza. :: 2.028 dividido por 5 deixa resto 3: terceira cor do ciclo.
- preta. :: É a quinta cor, do resto zero.
- branca. :: É a primeira cor, do resto 1.
E: O resto da divisão pelo tamanho do ciclo dá a posição.

Q: Um sistema recebeu 120 pedidos no primeiro dia e, a cada dia, 15 a mais do que no dia anterior. O total de pedidos recebidos nos 10 primeiros dias foi
+ 1.875. :: Décimo dia: 120 + 9 x 15 = 255. Soma: (120 + 255) x 10 / 2 = 1.875.
- 1.200. :: Desconsiderou o aumento diário.
- 255. :: É o número de pedidos do décimo dia.
- 1.350. :: Somou o aumento uma única vez por dia: 10 x 135.
- 1.950. :: Usou 270 no décimo dia, somando 10 vezes em vez de 9.
E: Do primeiro ao décimo dia há 9 aumentos.

Q: Na sequência 2, 5, 4, 10, 8, 15, 16, 20, ..., o décimo termo é
- 30. :: É o décimo segundo termo.
- 32. :: É o nono termo, das posições ímpares.
- 24. :: Somou 4 ao último termo, sem separar as sequências.
+ 25. :: Nas posições pares: 5, 10, 15, 20, 25. A décima posição é a quinta par.
- 64. :: É o décimo primeiro termo.
E: Se a sequência sobe e desce, separe posições ímpares e pares.

Q: A matriz A, de 3 linhas e 3 colunas, é definida por a(i, j) = 2i - j. A soma dos elementos da segunda linha é
- 9. :: Não corresponde a nenhuma linha.
- 3. :: É só o primeiro elemento da linha.
+ 6. :: Com i = 2: 4 - 1 = 3, 4 - 2 = 2 e 4 - 3 = 1. A soma é 6.
- 12. :: É a soma da terceira linha: 5, 4 e 3.
- 0. :: É a soma da primeira linha: 1, 0 e -1.
E: Fixe i e varie j de 1 a 3.

Q: As quantidades de relatórios por agência estão na matriz Q, de 4 agências por 3 tipos. O tempo de cada tipo está na matriz T, de 3 linhas por 1 coluna. O produto Q x T é uma matriz
- de 4 linhas por 3 colunas, com o tempo de cada tipo por agência. :: O produto soma os tipos.
+ de 4 linhas por 1 coluna, com o tempo total de cada agência. :: Soma, em cada linha, quantidade vezes tempo de cada tipo.
- de 1 linha por 4 colunas, com o tempo total de cada agência. :: A disposição está invertida.
- que não existe, pois as matrizes têm tamanhos diferentes. :: Basta que as colunas da primeira igualem as linhas da segunda.
- de 3 linhas por 1 coluna, com o tempo total de cada tipo. :: O número de linhas vem da primeira matriz.
E: (4 x 3) por (3 x 1): o 3 do meio some, e fica 4 x 1.

Q: Um robô de depósito está voltado para o norte. Ele gira 90 graus para a direita, depois 180 graus e, por fim, 90 graus para a direita. No final, ele está voltado para o
- oeste. :: É a direção depois do segundo giro.
- sudeste. :: Não há giro de 135 graus.
- leste. :: Seria um giro total de 90 graus para a direita.
- sul. :: Seria um giro total de 180 graus.
+ norte. :: O total é 360 graus, uma volta completa.
E: Some os giros e desconte as voltas completas.

Q: Uma pilha tem a forma de escada com 5 degraus. O degrau de cima tem 1 cubo, o seguinte tem 2, e assim por diante, até 5 na base. Para que a escada tenha 12 degraus com o mesmo padrão, o número de cubos que faltam é
+ 63. :: Doze degraus: 12 x 13 / 2 = 78. Cinco degraus: 15. Faltam 63.
- 78. :: É o total da escada maior, sem descontar os cubos existentes.
- 84. :: Usou 12 x 14 / 2.
- 68. :: Soma de 5 a 12, contando de novo o quinto degrau.
- 57. :: Soma só de 7 a 12.
E: Soma de 1 a n: n(n + 1) / 2.

## Flashcards
F: Termo n de uma PA?
V: a1 + (n - 1) r.
F: Soma de 1 a n?
V: n(n + 1) / 2.
F: Como achar o termo de uma sequência periódica?
V: Resto da divisão da posição pelo tamanho do ciclo. Resto zero é o último.
F: Tamanho do produto de matrizes?
V: (m x n) por (n x p) resulta em m x p.
