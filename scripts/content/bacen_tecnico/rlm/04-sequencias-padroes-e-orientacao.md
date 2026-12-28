# 04. Sequências, padrões e orientação
@ RLM 4. Raciocínio lógico-quantitativo: sequências lógicas (números, letras, palavras e figuras), padrões, orientação espacial e temporal, problemas com dados, figuras ou palitos.

## Sequências numéricas
Teste, nesta ordem:
1. Diferença constante (soma fixa).
2. Razão constante (multiplicação fixa).
3. Diferenças que formam outro padrão: 2, 5, 10, 17 tem diferenças 3, 5, 7.
4. Duas sequências intercaladas: posições ímpares e pares.
5. Cada termo é a soma dos anteriores.

Termo geral da progressão aritmética: a_n = a_1 + (n − 1) × r.

## Ciclos: letras, palavras e dias
Quando o padrão se repete a cada k termos, divida a posição por k e olhe o resto. Resto zero é o último do ciclo.
Exemplo: na repetição de BANCO, a letra de posição 38 é a do resto 3 (38 = 5 × 7 + 3), ou seja, N.

Dias da semana seguem ciclo de 7. Depois de 100 dias, o resto é 2: avance dois dias.

## Orientação, dados e palitos
• Direita e esquerda mudam se a pessoa está de frente para você.
• Giro horário de 90° partindo do norte aponta para o leste. Depois vêm sul e oeste.
• Em um dado comum, faces opostas somam 7.
• Palitos: uma fila de n quadrados colados usa 3n + 1 palitos. O primeiro gasta 4, e cada novo, 3.

## Contagem de intervalos
De 8 a 20, contando os extremos, há 20 − 8 + 1 = 13 números. Entre 5 postes há 4 vãos. Esquecer o “mais um” é a armadilha preferida.

## Questões
Q: Os malotes de uma agência recebem, em ordem, os números 7, 11, 15, 19 e assim por diante. O 25º malote recebe o número
- 175 :: Multiplicou o primeiro termo pela posição.
- 107 :: Somou 25 vezes o 4, em vez de 24.
- 100 :: Multiplicou 25 por 4 e esqueceu o ponto de partida.
+ 103 :: 7 + 24 × 4 = 103.
- 99 :: Usou 23 passos, em vez de 24.
E: Do primeiro ao n-ésimo termo há n − 1 passos.

Q: A palavra NORTE é escrita repetidas vezes, sem espaço: NORTENORTENORTE… A letra que ocupa a posição 243 é
- letra N :: Seria o resto 1.
- letra E :: Seria o resto 0.
- letra T :: Seria o resto 4.
+ letra R :: 243 dividido por 5 deixa resto 3, e a terceira letra é R.
- letra O :: Seria o resto 2.
E: Divida a posição pelo tamanho do ciclo e use o resto.

Q: Uma manutenção preventiva foi feita em uma quarta-feira. A próxima ocorrerá exatamente 90 dias depois. O dia da semana será
- quarta-feira. :: Só se 90 fosse múltiplo de 7.
- quinta-feira. :: Avançou um dia, e não seis.
- segunda-feira. :: Avançou cinco dias, e não seis.
+ terça-feira. :: 90 = 7 × 12 + 6. Seis dias depois de quarta é terça.
- domingo. :: Avançou quatro dias, e não seis.
E: O resto da divisão por 7 diz quantos dias avançar.

Q: Com palitos iguais, monta-se uma fila de quadrados colados lado a lado: 1 quadrado usa 4 palitos, 2 quadrados usam 7, e 3 usam 10. Com 100 palitos, o maior número de quadrados da fila é
- 30 :: Usa 91 palitos. Ainda cabem mais três quadrados.
- 34 :: Precisaria de 103 palitos.
+ 33 :: 3n + 1 = 100 dá n = 33, sem sobra.
- 32 :: Usa só 97 palitos, e ainda sobram 3 para mais um.
- 25 :: Dividiu 100 por 4, como se os quadrados não dividissem lados.
E: O primeiro quadrado gasta 4, e cada novo gasta 3.

Q: Observe a sequência 3, 4, 6, 9, 13, 18, … O oitavo termo é
- 28 :: Repetiu a diferença 5 duas vezes.
- 25 :: Somou 7 a 18 e parou no sétimo passo errado.
+ 31 :: As diferenças são 1, 2, 3, 4, 5, 6 e 7: 18 + 6 = 24 e 24 + 7 = 31.
- 39 :: É o nono termo.
- 24 :: É o sétimo termo.
E: Quando a diferença muda, procure o padrão das diferenças.

Q: Um vigilante está de frente para o norte. Ele gira 90° no sentido horário, depois 180° e, por fim, 90° no sentido anti-horário. Ao final, está de frente para o
- nordeste. :: Giros de 90° e 180° só levam aos pontos cardeais.
- oeste. :: É a posição depois do segundo giro.
- norte. :: Ignorou o giro de 180°.
- leste. :: É a posição depois do primeiro giro.
+ sul. :: Norte, leste (90° horário), oeste (180°) e sul (90° anti-horário).
E: Faça um giro por vez. De oeste, o anti-horário leva ao sul.

Q: Em uma fila, Rui é o 12º a contar do início e o 17º a contar do fim. O número de pessoas na fila é
- 29 :: Somou sem descontar a contagem dupla de Rui.
- 30 :: Somou um, em vez de subtrair.
- 26 :: Descontou três pessoas a mais.
+ 28 :: 12 + 17 − 1 = 28, porque Rui foi contado duas vezes.
- 27 :: Descontou Rui duas vezes.
E: Quem é contado pelos dois lados precisa ser descontado uma vez.

Q: Três dados comuns estão empilhados sobre uma mesa. A face do topo da pilha mostra 2. Em dados comuns, faces opostas somam 7. A soma das cinco faces horizontais não visíveis, isto é, as que se tocam e a que toca a mesa, é
- 12 :: Deixou um dos três dados fora da soma: 19 − 7.
- 16 :: Descontou 5, a face oposta ao 2, em vez do 2.
+ 19 :: Topo e fundo dos três dados somam 21. Descontado o 2 do topo, restam 19.
- 14 :: Considerou apenas dois dados.
- 21 :: É a soma com o topo incluído.
E: Cada dado soma 7 entre topo e fundo, qualquer que seja a posição.

## Flashcards
F: Termo geral da progressão aritmética?
V: a_n = a_1 + (n − 1) × r.
F: Como achar a posição em um padrão que se repete?
V: Divida pelo tamanho do ciclo e use o resto. Resto zero é o último.
F: Quanto somam as faces opostas de um dado comum?
V: 7.
F: Quantos números há de a até b, com os extremos?
V: b − a + 1.
F: Palitos para n quadrados em fila?
V: 3n + 1.
