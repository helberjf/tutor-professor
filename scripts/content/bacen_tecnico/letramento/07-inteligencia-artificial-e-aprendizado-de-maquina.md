# 07. Inteligência artificial e aprendizado de máquina
@ Letramento 3.1 a 3.5. Conceitos e aplicações de IA; diferenças entre IA, Machine Learning e Deep Learning; aprendizado supervisionado, não supervisionado e por reforço; dados de treinamento, validação e teste; aplicações nas organizações.

## Um dentro do outro
• Inteligência Artificial: área ampla. Sistemas que executam tarefas ligadas à inteligência humana. Inclui regras escritas à mão.
• Aprendizado de Máquina: parte da IA que aprende padrões com dados, sem regra escrita para cada caso.
• Aprendizado Profundo: parte do aprendizado de máquina que usa redes neurais com muitas camadas. Destaca-se em imagem, voz e texto e pede muitos dados.

Todo Deep Learning é Machine Learning, e todo Machine Learning é IA. O inverso não vale.

## Três formas de aprender
• Supervisionado: os exemplos trazem a resposta certa (rótulo). Classificação prevê categoria. Regressão prevê número.
• Não supervisionado: sem rótulo. Acha grupos ou associações.
• Por reforço: um agente age, recebe recompensa ou punição e ajusta a conduta.

Fraude já marcada como sim ou não: supervisionado. Agrupar fornecedores parecidos sem categorias prontas: não supervisionado.

## Treino, validação e teste
• Treinamento: o modelo aprende.
• Validação: comparam-se e ajustam-se versões do modelo.
• Teste: mede-se, no fim, o desempenho em dados nunca vistos.

Sobreajuste: vai muito bem no treino e mal em dados novos. Decorou, em vez de aprender. Usar o teste para ajustar o modelo dá uma nota falsa.

## Uso nas organizações
• Automação: responder dúvidas comuns.
• Classificação: separar documentos por assunto.
• Reconhecimento de padrões: detectar transação incomum.
• Previsão: estimar a demanda de material.
• Apoio à decisão: ordenar casos por risco. A decisão continua com a pessoa.

## Questões
Q: Um programa aprova ou rejeita pedidos por regras escritas por especialistas, como “se o valor passar de X, encaminhar ao chefe”. Ele não aprende com dados. É correto classificá-lo como
- aprendizado de máquina, pois toma decisões automáticas. :: O que define o aprendizado é extrair padrões de dados.
+ sistema que pode integrar a IA, mas não é aprendizado de máquina. :: Sistemas de regras fazem parte da IA clássica, sem aprender com dados.
- aprendizado profundo, pois usa muitas regras. :: Aprendizado profundo usa redes neurais com muitas camadas.
- aprendizado por reforço, pois as regras corrigem o programa. :: Não há recompensa que ajuste a conduta.
- aprendizado não supervisionado, pois não há supervisor humano. :: O termo se refere à falta de rótulos nos dados.
E: IA é mais ampla que aprendizado de máquina.

Q: Um órgão tem milhares de mensagens de cidadãos já marcadas como “reclamação”, “elogio” ou “dúvida” e quer que novas mensagens sejam marcadas automaticamente. O tipo de aprendizado e a tarefa são, respectivamente,
- não supervisionado e agrupamento. :: Os exemplos já têm rótulo.
+ supervisionado e classificação. :: Há rótulos, e a saída é uma categoria.
- não supervisionado e regressão. :: As duas escolhas estão erradas.
- supervisionado e regressão. :: Regressão prevê número.
- por reforço e classificação. :: Não há agente recebendo recompensa.
E: Rótulo existe: supervisionado. Saída em categoria: classificação.

Q: Um modelo que identifica documentos falsos acertou 99% nos dados de treinamento e 61% em documentos novos. O diagnóstico mais provável é
- falta de rótulos, pois o acerto deveria ser igual. :: Se há medida de acerto, havia rótulos.
+ sobreajuste: o modelo decorou os exemplos e generaliza mal. :: A distância entre treino e dados novos é o sinal típico.
- subajuste: o modelo é simples demais até para o treino. :: Nesse caso, iria mal também no treinamento.
- alucinação: o modelo inventou documentos inexistentes. :: O termo se aplica à geração de conteúdo.
- modelo adequado, pois o acerto no treinamento é alto. :: O que vale é o desempenho em dados novos.
E: Muito bem no treino e mal no teste: sobreajuste.

Q: Uma equipe treinou três versões de um modelo e vai escolher a melhor. Depois, quer medir o desempenho final sem favorecer a escolhida. Os conjuntos de dados para essas duas etapas são, respectivamente,
- treinamento e treinamento. :: Repetir os dados já vistos esconde o sobreajuste.
+ validação e teste. :: A validação escolhe, e o teste, guardado até o fim, mede.
- treinamento e validação. :: No treinamento se aprende, e a escolha pede outro conjunto.
- teste e treinamento. :: Medir com o treinamento dá resultado otimista.
- teste e validação. :: Inverte os papéis.
E: Treina, valida para escolher, testa uma vez no fim.

Q: Relacione cada situação ao tipo de aprendizado: (1) um robô de almoxarifado melhora sua rota ao receber pontos por entrega rápida; (2) um sistema agrupa fornecedores parecidos, sem categorias prontas; (3) um modelo prevê o consumo de papel com base em anos anteriores. Os tipos são, respectivamente,
+ por reforço, não supervisionado e supervisionado. :: Recompensa, grupos sem rótulo e previsão com respostas conhecidas.
- supervisionado, não supervisionado e por reforço. :: O robô aprende por recompensa, e a previsão usa respostas conhecidas.
- não supervisionado, por reforço e supervisionado. :: Trocou os dois primeiros.
- por reforço, supervisionado e não supervisionado. :: Agrupar sem categorias não é supervisionado.
- supervisionado, por reforço e não supervisionado. :: Nenhum está no lugar certo.
E: Recompensa, grupos, resposta conhecida.

Q: Um sistema ordena processos de prestação de contas pelo risco de irregularidade, e o servidor decide quais serão analisados primeiro. Esse uso de IA é um exemplo de
- automação completa, sem participação humana. :: O servidor decide.
+ apoio à tomada de decisão, com a escolha final humana. :: O sistema sugere a ordem, e a pessoa decide.
- IA generativa, pois o sistema cria processos. :: Ele ordena, e não gera conteúdo.
- substituição do controle interno. :: Ajuda a priorizar, sem substituir a análise.
- aprendizado sem dados, baseado em sorteio. :: A ordem vem de padrões em dados.
E: Apoiar a decisão não é decidir.

## Flashcards
F: Qual é a relação entre IA, Machine Learning e Deep Learning?
V: Deep Learning está dentro de Machine Learning, que está dentro de IA.
F: Classificação ou regressão?
V: Classificação prevê categoria. Regressão prevê número.
F: O que é sobreajuste?
V: Vai muito bem no treino e mal em dados novos.
F: Para que serve o conjunto de validação?
V: Para comparar e ajustar versões do modelo.
F: Para que serve o conjunto de teste?
V: Para medir, no fim, o desempenho em dados nunca vistos.
