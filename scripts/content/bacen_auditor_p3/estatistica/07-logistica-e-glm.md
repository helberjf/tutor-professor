# 07. Regressão logística e modelos lineares generalizados
@ Econometria aplicada: regressão logística e modelos lineares generalizados.

## Por que não usar regressão linear para resposta binária
Com Y igual a 0 ou 1, a reta pode prever probabilidades abaixo de 0 ou acima de 1, a variância do erro depende de X e o efeito é forçado a ser constante. A logística modela a probabilidade por uma curva em S.

## Modelo logístico
Chance (odds) = p / (1 − p)

logit(p) = ln[p/(1 − p)] = β0 + β1·X1 + ...

p = 1 / (1 + e^(−η)), em que η é a combinação linear.

• O coeficiente β é a variação no log da chance.
• e^β é a razão de chances (odds ratio): fator que multiplica a chance quando X aumenta 1 unidade, com o resto constante.
• e^β > 1 aumenta a chance, < 1 reduz, = 1 não altera.

Razão de chances não é razão de probabilidades. Com p = 0,20, a chance é 0,25. Dobrada, vira 0,50, e a nova probabilidade é 0,50/1,50 = 33%, e não 40%. As duas razões só se aproximam em eventos raros.

O efeito na probabilidade varia: é maior perto de p = 0,5 e menor nos extremos.

## Estimação e comparação
Estima-se por máxima verossimilhança, e não por mínimos quadrados.

Deviance mede a falta de ajuste: menor é melhor. Para modelos encaixados, a queda da deviance segue qui-quadrado, com graus de liberdade iguais ao número de parâmetros acrescentados (teste da razão de verossimilhança).

AIC e BIC comparam modelos penalizando a complexidade. Menor é melhor.

## Modelos lineares generalizados (GLM)
Três componentes:
1. Aleatório: distribuição de Y na família exponencial.
2. Sistemático: preditor linear η = Xβ.
3. Função de ligação: g(μ) = η, que conecta a média ao preditor.

• Normal com ligação identidade: regressão linear.
• Binomial com logit: logística.
• Poisson com log: contagens.
• Gama com log: valores positivos assimétricos, como custos e severidade de perdas.

## Contagens: exposição e superdispersão
Se as unidades têm exposições diferentes (número de clientes, tempo), inclui-se ln(exposição) como offset, com coeficiente fixo em 1. Assim modela-se a taxa. Na Poisson com log, e^β é a razão de taxas.

A Poisson supõe variância igual à média. Se a variância é maior (superdispersão), os erros padrão ficam pequenos demais e aparecem falsos significativos. Soluções: binomial negativa ou quasi-Poisson.

## Questões
Q: Um modelo logístico estima a probabilidade de inadimplência em 12 meses. O coeficiente da variável “atraso anterior” (1 = sim, 0 = não) é 0,693, com as demais variáveis mantidas constantes. Sabendo que e^0,693 ≈ 2, a interpretação correta é que o atraso anterior
- aumenta a probabilidade de inadimplência em 69,3 pontos percentuais. :: O coeficiente está na escala do logit, e não na da probabilidade.
- dobra a probabilidade de inadimplência, qualquer que seja o cliente. :: O fator 2 vale para a chance. A probabilidade cresce menos.
+ dobra a chance de inadimplência, na comparação com clientes sem atraso. :: e^β é a razão de chances.
- aumenta a chance de inadimplência em 69,3%. :: O aumento é de 100%, pois a razão é 2.
- eleva a probabilidade de inadimplência para cerca de 67%. :: Supõe chance inicial igual a 1, o que não foi dito.
E: Na logística, exponencie o coeficiente e fale em chance. Só traduza em probabilidade com um ponto de partida.

Q: Um cliente tem probabilidade de 20% de contratar determinado produto. O modelo logístico informa que certa ação de comunicação multiplica por 2 a chance de contratação. Após a ação, a probabilidade desse cliente será de aproximadamente
- 40%. :: Aplica o fator à probabilidade, e não à chance.
- 50%. :: 0,50 é a nova chance, que ainda precisa ser convertida.
- 25%. :: 0,25 é a chance inicial.
- 22%. :: Soma 2 pontos percentuais, sem relação com o modelo.
+ 33%. :: Chance 0,20/0,80 = 0,25. Dobrada, 0,50. Probabilidade 0,50/1,50.
E: O caminho é sempre probabilidade, chance, multiplicação e volta à probabilidade.

Q: O logit da probabilidade de atraso de uma remessa é dado por η = −2 + 0,5X, em que X é o número de sistemas de origem. Considerando e^(−1) ≈ 0,368, ao passar de X = 4 para X = 6, a probabilidade estimada de atraso
+ sobe de 50% para cerca de 73%. :: η passa de 0 para 1, e 1/(1 + 0,368) ≈ 0,731.
- sobe de 50% para 100%. :: Trata o logit como se fosse a própria probabilidade.
- sobe de 0% para 100%. :: Logit zero corresponde a 50%, e não a 0%.
- sobe de 27% para 50%. :: Seria o caso de X passar de 2 para 4.
- sobe de 50% para cerca de 82%. :: Corresponde a η = 1,5. Com X = 6, η vale 1.
E: Logit zero é o ponto médio da curva, com p = 0,5. A probabilidade nunca chega a 0 ou 1.

Q: O número anual de reclamações de cada instituição será modelado em função de características do serviço. As instituições têm quantidades muito diferentes de clientes, e o interesse é comparar taxas de reclamação por cliente. A especificação mais adequada, em um modelo linear generalizado, é
- distribuição normal com ligação identidade, e número de clientes na resposta. :: Contagem não é normal, e clientes são exposição, e não resposta.
- distribuição binomial com ligação logit, sem ajuste pelo número de clientes. :: Um cliente pode reclamar várias vezes, e a exposição foi ignorada.
- distribuição de Poisson com ligação log, sem ajuste pelo número de clientes. :: Compara totais, e as maiores pareceriam piores só pelo porte.
+ distribuição de Poisson com ligação log e o log do número de clientes como offset. :: O offset transforma o modelo de contagem em modelo de taxa.
- distribuição gama com ligação log e o número de clientes como offset. :: A gama é contínua e positiva, e o offset deve estar em log.
E: ln(contagem) = ln(exposição) + Xβ equivale a ln(contagem/exposição) = Xβ.

Q: Em um modelo de Poisson para o número de incidentes operacionais por instituição, a média condicional estimada é próxima de 4, mas a variância observada é próxima de 15. Quase todos os coeficientes aparecem como significativos. O diagnóstico e a providência adequados são:
- subdispersão, com troca pela distribuição binomial. :: A variância está acima da média, e não abaixo.
- multicolinearidade, com exclusão das variáveis de maior VIF. :: Multicolinearidade reduziria a significância individual.
+ superdispersão, com uso de binomial negativa ou quasi-Poisson. :: Variância maior que a média torna os erros padrão da Poisson pequenos demais.
- superdispersão, sem consequência para os testes, pois os coeficientes são estimados por máxima verossimilhança. :: Os testes usam erros padrão que ficam subestimados.
- heterocedasticidade, com troca da ligação log pela identidade. :: A Poisson já prevê variância que muda com a média. O excesso é que é o problema.
E: A Poisson impõe variância igual à média. Verifique isso antes de confiar nos p-valores.

Q: Para prever o descumprimento de um limite regulatório, comparam-se dois modelos logísticos encaixados. O modelo reduzido tem deviance de 240. O modelo completo acrescenta três variáveis e tem deviance de 228. O valor crítico da qui-quadrado a 5% é 3,84 com 1 grau, 7,81 com 3 graus e 9,49 com 4 graus de liberdade. A conclusão é que as três variáveis
- não melhoram o ajuste, pois a deviance diminuiu. :: Queda da deviance é melhora do ajuste.
+ melhoram significativamente o ajuste, pois 12 supera 7,81. :: 240 − 228 = 12, com 3 graus, um por parâmetro acrescentado.
- não melhoram o ajuste, pois a queda relativa foi de apenas 5%. :: O teste usa a queda absoluta, e não a relativa.
- melhoram o ajuste, e cada uma delas é individualmente significativa. :: O teste é conjunto. Basta uma contribuir.
- não podem ser avaliadas, pois a deviance só compara modelos não encaixados. :: É o contrário: esse teste exige modelos encaixados.
E: É o teste da razão de verossimilhança. Para modelos não encaixados, usam-se critérios como AIC e BIC.

Q: Sobre a estrutura dos modelos lineares generalizados, um analista precisa justificar a escolha da ligação log em um modelo de severidade de perdas operacionais, com distribuição gama. A afirmação correta é que a função de ligação
- transforma cada observação de Y antes do ajuste, como na regressão sobre ln(Y). :: A ligação atua sobre a média, e não sobre os dados.
- define a distribuição de probabilidade da variável resposta. :: Isso cabe ao componente aleatório.
- exige que a variância da resposta seja constante. :: Na gama, a variância cresce com o quadrado da média.
- garante que os coeficientes sejam obtidos por mínimos quadrados ordinários. :: Os GLM usam máxima verossimilhança.
+ relaciona a média da resposta ao preditor linear e, no caso do log, mantém a média positiva. :: g(μ) = η, com μ = e^η sempre maior que zero.
E: ln E(Y) é diferente de E(ln Y). O GLM modela a média na escala original e dispensa a retransformação.

Q: Dois modelos logísticos para a probabilidade de descumprimento de prazo foram ajustados às mesmas 1.000 observações. O modelo A tem 3 parâmetros e log-verossimilhança máxima de −210. O modelo B tem 5 parâmetros e log-verossimilhança máxima de −206. Os modelos não são encaixados, e a escolha será feita por critérios de informação.\nConsidere AIC = 2k − 2·ln(L), BIC = k·ln(n) − 2·ln(L) e ln(1.000) = 6,9.\nÉ correto afirmar que o modelo preferido é
- A, tanto pelo AIC quanto pelo BIC. :: Pelo AIC, B vence: 422 contra 426.
- B, tanto pelo AIC quanto pelo BIC. :: Pelo BIC, A vence: 440,7 contra 446,5.
- A pelo AIC e B pelo BIC. :: Inverte os critérios. O BIC é o que mais penaliza os dois parâmetros a mais do segundo modelo.
+ B pelo AIC e A pelo BIC. :: AIC: 422 contra 426. BIC: 446,5 contra 440,7. Menor é melhor.
- B pelo AIC, sem que o BIC possa ser usado. :: Os dois critérios servem a modelos não encaixados ajustados aos mesmos dados.
E: Os dois critérios partem do mesmo ajuste e diferem na penalidade por parâmetro: 2 no AIC e ln(n) no BIC. Com n a partir de 8, o BIC é mais severo e tende a modelos menores.

Q: Uma equipe apresentou à diretoria um modelo de regressão logística que estima a probabilidade de uma instituição entregar informações fora do prazo. Instituições com probabilidade estimada acima de 0,5 recebem um aviso preventivo. A razão de chances da variável “possui equipe dedicada” foi 0,8.\nAvalie as afirmativas a seguir e assinale (V) para a verdadeira e (F) para a falsa.\n( ) Possuir equipe dedicada reduz em 20% a probabilidade de atraso, qualquer que seja a instituição.\n( ) Os coeficientes são usualmente estimados por máxima verossimilhança.\n( ) Reduzir de 0,5 para 0,3 o limite que dispara o aviso altera os coeficientes estimados.\nAs afirmativas são, respectivamente,
- V – V – F. :: A primeira é falsa: 0,8 multiplica a chance p/(1 − p), e não a probabilidade.
- V – F – V. :: Erra as três classificações.
+ F – V – F. :: Só a segunda vale. Razão de chances não é de probabilidades, e o limite vem depois do ajuste.
- F – V – V. :: O limite de decisão é aplicado às probabilidades já estimadas e não refaz o modelo.
- F – F – F. :: Nega a máxima verossimilhança, que é o método usual da logística.
E: O modelo entrega probabilidades. O limite de decisão é uma escolha posterior, ligada ao custo de cada erro. Mudá-lo altera quem é avisado, e não os coeficientes.

Q: O número anual de reclamações por instituição é modelado por uma regressão de Poisson com ligação logarítmica: ln(λ) = −5 + 0,7·D + ln(C), em que D vale 1 para instituições que operam só por canais digitais e 0 para as demais, e C é o número de clientes, incluído como offset.\nSe necessário, use e^(−5) = 0,0067, e^(−4,3) = 0,0136 e e^(0,7) = 2,0.\nPara uma instituição que opera só por canais digitais e tem 2.000 clientes, o número esperado de reclamações no ano é, aproximadamente,
- 2. :: É a razão de taxas entre digitais e demais, e não uma contagem esperada.
- 13. :: Ignora o termo de D: 2.000 × 0,0067 é o valor de uma instituição não digital.
- 14. :: É a taxa por mil clientes, sem multiplicar pelos 2.000.
+ 27. :: 2.000 × e^(−4,3) = 2.000 × 0,0136 ≈ 27.
- 54. :: Multiplica de novo por 2, contando duas vezes o efeito do canal digital.
E: O offset entra com coeficiente 1, e a contagem esperada é exposição vezes taxa. O exponencial do coeficiente de D compara taxas: as digitais têm cerca do dobro.

## Flashcards
F: O que é e^β na regressão logística?
V: Razão de chances para 1 unidade a mais de X, com as demais constantes.
F: Converter chance em probabilidade?
V: p = chance / (1 + chance).
F: Três componentes de um GLM?
V: Distribuição da resposta, preditor linear e função de ligação.
F: Para que serve o offset?
V: Ajustar pela exposição e modelar taxas, com coeficiente fixo em 1.
F: Sinal de superdispersão e solução?
V: Variância maior que a média. Binomial negativa ou quasi-Poisson.
F: Graus de liberdade do teste entre modelos encaixados?
V: Número de parâmetros acrescentados.
