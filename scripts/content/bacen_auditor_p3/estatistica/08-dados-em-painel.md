# 08. Dados em painel
@ Econometria aplicada: dados em painel.

## O que é um painel
As mesmas unidades (instituições, municípios) observadas em vários períodos. Notação: Y com índice i para a unidade e t para o tempo.

• Balanceado: todas as unidades em todos os períodos. Desbalanceado: faltam observações.
• Vantagem: controlar características não observadas que não mudam no tempo, como cultura de risco ou localização.

Cortes repetidos com unidades diferentes a cada período não formam painel.

## Três abordagens
Modelo: Y(it) = β·X(it) + a(i) + u(it), em que a(i) é o efeito da unidade.

• Pooled (MQO empilhado): ignora a(i). É viesado se a(i) se relaciona com X.
• Efeitos fixos: permite que a(i) se relacione com X. Usa só a variação dentro de cada unidade (desvios em relação à própria média) ou uma dummy por unidade.
• Efeitos aleatórios: supõe a(i) não relacionado com X. É mais eficiente e estima variáveis constantes no tempo, mas é inconsistente se a suposição falha.

## O que efeitos fixos não fazem
• Não estimam o efeito de variável constante no tempo (região, tipo de controle), que some na subtração da média.
• Não controlam o que muda no tempo e foi omitido.

Efeitos fixos de tempo captam choques comuns a todas as unidades em cada período, como uma mudança da Selic.

Com N unidades, T períodos e k regressores, efeitos fixos por unidade deixam NT − N − k graus de liberdade.

## Teste de Hausman
H0: a(i) não se relaciona com os regressores. Os dois estimadores são consistentes, e efeitos aleatórios é preferível pela eficiência.

Rejeitar H0: use efeitos fixos.

## Erros padrão
Observações da mesma unidade ao longo do tempo tendem a ser correlacionadas. Tratá-las como independentes subestima os erros padrão. Use erros agrupados (clusterizados) por unidade.

## Questões
Q: Um painel de 90 instituições em 12 trimestres é usado para estimar o efeito do capital regulatório sobre o crescimento do crédito. A equipe acredita que a cultura de risco de cada instituição, não observada e praticamente constante no período, influencia tanto o capital quanto o crédito. O estimador adequado e sua justificativa são:
- pooled, pois empilhar os dados aumenta a amostra e elimina o efeito não observado. :: Mais observações não removem o viés da cultura de risco.
- efeitos aleatórios, pois o efeito não observado varia entre as instituições. :: Variar entre unidades é comum aos dois modelos. O que decide é a relação com X.
- efeitos aleatórios, pois a cultura de risco se relaciona com o capital. :: Essa relação é exatamente o que invalida o modelo.
+ efeitos fixos, pois removem características constantes, ainda que relacionadas ao capital. :: Subtrair a média de cada instituição elimina o termo a(i).
- efeitos fixos, pois a cultura de risco não se relaciona com o capital. :: Sem relação, efeitos aleatórios seria mais eficiente. O enunciado diz o contrário.
E: A pergunta decisiva é se o efeito não observado se relaciona com os regressores. Se sim, efeitos fixos.

Q: Após estimar um modelo de efeitos fixos por instituição, um diretor pede o coeficiente da variável “controle estatal”, que não mudou para nenhuma instituição durante o período. O software omitiu a variável. A explicação correta é que
- a variável foi omitida por não ser significativa. :: O software não descarta variável por p-valor.
+ sua variação dentro de cada instituição é nula, e ela é absorvida pelo efeito fixo. :: Ao subtrair a média da unidade, a coluna vira zero.
- o painel é desbalanceado, o que impede estimar variáveis binárias. :: Desbalanceamento não causa isso, e binárias que mudam são estimáveis.
- a variável é endógena e só poderia entrar em primeira diferença. :: Em primeira diferença ela também se anula.
- faltou incluir efeitos fixos de tempo para identificá-la. :: Efeitos de tempo não recuperam o que é constante por unidade.
E: Efeitos fixos aprendem com mudanças dentro da unidade. O que não muda não pode ser separado do efeito da unidade.

Q: O teste de Hausman comparou os estimadores de efeitos fixos e aleatórios de um painel de cooperativas e resultou em p-valor de 0,002. Ao nível de 5%, a decisão adequada é
- adotar efeitos aleatórios, pois a hipótese nula favorece esse modelo e foi confirmada. :: Com p-valor de 0,002, a nula foi rejeitada.
- adotar o modelo pooled, pois os dois estimadores diferem entre si. :: A diferença aponta para efeitos fixos, e não para ignorar o efeito.
+ adotar efeitos fixos, pois há evidência de relação entre efeitos individuais e regressores. :: A rejeição indica que efeitos aleatórios é inconsistente.
- adotar efeitos fixos, pois o teste provou que não há efeitos individuais. :: O teste pressupõe efeitos individuais e avalia sua relação com X.
- adotar efeitos aleatórios, por ser mais eficiente em qualquer situação. :: Eficiência não compensa a inconsistência.
E: Em Hausman, a nula é a boa situação para efeitos aleatórios. Rejeitar leva a efeitos fixos.

Q: Um painel simplificado tem duas instituições e dois períodos. Na instituição P, (X; Y) passou de (2; 10) para (4; 14). Na instituição Q, passou de (1; 30) para (3; 34). Observa-se que Q tem X menor e Y muito maior que P. A estimativa de β por efeitos fixos de instituição é
- negativa, pois a instituição com menor X tem maior Y. :: Usa a comparação entre instituições, que efeitos fixos descarta.
- 0, pois as duas relações se compensam. :: Dentro de cada instituição a relação é positiva, e nada se compensa.
- 4, pois Y aumentou 4 em cada instituição. :: Faltou dividir pela variação de X.
- 1, pois o desvio de X em relação à média é 1. :: Usa só X e ignora que o desvio de Y é 2.
+ 2, pois cada unidade a mais de X veio com 2 de Y em cada instituição. :: Variação de 4 em Y para 2 em X, nas duas.
E: A comparação entre unidades daria sinal errado por causa do nível próprio de cada uma. É o viés que efeitos fixos eliminam.

Q: Em um painel mensal de instituições de pagamento, a taxa básica de juros, igual para todas em cada mês, afeta a variável de interesse. Outros choques comuns também ocorreram. Para controlar todos os choques comuns sem precisar medi-los, a equipe deve
+ incluir efeitos fixos de tempo, ciente de que a taxa básica não terá coeficiente próprio. :: As dummies de mês absorvem tudo o que é igual para todas no mês.
- incluir efeitos fixos de instituição, que absorvem choques comuns de cada mês. :: Eles absorvem o que é constante no tempo, e não o que muda por mês.
- incluir efeitos fixos de tempo e a taxa básica, para separar os dois efeitos. :: A taxa é combinação exata das dummies de mês e não é identificada.
- usar efeitos aleatórios, que dispensam controle de choques comuns. :: O modelo não resolve choques comuns por si.
- excluir os meses em que houve choque, para manter o painel balanceado. :: Perde informação e não trata os demais meses.
E: Efeito de unidade controla o que não muda no tempo. Efeito de tempo controla o que não muda entre unidades.

Q: Um pesquisador estimou, por mínimos quadrados, um painel com 50 instituições e 40 trimestres, usando a fórmula usual de erro padrão, que trata as 2.000 observações como independentes. Os resíduos de cada instituição são positivamente correlacionados ao longo do tempo, assim como o regressor principal. O efeito mais provável e a correção são:
- coeficientes viesados, corrigidos com mais trimestres. :: Correlação dos erros, por si só, não gera viés.
- erros padrão superestimados, corrigidos com erros agrupados por trimestre. :: O usual é subestimar, e a correlação descrita está na instituição.
- erros padrão corretos, pois 2.000 observações bastam para a normalidade. :: Normalidade aproximada não corrige a dependência.
+ erros padrão subestimados, corrigidos com erros agrupados por instituição. :: Observações repetidas trazem menos informação nova do que a fórmula supõe.
- erros padrão subestimados, corrigidos com a exclusão das instituições maiores. :: Porte não é a causa da dependência.
E: Quarenta trimestres da mesma instituição não equivalem a quarenta instituições. O agrupamento reconhece isso.

Q: Para estimar o efeito da concentração bancária sobre o custo do crédito, uma equipe montou um painel de municípios observados por dez anos e comparou os estimadores de efeitos fixos e de efeitos aleatórios.\nAvalie as afirmativas a seguir.\nI. O estimador de efeitos fixos por município elimina o viés de qualquer variável omitida, inclusive as que mudam ao longo do tempo.\nII. O estimador de efeitos aleatórios permite estimar o coeficiente de características do município constantes no período, como a região.\nIII. A não rejeição da hipótese nula no teste de Hausman prova que o estimador de efeitos fixos é inconsistente.\nEstá correto o que se afirma em
- I, apenas. :: Os efeitos fixos só removem o que é constante no tempo em cada município.
+ II, apenas. :: Os efeitos aleatórios não descartam a variação entre municípios, e por isso estimam variáveis constantes.
- I e II, apenas. :: A I é falsa: fatores omitidos que variam no tempo continuam a causar viés.
- II e III, apenas. :: A III é falsa: sob a hipótese nula, os dois são consistentes, e efeitos aleatórios é mais eficiente.
- I, II e III. :: Atribui aos efeitos fixos um alcance que não têm e lê mal o teste de Hausman.
E: Efeitos fixos protegem contra omitidas constantes no tempo. O preço é perder os coeficientes dessas variáveis. No Hausman, não rejeitar favorece efeitos aleatórios pela eficiência, e não condena os fixos.

Q: Três instituições foram observadas em dois anos. Entre o primeiro e o segundo, as variações do indicador de capital (X) foram 1, 2 e 3, e as do crédito concedido (Y) foram 5, 4 e 5, na mesma ordem. O modelo supõe um efeito não observado constante para cada instituição e nenhum choque comum de tempo, de modo que a regressão em primeiras diferenças é estimada sem intercepto. A estimativa do coeficiente de X é
- 0,0. :: É a inclinação com intercepto, que equivaleria a incluir um efeito de tempo.
+ 2,0. :: (1×5 + 2×4 + 3×5)/(1² + 2² + 3²) = 28/14.
- 2,3. :: Divide a soma das variações de Y pela de X: 14/6.
- 2,9. :: Calcula a média das três razões entre variação de Y e variação de X.
- 28,0. :: É a soma dos produtos, sem dividir pela soma dos quadrados de X.
E: A primeira diferença elimina o efeito fixo da instituição. Sem intercepto, o estimador de mínimos quadrados é a soma dos produtos dividida pela soma dos quadrados do regressor.

Q: Um painel balanceado acompanha 40 cooperativas durante 20 trimestres. Será estimado um modelo de efeitos fixos por cooperativa, sem efeitos de tempo, com 3 variáveis explicativas que mudam ao longo dos trimestres. Para calcular a variância residual, a equipe precisa dos graus de liberdade do modelo. O valor correto é
- 797. :: Desconta só as 3 inclinações: 800 − 3.
- 796. :: Desconta 3 inclinações e um intercepto comum, como no modelo empilhado.
- 760. :: Desconta os 40 efeitos fixos e esquece as 3 inclinações.
+ 757. :: 40 × 20 = 800 observações, menos 40 efeitos e menos 3 inclinações.
- 738. :: Desconta também 19 efeitos de tempo, que o modelo não inclui.
E: Cada efeito fixo é um parâmetro estimado, mesmo quando o programa calcula tudo por desvios da média e não os exibe. Por isso, os graus de liberdade são NT − N − k.

## Flashcards
F: Efeitos fixos ou aleatórios: o que decide?
V: Se o efeito não observado se relaciona com os regressores. Se sim, fixos.
F: H0 do teste de Hausman?
V: O efeito individual não se relaciona com os regressores. Rejeitar leva a efeitos fixos.
F: Por que efeitos fixos não estimam variável constante no tempo?
V: Porque ela some quando se subtrai a média da unidade.
F: O que captam os efeitos fixos de tempo?
V: Choques comuns a todas as unidades em cada período.
F: Por que agrupar erros padrão por unidade?
V: Porque observações da mesma unidade são correlacionadas.
