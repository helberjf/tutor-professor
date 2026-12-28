# 02. Quantificadores, argumentos e conjuntos
@ RLM Quantificadores e predicados. Conjuntos e suas operações, diagramas.

## Todo, algum, nenhum
• Negação de “todo A é B”: algum A não é B.
• Negação de “algum A é B”: nenhum A é B.
• Negação de “nenhum A é B”: algum A é B.

“Todo A é B” não garante que todo B é A.

Com predicados, a ordem importa: “para todo x, existe y” não é igual a “existe y para todo x”.

## Argumento válido
É válido quando a conclusão é obrigatória, mesmo que as premissas sejam estranhas. Desenhe os conjuntos. Se couber um desenho em que as premissas valem e a conclusão não, o argumento é inválido.

## Contas com conjuntos
Dois conjuntos: n(A ou B) = n(A) + n(B) - n(A e B).

Três conjuntos: some os três, tire as três interseções duas a duas e devolva a tripla. No diagrama, preencha do centro para fora.

Interseção mínima de A e B: n(A) + n(B) - total, se positivo.

## Questões
Q: A negação de “Todos os contratos foram revisados” é
- Poucos contratos foram revisados. :: Não é a negação lógica.
- Nenhum contrato foi revisado. :: É mais forte do que o necessário para negar.
- Todos os contratos não foram revisados. :: Equivale a “nenhum foi revisado”.
+ Pelo menos um contrato não foi revisado. :: Um caso contrário basta para tornar o “todos” falso.
- Pelo menos um contrato foi revisado. :: Não contraria a frase original.
E: Negar “todos” é mostrar uma exceção.

Q: Considere os argumentos:\nI. Todo analista é curioso. Todo auditor é curioso. Logo, todo analista é auditor.\nII. Todo analista é curioso. Nenhum curioso é apressado. Logo, nenhum analista é apressado.\nIII. Algum analista é auditor. Todo auditor é curioso. Logo, algum analista é curioso.\nSão válidos os argumentos
- I, apenas. :: Os dois grupos podem estar em partes separadas dos curiosos.
- II, apenas. :: O III também é válido.
- I e II, apenas. :: O I é inválido.
- I e III, apenas. :: O I é inválido.
+ II e III, apenas. :: Nos dois, a conclusão é obrigatória a partir das premissas.
E: Ter algo em comum não faz de um grupo parte do outro.

Q: Em um setor com 60 servidores, 38 falam inglês, 27 falam espanhol e 9 não falam nenhum dos dois idiomas. O número de servidores que falam os dois idiomas é
- 51. :: É o número dos que falam ao menos um idioma.
- 11. :: É 38 - 27, sem relação com a interseção.
+ 14. :: Falam algum: 60 - 9 = 51. Então 38 + 27 - 51 = 14.
- 23. :: Somou os 9 à interseção.
- 5. :: Ignora os 9 que não falam nenhum: 65 - 60.
E: Tire primeiro quem está fora. Depois, o que excede é a interseção.

Q: Em um grupo de 100 pessoas, 80 têm conta corrente, 75 têm poupança e 70 têm cartão. O menor número possível de pessoas que têm os três produtos é
- 0. :: Seria preciso que as faltas somassem 100 ou mais.
+ 25. :: Faltam os produtos a, no máximo, 20 + 25 + 30 = 75 pessoas. Sobram 25.
- 70. :: É o maior número possível, e não o menor.
- 30. :: É o número de pessoas sem cartão.
- 55. :: É o mínimo só para conta e poupança.
E: Some quantos ficam de fora em cada conjunto e desconte do total.

Q: Se é verdade que “nenhum relatório sigiloso é público” e que “alguns relatórios do setor são públicos”, então é necessariamente verdade que
- nenhum relatório do setor é sigiloso. :: Só se sabe sobre os que são públicos.
- todos os relatórios sigilosos são do setor. :: Nada garante essa relação.
+ alguns relatórios do setor não são sigilosos. :: Os que são públicos não podem ser sigilosos.
- todos os relatórios públicos são do setor. :: As premissas não falam dos públicos de fora.
- alguns relatórios do setor são sigilosos. :: É possível, mas não obrigatório.
E: Siga os elementos que existem com certeza: aqui, os públicos do setor.

Q: Em uma pesquisa sobre três aplicativos, 50 pessoas usam A, 40 usam B, 30 usam C, 15 usam A e B, 12 usam A e C, 10 usam B e C, e 5 usam os três. O número de pessoas que usam exatamente um aplicativo é
+ 61. :: Só A: 50 - 15 - 12 + 5 = 28. Só B: 20. Só C: 13. Total: 61.
- 88. :: É o número de pessoas que usam pelo menos um.
- 83. :: Conta quem usa ao menos um e retira só os 5 da tripla.
- 120. :: É a soma simples dos três conjuntos.
- 46. :: Desconta a tripla em excesso: 23 + 15 + 8.
E: Preencha do centro para fora. A interseção de A e B inclui os que usam os três.

Q: Considere as afirmações, em um órgão: (1) “Para todo sistema, existe um responsável”; (2) “Existe um responsável por todos os sistemas”. É correto afirmar que
- a primeira implica a segunda, mas a segunda não implica a primeira. :: A direção está invertida.
- nenhuma delas implica a outra em situação alguma. :: A segunda garante a primeira.
- as duas são equivalentes, pois usam os mesmos termos. :: A ordem dos quantificadores muda o sentido.
- as duas são contraditórias, e só uma pode ser verdadeira. :: As duas podem ser verdadeiras juntas.
+ a segunda implica a primeira, mas a primeira não implica a segunda. :: Se um só responde por todos, cada um tem responsável. O contrário pode falhar.
E: “Cada um tem o seu” é diferente de “há um para todos”.

Q: Em uma repartição, todos os que usam o sistema novo fizeram o curso. Marta fez o curso, e João não fez. É correto concluir que
- só Marta usa o sistema novo. :: Nada se sabe sobre os demais.
- Marta usa o sistema novo. :: Fazer o curso não garante o uso.
- Marta não usa o sistema novo. :: Nada impede que ela use.
+ João não usa o sistema novo. :: Quem usa fez o curso. João não fez, logo não usa.
- João usa o sistema antigo. :: O enunciado não trata do sistema antigo.
E: A contrapositiva decide o caso de João. O caso de Marta fica em aberto.

## Flashcards
F: Negação de “todo A é B”?
V: Algum A não é B.
F: Negação de “algum A é B”?
V: Nenhum A é B.
F: União de dois conjuntos?
V: n(A) + n(B) - n(A e B).
F: Como testar a validade de um argumento?
V: Procure um desenho com premissas verdadeiras e conclusão falsa. Se existir, é inválido.
