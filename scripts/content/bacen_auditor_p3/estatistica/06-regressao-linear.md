# 06. Regressão linear simples e múltipla
@ Econometria aplicada: regressão linear simples e múltipla; pressupostos, resíduos, multicolinearidade e diagnóstico.

## Modelo e estimação
Y = β0 + β1·X1 + ... + βk·Xk + erro

Mínimos quadrados ordinários (MQO) escolhe os coeficientes que minimizam a soma dos quadrados dos resíduos. Na regressão simples:

b1 = cov(X,Y)/var(X) e b0 = ȳ − b1·x̄

A reta sempre passa pelo ponto das médias. Resíduo é o observado menos o previsto: é a versão calculável do erro, que não se observa.

## Como interpretar coeficientes
• Nível-nível: X aumenta 1 unidade, e Y muda, em média, b unidades, mantidas constantes as demais variáveis.
• Log-nível (ln Y em X): 1 unidade a mais em X muda Y em cerca de 100·b %.
• Log-log: elasticidade. X aumenta 1%, e Y muda cerca de b %.
• Dummy: diferença média em relação à categoria de referência.

Com intercepto, use k − 1 dummies para k categorias. Usar todas gera multicolinearidade perfeita (armadilha das dummies).

## Pressupostos e o que cada falha causa
• Exogeneidade: erro não relacionado com os X. Se falha (variável omitida, simultaneidade, erro de medida em X), os coeficientes ficam viesados. É a falha mais grave.
• Ausência de multicolinearidade perfeita. Se falha, não há solução única.
• Homocedasticidade (variância constante do erro) e ausência de autocorrelação. Se falham, os coeficientes seguem não viesados, com regressores exógenos, mas os erros padrão usuais ficam errados. Usam-se erros robustos.
• Normalidade dos erros: importa para testes em amostras pequenas. Não é exigida para ausência de viés.

Com exogeneidade, sem multicolinearidade perfeita, com homocedasticidade e sem autocorrelação, MQO é o melhor estimador linear não viesado (Gauss-Markov). Normalidade não entra nessa lista.

## Ajuste e testes
R² = 1 − SQR/SQT, em que SQR é a soma dos quadrados dos resíduos e SQT a soma total. É a fração da variação de Y explicada. Nunca cai quando se inclui uma variável, mesmo inútil.

R² ajustado = 1 − [SQR/(n − k − 1)] / [SQT/(n − 1)]. Penaliza variáveis a mais e pode cair.

• Teste t: um coeficiente por vez.
• Teste F: todos os coeficientes de inclinação conjuntamente.

Fórmulas que a FGV pede com números:
• t = coeficiente / erro padrão. Na regressão simples, n − 2 graus de liberdade.
• Intervalo: coeficiente ± t·erro padrão. Se contém o zero, não há significância.
• F = (R²/k) / [(1 − R²)/(n − k − 1)].
• Na regressão simples com intercepto, R² = r².

## Multicolinearidade e diagnóstico
Correlação alta entre os X infla os erros padrão. Não causa viés nem prejudica necessariamente a previsão. VIF = 1/(1 − R²j), em que R²j vem da regressão de Xj contra os demais. Valores acima de 5 ou 10 acendem alerta.

Sintoma clássico: F significativo e R² alto, com nenhum t significativo.

Diagnóstico:
• resíduos × previstos em funil: heterocedasticidade (Breusch-Pagan, White);
• resíduos × previstos em curva: forma funcional errada;
• Durbin-Watson perto de 2: sem autocorrelação de primeira ordem; perto de 0: positiva; perto de 4: negativa;
• alavancagem mede X incomum; distância de Cook mede influência no ajuste.

## Viés de variável omitida
O sinal do viés é o produto de dois sinais: efeito da omitida sobre Y × correlação da omitida com X.

Exemplo: omitir "garantia" ao estudar juros e risco. Se a garantia reduz os juros (−) e aparece mais em clientes arriscados (+), o viés no coeficiente do risco é negativo: o efeito parece menor do que é.

## Questões
Q: Um modelo explica o spread de crédito, em pontos percentuais, por meio do porte da instituição, do prazo médio da carteira, em anos, e da inadimplência, em pontos percentuais. O coeficiente estimado da inadimplência foi 0,8, com p-valor de 0,001. A interpretação adequada desse coeficiente é que
- a inadimplência explica 80% da variação do spread. :: Isso seria leitura de R², e não de coeficiente.
- um aumento de 1% na inadimplência eleva o spread em 0,8%. :: Leitura de elasticidade, válida só no modelo log-log.
- a inadimplência causa aumento do spread, dado o p-valor baixo. :: Significância não elimina variável omitida nem causalidade reversa.
+ um ponto a mais de inadimplência está associado a 0,8 ponto a mais de spread, com porte e prazo constantes. :: É o efeito parcial no modelo em nível.
- a correlação entre inadimplência e spread é de 0,8. :: O coeficiente tem unidade e não se limita ao intervalo de −1 a 1.
E: Na regressão múltipla, cada coeficiente é um efeito parcial, na unidade de Y por unidade de X.

Q: Em uma regressão linear simples do custo operacional Y sobre o número de processos X, obtiveram-se: média de X igual a 5, média de Y igual a 20, variância de X igual a 4 e covariância entre X e Y igual a 12. O valor previsto de Y para X = 7 é
- 21. :: Calcula 3 × 7 e esquece o intercepto.
+ 26. :: b1 = 12/4 = 3, b0 = 20 − 15 = 5 e 5 + 21 = 26.
- 41. :: Usa a média de Y como intercepto: 20 + 21.
- 104. :: Usa a covariância como inclinação: 20 + 12 × 7.
- 23. :: Avança só uma unidade a partir da média, mas X vai de 5 a 7.
E: Atalho: a reta passa por (5; 20). Duas unidades a mais em X somam 2 × 3 = 6.

Q: Uma regressão com 26 observações e 5 variáveis explicativas, além do intercepto, apresentou soma total de quadrados de 500 e soma de quadrados dos resíduos de 125. Um analista quer comparar esse modelo com outro, de número diferente de variáveis. O R² e o R² ajustado são, respectivamente,
- 0,25 e 0,06. :: 0,25 é a fração não explicada.
- 0,75 e 0,75. :: O ajuste penaliza as 5 variáveis e reduz o valor.
- 0,75 e 0,80. :: O R² ajustado não supera o R².
- 0,75 e 0,70. :: Usou 21 graus de liberdade, esquecendo de descontar o intercepto.
+ 0,75 e 0,69. :: 1 − (125/20)/(500/25) = 1 − 6,25/20 = 0,6875.
E: Os graus de liberdade dos resíduos são n − k − 1 = 20. Para comparar modelos de tamanhos diferentes, o ajustado é preferível ao R².

Q: No gráfico de resíduos contra valores previstos de uma regressão por mínimos quadrados, a dispersão dos resíduos cresce à medida que o valor previsto aumenta, formando um funil. Não há sinal de curvatura, e os regressores são considerados exógenos. A consequência e o tratamento usual são:
- coeficientes viesados, o que exige incluir termo quadrático. :: O funil afeta a variância, e termo quadrático trata curvatura.
- coeficientes inconsistentes, o que exige variáveis instrumentais. :: Instrumentos tratam endogeneidade, descartada no enunciado.
+ erros padrão usuais inválidos, o que recomenda erros padrão robustos. :: Heterocedasticidade compromete a inferência, e não a ausência de viés.
- multicolinearidade, o que recomenda excluir variáveis. :: Ela se detecta entre regressores, com VIF, e não nesse gráfico.
- autocorrelação dos resíduos, o que recomenda diferenciar a série. :: Autocorrelação aparece na ordem temporal dos resíduos.
E: Heterocedasticidade deixa os coeficientes não viesados, mas ineficientes, e distorce os testes t e F.

Q: Um modelo para o custo de captação inclui ativo total, patrimônio e número de clientes, todos fortemente relacionados entre si. O teste F global tem p-valor de 0,0001 e o R² é 0,86, mas nenhum coeficiente é individualmente significativo. Na regressão do ativo total contra as outras duas variáveis, o R² foi 0,90. É correto afirmar que
+ há multicolinearidade, com VIF do ativo total igual a 10. :: 1/(1 − 0,90) = 10. O F alto com t baixos é o sintoma típico.
- há multicolinearidade, com VIF do ativo total igual a 1,11. :: Calcula 1/0,90 em vez de 1/(1 − 0,90).
- há contradição entre os testes, o que indica erro de cálculo. :: O F avalia o conjunto, e o t avalia a contribuição isolada.
- os coeficientes são viesados, e o modelo não serve para previsão. :: Multicolinearidade imperfeita não gera viés, e a previsão pode ser boa.
- há heterocedasticidade, pois os erros padrão estão inflados. :: A inflação vem da redundância entre os regressores.
E: Com variáveis que andam juntas, o modelo sabe que o conjunto importa, mas não separa o efeito de cada uma.

Q: Deseja-se medir o efeito da educação financeira (X) sobre a poupança (Y). A renda, que não está disponível, tem efeito positivo sobre a poupança. Na população estudada, os programas de educação financeira foram direcionados a pessoas de menor renda. Em uma regressão simples de Y sobre X, o coeficiente estimado tende a
- superestimar o efeito, pois a renda tem efeito positivo sobre a poupança. :: Considera só um dos dois sinais.
- ser não viesado, desde que a amostra seja grande. :: O viés de variável omitida não desaparece com n.
- ser não viesado, mas com erro padrão maior. :: Isso valeria se renda e X não fossem correlacionados.
+ subestimar o efeito, pois a renda aumenta a poupança e é menor entre os participantes. :: Sinal do viés: (+) × (−) = negativo.
- superestimar o efeito, pois a correlação entre renda e X é negativa. :: O sinal negativo da correlação leva à subestimação.
E: O viés tem o sinal do efeito da omitida sobre Y multiplicado pelo da sua correlação com X.

Q: Em um modelo cuja variável dependente é o logaritmo natural do salário, o coeficiente de anos de experiência, medidos em nível, é 0,05. Em outro modelo, com logaritmo natural da demanda por crédito e logaritmo natural da taxa de juros, o coeficiente da taxa é −1,2. As interpretações corretas são, respectivamente:
- um ano a mais eleva o salário em R$ 0,05; juros 1% maiores reduzem a demanda em 1,2 unidade. :: Lê os dois modelos como se fossem em nível.
- 1% a mais de experiência eleva o salário em 5%; juros 1% maiores reduzem a demanda em 1,2%. :: A experiência está em anos, e não em log.
+ um ano a mais eleva o salário em cerca de 5%; juros 1% maiores reduzem a demanda em cerca de 1,2%. :: Log-nível é semielasticidade e log-log é elasticidade.
- um ano a mais eleva o salário em cerca de 5%; juros 1 ponto maiores reduzem a demanda em 120%. :: No log-log, a variação de X é percentual, e não em pontos.
- um ano a mais eleva o salário em 0,05%; juros 1% maiores reduzem a demanda em cerca de 1,2%. :: No log-nível, multiplica-se o coeficiente por 100.
E: Veja quais variáveis estão em log. O log em Y dá variação percentual de Y, e o log em X dá variação percentual de X.

Q: Um modelo com intercepto inclui a região da instituição, que assume cinco categorias: Norte, Nordeste, Centro-Oeste, Sudeste e Sul. Um programador criou cinco variáveis dummy, uma por região, e o software informou matriz singular. A correção adequada e a leitura resultante são:
- substituir as dummies por um código de 1 a 5, cujo coeficiente mede o efeito médio da região. :: Impõe ordem e distância a uma variável nominal.
+ retirar uma dummy, e cada coeficiente passa a medir a diferença em relação à região retirada. :: Elimina a dependência exata com o intercepto e define a referência.
- retirar uma dummy, e cada coeficiente passa a medir a média de Y na respectiva região. :: Isso ocorreria sem intercepto e sem outros regressores.
- padronizar as cinco dummies, para eliminar a multicolinearidade. :: A dependência linear permanece após a padronização.
- aumentar a amostra, pois a multicolinearidade perfeita desaparece com mais dados. :: A soma das dummies é 1 em qualquer amostra.
E: As cinco dummies somam exatamente a coluna do intercepto. É a armadilha das dummies.

Q: Um analista ajustou, com 18 observações mensais, uma regressão linear simples do spread bancário (y) sobre um indicador de risco (x). Os pressupostos do modelo clássico, inclusive a normalidade dos erros, são considerados válidos. O coeficiente estimado de x foi 1,20, com erro padrão de 0,50.\nQuantis de t com 2,5% em cada cauda: 2,120 (16 graus) e 2,101 (18 graus). Com 5% em cada cauda: 1,746 (16 graus). Na normal, 1,96 deixa 2,5% em cada cauda.\nO intervalo de 95% de confiança para o efeito de x sobre y e a conclusão a 5% são
- [0,22; 2,18], e o efeito é significante. :: Usa 1,96, da normal, com apenas 18 observações.
- [0,15; 2,25], e o efeito é significante. :: Usa 18 graus de liberdade, sem descontar os dois coeficientes estimados.
- [0,33; 2,07], e o efeito é significante. :: Usa 1,746, que produz um intervalo de 90%.
+ [0,14; 2,26], e o efeito é significante. :: 1,20 ± 2,120 × 0,50, e o intervalo não contém o zero.
- [0,14; 2,26], e o efeito não é significante. :: O intervalo está certo, mas a referência é o zero, que ficou de fora.
E: Na regressão simples, são n − 2 graus de liberdade, pois se estimam intercepto e inclinação. O coeficiente é significante a 5% quando o intervalo de 95% exclui o zero.

Q: Em uma nota técnica sobre os determinantes do crédito, a equipe estimou modelos por mínimos quadrados ordinários, com intercepto, e incluiu um quadro com as propriedades do método. O revisor precisa apontar o que está correto antes da publicação.\nAvalie as afirmativas a seguir.\nI. Na regressão linear simples, o R² é igual ao quadrado do coeficiente de correlação de Pearson entre as duas variáveis.\nII. A inclusão de uma variável irrelevante, mantidos os mesmos dados, pode reduzir o R² do modelo.\nIII. A homocedasticidade é condição necessária para que os estimadores dos coeficientes sejam não viesados.\nEstá correto o que se afirma em
+ I, apenas. :: Só a I vale. O R² nunca cai com variável adicional, e a variância do erro não afeta o viés.
- I e II, apenas. :: Quem pode cair é o R² ajustado, que penaliza variáveis a mais.
- I e III, apenas. :: Com heterocedasticidade, os coeficientes seguem não viesados. O problema está nos erros padrão.
- II e III, apenas. :: Aceita as duas falsas e rejeita a única verdadeira.
- I, II e III. :: Confunde R² com R² ajustado e eficiência com ausência de viés.
E: A ausência de viés depende da exogeneidade dos regressores. A homocedasticidade é necessária para a eficiência do método e para a validade dos erros padrão usuais.

Q: Uma regressão múltipla explica a rentabilidade de 65 instituições por meio de 4 variáveis, além do intercepto, e apresentou R² igual a 0,40. Um diretor considera o valor baixo e pergunta se o modelo, como um todo, explica alguma coisa. A equipe aplicou o teste F de significância global, com 5% de significância e valor crítico aproximado de 2,53. A estatística do teste e a conclusão são:
- 0,67, com 4 e 60 graus de liberdade; o modelo não é significativo. :: Calcula R²/(1 − R²) sem dividir pelos graus de liberdade.
+ 10,0, com 4 e 60 graus de liberdade; ao menos uma inclinação difere de zero. :: (0,40/4)/(0,60/60) = 0,10/0,01 = 10,0, acima de 2,53.
- 10,0, com 4 e 60 graus de liberdade; todas as inclinações diferem de zero. :: O cálculo está certo, mas a alternativa do teste F é “ao menos uma”, e não “todas”.
- 10,8, com 4 e 65 graus de liberdade; ao menos uma inclinação difere de zero. :: Usa n no denominador, em vez de n − k − 1 = 60.
- 40,0, com 1 e 60 graus de liberdade; todas as inclinações diferem de zero. :: Não divide o R² pelas 4 variáveis e exagera a conclusão.
E: F = (R²/k)/[(1 − R²)/(n − k − 1)]. Um R² moderado pode ser altamente significativo. O teste global não diz quais variáveis importam: para isso servem os testes t.

## Flashcards
F: Heterocedasticidade gera viés nos coeficientes?
V: Não. Invalida os erros padrão usuais e tira a eficiência.
F: Qual falha de pressuposto causa viés?
V: Endogeneidade: variável omitida relacionada a X, simultaneidade ou erro de medida em X.
F: Fórmula do VIF?
V: 1 / (1 − R²j), com R²j da regressão de Xj contra os demais X.
F: F significativo com todos os t não significativos sugere o quê?
V: Multicolinearidade.
F: Durbin-Watson perto de 2, 0 e 4?
V: Sem autocorrelação, positiva e negativa.
F: Sinal do viés de variável omitida?
V: Efeito da omitida sobre Y × correlação da omitida com X.
F: Gauss-Markov exige normalidade?
V: Não.
