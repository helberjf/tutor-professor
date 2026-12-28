# 01. Estatística descritiva: variáveis, posição, dispersão, forma e associação
@ População, amostra, parâmetros, estatísticas, tipos de variáveis e escalas; estatística descritiva; medidas de posição, dispersão, forma e associação; distribuições de frequência.

## População, amostra, parâmetro e estatística
População é o conjunto completo que interessa. Amostra é a parte observada. Parâmetro é um número da população, fixo e em geral desconhecido (μ, σ, p). Estatística é uma função da amostra, que varia de amostra para amostra (x̄, s, p̂).

Exemplo: a inadimplência média de todas as operações registradas no SCR é parâmetro. A média de 2.000 operações sorteadas é estatística.

A FGV troca os dois nomes no enunciado. Pergunte: o número veio de todos ou de alguns?

## Tipos de variáveis e escalas
• Nominal: só rótulo, sem ordem. Ex.: segmento, UF, código da instituição.
• Ordinal: há ordem, mas a distância entre níveis não tem significado. Ex.: classificação de risco de AA a H.
• Intervalar: a distância tem significado, mas o zero é convenção. Ex.: temperatura em °C, ano do calendário.
• Razão: o zero é ausência da grandeza, e "o dobro" faz sentido. Ex.: saldo, prazo em dias, número de transações.

Quantitativa discreta vem de contagem. Contínua vem de medição.

Pegadinha: código numérico não é variável quantitativa. Média de CNPJ não existe.

## Posição e dispersão
• Média: usa todos os valores e é sensível a extremos.
• Mediana: valor central dos dados ordenados. É resistente a extremos.
• Moda: valor mais frequente. É a única que serve para dado nominal.
• Variância amostral: s² = Σ(x − x̄)² / (n − 1). Na população, divide-se por N.
• Desvio padrão: raiz da variância, na mesma unidade dos dados.
• Coeficiente de variação: CV = desvio padrão / média. Sem unidade, compara grupos de médias diferentes.
• Intervalo interquartil: IQR = Q3 − Q1, resistente a extremos.

Transformação Y = aX + b: a média vira a·x̄ + b, o desvio padrão é multiplicado por |a| e a variância por a². Somar constante não altera a dispersão.

## Forma e boxplot
• Assimetria positiva (cauda à direita): em geral, moda < mediana < média. É o padrão de renda, saldo e perda.
• Assimetria negativa (cauda à esquerda): em geral, média < mediana < moda.
• Curtose mede o peso das caudas. Cauda pesada significa mais valores extremos do que a normal prevê.

No boxplot, as cercas ficam em Q1 − 1,5·IQR e Q3 + 1,5·IQR. O bigode vai até o último dado observado dentro da cerca, e não até a cerca. Pontos fora dela são candidatos a outlier, não erros comprovados.

## Associação
Covariância indica o sentido da relação linear, mas depende das unidades. A correlação de Pearson padroniza: r = cov(X,Y) / (sx·sy), entre −1 e 1.

• r = 0 indica ausência de relação linear. Pode existir relação curva perfeita.
• Mudar a unidade (somar constante ou multiplicar por número positivo) não altera r.
• Spearman aplica Pearson aos postos. Capta relação monótona, inclusive curva, e resiste a extremos.
• Correlação não prova causa.

## Dados agrupados em classes
Média: Σ(ponto médio × frequência) / n.

Mediana por interpolação: L + [(n/2 − F) / f] · h, em que L é o limite inferior da classe mediana, F a frequência acumulada antes dela, f a sua frequência e h a amplitude.

Os dois resultados são aproximações, porque os valores individuais se perderam.

## Questões
Q: Um auditor prepara o dicionário de uma base de supervisão com quatro campos: (I) código identificador da instituição, com oito dígitos; (II) classificação interna de risco, de 1 (muito baixo) a 5 (muito alto); (III) ano de início das atividades; (IV) saldo da carteira de crédito, em reais. Ele precisa registrar a escala de medida de cada campo para definir quais estatísticas são admissíveis. A classificação correta, na ordem apresentada, é:
- razão, ordinal, intervalar e razão. :: O código tem dígitos, mas é rótulo. Não admite soma nem razão.
- nominal, intervalar, razão e razão. :: A distância entre as notas 1 e 2 pode diferir da distância entre 4 e 5, e o ano não tem zero absoluto.
+ nominal, ordinal, intervalar e razão. :: Código é rótulo; nota de risco tem só ordem; ano tem distância, mas zero convencional; saldo tem zero absoluto.
- ordinal, ordinal, razão e intervalar. :: O código não expressa ordem, e o saldo zero significa ausência de saldo.
- nominal, ordinal, razão e intervalar. :: Inverte os dois últimos: é o saldo, e não o ano, que tem zero absoluto.
E: A escala depende do significado do número, e não de ele ser escrito com algarismos.

Q: Os tempos de resposta, em minutos, de sete chamados de uma equipe foram registrados como 2, 3, 3, 4, 5, 6 e 47. Na revisão da base, descobriu-se que o último valor havia sido digitado errado: o correto era 7. Todos os demais registros foram confirmados. Comparando as estatísticas antes e depois da correção, é correto afirmar que
- a média cai de 10 para cerca de 4,3 e a mediana cai de 5 para 4. :: A mediana é o quarto valor ordenado, 4, nas duas versões.
- a média e a mediana caem, e apenas a moda permanece em 3. :: A mediana não caiu, porque o valor corrigido continua sendo o maior.
- a média permanece em 10, pois o número de observações não mudou. :: A soma caiu de 70 para 30, então a média mudou.
+ a média cai de 10 para cerca de 4,3, com mediana e moda inalteradas. :: 70/7 = 10 e 30/7 ≈ 4,29. A mediana segue 4 e a moda segue 3.
- a mediana cai de 10 para 4, com média e moda inalteradas. :: Troca os papéis: 10 era a média, e é ela que muda.
E: A média usa todos os valores. A mediana depende só da posição central, por isso resiste ao erro no extremo.

Q: Uma área de monitoramento compara a estabilidade do volume diário de operações de dois participantes. O participante Alfa tem média de 200 mil operações e desvio padrão de 40 mil. O participante Beta tem média de 50 mil operações e desvio padrão de 15 mil. O relatório deve indicar qual deles é mais variável em termos relativos ao próprio porte. A conclusão correta é que
- Alfa é mais variável, pois seu desvio padrão supera o de Beta em 25 mil operações. :: Compara dispersão absoluta, que cresce com o porte.
+ Beta é mais variável, com coeficiente de variação de 30%, contra 20% de Alfa. :: 15/50 = 30% e 40/200 = 20%.
- Alfa é mais variável, com coeficiente de variação de 5, contra 3,3 de Beta. :: Calculou média dividida por desvio, o inverso do CV.
- ambos têm a mesma variabilidade relativa, pois as médias são proporcionais aos desvios. :: As razões são diferentes: 0,20 e 0,30.
- a comparação é inviável, pois as médias dos participantes são diferentes. :: Médias diferentes são justamente o caso de uso do CV.
E: O coeficiente de variação divide o desvio padrão pela média e permite comparar grupos de tamanhos distintos.

Q: Uma tarifa X, em reais, cobrada por instituições de pagamento tem média 20 e desvio padrão 5. Uma proposta regulatória simula a nova tarifa Y = 1,2X + 4 para todas as instituições. A equipe quer saber como a proposta altera a dispersão e a associação da tarifa com o número de clientes, variável que não muda. É correto afirmar que
- o desvio padrão passa a 10 e a correlação com o número de clientes aumenta. :: A constante 4 não entra no desvio, e a correlação não muda.
- a variância passa a 30 e a correlação permanece a mesma. :: A variância é multiplicada por 1,2² = 1,44, e não por 1,2.
- o desvio padrão passa a 6 e a correlação é multiplicada por 1,2. :: O desvio está certo, mas a correlação não depende de escala.
- a variância passa a 40 e a correlação diminui. :: Somou a constante à variância, o que não se faz.
+ a variância passa a 36 e a correlação permanece a mesma. :: 25 × 1,44 = 36. Transformação linear com fator positivo preserva r.
E: Em Y = aX + b, a dispersão responde só a “a”, e a correlação só mudaria de sinal se “a” fosse negativo.

Q: Ao analisar as perdas operacionais de um conjunto de instituições, um relatório informa: moda de R$ 12 mil, mediana de R$ 30 mil e média de R$ 95 mil. Um gestor pede uma medida de posição que represente a perda de uma instituição típica e uma leitura da forma da distribuição. A resposta mais adequada é:
- assimetria negativa, com a média como melhor resumo da instituição típica. :: A média acima da mediana aponta cauda à direita.
- assimetria positiva, com a média como melhor resumo, por usar todos os dados. :: Usar todos os dados é a razão de a média ser puxada pelas perdas gigantes.
+ assimetria positiva, com a mediana como melhor resumo da instituição típica. :: Moda < mediana < média indica cauda à direita, e a mediana resiste a ela.
- simetria com outliers, com a moda como melhor resumo. :: Em distribuição simétrica unimodal as três medidas seriam próximas.
- assimetria negativa, com a mediana como melhor resumo. :: A medida está certa, mas o sinal da assimetria está invertido.
E: A média é deslocada na direção da cauda. Poucas perdas muito altas a afastam do caso típico.

Q: Um analista calculou correlação de Pearson igual a zero entre a taxa de utilização do limite de crédito e a rentabilidade de um conjunto de carteiras. No gráfico de dispersão, porém, a rentabilidade é baixa nos dois extremos de utilização e alta no meio, em um padrão simétrico de U invertido. A interpretação correta é que
- as variáveis são independentes, pois a correlação é nula. :: Independência implica correlação nula, mas a volta não vale.
- houve erro de cálculo, pois padrão visível exige correlação diferente de zero. :: Pearson só mede a parte linear, que aqui se cancela.
- a correlação de Spearman seria próxima de −1, por captar relações curvas. :: Spearman capta relação monótona, e esta sobe e depois desce.
- a covariância é positiva, embora a correlação seja nula. :: As duas têm sempre o mesmo sinal e se anulam juntas.
+ não há associação linear, mas há forte associação não linear. :: As metades crescente e decrescente se compensam no cálculo de Pearson.
E: Correlação zero significa ausência de relação linear, e não ausência de relação. Por isso o gráfico vem antes do coeficiente.

Q: No painel de prazos de análise de processos, em dias, o primeiro quartil é 20 e o terceiro quartil é 36. Os quatro maiores valores observados são 52, 58, 61 e 75. O boxplot segue a regra usual de 1,5 vez o intervalo interquartil. Sobre o lado superior do gráfico, é correto afirmar que
+ o bigode termina em 58, com dois pontos marcados além dele. :: A cerca é 36 + 24 = 60. O maior dado dentro dela é 58, e 61 e 75 ficam fora.
- o bigode termina em 60, com dois pontos marcados além dele. :: 60 é a cerca. O bigode para em um dado observado.
- o bigode termina em 52, com três pontos marcados além dele. :: 58 está abaixo de 60, portanto dentro da cerca.
- o bigode termina em 75, pois ele sempre alcança o valor máximo. :: Isso só ocorre quando não há pontos além da cerca.
- os valores 61 e 75 devem ser excluídos, pois são erros de registro. :: Outlier é sinal para investigar, e não prova de erro.
E: IQR = 36 − 20 = 16 e 1,5 × 16 = 24. A cerca define o corte, mas o bigode vai até um valor existente.

Q: A distribuição do atraso, em dias, de 50 remessas de informação foi publicada apenas em classes: 0 a 10 (10 remessas), 10 a 20 (20 remessas), 20 a 30 (15 remessas) e 30 a 40 (5 remessas). Supondo dados uniformemente distribuídos em cada classe, a média e a mediana estimadas são, em dias, respectivamente:
- 17,5 e 18,0. :: Os valores estão trocados.
- 20,0 e 17,5. :: 20 é a média simples dos pontos médios, sem ponderar pelas frequências.
- 18,0 e 15,0. :: 15 é o ponto médio da classe mediana. Faltou interpolar.
+ 18,0 e 17,5. :: Média: 900/50 = 18. Mediana: 10 + (25 − 10)/20 × 10 = 17,5.
- 18,0 e 20,0. :: 20 é o limite superior da classe mediana, atingido só na 30ª remessa.
E: Na média, cada classe é representada pelo ponto médio (5, 15, 25, 35). Na mediana, procura-se a posição 25 dentro da classe 10 a 20.

Q: A ouvidoria de uma autarquia registrou o tempo de resposta, em dias, de nove demandas recebidas de cidadãos: 2, 4, 4, 5, 7, 8, 10, 14 e 18. Para compor o relatório trimestral, um auditor calculou as medidas de posição e de dispersão dessa amostra e simulou o efeito de um acréscimo de 3 dias em todos os registros, correspondente ao prazo de triagem que não havia sido computado.\nSobre os resultados, avalie as afirmativas a seguir.\nI. A média supera a mediana, o que é compatível com assimetria à direita.\nII. A variância amostral, com divisor n − 1, é igual a 27,25.\nIII. Após o acréscimo de 3 dias, o coeficiente de variação permanece o mesmo.\nEstá correto o que se afirma em
- I, apenas. :: Deixa de fora a II: a soma dos quadrados dos desvios é 218, e 218/8 = 27,25.
+ I e II, apenas. :: Média 8 contra mediana 7, e variância 218/8 = 27,25. A III falha.
- I e III, apenas. :: A III é falsa: a média sobe de 8 para 11 e o desvio padrão não muda, logo o coeficiente cai.
- II e III, apenas. :: Rejeita a I, que é verdadeira, e aceita a III, que é falsa.
- I, II e III. :: Só estaria certa se o coeficiente de variação ignorasse a mudança da média.
E: Somar uma constante desloca a média e preserva o desvio padrão. Como o coeficiente de variação é desvio padrão dividido pela média, ele muda.

Q: Um auditor estuda a associação entre o valor das operações (X), em reais, e o número de alertas gerados (Y) em um conjunto de instituições. Para facilitar a leitura do painel, X será convertido de reais para milhares de reais. Ele também comparou os coeficientes de Pearson e de Spearman.\nAvalie as afirmativas a seguir e assinale (V) para a verdadeira e (F) para a falsa.\n( ) A conversão de X não altera o coeficiente de correlação de Pearson entre X e Y.\n( ) A conversão de X não altera a covariância entre X e Y.\n( ) Um coeficiente de Spearman igual a 1 garante que os pontos estão sobre uma reta.\nAs afirmativas são, respectivamente,
- V – V – F. :: A segunda é falsa: a covariância é dividida por 1.000, porque depende da unidade.
- V – F – V. :: A terceira é falsa: Spearman igual a 1 indica relação crescente, que pode ser curva.
+ V – F – F. :: Pearson não tem unidade, a covariância tem, e Spearman mede relação monótona.
- F – V – F. :: Troca as propriedades: quem depende da unidade é a covariância, e não a correlação.
- F – F – V. :: Nega a invariância de Pearson, que vale para mudança de escala por fator positivo.
E: Mudar a unidade por um fator positivo altera a covariância na mesma proporção e deixa a correlação intacta. Spearman trabalha com postos, e por isso basta que a ordem seja preservada.

Q: A inadimplência, em pontos percentuais, de onze cooperativas de uma região foi registrada como 2, 3, 3, 4, 5, 5, 6, 7, 8, 9 e 14. Depois de fechado o relatório, chegou a informação de uma décima segunda cooperativa, com inadimplência de 6 pontos percentuais, que foi incorporada à amostra. Comparando as medidas de tendência central antes e depois da inclusão, é correto afirmar que
- a média e a mediana permanecem iguais às anteriores. :: A média de fato não muda, mas a mediana passa a ser o ponto médio entre 5 e 6.
- a média permanece em 6 e a mediana passa a 6. :: Com 12 valores, a mediana usa os dois centrais, 5 e 6, e não só o sétimo.
- a média cai para 5,5 e a mediana permanece em 5. :: Divide a soma antiga, 66, por 12, sem somar o novo valor.
+ a média permanece em 6 e a mediana passa a 5,5. :: A soma vai de 66 para 72, e 72/12 = 6. Os centrais são 5 e 6.
- a média sobe para 6,5 e a mediana passa a 5,5. :: Incluir um valor igual à média não a altera.
E: Um novo dado igual à média mantém a média. A mediana depende só da ordem e precisa ser recalculada quando n passa de ímpar a par.

## Flashcards
F: Parâmetro ou estatística: qual varia de amostra para amostra?
V: A estatística (x̄, s, p̂). O parâmetro é fixo.
F: Y = aX + b. O que acontece com média, desvio padrão e variância?
V: Média: a·x̄ + b. Desvio: |a|·s. Variância: a²·s².
F: Moda < mediana < média indica qual assimetria?
V: Positiva, com cauda à direita.
F: Até onde vai o bigode superior do boxplot?
V: Até o maior dado observado que não passa de Q3 + 1,5·IQR.
F: Pearson igual a zero prova independência?
V: Não. Só indica ausência de relação linear.
F: Quando usar o coeficiente de variação?
V: Para comparar dispersão entre grupos de médias ou unidades diferentes. CV = s / x̄.
