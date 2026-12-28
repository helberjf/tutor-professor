# 05. Estruturas lógicas: relações, verdades e mentiras
@ RLM Estrutura lógica de relações arbitrárias entre pessoas, lugares, objetos ou eventos fictícios; dedução de novas informações; raciocínio verbal; orientação temporal; discriminação de elementos.

## Método
• Associação: monte uma tabela com pessoas e atributos. Marque sim e não. Um sim elimina a linha e a coluna.
• Ordenação: desenhe a fila e comece pela informação mais restritiva.
• Verdade e mentira: suponha que um diz a verdade e procure contradição.

## Pistas úteis
• Se duas falas se contradizem, uma é verdadeira e a outra é falsa.
• Se só um mente, a mentira está no par que se contradiz.
• “Imediatamente antes” é diferente de “antes”.

## Pior caso
Para ter certeza, suponha o máximo de azar. Com meias de 3 cores no escuro, 4 meias garantem um par da mesma cor.

## Questões
Q: Ana, Bia e Caio trabalham, um em cada, nos setores de Câmbio, Crédito e Dados. Ana não trabalha em Dados. Bia não trabalha em Câmbio nem em Dados. É correto afirmar que
- Caio trabalha em Câmbio. :: Câmbio é de Ana.
- Ana trabalha em Crédito. :: Crédito é de Bia, a única opção que sobra para ela.
- não é possível definir o setor de Ana. :: Os três setores ficam definidos.
+ Caio trabalha em Dados. :: Bia está em Crédito, Ana só pode estar em Câmbio, e sobra Dados para Caio.
- Bia trabalha em Dados. :: O enunciado exclui essa possibilidade.
E: Comece por quem tem mais restrições.

Q: Três servidores falaram sobre um arquivo apagado por um deles. Davi: “Foi a Eva”. Eva: “Não fui eu”. Félix: “Não fui eu”. Só um disse a verdade. Quem apagou o arquivo foi
- Eva. :: Davi e Félix diriam a verdade, e seriam duas verdades.
- Davi. :: Eva e Félix diriam a verdade, e seriam duas verdades.
+ Félix. :: Davi e Eva se contradizem, e um deles diz a verdade. Logo, Félix mente.
- nenhum dos três. :: O enunciado afirma que foi um deles.
- Eva ou Davi, sem que se possa decidir. :: Os dois casos geram duas verdades.
E: Ache o par que se contradiz. A única verdade está nele.

Q: Cinco processos, P, Q, R, S e T, foram analisados um por vez. P foi analisado imediatamente antes de R. Q foi o terceiro. S foi analisado depois de Q. T não foi o último. A ordem de análise foi
+ P, R, Q, T, S. :: P e R só cabem juntos em 1 e 2 ou 4 e 5. S depois de Q exclui 4 e 5, e T não é o último.
- T, P, Q, R, S. :: P e R não estariam em sequência imediata.
- R, P, Q, T, S. :: R estaria antes de P.
- P, R, Q, S, T. :: T seria o último.
- T, S, Q, P, R. :: S estaria antes de Q.
E: Fixe o terceiro lugar e teste onde o par P e R cabe.

Q: Em uma gaveta há 10 canetas azuis, 8 pretas e 6 vermelhas. Sem olhar, o menor número de canetas que se deve retirar para ter certeza de obter pelo menos 3 da mesma cor é
- 19. :: É o número para garantir ao menos uma de cada cor.
+ 7. :: No pior caso, saem 2 de cada cor, em um total de 6. A sétima completa 3.
- 9. :: Garante mais do que o pedido.
- 4. :: Garante 2 da mesma cor, e não 3.
- 3. :: É o melhor caso, e não a certeza.
E: Imagine o maior azar possível e some um.

Q: Quatro amigos sentam-se em volta de uma mesa quadrada, um em cada lado. Lia está de frente para Mauro. Nina está à direita de Mauro. Logo, Otávio está
- de frente para Mauro e ao lado de Lia. :: Quem está de frente para Mauro é Lia.
- à esquerda de Mauro e de frente para Lia. :: Quem está de frente para Lia é Mauro.
- à direita de Mauro e de frente para Lia. :: A direita de Mauro é de Nina.
- à direita de Lia e ao lado de Nina. :: Otávio está de frente para Nina, e não ao lado.
+ à esquerda de Mauro e de frente para Nina. :: Sobra o lado oposto ao de Nina, à esquerda de Mauro.
E: Coloque-se no lugar da pessoa para saber direita e esquerda.

Q: Hoje é quarta-feira. O prazo de uma tarefa vence daqui a 100 dias. O vencimento será em uma
- sábado. :: O resto da divisão é 2, e não 3.
- quinta-feira. :: O resto da divisão é 2, e não 1.
- segunda-feira. :: Contou dois dias para trás.
- quarta-feira. :: Seria o caso de um múltiplo de 7.
+ sexta-feira. :: 100 = 14 x 7 + 2. Dois dias depois de quarta é sexta.
E: Divida por 7 e ande só o resto.

Q: Em uma ilha, os sinceros sempre dizem a verdade, e os falsos sempre mentem. Um morador, X, diz: “Eu e Y somos ambos falsos”. É correto concluir que
- X é falso e Y é falso. :: A frase de X seria verdadeira, o que um falso não diz.
+ X é falso e Y é sincero. :: Um sincero não diria ser falso. Como a frase de X é mentira, Y não é falso.
- X é sincero e Y é falso. :: Um sincero não afirmaria ser falso.
- não é possível identificar Y. :: A negação da frase define Y.
- X é sincero e Y é sincero. :: A frase seria uma mentira dita por um sincero.
E: Ninguém pode dizer “eu sou falso”. Comece por aí.

Q: Em uma corrida, Rui chegou antes de Sara e depois de Téo. Úrsula chegou depois de Sara. Vera chegou antes de Téo. Quem chegou em terceiro lugar foi
- Úrsula. :: Chegou em quinto.
- Téo. :: Chegou em segundo.
- Vera. :: Chegou em primeiro.
+ Rui. :: A ordem é Vera, Téo, Rui, Sara, Úrsula.
- Sara. :: Chegou em quarto.
E: Junte as desigualdades em uma única fila.

## Flashcards
F: Só um diz a verdade e dois se contradizem. O que se conclui?
V: A verdade está no par. Todos os outros mentem.
F: Como garantir n itens da mesma cor?
V: Pior caso: n - 1 de cada cor, mais um.
F: Que dia será daqui a 100 dias?
V: Divida por 7 e ande o resto: 2 dias.
F: Por onde começar uma ordenação?
V: Pela informação mais restritiva: posição fixa ou “imediatamente antes”.
