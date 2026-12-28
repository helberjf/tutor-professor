# 05. Análise combinatória
@ RLM 5. Análise combinatória: princípios de contagem, permutações, arranjos, combinações.

## Princípio multiplicativo
Etapas que acontecem juntas se multiplicam. Casos que se excluem se somam.
Exemplo: 4 camisas e 3 calças dão 12 trajes. Ir de um dos 5 ônibus ou de um dos 2 trens dá 7 escolhas.

Comece pela etapa com restrição. Em senha que não começa por zero, o primeiro dígito tem 9 opções.

## Permutação, arranjo e combinação
• Permutação: ordenar todos os n elementos. n! = n × (n − 1) × … × 1.
• Com repetição: divida pelos fatoriais dos repetidos. ANA tem 3!/2! = 3 anagramas.
• Arranjo: escolher p entre n quando a ordem importa. n!/(n − p)!
• Combinação: escolher p entre n quando a ordem não importa. n!/[p! (n − p)!]

A pergunta que decide: trocar a ordem gera outro resultado? Presidente e vice, sim. Comissão de iguais, não.

## “Pelo menos um” e elementos juntos
• Pelo menos um = total − nenhum.
• Pessoas que devem ficar juntas viram um bloco. Permute os blocos e, depois, as pessoas dentro dele.
• Pessoas que não podem ficar juntas: total − juntas.

## Questões
Q: Um setor com 8 servidores formará uma comissão de 3 membros, sem funções distintas. O número de comissões possíveis é
- 512 :: Calculou 8 elevado a 3, com repetição de pessoas.
- 24 :: Multiplicou 8 por 3.
- 112 :: Dividiu 336 por 3, e não por 3!.
- 336 :: É o arranjo, que trataria a ordem como importante.
+ 56 :: Combinação de 8, 3 a 3: 336 ÷ 6 = 56.
E: Sem funções distintas, a ordem não importa.

Q: Entre os mesmos 8 servidores de um setor, serão escolhidos um presidente, um relator e um secretário, pessoas diferentes. O número de escolhas possíveis é
- 56 :: É a combinação, que ignora as funções.
- 21 :: Somou 8 + 7 + 6.
- 512 :: Permite a mesma pessoa em mais de uma função.
- 168 :: Dividiu por 2 sem motivo.
+ 336 :: 8 × 7 × 6 = 336, pois as funções são distintas.
E: Com funções distintas, trocar as pessoas de lugar muda o resultado.

Q: Uma senha tem 4 algarismos distintos e não pode começar por zero. O número de senhas possíveis é
- 3.024 :: 9 × 8 × 7 × 6 exclui o zero de todas as posições.
+ 4.536 :: 9 × 9 × 8 × 7 = 4.536. O zero volta a ser opção na segunda posição.
- 5.040 :: 10 × 9 × 8 × 7 inclui as que começam por zero.
- 9.000 :: Permite algarismos repetidos.
- 6.561 :: Calculou 9 elevado a 4.
E: Comece pela posição com restrição.

Q: De um grupo com 5 homens e 4 mulheres, será formada uma equipe de 3 pessoas com pelo menos uma mulher. O número de equipes possíveis é
- 84 :: É o total, que inclui as equipes sem mulher.
- 10 :: É o número de equipes só de homens.
- 80 :: Descontou as 4 equipes só de mulheres.
+ 74 :: Total 84, menos 10 equipes só de homens.
- 40 :: Contou só as equipes com exatamente uma mulher.
E: Pelo menos um = total menos nenhum.

Q: Seis servidores ficarão em fila para uma foto. Lia e Beto exigem ficar um ao lado do outro. O número de filas possíveis é
- 720 :: É o total sem a exigência.
- 480 :: É o número de filas em que eles não ficam juntos.
- 48 :: Usou 4! × 2!, com um elemento a menos.
+ 240 :: O par vira um bloco: 5! × 2! = 240.
- 120 :: Esqueceu que Lia e Beto podem trocar de lugar no bloco.
E: Juntos formam um bloco, com ordem interna.

Q: O número de anagramas da palavra BANCADA é
- 5.040 :: Tratou como diferentes as letras que se repetem.
+ 840 :: São 7 letras com 3 letras A: 5.040 ÷ 6 = 840.
- 2.520 :: Dividiu por 2!, como se a letra aparecesse só duas vezes.
- 1.680 :: Dividiu por 3, e não por 3!.
- 210 :: Dividiu por 4!, como se uma letra aparecesse quatro vezes.
E: Divida pelo fatorial do número de letras repetidas.

Q: Um código de localização no almoxarifado tem uma letra entre 5 possíveis, seguida de dois algarismos, que podem se repetir, sendo o último par. O número de códigos é
- 225 :: Proibiu a repetição e contou 5 × 9 × 5.
- 20 :: Somou 5 + 10 + 5.
+ 250 :: 5 × 10 × 5 = 250.
- 500 :: Esqueceu a exigência de o último ser par.
- 200 :: Considerou só 4 algarismos pares e esqueceu o zero.
E: Etapas sucessivas se multiplicam. Zero é par.

## Flashcards
F: Arranjo ou combinação: qual pergunta decide?
V: Trocar a ordem gera outro resultado? Se sim, arranjo. Se não, combinação.
F: Combinação de n, p a p?
V: n! ÷ [p! × (n − p)!].
F: Como contar “pelo menos um”?
V: Total menos nenhum.
F: Como contar anagramas com letras repetidas?
V: n! dividido pelos fatoriais das repetições.
F: Como contar filas com duas pessoas juntas?
V: Trate o par como um bloco e multiplique por 2!.
