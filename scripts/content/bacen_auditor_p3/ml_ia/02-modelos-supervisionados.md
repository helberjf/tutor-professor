# 02. Modelos supervisionados
@ 6 Regressão linear e logística, k-NN, naive Bayes, SVM, árvores, random forest, gradient boosting, XGBoost e LightGBM.

## Modelos simples
• Regressão logística: dá a probabilidade de uma classe. Razão de chances = e elevado ao coeficiente.
• k-NN: olha os k vizinhos. Não treina, mas prevê devagar. Exige escala. k pequeno sobreajusta.
• Naive Bayes: supõe variáveis independentes, dada a classe. Rápido em textos.
• SVM: maximiza a margem. O kernel permite fronteira curva.
• Árvore: regras legíveis. Sozinha, é instável e sobreajusta.

## Conjuntos de árvores
• Bagging, como random forest: árvores em paralelo, com amostras e variáveis sorteadas. Reduz a variância.
• Boosting: árvores em sequência, cada uma corrige o erro anterior. Reduz o viés.
• XGBoost: boosting com regularização. LightGBM: cresce por folha e é rápido em bases grandes.

Mais árvores na floresta não causam sobreajuste relevante. No boosting, podem causar: use parada antecipada e taxa de aprendizado menor.

## Impureza
Gini = 1 - soma dos quadrados das proporções. Nó puro: 0. Duas classes meio a meio: 0,5. A entropia, nesse caso, é 1.

## Questões
Q: Em uma regressão logística de inadimplência, o coeficiente de “possui atraso anterior” é 0,693. Mantidas as demais variáveis, ter atraso anterior
- aumenta a chance em 0,693 unidade. :: O efeito na chance é multiplicativo.
- dobra a probabilidade de inadimplência. :: Chance (p / (1 - p)) não é probabilidade.
- aumenta a probabilidade em 69,3 pontos. :: O coeficiente está na escala do logaritmo da chance.
+ dobra a chance de inadimplência. :: e elevado a 0,693 é cerca de 2, a razão de chances.
- reduz a chance de inadimplência à metade. :: O sinal é positivo.
E: Coeficiente vira razão de chances pela exponencial.

Q: A diferença essencial entre random forest e gradient boosting é que, no boosting,
- o objetivo principal é reduzir a variância de árvores profundas. :: Esse é o foco do bagging.
- a previsão final é sempre dada por uma única árvore. :: Todas as árvores contribuem.
+ cada árvore é treinada para corrigir os erros das anteriores. :: O treino é em sequência.
- cada árvore usa todas as variáveis e todos os registros, sem erro. :: Não descreve o método.
- as árvores são treinadas em paralelo, sem relação entre si. :: Essa é a floresta aleatória.
E: Floresta: votação de independentes. Boosting: equipe que se corrige.

Q: Um k-NN com k = 1 teve 100% de acerto no treino e 71% no teste. A medida mais adequada é
- acrescentar cópias dos registros do treino. :: Reforça a memorização.
+ aumentar k, para suavizar a fronteira de decisão. :: Mais vizinhos reduzem a influência do ruído.
- avaliar só no treino, onde o acerto é maior. :: Esconde o sobreajuste.
- reduzir k para zero, para simplificar o modelo. :: k precisa ser pelo menos 1.
- retirar a escala das variáveis, para ampliar distâncias. :: Piora modelos baseados em distância.
E: No treino, o vizinho mais próximo de cada ponto é ele mesmo.

Q: Um nó de árvore tem 8 registros de uma classe e 2 de outra. O índice de Gini desse nó é
- 0,20. :: É a proporção da classe menor.
- 0,16. :: É o produto 0,8 x 0,2, sem multiplicar por 2.
+ 0,32. :: 1 - (0,64 + 0,04) = 0,32.
- 0,50. :: É o valor de um nó meio a meio.
- 0,68. :: É a soma dos quadrados, sem subtrair de 1.
E: Quanto mais misturado, maior o Gini.

Q: Em um gradient boosting, o erro de validação cai até a árvore 300 e depois sobe, enquanto o de treino continua caindo. A decisão adequada é
+ parar perto da árvore 300. :: A parada antecipada evita o sobreajuste.
- acrescentar mais árvores, até zerar o erro de treino. :: Aumentaria o sobreajuste.
- aumentar a taxa de aprendizado e a profundidade. :: Aceleraria o sobreajuste.
- trocar a validação por mais dados de treino iguais. :: Perde-se o sinal que mostra o problema.
- usar só a primeira árvore da sequência. :: Causaria subajuste.
E: Validação sobe enquanto treino cai: hora de parar.

Q: O classificador naive Bayes é chamado de “ingênuo” porque supõe que
- as classes têm sempre a mesma probabilidade inicial. :: As probabilidades iniciais podem diferir.
- a fronteira entre as classes tem margem máxima. :: Essa ideia é da SVM.
- as variáveis seguem todas a distribuição uniforme. :: Há versões gaussiana, multinomial e outras.
- os registros foram rotulados sem nenhum erro. :: Não é a suposição que dá o nome.
+ as variáveis são independentes entre si, dada a classe. :: Isso permite multiplicar as probabilidades.
E: A suposição quase nunca é exata, mas o método costuma funcionar em textos.

Q: Um regulador exige que a recusa de crédito seja explicada por regras simples, que um servidor consiga seguir no papel. O modelo mais adequado é
- um k-NN com milhares de registros e variáveis. :: Exige calcular distâncias a toda a base.
- uma floresta com mil árvores profundas. :: Não pode ser seguida à mão.
- um boosting com centenas de árvores em sequência. :: Precisa de ferramentas de explicação.
+ uma árvore de decisão com pouca profundidade. :: O caminho até a folha é a própria explicação.
- uma SVM com kernel não linear e muitas variáveis. :: A fronteira não vira regra simples.
E: Quando a explicação é requisito, comece pelo modelo simples.

Q: Sobre modelos supervisionados, avalie as afirmativas a seguir.\nI. Na SVM, o kernel permite separar classes com fronteira não linear.\nII. A random forest sorteia registros e variáveis para diferenciar as árvores.\nIII. A regressão logística é indicada para prever valores contínuos, como renda.\nEstá correto o que se afirma em
- I, apenas. :: A II também é verdadeira.
- III, apenas. :: Ela estima a probabilidade de uma classe.
+ I e II, apenas. :: Função do kernel e sorteio da floresta.
- I e III, apenas. :: A III é falsa.
- II e III, apenas. :: A III é falsa.
E: Apesar do nome, regressão logística é usada para classificar.

## Flashcards
F: Bagging ou boosting?
V: Bagging: paralelo, reduz variância. Boosting: sequência, reduz viés.
F: k pequeno no k-NN causa o quê?
V: Sobreajuste.
F: Como ler o coeficiente da logística?
V: A exponencial dele é a razão de chances.
F: Gini de um nó puro?
V: Zero.
