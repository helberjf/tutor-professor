# 03. Agrupamento, redução de dimensão e anomalias
@ 6 k-means, agrupamento hierárquico, DBSCAN e PCA; detecção de anomalias.

## Agrupar
• k-means: define k antes, usa centroides. Sensível a escala, extremos e ponto inicial. Prefere grupos arredondados.
• Hierárquico: une ou divide em etapas. O dendrograma ajuda a escolher o corte.
• DBSCAN: usa densidade (raio e mínimo de pontos). Acha formas livres e marca ruído. Não pede k. Sofre com densidades diferentes.

Escolha de k: cotovelo ou silhueta. A silhueta vai de -1 a 1, e perto de 1 é melhor.

## PCA
Cria eixos sem correlação, em ordem de variância explicada. Padronize antes, senão domina a variável de maior escala. Perde interpretação. t-SNE e UMAP servem mais para visualizar.

## Anomalias
• Isolation Forest: anomalia se isola com poucos cortes.
• Também: distância, densidade (LOF) e erro de reconstrução.

Anomalia não é prova de fraude. É caso para verificar.

## Questões
Q: Os dados têm grupos em forma de meia-lua e pontos isolados que não pertencem a nenhum grupo. O número de grupos é desconhecido. O algoritmo mais adequado é o
- Apriori, que define os grupos por regras. :: Trata de associação entre itens.
+ DBSCAN, que usa densidade e identifica ruído. :: Acha formas livres e não exige k.
- k-means, que define os grupos por centroides. :: Prefere grupos arredondados e exige k.
- k-NN, que define os grupos pelos vizinhos. :: É supervisionado e precisa de rótulos.
- PCA, que define os grupos por componentes. :: PCA reduz dimensões, sem agrupar.
E: Forma livre e ruído: densidade.

Q: Antes de aplicar o PCA a variáveis como renda (em reais) e idade (em anos), a equipe não padronizou os dados. O efeito provável é que o primeiro componente
+ reflita quase só a renda, por ter maior variância. :: O PCA busca variância, e a escala a determina.
- reflita quase só a idade, por ter menor variância. :: Menor variância pesa menos.
- divida o peso por igual entre as variáveis. :: Isso exigiria escalas comparáveis.
- deixe de existir, por falta de unidade comum. :: O cálculo é feito, mas o resultado engana.
- fique correlacionado com o segundo componente. :: Os componentes não têm correlação entre si.
E: Padronize antes do PCA, e não depois.

Q: Dois agrupamentos dos mesmos dados têm silhueta média de 0,62 (k = 3) e 0,18 (k = 7). A leitura correta é que
- os dois são iguais, pois ambos são positivos. :: A diferença é relevante.
- k = 7 dá grupos melhores, pois a silhueta é menor. :: Valor baixo indica grupos próximos ou misturados.
+ k = 3 dá grupos mais coesos e separados. :: Silhueta mais perto de 1 é melhor.
- k = 7 dá grupos melhores, pois há mais grupos. :: Mais grupos não significam qualidade.
- k = 3 está errado, pois a silhueta deve ser zero. :: Zero indica pontos na fronteira.
E: Combine a medida com o sentido dos grupos para o negócio.

Q: Os quatro primeiros componentes de um PCA explicam 45%, 25%, 15% e 8% da variância. Para manter pelo menos 80%, o menor número de componentes é
- 5. :: Três já bastam.
- 4. :: Somam 93%, mais do que o necessário.
- 1. :: Explica só 45%.
+ 3. :: 45 + 25 + 15 = 85%.
- 2. :: Somam 70%.
E: Some na ordem até passar do limite.

Q: Um Isolation Forest marcou 200 transações como anômalas. O relatório afirma: “foram encontradas 200 fraudes”. A frase deve ser corrigida, pois
- anomalia é sempre erro de digitação no registro. :: Pode ser evento real.
+ anomalia indica raridade, e a fraude depende de verificação. :: Pode haver compra legítima e incomum.
- o algoritmo só pode ser usado com dados rotulados. :: Ele é não supervisionado.
- o número de fraudes é sempre o dobro do de anomalias. :: Não existe essa relação.
- o algoritmo encontra os grupos, e não os pontos raros. :: O foco dele é justamente o ponto raro.
E: O modelo aponta. A apuração confirma.

Q: Duas execuções do k-means nos mesmos dados, com o mesmo k, deram grupos diferentes. A explicação e a prática recomendada são, respectivamente,
- escala diferente e retirada da padronização. :: Os dados são os mesmos nas duas execuções.
- rótulos diferentes e treinamento supervisionado. :: O k-means não usa rótulos.
- densidade diferente e aumento do raio. :: Raio é parâmetro do DBSCAN.
- erro no algoritmo e troca do valor de k a cada vez. :: O método depende do ponto inicial.
+ centroides iniciais diferentes e várias inicializações. :: Fica-se com a solução de menor soma de distâncias.
E: k-means pode parar em um ótimo local.

Q: Em um agrupamento hierárquico aglomerativo, o dendrograma mostra
+ a ordem e a distância em que os grupos foram unidos. :: O corte na altura escolhida define os grupos.
- a probabilidade de cada registro pertencer a uma classe. :: Não é um classificador.
- a variância explicada por cada componente principal. :: Isso é do PCA.
- a taxa de acerto do agrupamento em dados de teste. :: Não há rótulo para medir acerto.
- a importância de cada variável na formação do modelo. :: O dendrograma trata de registros e grupos.
E: Uniões em altura grande juntam grupos bem diferentes.

Q: Sobre aprendizado não supervisionado, avalie as afirmativas a seguir.\nI. O k-means exige a definição prévia do número de grupos.\nII. O DBSCAN funciona bem quando os grupos têm densidades muito diferentes.\nIII. Os componentes do PCA são não correlacionados.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Um único raio não serve a densidades diferentes.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: k é definido antes, e os componentes são ortogonais.
- II e III, apenas. :: A II é falsa.
E: HDBSCAN lida melhor com densidades variadas.

## Flashcards
F: k-means ou DBSCAN?
V: k-means: k definido, grupos arredondados. DBSCAN: densidade, forma livre e ruído.
F: O que fazer antes do PCA?
V: Padronizar as variáveis.
F: Silhueta perto de 1 indica o quê?
V: Grupos coesos e bem separados.
F: Como o Isolation Forest acha anomalias?
V: Elas são isoladas com poucos cortes.
