# 07. Contagem e noções de probabilidade
@ RLM Problemas de contagem e noções de probabilidade.

## Contar
• Princípio multiplicativo: multiplique as opções de cada etapa.
• Ordem importa: arranjo ou permutação.
• Ordem não importa: combinação. C(n, k) = n! / (k! (n - k)!).
• Anagramas com letras repetidas: divida pelo fatorial de cada repetição.
• Pelo menos um: total menos nenhum.

Pergunta que decide: trocar a ordem gera um caso novo? Comissão, não. Presidente e vice, sim.

## Probabilidade
P = casos favoráveis / casos possíveis, se todos forem igualmente prováveis.
• E, em sequência: multiplique. Sem reposição, atualize os números.
• Ou: some e desconte a parte comum.
• Condicional: reduza o universo ao que já se sabe.

## Armadilhas
• “Exatamente um” não é “pelo menos um”.
• Eventos independentes não são o mesmo que eventos que não podem ocorrer juntos.
• Casos possíveis só valem como denominador se tiverem a mesma chance.
• Em dois caminhos (urna 1 ou urna 2), multiplique em cada um e some no fim.

## Questões
Q: De um grupo de 5 auditores e 4 analistas, será formada uma comissão com 2 auditores e 2 analistas. O número de comissões possíveis é
- 16. :: Somou 10 e 6 em vez de multiplicar.
+ 60. :: C(5, 2) x C(4, 2) = 10 x 6.
- 126. :: É C(9, 4), sem exigir 2 de cada cargo.
- 120. :: Contou cada comissão duas vezes.
- 240. :: Considerou a ordem de escolha.
E: Escolha cada grupo com combinação e multiplique.

Q: Em um setor com 8 servidores, serão escolhidos um coordenador e um substituto, que não podem ser a mesma pessoa. O número de escolhas possíveis é
- 64. :: Permite a mesma pessoa nas duas funções.
- 16. :: Multiplicou 8 por 2.
+ 56. :: 8 x 7, pois a troca de funções gera nova escolha.
- 28. :: É a combinação, que ignora a ordem.
- 15. :: Somou 8 e 7.
E: Funções diferentes: a ordem importa.

Q: O número de anagramas da palavra BANCO que começam por consoante é
- 120. :: É o total de anagramas.
- 24. :: Fixou uma única consoante.
- 48. :: É o número dos que começam por vogal.
+ 72. :: Três consoantes para a primeira posição, vezes 4! = 24.
- 36. :: Usou 3! x 6 sem justificativa no problema.
E: Resolva primeiro a posição com restrição.

Q: Uma senha tem 4 algarismos, com repetição permitida. O número de senhas com pelo menos um algarismo 7 é
- 6.561. :: É o número de senhas sem o 7.
- 4.000. :: Conta mais de uma vez as senhas com vários algarismos 7.
- 2.916. :: É o número de senhas com exatamente um 7.
- 1.000. :: Fixa o 7 em uma só posição.
+ 3.439. :: 10.000 - 9 x 9 x 9 x 9 = 10.000 - 6.561.
E: “Pelo menos um”: conte o total e retire os casos sem nenhum.

Q: Uma urna tem 5 bolas brancas e 3 pretas. São retiradas duas bolas, sem reposição. A probabilidade de que tenham cores diferentes é
- 1/2. :: Supôs casos igualmente prováveis.
+ 15/28. :: 2 x (5/8) x (3/7) = 30/56.
- 15/56. :: Considerou só uma das duas ordens.
- 15/32. :: Usou reposição: 2 x (5/8) x (3/8).
- 13/28. :: É a probabilidade de cores iguais.
E: Branca e preta ou preta e branca: são duas ordens.

Q: Um dado comum é lançado. Se sair 1 ou 2, sorteia-se uma bola da urna 1, com 3 pretas e 1 branca. Nos outros casos, sorteia-se da urna 2, com 1 preta e 3 brancas. A probabilidade de sair bola preta é
+ 5/12. :: (1/3)(3/4) + (2/3)(1/4) = 3/12 + 2/12.
- 1/4. :: Considerou só o caminho da urna 1.
- 7/12. :: É a probabilidade de sair branca.
- 1/6. :: Considerou só o caminho da urna 2.
- 1/2. :: Juntou as bolas das duas urnas, sem considerar o dado.
E: Multiplique em cada caminho e some os caminhos.

Q: Entre 100 processos, 60 são digitais e 40 são físicos. Têm erro 6 dos digitais e 10 dos físicos. Sorteou-se um processo e verificou-se que ele tem erro. A probabilidade de que seja digital é
- 5/8. :: É a probabilidade de ser físico, dado o erro.
- 1/10. :: É a probabilidade de erro entre os digitais.
+ 3/8. :: Há 16 processos com erro, dos quais 6 são digitais.
- 3/5. :: É a probabilidade de ser digital, sem a informação do erro.
- 3/50. :: É a probabilidade de ser digital e ter erro, no total.
E: A informação reduz o universo: agora ele tem só 16 casos.

Q: Dois sistemas independentes falham, em um dia, com probabilidades 0,1 e 0,2. A probabilidade de que pelo menos um falhe é
- 0,02. :: É a probabilidade de os dois falharem.
- 0,30. :: Somou e contou duas vezes a falha conjunta.
- 0,26. :: É a probabilidade de exatamente um falhar.
- 0,72. :: É a probabilidade de nenhum falhar.
+ 0,28. :: 1 - 0,9 x 0,8 = 1 - 0,72.
E: Pelo menos um = 1 - nenhum.

## Flashcards
F: Arranjo ou combinação?
V: Se a ordem importa, arranjo. Se não importa, combinação.
F: Como calcular “pelo menos um”?
V: Total menos nenhum, ou 1 - P(nenhum).
F: Sem reposição, o que muda?
V: O total e os casos favoráveis diminuem a cada retirada.
F: Como tratar “sabendo que”?
V: Reduza o universo aos casos que atendem à informação.
