# 04. Validação, sobreajuste e regularização
@ 6 Treino, validação e teste; validação cruzada; hiperparâmetros; regularização L1 e L2; sobreajuste, subajuste, viés e variância.

## Três partes
• Treino: aprende os parâmetros.
• Validação: escolhe hiperparâmetros e modelo.
• Teste: mede uma vez, no fim. Se escolher por ele, ele deixa de ser neutro.

Validação cruzada k-fold: k rodadas, e cada parte valida uma vez. Estratificada: mantém a proporção das classes. No tempo: treine no passado, valide no futuro.

## Viés e variância
• Subajuste: erro alto no treino e no teste. Viés alto. Modelo mais rico, mais variáveis.
• Sobreajuste: erro baixo no treino e alto no teste. Variância alta. Mais dados, modelo mais simples, regularização.

## Regularização
• L1 (lasso): soma dos módulos. Zera coeficientes e seleciona variáveis.
• L2 (ridge): soma dos quadrados. Encolhe, mas não zera. Boa com variáveis correlacionadas.
• Elastic net: mistura as duas.

Lambda maior: mais simples. Parâmetro é aprendido. Hiperparâmetro é escolhido antes: grade, sorteio ou busca bayesiana.

## Questões
Q: Um modelo tem erro de 24% no treino e 25% no teste, e a meta é 10%. O diagnóstico e a ação adequados são
- subajuste e retirada de variáveis relevantes. :: Aumentaria o viés.
- sobreajuste e coleta de mais registros iguais. :: Não há diferença entre treino e teste.
+ subajuste e uso de modelo mais flexível. :: Erra muito até no que já viu.
- vazamento e nova divisão dos dados. :: Vazamento daria resultado bom demais.
- sobreajuste e uso de regularização mais forte. :: Os erros são próximos, e regularizar pioraria.
E: Treino ruim: viés. Só o teste ruim: variância.

Q: Entre 300 variáveis, muitas são irrelevantes, e a equipe quer que o próprio modelo linear descarte parte delas. A regularização indicada é a
- L1, que mantém todos os coeficientes iguais. :: Ela não iguala coeficientes.
+ L1, que pode levar coeficientes a zero. :: Faz seleção de variáveis.
- L2, que pode levar coeficientes a zero. :: L2 encolhe, mas em regra não zera.
- L2, que elimina as variáveis correlacionadas. :: Ela divide o peso entre elas.
- L1, que aumenta os coeficientes mais altos. :: A penalidade reduz os coeficientes.
E: Lasso corta. Ridge encolhe.

Q: Uma equipe testou 80 combinações de hiperparâmetros, escolheu a de melhor resultado no conjunto de teste e informou esse resultado como estimativa em produção. O erro é que
- a escolha deveria usar o pior resultado no teste. :: O teste não deve participar da escolha.
- hiperparâmetros devem ser aprendidos no treino. :: São definidos antes do treino e escolhidos na validação.
- o teste deveria ter sido usado também para treinar. :: Eliminaria qualquer medida neutra.
+ o teste foi usado na escolha, e a estimativa ficou otimista. :: Deveria escolher na validação e testar uma vez.
- o número de combinações deveria ser maior que cem. :: Aumentaria o problema.
E: Quem escolhe não pode ser o juiz final.

Q: Para prever a demanda mensal por dinheiro em espécie, uma validação cruzada misturou os meses ao acaso. A crítica correta é que
- a validação cruzada só pode ser usada em classificação. :: Também serve à regressão.
- a mistura aumenta o número de parâmetros do modelo. :: Não altera os parâmetros.
- os meses deveriam ter o mesmo valor em cada parte. :: Não há essa exigência.
- a validação deveria usar apenas o primeiro mês. :: Um mês não basta para avaliar.
+ o modelo treinou com meses futuros para prever passados. :: Em séries, a validação deve respeitar o tempo.
E: Janela que avança: treina até t, valida depois de t.

Q: Em uma validação cruzada com 5 partes e 1.000 registros, em cada rodada o modelo treina com
- 950 registros e valida com 50. :: Seria o caso de 20 partes.
- 200 registros e valida com 800. :: Os papéis estão trocados.
+ 800 registros e valida com 200. :: Quatro partes treinam, e uma valida.
- 500 registros e valida com 500. :: Seria o caso de duas partes.
- 1.000 registros e valida com 200. :: A parte de validação não entra no treino.
E: Cada registro valida uma vez e treina k - 1 vezes.

Q: O aumento do parâmetro de regularização de um modelo linear tende a
+ aumentar o viés e reduzir a variância. :: O modelo fica mais simples e estável.
- reduzir o viés e a variância ao mesmo tempo. :: Há troca entre os dois.
- aumentar o viés e a variância ao mesmo tempo. :: A variância cai.
- reduzir o viés e aumentar a variância. :: Seria o efeito de reduzir a penalidade.
- manter os dois e acelerar o treinamento. :: A penalidade altera o ajuste.
E: Penalidade demais leva ao subajuste.

Q: Em uma base com 1% de fraudes, algumas partes da validação cruzada ficaram sem nenhuma fraude. A solução é
- validar só nas partes que tiverem fraudes. :: Desperdiça dados e distorce a média.
+ usar a validação estratificada, que mantém a proporção. :: Cada parte terá cerca de 1% de fraudes.
- trocar a classificação por uma regressão linear. :: Não resolve a divisão.
- retirar as fraudes de todas as partes da base. :: Elimina o que se quer prever.
- usar mais partes, com menos registros em cada. :: Aumentaria a chance de partes sem fraude.
E: Classe rara pede estratificação.

Q: Sobre ajuste de modelos, avalie as afirmativas a seguir.\nI. A profundidade máxima de uma árvore é um hiperparâmetro.\nII. Coletar mais dados é a principal solução para o subajuste.\nIII. A busca aleatória pode achar boas combinações com menos testes que a grade.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Mais dados ajudam sobretudo o sobreajuste.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: É definida antes do treino, e o sorteio cobre melhor o espaço.
- II e III, apenas. :: A II é falsa.
E: Modelo simples demais continua simples com mais dados.

## Flashcards
F: Validação ou teste?
V: Validação escolhe. Teste mede uma vez, no fim.
F: L1 ou L2?
V: L1 zera coeficientes. L2 encolhe.
F: Sobreajuste em números?
V: Erro baixo no treino e alto no teste.
F: Parâmetro ou hiperparâmetro?
V: Aprendido no treino; definido antes dele.
