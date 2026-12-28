# 02. Cenários, sensibilidade e análise multicritério
@ 8 Análise de cenários, sensibilidade e alternativas; análise multicritério; decisão sob risco e incerteza.

## Sensibilidade e cenário
• Sensibilidade: muda uma variável por vez e mede o efeito. Mostra qual variável mais importa.
• Cenário: muda várias variáveis juntas, em uma história coerente (crise, base, otimista).
• Teste de estresse: cenário severo, mas plausível.

Cenário não é previsão. Serve para preparar a decisão.

## Risco e incerteza
Risco: as probabilidades são conhecidas ou estimáveis. Usa-se o valor esperado: soma de resultado x probabilidade.

Incerteza: sem probabilidades. Critérios:
• Maximax (otimista): escolhe o maior entre os melhores resultados.
• Maximin (Wald, pessimista): escolhe o maior entre os piores.
• Laplace: trata os estados como igualmente prováveis.
• Hurwicz: pondera o melhor e o pior por um grau de otimismo.
• Savage (arrependimento minimax): minimiza o maior arrependimento.

Arrependimento é a diferença entre o melhor resultado daquele estado e o obtido.

## Multicritério
Compara alternativas em critérios diferentes. Na soma ponderada: normalize as notas, multiplique pelos pesos e some.

Cuidado: uma nota alta pode compensar outra muito ruim. Se um critério é obrigatório, use-o como filtro.

AHP: compara critérios aos pares e verifica a consistência. Razão de consistência de até 0,10 costuma ser aceita.

## Questões
Q: Um órgão compara três projetos conforme o cenário econômico. Os ganhos, em R$ milhões, são: A: 10 (crise) e 60 (expansão); B: 25 e 40; C: 5 e 80. Não há probabilidades disponíveis. Pelos critérios maximin e maximax, os projetos escolhidos são, respectivamente,
- C e C. :: C tem o pior resultado mais baixo de todos.
- C e B. :: Os critérios estão trocados.
- A e C. :: O pior resultado de A, 10, é menor que o de B, 25.
+ B e C. :: Os piores resultados são 10, 25 e 5: maior é 25. Os melhores são 60, 40 e 80: maior é 80.
- B e A. :: O melhor resultado de A, 60, é menor que o de C, 80.
E: Maximin olha os piores e fica com o maior. Maximax olha os melhores e fica com o maior.

Q: Considere os ganhos: A: 10 (crise) e 60 (expansão); B: 25 e 40; C: 5 e 80. Pelo critério de Savage, que minimiza o arrependimento máximo, a escolha e o respectivo arrependimento máximo são
- C, com 75. :: 75 é a diferença entre os ganhos de C, e não arrependimento.
- B, com 40. :: O máximo de B é 40, o maior dos três.
+ C, com 20. :: Arrependimentos de C: 25 - 5 = 20 e 0. O máximo é 20, o menor entre os três.
- B, com zero. :: Zero é o arrependimento de B só na crise.
- A, com 15. :: Os arrependimentos de A são 15 e 20: o máximo é 20, e não 15.
E: Em cada estado, subtraia do melhor ganho. Depois compare os máximos.

Q: Um projeto pode gerar ganho de R$ 200 mil com probabilidade 0,3, ganho de R$ 50 mil com probabilidade 0,5 ou perda de R$ 100 mil com probabilidade 0,2. O valor esperado do projeto, em R$ mil, é
- 150. :: É a soma dos três resultados sem as probabilidades.
+ 65. :: 60 + 25 - 20 = 65.
- 50. :: É o resultado mais provável, e não o esperado.
- 105. :: Somou a perda como se fosse ganho.
- 85. :: Desconsiderou a perda de 20.
E: Perda entra com sinal negativo. Valor esperado não é o valor mais provável.

Q: Em um modelo de custo, a equipe variou apenas a taxa de câmbio em 10%, mantendo o restante, e repetiu o exercício para cada variável. Depois, montou uma situação com câmbio alto, inflação alta e demanda baixa. As duas técnicas são, respectivamente,
- análise de sensibilidade e análise multicritério. :: A segunda técnica não compara critérios de decisão.
- análise multicritério e teste de estresse isolado. :: A primeira técnica não atribuiu pesos a critérios.
+ análise de sensibilidade e análise de cenários. :: Primeiro uma variável por vez. Depois um conjunto coerente.
- simulação de Monte Carlo e análise de cenários. :: Não houve sorteio a partir de distribuições.
- análise de cenários e análise de sensibilidade. :: A ordem está invertida.
E: Uma por vez: sensibilidade. Todas juntas em uma história: cenário.

Q: Para escolher um sistema, foram dados pesos 0,5 à segurança, 0,3 ao custo e 0,2 ao prazo. As notas, já normalizadas de 0 a 10, são: X: 6, 9 e 8; Y: 9, 5 e 6; Z: 7, 7 e 7. Pela soma ponderada, a ordem do melhor para o pior é
+ X, Y, Z. :: X = 3 + 2,7 + 1,6 = 7,3. Y = 4,5 + 1,5 + 1,2 = 7,2. Z = 7,0.
- Y, X, Z. :: Y tem a maior nota em segurança, mas soma 7,2 contra 7,3.
- X, Z, Y. :: Z soma 7,0, menos que os 7,2 de Y.
- Z, X, Y. :: Z tem notas iguais, mas a menor soma ponderada.
- Y, Z, X. :: X tem a maior soma, e não a menor.
E: Diferenças pequenas pedem teste de sensibilidade dos pesos.

Q: Na escolha de um fornecedor de nuvem, a proposta mais barata não atende à exigência legal de proteção de dados. Mesmo assim, venceu na soma ponderada, pois a nota do preço compensou a da conformidade. A correção adequada do método é
- aumentar em um ponto o peso do critério de preço. :: Reforçaria a distorção.
- escolher o fornecedor pela média simples dos critérios. :: A média simples também permite compensar.
- retirar a conformidade da lista de critérios avaliados. :: O requisito legal deixaria de ser verificado.
- repetir o cálculo com notas de 0 a 100 em vez de 0 a 10. :: Mudar a escala não altera a compensação.
+ tratar a exigência legal como filtro eliminatório. :: O que é obrigatório não pode ser compensado por outro critério.
E: Primeiro elimine quem não cumpre o obrigatório. Depois pontue.

Q: No método AHP, um gestor declarou que segurança importa mais que custo, custo importa mais que prazo e prazo importa mais que segurança. O recurso do método que aponta esse problema é
- a matriz de arrependimento das alternativas. :: Pertence ao critério de Savage.
- a normalização das notas de cada alternativa. :: Ajusta escalas, sem avaliar a coerência.
- o valor esperado de cada critério de decisão. :: Exige probabilidades, que não aparecem no caso.
+ a razão de consistência das comparações. :: Ela mede contradições entre os julgamentos par a par.
- o coeficiente de otimismo aplicado aos pesos. :: Pertence ao critério de Hurwicz.
E: Julgamento circular é incoerente. O AHP mede e pede revisão.

Q: Sobre decisão e cenários, avalie as afirmativas a seguir.\nI. O cenário mais provável deve ser o único considerado no planejamento.\nII. Com probabilidades conhecidas, fala-se em decisão sob risco.\nIII. No critério de Laplace, os estados da natureza recebem a mesma probabilidade.\nEstá correto o que se afirma em
- I, apenas. :: Planejar com um só cenário ignora situações graves.
- II, apenas. :: A III também é verdadeira.
- I e II, apenas. :: A I é falsa.
- I e III, apenas. :: A I é falsa.
+ II e III, apenas. :: As duas definem corretamente os conceitos.
E: Risco: há probabilidades. Incerteza: não há.

## Flashcards
F: Sensibilidade ou cenário?
V: Uma variável por vez; várias juntas em uma história coerente.
F: Maximin e maximax?
V: Maior entre os piores; maior entre os melhores.
F: O que é arrependimento no critério de Savage?
V: Melhor resultado do estado menos o resultado obtido.
F: Como tratar critério obrigatório no multicritério?
V: Como filtro eliminatório, antes da soma ponderada.
F: Risco ou incerteza?
V: Risco tem probabilidades. Incerteza, não.
