# 02. Proposta 1: regressão com séries temporais
@ 4 Estatística e econometria: regressão, séries temporais, estacionariedade e cointegração.

## Proposta
Escreva até 30 linhas, à mão, antes de abrir a resposta.

Uma equipe estimou, com 60 trimestres, o modelo ln(Crédito) = 2,1 - 0,08 x Juros + 0,50 x ln(PIB), em que Juros está em pontos percentuais. O erro-padrão do coeficiente de Juros é 0,02. O R² é 0,97, e a estatística de Durbin-Watson, 0,40. As três séries têm tendência. O relatório conclui: “o modelo é excelente, pois o R² é quase 1”.

a) Interprete os coeficientes de Juros e de ln(PIB) e avalie a significância do primeiro, pelo critério usual de 5%. (7 pontos)

b) Explique por que o R² alto não sustenta a conclusão do relatório, com base nos dados do caso. (7 pontos)

c) Indique os procedimentos para verificar e corrigir o problema. (6 pontos)

## Resposta modelo
a) Mantido o PIB constante, o aumento de 1 ponto percentual nos juros está associado a uma queda de cerca de 8% no crédito, pois a variável dependente está em logaritmo. O coeficiente de ln(PIB) é uma elasticidade: 1% a mais no PIB está associado a 0,5% a mais no crédito. A estatística do coeficiente de juros é t = -0,08 / 0,02 = -4. Como 4 é maior que o valor crítico, próximo de 2, rejeita-se, em princípio, a hipótese de efeito nulo.

b) O R² mede a parcela da variação explicada na amostra, e não a validade do modelo. As séries têm tendência, e séries não estacionárias podem mostrar R² alto mesmo sem relação real: é a regressão espúria. O Durbin-Watson de 0,40, distante de 2, indica forte autocorrelação positiva dos resíduos. Com isso, os erros-padrão usuais não são confiáveis, e a própria estatística t do item anterior fica comprometida. R² maior que o Durbin-Watson é um sinal conhecido desse problema.

c) Primeiro, testar a raiz unitária em cada série, por exemplo, com o teste ADF, cuja hipótese nula é a presença de raiz unitária. Se as séries forem integradas de ordem 1, testar a cointegração, pelos métodos de Engle-Granger ou Johansen. Se houver cointegração, a relação de longo prazo é válida e pode-se estimar um modelo de correção de erros. Se não houver, estimar o modelo com as séries em diferenças. Por fim, reavaliar a autocorrelação dos resíduos e usar erros-padrão robustos, se necessário.

## Grade de correção
Sugestão de grade, feita para estudo. A banca publica a sua própria.

• a) Juros: cerca de -8% por ponto, com o PIB constante (2). Elasticidade de 0,5 (2). t = -4 (2). Decisão (1).
• b) R² não prova validade (2). Tendência e regressão espúria (3). Durbin-Watson e autocorrelação (2).
• c) Teste de raiz unitária (2). Cointegração (2). Correção de erros ou diferenças (2).

Erros que custam pontos: dizer que o efeito dos juros é de 0,08%, chamar R² de probabilidade de acerto e parar em “fazer mais testes”, sem dizer quais.

## Questões
Q: No caso, o coeficiente -0,08 de Juros, em modelo com ln(Crédito), significa que 1 ponto percentual a mais nos juros está associado a
- queda de 0,08% no crédito. :: Faltou multiplicar por 100.
+ queda de cerca de 8% no crédito. :: Em log-nível, multiplica-se o coeficiente por 100.
- queda de 8 pontos no PIB. :: O coeficiente trata do crédito.
- queda de R$ 0,08 no crédito. :: Seria assim se o crédito estivesse em nível.
- queda de 0,8% no crédito. :: Erro de escala.
E: Log-nível: 100 x coeficiente, em %. Log-log: elasticidade.

Q: No caso, o Durbin-Watson de 0,40 indica
- ausência de autocorrelação nos resíduos. :: Isso ocorreria perto de 2.
- autocorrelação negativa nos resíduos. :: Isso ocorreria perto de 4.
- variância constante dos resíduos. :: O teste não mede isso.
- normalidade da distribuição dos resíduos. :: O teste não mede isso.
+ autocorrelação positiva nos resíduos. :: Valores próximos de 0 indicam essa situação.
E: 0: positiva. 2: nenhuma. 4: negativa.

Q: Uma resposta ao item b) afirma: “o R² de 0,97 está errado, pois foi mal calculado”. A avaliação dessa resposta é
- correta, pois R² não pode passar de 0,90. :: R² vai até 1.
- correta, pois modelos com log não têm R². :: Eles têm R².
+ incorreta, pois o R² pode estar certo e enganar. :: O problema é a relação espúria, e não a conta.
- incorreta, pois R² alto prova relação de causa. :: R² não prova causa.
- correta, pois R² só se usa em dados sem tendência. :: Ele é calculado, mas a leitura exige cuidado.
E: Conta certa, conclusão errada: ponto típico da FGV.

Q: Se os testes mostrarem que as séries são integradas de ordem 1 e cointegradas, o passo adequado é
+ estimar um modelo de correção de erros. :: Une o curto prazo ao equilíbrio de longo prazo.
- descartar a relação, por ser sempre espúria. :: A cointegração indica relação de longo prazo.
- aumentar o número de variáveis até R² = 1. :: Causaria sobreajuste.
- retirar o logaritmo de todas as variáveis. :: Não trata da não estacionariedade.
- usar só o último trimestre da amostra. :: Uma observação não permite estimar.
E: Cointegradas: correção de erros. Não cointegradas: diferenças.

Q: No teste ADF, o p-valor da série de crédito foi 0,64. A conclusão, a 5%, é que
- a série é estacionária, pois o p-valor é alto. :: A hipótese nula é a raiz unitária.
- a série é estacionária, pois rejeita-se a nula. :: Com 0,64, não se rejeita.
- a série não tem tendência, pois o p-valor é alto. :: O teste não permite essa conclusão.
+ não se rejeita a presença de raiz unitária. :: Não há evidência de estacionariedade.
- há cointegração entre o crédito e os juros. :: O teste foi feito em uma só série.
E: No ADF, p-valor alto é sinal de não estacionariedade.

Q: Para o item c), a resposta que mais pontua é a que
- diz que a equipe deve rever o modelo com cuidado. :: É vaga, sem procedimento.
- recomenda coletar dados de outros países. :: Não trata do problema.
- repete que o R² alto não é suficiente. :: Isso é do item b).
- cita dez testes, sem dizer para que servem. :: Lista sem uso não mostra domínio.
+ indica os testes, a ordem e a decisão em cada caso. :: Traz procedimento e consequência.
E: Procedimento bom tem “se... então...”.

## Flashcards
F: O que é regressão espúria?
V: Relação aparente entre séries não estacionárias, com R² alto e sem ligação real.
F: Hipótese nula do ADF?
V: Presença de raiz unitária.
F: Log-log dá o quê?
V: Elasticidade.
F: Durbin-Watson ideal?
V: Perto de 2.
