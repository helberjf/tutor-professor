# 01. Algoritmos, complexidade e estruturas de dados
@ 2 Lógica, algoritmos e complexidade; tipos e estruturas de dados; busca, ordenação e hashing.

## Complexidade
Mede como o trabalho cresce com n. Do melhor para o pior: O(1), O(log n), O(n), O(n log n), O(n²), O(2ⁿ).

Laços um dentro do outro multiplicam. Laços em sequência somam, e fica o maior.

## Busca e ordenação
• Linear: O(n), em qualquer lista. Binária: O(log n), só em lista ordenada.
• Merge sort: sempre O(n log n), usa memória extra, estável.
• Quick sort: O(n log n) em média, O(n²) no pior caso.
• Heap sort: O(n log n), sem memória extra relevante. Inserção: O(n²), mas O(n) se quase ordenada.

Estável: mantém a ordem original dos empates.

## Estruturas
• Pilha: último a entrar, primeiro a sair. Fila: primeiro a entrar, primeiro a sair.
• Lista ligada: insere barato, mas não acessa por posição.
• Tabela hash: busca O(1) em média, O(n) no pior caso, sem ordem. Colisão: encadeamento ou endereçamento aberto.
• Árvore balanceada: O(log n) e mantém ordem. Sem balancear, pode virar lista.
• Heap: acesso rápido ao maior ou ao menor. Serve à fila de prioridade.

## Questões
Q: Um programa compara cada um dos n registros de uma lista com todos os outros, para achar duplicados. Trocar esse método por um conjunto baseado em hash muda o custo médio de tempo de
- O(n) para O(1), com uso de memória adicional. :: O método original tem dois laços.
- O(2ⁿ) para O(n²), com uso de memória adicional. :: Comparar pares não é exponencial.
+ O(n²) para O(n), com uso de memória adicional. :: Cada registro é verificado no conjunto em tempo médio constante.
- O(n log n) para O(n), sem uso de memória adicional. :: O método original não ordena, e o conjunto usa memória.
- O(n²) para O(log n), sem uso de memória adicional. :: É preciso ler os n registros, e o conjunto ocupa memória.
E: Hash troca memória por tempo.

Q: Uma lista ordenada tem 1.000.000 de registros. No pior caso, o número aproximado de comparações da busca binária é
- 500.000. :: É a média da busca linear.
+ 20. :: 2 elevado a 20 é cerca de 1 milhão.
- 1.000. :: É a raiz quadrada, e não o logaritmo.
- 1.000.000. :: É o pior caso da busca linear.
- 100. :: Superestima o logaritmo de base 2.
E: Cada comparação elimina metade da lista.

Q: Considere o código a seguir.\nfor i in range(n):\n    for j in range(n):\n        total += 1\nfor k in range(n):\n    total += k\nSua complexidade de tempo é
- O(n log n), pois os laços se dividem. :: Nenhum laço divide o problema.
- O(2n), pois há dois blocos de laços. :: O primeiro bloco tem laços encaixados.
- O(n³), pois há três laços no código. :: O terceiro laço está em sequência, e não dentro dos outros.
+ O(n²), pois o termo quadrático domina a soma. :: n² + n cresce como n².
- O(n), pois o último laço é linear. :: Prevalece o maior termo.
E: Encaixados multiplicam. Em sequência, somam.

Q: Um processo precisa ordenar registros por data e, nas datas iguais, manter a ordem de chegada. Com pior caso O(n log n), o algoritmo adequado é o
+ merge sort, por ser estável. :: Mantém os empates e tem custo garantido.
- insertion sort, por ser estável. :: É estável, mas o pior caso é O(n²).
- quick sort, por ser estável. :: Na forma usual, não é estável e pode chegar a O(n²).
- heap sort, por ser estável. :: Tem o custo pedido, mas não é estável.
- selection sort, por ser estável. :: O custo é O(n²), e a forma usual não é estável.
E: Duas exigências: estabilidade e pior caso.

Q: Em uma tabela hash, uma função ruim envia quase todas as chaves para a mesma posição. O efeito na busca é
- a ordenação das chaves dentro da posição ocupada. :: O hash não ordena.
- a redução do custo para O(log n), como em uma árvore. :: Isso exigiria árvore em cada posição.
- a manutenção do custo O(1), pois a tabela cresce sozinha. :: Crescer não ajuda se a função continua ruim.
- a perda das chaves que chegam à posição já ocupada. :: Colisões são tratadas, e não descartadas.
+ a aproximação do custo de O(n), por causa das colisões. :: A posição vira uma longa lista a percorrer.
E: Boa função espalha as chaves.

Q: Um sistema atende primeiro o alerta mais grave, e novos alertas chegam o tempo todo. A estrutura mais adequada é
+ o heap, com inserção e retirada em O(log n). :: Implementa a fila de prioridade.
- a fila simples, com retirada do primeiro recebido. :: Atende por ordem de chegada.
- a lista sem ordem, com busca do maior em O(1). :: Achar o maior nela custa O(n).
- a pilha, com retirada do último alerta recebido. :: Ignora a gravidade.
- a tabela hash, com os alertas em ordem de gravidade. :: O hash não mantém ordem.
E: Precisa sempre do maior ou do menor: heap.

Q: Em uma pilha vazia, foram feitas, nesta ordem, as operações: empilha 5, empilha 8, desempilha, empilha 3, empilha 9, desempilha. O elemento no topo é
- 8. :: Foi retirado na primeira remoção.
- nenhum, pois a pilha está vazia. :: Restam 5 e 3.
- 9. :: Foi retirado na última remoção.
- 5. :: Está na base da pilha.
+ 3. :: Sai o 8, depois entram 3 e 9, e sai o 9.
E: Último a entrar, primeiro a sair.

Q: Sobre estruturas de dados, avalie as afirmativas a seguir.\nI. Uma árvore binária de busca sem balanceamento pode ter busca em O(n).\nII. Acessar o elemento de posição k em uma lista ligada custa O(1).\nIII. A busca binária exige dados ordenados.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: É preciso percorrer os nós até k.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Inserir em ordem gera uma árvore em linha, e a binária depende da ordem.
- II e III, apenas. :: A II é falsa.
E: Vetor acessa por posição. Lista ligada percorre.

## Flashcards
F: Busca binária exige o quê?
V: Lista ordenada. Custa O(log n).
F: Pior caso do quick sort?
V: O(n²).
F: Pilha ou fila?
V: Pilha: último entra, primeiro sai. Fila: primeiro entra, primeiro sai.
F: O que é ordenação estável?
V: A que mantém a ordem original dos empates.
