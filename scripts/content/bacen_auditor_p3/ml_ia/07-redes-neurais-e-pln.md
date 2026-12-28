# 07. Redes neurais e linguagem natural
@ 6 Redes neurais, retropropagação, ativações, CNN, RNN e PyTorch; PLN: tokenização, bag of words, TF-IDF, classificação e entidades; Transformer e atenção.

## Redes
Cada neurônio: soma ponderada mais viés, e depois ativação. Sem ativação não linear, muitas camadas equivalem a uma.

• ReLU: camadas ocultas. Sigmoide: binária. Softmax: várias classes, soma 1.
• Retropropagação calcula os gradientes. O otimizador atualiza os pesos.
• Gradiente que some: comum com sigmoide e redes profundas.
• Dropout desliga neurônios no treino. Na previsão, não.

CNN: imagem, filtros locais. RNN e LSTM: sequência, passo a passo. Transformer: atenção, em paralelo.

## PyTorch
Ordem do treino: zero_grad, previsão, perda, backward, step. Use model.eval() e torch.no_grad() para prever.

Camada densa de n entradas e m saídas: n x m + m parâmetros.

## Texto
• Tokenizar, normalizar, retirar palavras vazias, reduzir à raiz (stemming) ou à forma de dicionário (lematização).
• Bag of words: conta e perde a ordem. TF-IDF: alto se frequente no texto e raro na coleção.
• NER: acha pessoa, lugar, organização.

Atenção: cada palavra pesa as demais (consulta, chave e valor). Codificação posicional informa a ordem. BERT lê os dois lados. GPT gera da esquerda para a direita.

## Questões
Q: Uma camada densa recebe 20 entradas e tem 8 neurônios, com viés. O número de parâmetros treináveis é
- 180. :: Somou 20 vieses, um por entrada.
- 169. :: Contou um único viés a mais, além dos 8.
+ 168. :: 20 x 8 pesos mais 8 vieses.
- 28. :: Somou entradas e neurônios.
- 160. :: Faltaram os vieses.
E: Pesos: entradas x saídas. Vieses: um por saída.

Q: Uma rede classifica cada processo em uma única entre 6 categorias. A ativação da camada de saída e a função de perda adequadas são
- softmax e erro quadrático médio dos rótulos em texto. :: Rótulo em texto não entra em erro quadrático.
+ softmax e entropia cruzada. :: Probabilidades que somam 1, comparadas à classe certa.
- sigmoide única e entropia cruzada binária. :: Serve a duas classes.
- linear e erro absoluto médio. :: Combinação usual de regressão.
- ReLU e entropia cruzada. :: ReLU não gera probabilidades.
E: Uma entre várias: softmax. Várias ao mesmo tempo: uma sigmoide para cada.

Q: Em um laço de treino no PyTorch, faltou chamar optimizer.zero_grad(). O efeito é que
- o modelo passa a prever sem usar as ativações. :: As ativações não mudam.
- os dados do lote anterior são apagados da base. :: A chamada não mexe nos dados.
- a perda deixa de ser calculada em cada lote. :: A perda é calculada na previsão.
- os pesos deixam de ser atualizados pelo step. :: Eles são atualizados, com gradiente errado.
+ os gradientes se acumulam de um lote para o outro. :: backward soma aos valores já guardados.
E: Zere, preveja, meça, retropropague, atualize.

Q: Em uma coleção de 10 mil contratos, a palavra “contrato” aparece em todos, e “derivativo”, em 30. Em um texto no qual as duas aparecem 5 vezes, o TF-IDF
+ é maior para “derivativo”, por ser rara na coleção. :: O fator IDF premia a palavra que distingue.
- é maior para “contrato”, por estar em todos os textos. :: Estar em todos reduz o seu peso.
- não pode ser calculado sem a ordem das palavras. :: O método ignora a ordem.
- é zero para as duas, pois elas aparecem no mesmo texto. :: A raridade dá peso a “derivativo”.
- é igual, pois as duas aparecem 5 vezes no texto. :: Igual é só a frequência no texto.
E: Comum no texto e rara na coleção: peso alto.

Q: A vantagem do Transformer sobre as redes recorrentes, ao tratar textos longos, é que ele
- processa uma palavra por vez, na ordem do texto. :: Descreve as redes recorrentes.
+ relaciona todas as posições diretamente e em paralelo. :: A atenção não precisa percorrer passo a passo.
- dispensa qualquer informação de posição das palavras. :: Precisa da codificação posicional.
- tem custo que não cresce com o tamanho do texto. :: A atenção usual cresce com o quadrado do tamanho.
- usa filtros locais, como os das redes de imagem. :: Descreve as redes convolucionais.
E: Atenção liga pontos distantes sem passar pelo meio.

Q: Uma rede profunda com ativação sigmoide quase não ajusta as primeiras camadas durante o treino. O fenômeno e uma medida para reduzi-lo são
- sobreajuste e aumento do número de camadas. :: As camadas mal aprendem.
- vazamento de dados e nova divisão da base. :: Não explica a falta de ajuste das primeiras camadas.
+ gradiente que desaparece e uso de ReLU. :: Derivadas pequenas se multiplicam ao voltar pelas camadas.
- gradiente que explode e uso de sigmoide. :: O sintoma é de gradiente pequeno, e a sigmoide já é usada.
- partida a frio e coleta de novos usuários. :: É problema de recomendação.
E: ReLU, normalização e conexões residuais ajudam.

Q: Para extrair de notificações os nomes de bancos, pessoas e cidades, a tarefa de PLN é
- a análise de sentimento. :: Identifica a opinião expressa.
- a lematização das palavras. :: Leva a palavra à forma de dicionário.
- a sumarização automática. :: Produz um resumo.
+ o reconhecimento de entidades nomeadas. :: Localiza e classifica nomes no texto.
- a modelagem de tópicos. :: Descobre assuntos em uma coleção.
E: Quem, onde, qual organização: entidades.

Q: Sobre redes neurais e PLN, avalie as afirmativas a seguir.\nI. O dropout deve permanecer ativo no uso normal do modelo, para aumentar a precisão.\nII. A representação bag of words não guarda a ordem das palavras.\nIII. Sem ativação não linear, várias camadas lineares equivalem a uma.\nEstá correto o que se afirma em
- I, apenas. :: Na previsão, ele é desligado.
- II, apenas. :: A III também é verdadeira.
- I e III, apenas. :: A I é falsa.
+ II e III, apenas. :: Só há contagem, e composição de lineares é linear.
- I, II e III. :: A I é falsa.
E: model.eval() desliga o dropout.

## Flashcards
F: Softmax ou sigmoide na saída?
V: Softmax: uma entre várias. Sigmoide: binária ou várias ao mesmo tempo.
F: O que a retropropagação calcula?
V: Os gradientes da perda em relação aos pesos.
F: TF-IDF alto significa o quê?
V: Palavra frequente no texto e rara na coleção.
F: BERT ou GPT?
V: BERT lê os dois lados. GPT gera da esquerda para a direita.
