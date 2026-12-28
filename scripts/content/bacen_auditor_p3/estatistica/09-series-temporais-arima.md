# 09. Séries temporais e modelos ARIMA
@ Séries temporais: tendência, sazonalidade, estacionariedade e modelos ARIMA.

## Componentes
• Tendência: movimento de longo prazo.
• Sazonalidade: padrão que se repete em período fixo e conhecido (mês, dia da semana).
• Ciclo: oscilação sem período fixo.
• Irregular: o que sobra.

Aditivo: a amplitude sazonal é constante. Multiplicativo: a amplitude cresce com o nível. O logaritmo transforma o multiplicativo em aditivo.

## Estacionariedade
Estacionariedade fraca: média constante, variância constante e covariância que depende só da defasagem.

• Tendência determinística: retira-se a tendência (regressão no tempo).
• Tendência estocástica (raiz unitária): diferencia-se a série.

Passeio aleatório: Y(t) = Y(t−1) + e(t). A variância cresce com o tempo, e os choques são permanentes. A primeira diferença é ruído branco.

Regredir uma série com raiz unitária em outra, sem relação entre elas, costuma dar R² alto e t significativo: regressão espúria. A exceção é a cointegração, quando uma combinação das séries é estacionária.

## Testes de raiz unitária
• ADF: H0 = há raiz unitária (não estacionária). p-valor baixo favorece estacionariedade.
• KPSS: H0 = estacionária. É o contrário.

A inversão das hipóteses nulas é pegadinha frequente.

## Cointegração
Duas séries I(1) são cointegradas quando alguma combinação linear delas é estacionária. Há relação de longo prazo, e a regressão em nível faz sentido.

Engle-Granger: regrida uma na outra e aplique o ADF aos resíduos, com valores críticos próprios.
• Rejeitar H0: resíduos estacionários, séries cointegradas.
• Não rejeitar H0: resíduos com raiz unitária, regressão espúria.

## AR, MA e ARIMA
• AR(p): depende dos p valores passados. AR(1): Y(t) = c + φ·Y(t−1) + e(t), estacionário se |φ| < 1, com média c/(1 − φ).
• MA(q): depende dos q choques passados. É sempre estacionário.
• ARIMA(p, d, q): d é o número de diferenças.
• SARIMA (p,d,q)(P,D,Q)s: acrescenta a parte sazonal de período s.

## Identificação por FAC e FACP
• AR(p): FAC decai aos poucos, FACP corta após p.
• MA(q): FAC corta após q, FACP decai aos poucos.
• ARMA: as duas decaem.
• FAC que decai muito devagar: sinal de não estacionariedade.

Memorize: a parcial identifica o AR.

## Diagnóstico e previsão
Resíduos devem parecer ruído branco. Ljung-Box: H0 = sem autocorrelação. Aqui se deseja p-valor alto.

Entre candidatos, prefira menor AIC ou BIC e valide em período posterior ao do ajuste, nunca em amostra aleatória.

A previsão de um AR(1) estacionário converge para a média, e o intervalo se alarga com o horizonte até um limite. No passeio aleatório, a previsão é o último valor, e o intervalo cresce sem limite.

## Questões
Q: A variação mensal de um indicador é modelada por Y(t) = 2 + 0,6·Y(t−1) + e(t), com e(t) ruído branco de média zero. O último valor observado foi 10. A média de longo prazo do processo e a previsão para dois períodos à frente são, respectivamente,
- 2 e 6,8. :: 2 é a constante do modelo, e não a média do processo.
+ 5 e 6,8. :: Média 2/(1 − 0,6) = 5. Previsões: 2 + 6 = 8 e 2 + 4,8 = 6,8.
- 5 e 8,0. :: 8,0 é a previsão de um período à frente.
- 5 e 3,6. :: Eleva φ ao quadrado, mas esquece as constantes: 0,36 × 10.
- 3,3 e 6,8. :: Divide 2 por 0,6 em vez de por 1 − 0,6.
E: Para prever dois passos, use a previsão do primeiro. As previsões 8 e 6,8 caminham para a média 5.

Q: Aplicou-se à série mensal do saldo de crédito o teste ADF, com p-valor de 0,62, e o teste KPSS, com p-valor menor que 0,01. Com 5% de significância, a leitura conjunta adequada é que
- os testes se contradizem, pois um rejeita e o outro não rejeita sua hipótese nula. :: As nulas são opostas, então os resultados concordam.
- a série é estacionária, pois o ADF não rejeitou a hipótese nula. :: A nula do ADF é a presença de raiz unitária.
- a série é estacionária, pois o KPSS rejeitou a hipótese nula. :: A nula do KPSS é a própria estacionariedade.
- nada se conclui, pois seria preciso que os dois rejeitassem. :: Se os dois rejeitassem, haveria conflito.
+ há evidência de não estacionariedade nos dois testes, o que sugere diferenciar a série. :: ADF não rejeita raiz unitária e KPSS rejeita estacionariedade.
E: ADF e KPSS têm hipóteses nulas invertidas. Leia a nula antes de ler o p-valor.

Q: A função de autocorrelação de uma série estacionária decai gradualmente, sem corte nítido. A função de autocorrelação parcial tem valores significativos nas defasagens 1 e 2 e praticamente nulos a partir da terceira. O modelo sugerido por esse padrão é
- MA(2). :: No MA(2), o corte após 2 aparece na autocorrelação total, e não na parcial.
- ARMA(2,2). :: No misto, as duas funções decaem sem corte.
+ AR(2). :: A parcial corta após p, e a total decai.
- ARIMA(0,2,0). :: A série já é estacionária e não pede diferenças.
- AR(3). :: A terceira defasagem parcial já é nula.
E: A autocorrelação parcial mede o efeito direto de cada defasagem, descontadas as intermediárias. Por isso identifica a ordem do AR.

Q: Duas séries anuais sem relação econômica, ambas passeios aleatórios independentes, foram usadas em uma regressão em nível. O resultado apresentou R² de 0,88 e estatística t de 14, com Durbin-Watson de 0,15. Um relatório concluiu que uma variável explica a outra. O problema mais provável é
- multicolinearidade, corrigida com a exclusão do regressor. :: Há um só regressor.
- heterocedasticidade, corrigida com erros padrão robustos de White. :: Eles não corrigem as raízes unitárias.
- cointegração, que invalida a regressão em nível. :: Cointegração é o caso em que a regressão em nível faz sentido.
+ regressão espúria, e as séries deveriam ser analisadas em diferenças. :: Raízes unitárias geram R² e t altos sem relação real.
- sazonalidade, corrigida com variáveis dummy mensais. :: Os dados são anuais.
E: R² alto com Durbin-Watson muito baixo é o sinal clássico de regressão espúria.

Q: O volume mensal de transações de um sistema cresce ao longo dos anos. Em dezembro há sempre um pico, que era de cerca de 10 milhões acima da tendência no início da série e hoje é de cerca de 60 milhões, mantendo-se próximo de 20% do nível. Antes de ajustar um modelo com sazonalidade aditiva, o tratamento mais adequado é
+ aplicar o logaritmo, pois a amplitude sazonal é proporcional ao nível. :: O log converte efeito percentual constante em parcela constante.
- remover os meses de dezembro, por serem valores atípicos. :: O pico é regular e previsível, e não atípico.
- aplicar apenas a primeira diferença, que estabiliza a variância. :: A diferença trata a tendência, e não a amplitude crescente.
- padronizar a série pela média e desvio padrão globais. :: Mudança linear de escala não altera a proporção entre pico e nível.
- somar uma constante à série, para reduzir o peso dos picos. :: Constante desloca o nível, mas mantém a amplitude crescente.
E: Amplitude que cresce com o nível indica modelo multiplicativo. O log o torna aditivo.

Q: Ajustou-se um modelo SARIMA (0,1,1)(0,1,1)12 a uma série mensal. Sobre a notação, é correto afirmar que o modelo
- tem um termo autorregressivo comum e um sazonal, com 12 diferenças. :: O primeiro número de cada grupo, p e P, é zero.
- usa uma diferença comum e 12 diferenças sazonais. :: O 12 é o período. A ordem da diferença sazonal é 1.
- supõe série estacionária em nível, com dois termos de médias móveis. :: Os valores 1 no meio indicam diferenciação.
- tem uma média móvel de janela 12 aplicada para suavizar a série. :: MA no ARIMA é combinação de choques, e não suavização.
+ usa uma diferença comum e uma na defasagem 12, com termos de médias móveis comum e sazonal. :: d = 1, D = 1, q = 1 e Q = 1, com período 12.
E: Leia os grupos como (p,d,q) e (P,D,Q), seguidos do período sazonal.

Q: Depois de ajustar um ARIMA, a equipe aplicou o teste de Ljung-Box aos resíduos e obteve p-valor de 0,003. Um integrante comemorou: “p-valor baixo, modelo aprovado”. A avaliação correta é que
- o integrante tem razão, pois p-valor baixo confirma que os resíduos são ruído branco. :: Ruído branco é a hipótese nula, que foi rejeitada.
- o resultado indica resíduos não normais, o que impede qualquer previsão. :: O teste avalia autocorrelação, e não normalidade.
+ resta autocorrelação nos resíduos, e a especificação do modelo deve ser revista. :: A nula de ausência de autocorrelação foi rejeitada.
- o resultado indica raiz unitária nos resíduos, e basta diferenciar outra vez. :: Raiz unitária é avaliada por ADF ou KPSS.
- o teste não se aplica a resíduos, apenas à série original. :: O uso em resíduos é justamente o diagnóstico padrão.
E: No diagnóstico, deseja-se não rejeitar a nula do Ljung-Box. Informação que sobrou nos resíduos poderia estar no modelo.

Q: Dois modelos geram previsões para uma taxa: um AR(1) estacionário e um passeio aleatório sem tendência. O comitê pergunta o que esperar das previsões e dos intervalos em horizontes longos. É correto afirmar que
- nos dois modelos, a previsão converge para a média histórica. :: O passeio aleatório não tem média para a qual voltar.
+ a previsão do AR(1) tende à média, e a do passeio aleatório fica no último valor. :: Nos estacionários o choque se dissipa. No passeio, ele é permanente.
- nos dois modelos, a largura do intervalo é constante no horizonte. :: A incerteza cresce em ambos, com limite só no AR(1).
- a previsão do AR(1) fica no último valor, e a do passeio aleatório tende à média. :: Inverte os comportamentos.
- o intervalo do passeio aleatório se estabiliza, e o do AR(1) cresce sem limite. :: Também está invertido.
E: Estacionariedade significa retorno à média e incerteza limitada. Raiz unitária significa memória permanente e incerteza crescente.

Q: A inflação mensal anualizada de um setor, em %, é modelada por um AR(1): y(t) = c + 0,7·y(t−1) + e(t), em que e(t) é ruído branco de média zero. O relatório informa que a previsão do modelo para horizontes muito longos converge para 5%. A última observação disponível é 8%. O valor da constante c e a previsão para o próximo período são, respectivamente,
- 1,5 e 5,6. :: A previsão deixa de somar a constante: 0,7 × 8 = 5,6.
- 1,5 e 6,5. :: É a previsão para dois períodos à frente: 1,5 + 0,7 × 7,1.
+ 1,5 e 7,1. :: c = 5 × (1 − 0,7) = 1,5, e 1,5 + 0,7 × 8 = 7,1.
- 3,5 e 9,1. :: Calcula c como 5 × 0,7, em vez de 5 × (1 − 0,7).
- 5,0 e 10,6. :: Trata a média de longo prazo como se fosse a constante do modelo.
E: No AR(1) estacionário, a média de longo prazo é c/(1 − φ). A constante só coincide com a média quando φ é zero. A previsão parte do último valor e se aproxima da média a cada passo.

Q: As séries do crédito total e do produto de uma economia são ambas integradas de ordem 1. Um analista regrediu o logaritmo da primeira no da segunda e aplicou o teste ADF aos resíduos, obtendo estatística de −4,10. O valor crítico a 5% proposto por Engle e Granger para resíduos de regressão é −3,34. É correto concluir que as séries
- não são cointegradas, pois a rejeição da hipótese nula indica raiz unitária nos resíduos. :: No ADF, a hipótese nula é a presença de raiz unitária. Rejeitá-la indica estacionariedade.
- não são cointegradas, pois cada uma tem raiz unitária, o que torna espúria a regressão em nível. :: Ter raiz unitária é o ponto de partida. A cointegração é a exceção à regressão espúria.
+ são cointegradas, pois os resíduos são estacionários, embora cada série tenha raiz unitária. :: −4,10 é menor que −3,34, e se rejeita a raiz unitária nos resíduos.
- são cointegradas, pois os resíduos têm raiz unitária, assim como as duas séries. :: Resíduos com raiz unitária indicariam o contrário: regressão espúria.
- são estacionárias, pois a rejeição obtida nos resíduos se estende às séries originais. :: O teste trata da combinação das séries, e não de cada uma isoladamente.
E: Há cointegração quando séries não estacionárias têm uma combinação linear estacionária, sinal de relação de longo prazo. O teste é feito nos resíduos, com valores críticos próprios.

Q: Uma equipe prepara o manual interno de previsão de séries de meios de pagamento, com base na metodologia de Box e Jenkins. O revisor assinalou três trechos para conferência.\nAvalie as afirmativas a seguir e assinale (V) para a verdadeira e (F) para a falsa.\n( ) Um processo de médias móveis de ordem finita é estacionário, quaisquer que sejam os valores de seus coeficientes.\n( ) Ajustar um ARIMA(1,1,0) a uma série equivale a ajustar um AR(1) à sua primeira diferença.\n( ) A capacidade preditiva deve ser avaliada com observações sorteadas ao acaso de todo o período.\nAs afirmativas são, respectivamente,
- V – V – V. :: A terceira é falsa: o sorteio deixaria o modelo usar o futuro para prever o passado.
+ V – V – F. :: As duas primeiras são definições corretas. A validação deve respeitar a ordem do tempo.
- V – F – F. :: O termo do meio indica uma diferença, logo a segunda é verdadeira.
- F – V – F. :: A restrição sobre coeficientes vale para o AR. O MA finito é sempre estacionário.
- F – F – V. :: Erra as três classificações.
E: O MA finito é soma ponderada de poucos choques e tem média e variância constantes. Na validação de séries, treina-se em um período e testa-se em outro posterior.

## Flashcards
F: H0 do ADF e do KPSS?
V: ADF: raiz unitária. KPSS: estacionariedade.
F: Média de um AR(1) Y(t) = c + φ·Y(t−1) + e(t)?
V: c / (1 − φ), se |φ| < 1.
F: Qual função corta no AR(p)? E no MA(q)?
V: AR: parcial (FACP). MA: total (FAC).
F: O que se deseja no Ljung-Box dos resíduos?
V: p-valor alto, sem autocorrelação.
F: Sinal clássico de regressão espúria?
V: R² alto com Durbin-Watson muito baixo, em séries não estacionárias.
F: Amplitude sazonal cresce com o nível. O que fazer?
V: Aplicar log, porque o modelo é multiplicativo.
