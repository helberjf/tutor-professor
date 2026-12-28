# 07. Conjuntos e diagrama de Venn
@ RLM 6. Conjuntos: operações com conjuntos, diagrama de Venn.

## Operações
• União: está em A, em B ou nos dois.
• Interseção: está em A e em B.
• Diferença A − B: está em A e não está em B.
• Complementar: está no total e não está em A.

## Fórmula da união
• Dois conjuntos: n(A ou B) = n(A) + n(B) − n(A e B).
• Três conjuntos: some os três, subtraia as três interseções duas a duas e some a interseção dos três.

## Como preencher o diagrama
Comece pelo centro (quem está em todos). Depois preencha as interseções de dois, descontando o centro. Por fim, a parte só de cada conjunto.

Leia bem: “10 usam os sistemas X e Y” inclui quem usa também o Z. “10 usam apenas X e Y” não inclui. Essa palavra muda a conta.

## Questões
Q: Em um departamento com 80 servidores, 45 usam o sistema de protocolo, 38 usam o de compras e 12 não usam nenhum dos dois. O número de servidores que usam os dois sistemas é
- 30 :: É o número dos que usam só o de protocolo.
+ 15 :: Usam ao menos um: 68. Então 45 + 38 − 68 = 15.
- 3 :: Usou 80 no lugar de 68 e esqueceu os 12.
- 23 :: É o número dos que usam só o de compras.
- 27 :: Somou os 12, em vez de descontá-los.
E: Primeiro retire quem está fora dos dois conjuntos.

Q: Numa pesquisa com 100 pessoas, 50 usam Pix, 40 usam cartão e 30 usam dinheiro. Usam Pix e cartão 20; Pix e dinheiro, 15; cartão e dinheiro, 10; e os três meios, 5. O número de pessoas que não usam nenhum dos três é
- 5 :: É o número dos que usam os três.
- 15 :: Somou duas vezes a interseção dos três.
+ 20 :: 50 + 40 + 30 − 20 − 15 − 10 + 5 = 80. Restam 20.
- 25 :: Esqueceu de somar de volta quem usa os três.
- 80 :: É o número dos que usam ao menos um.
E: Some os três, tire as interseções duas a duas e devolva a dos três.

Q: Com os dados da pesquisa a seguir, responda. De 60 servidores, 28 falam inglês, 20 falam espanhol e 8 falam os dois idiomas. O número de servidores que falam exatamente um dos dois idiomas é
+ 32 :: Só inglês, 20. Só espanhol, 12. Total, 32.
- 48 :: Somou 28 e 20 e contou os bilíngues duas vezes.
- 20 :: É o número dos que falam só inglês, ou dos que não falam nenhum.
- 12 :: É o número dos que falam só espanhol.
- 40 :: É o número dos que falam ao menos um.
E: Exatamente um = união menos interseção.

Q: Sejam A = {1, 2, 3, 4, 5}, B = {4, 5, 6} e C = {2, 5, 7}. O conjunto (A − B) ∩ C é
- {1, 3} :: Retirou da diferença os elementos do terceiro conjunto, em vez de mantê-los.
+ {2} :: A − B = {1, 2, 3}. Em comum com C, só o 2.
- {5} :: O 5 está em B e foi retirado.
- {2, 5} :: É a interseção do primeiro com o terceiro conjunto, sem fazer a diferença antes.
- {1, 2, 3} :: É só a diferença, sem a interseção com o terceiro conjunto.
E: Resolva primeiro o que está entre parênteses.

Q: Dos 90 candidatos de um processo seletivo, 60 foram aprovados na prova escrita e 50, na entrevista. O menor número possível de candidatos aprovados nas duas etapas é
- 0 :: Seria possível só se a soma não passasse de 90.
+ 20 :: 60 + 50 − 90 = 20, quando todos foram aprovados em ao menos uma.
- 30 :: É o número dos reprovados na escrita.
- 10 :: É a diferença entre 60 e 50.
- 50 :: É o maior número possível, e não o menor.
E: A interseção é mínima quando a união é a maior possível.

Q: Em um arquivo, todos os documentos sigilosos são digitalizados, e nenhum documento digitalizado está na sala 3. Considere:\nI. Nenhum documento sigiloso está na sala 3.\nII. Todo documento fora da sala 3 é digitalizado.\nIII. Todo documento digitalizado é sigiloso.\nEstá correto o que se afirma em
- I e II, apenas. :: A II não decorre das premissas.
- III, apenas. :: Inverte o “todo”.
+ I, apenas. :: Sigilosos estão dentro dos digitalizados, que não tocam a sala 3.
- II, apenas. :: Pode haver documento não digitalizado em outra sala.
- I e III, apenas. :: A III não decorre das premissas.
E: Se A está dentro de B e B não toca C, então A e C também não se tocam.

## Flashcards
F: n(A ou B)?
V: n(A) + n(B) − n(A e B).
F: Por onde começar o diagrama de três conjuntos?
V: Pelo centro, isto é, por quem está nos três.
F: “X e Y” e “apenas X e Y” são iguais?
V: Não. O primeiro inclui quem está também em Z.
F: Como achar a menor interseção possível?
V: n(A) + n(B) − total, se for positivo. Senão, zero.
