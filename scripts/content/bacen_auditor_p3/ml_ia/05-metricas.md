# 05. Métricas e desbalanceamento
@ 6 Matriz de confusão, acurácia, precisão, revocação, especificidade, F1, ROC-AUC, curva precisão-revocação e RMSE; desbalanceamento.

## Matriz de confusão
• Precisão = VP / (VP + FP): dos apontados, quantos eram.
• Revocação = VP / (VP + FN): dos que eram, quantos foram achados.
• Especificidade = VN / (VN + FP).
• F1 = 2 x P x R / (P + R).
• Acurácia: acertos / total. Engana com classe rara.

Perder um caso custa caro? Revocação. Alarme falso custa caro? Precisão.

## Curvas e corte
Baixar o corte aumenta a revocação e costuma reduzir a precisão.

ROC: revocação contra taxa de falso positivo. AUC 0,5 é acaso. Com classe muito rara, prefira a curva precisão-revocação.

## Regressão e classe rara
MAE: média dos módulos. RMSE: pune erros grandes, na unidade do alvo. R²: parte da variação explicada.

Classe rara: pesos, mais exemplos da rara (SMOTE) ou menos da comum, só no treino. Ajuste também o corte.

## Questões
Q: Um modelo avaliou 1.000 transações. Das 50 fraudes, apontou 40. Também apontou 60 transações legítimas. A precisão e a revocação são, respectivamente,
- 80% e 40%. :: As medidas estão trocadas.
- 67% e 80%. :: 40 / 60 não é a precisão.
- 40% e 93%. :: 93% é a acurácia: (40 + 890) / 1.000.
- 80% e 94%. :: 94% é a especificidade aproximada: 890 / 950.
+ 40% e 80%. :: 40 / 100 e 40 / 50.
E: Precisão olha os apontados. Revocação olha os reais.

Q: Em uma base com 0,5% de fraudes, um modelo que nunca aponta fraude tem acurácia de
- 50% e revocação de 50%. :: Não corresponde às proporções.
- 0,5% e revocação zero. :: A acurácia conta os legítimos certos.
- 99,5% e precisão de 100%. :: Sem casos apontados, a precisão nem é definida.
+ 99,5% e revocação zero. :: Acerta todos os legítimos e não acha nenhuma fraude.
- 99,5% e revocação de 100%. :: Nenhuma fraude foi achada.
E: Acurácia alta pode esconder um modelo inútil.

Q: Em uma triagem de casos de lavagem de dinheiro, deixar passar um caso é muito mais grave do que revisar um alerta falso. A equipe deve
- priorizar a precisão e elevar o corte. :: Reduz alertas falsos e perde casos.
- priorizar a acurácia e manter o corte em 0,5. :: Engana com classe rara.
- priorizar o RMSE e baixar o corte. :: RMSE é métrica de regressão.
+ priorizar a revocação e baixar o corte. :: Acha mais casos, ao custo de mais alertas.
- priorizar a especificidade e elevar o corte. :: Foca em não incomodar os legítimos.
E: O custo do erro escolhe a métrica e o corte.

Q: Um classificador tem precisão de 50% e revocação de 100%. O seu F1 é de, aproximadamente,
- 0,75. :: É a média aritmética.
- 0,50. :: É só a precisão.
+ 0,67. :: 2 x 0,5 x 1 / 1,5 = 0,667.
- 0,33. :: Faltou multiplicar por 2.
- 1,00. :: É só a revocação.
E: A média harmônica puxa para o menor valor.

Q: Dois modelos de previsão têm o mesmo MAE. O primeiro tem RMSE bem maior. Isso indica que o primeiro
+ comete alguns erros muito grandes. :: O quadrado dá mais peso aos erros grandes.
- foi avaliado como classificador. :: As duas são métricas de regressão.
- tem unidade diferente da variável prevista. :: O RMSE usa a unidade do alvo.
- comete sempre erros do mesmo tamanho. :: Nesse caso, RMSE e MAE seriam iguais.
- é melhor, pois o RMSE deve ser alto. :: RMSE menor é melhor.
E: RMSE muito acima do MAE: procure erros extremos.

Q: A equipe aplicou SMOTE em toda a base e só depois separou treino e teste. O problema é que
- a divisão deveria ocorrer duas vezes, para equilibrar. :: Não corrige o vazamento.
+ o teste recebeu exemplos criados a partir do treino. :: A avaliação fica otimista e irreal.
- o teste deveria ter só exemplos artificiais. :: O teste deve refletir a realidade.
- o SMOTE só pode ser aplicado na classe mais comum. :: Ele cria exemplos da classe rara.
- o SMOTE reduz o número de registros da base. :: Ele aumenta.
E: Reamostre só o treino. O teste fica como no mundo real.

Q: Um modelo tem ROC-AUC de 0,95 em uma base com 0,1% de positivos, mas quase todos os alertas são falsos. A explicação é que
- a curva ROC usa a precisão no eixo vertical. :: Usa a revocação.
- o modelo inverteu as classes na hora de prever. :: Nesse caso, a AUC seria menor que 0,5.
- a ROC-AUC mede a proporção de alertas verdadeiros. :: Essa é a precisão.
- a ROC-AUC de 0,95 equivale a um modelo ao acaso. :: O acaso é 0,5.
+ a taxa de falso positivo é baixa, mas incide sobre muitos negativos. :: 1% de um grupo enorme supera os poucos positivos.
E: Classe muito rara: olhe a curva precisão-revocação.

Q: Sobre avaliação de modelos, avalie as afirmativas a seguir.\nI. Elevar o corte de decisão tende a reduzir a revocação.\nII. A especificidade mede a parcela de positivos corretamente identificados.\nIII. A ROC-AUC avalia a ordenação dos casos, sem depender de um único corte.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Ela mede a parcela de negativos corretos.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Menos casos são apontados, e a AUC percorre todos os cortes.
- II e III, apenas. :: A II é falsa.
E: Positivos achados: revocação. Negativos certos: especificidade.

## Flashcards
F: Precisão ou revocação?
V: Precisão: dos apontados, quantos eram. Revocação: dos reais, quantos foram achados.
F: Quando a acurácia engana?
V: Com classes desbalanceadas.
F: MAE ou RMSE?
V: RMSE pune mais os erros grandes.
F: Onde aplicar SMOTE?
V: Só no treino, depois da divisão.
F: AUC de 0,5 indica o quê?
V: Desempenho igual ao acaso.
