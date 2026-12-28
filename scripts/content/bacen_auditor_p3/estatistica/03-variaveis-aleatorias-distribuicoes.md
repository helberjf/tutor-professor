# 03. Variáveis aleatórias, esperança, variância e distribuições
@ Esperança e variância; variáveis aleatórias e distribuições normal, binomial, Poisson, t de Student e qui-quadrado.

## Esperança e variância
E(X) = Σ x·P(x). É a média de longo prazo e pode ser um valor que nunca ocorre.

Var(X) = E(X²) − [E(X)]².

Propriedades:
• E(aX + bY) = a·E(X) + b·E(Y), sempre, mesmo com dependência.
• Var(aX + b) = a²·Var(X).
• Var(aX + bY) = a²·Var(X) + b²·Var(Y) + 2ab·Cov(X,Y).
• Com independência, a covariância é zero e Var(X − Y) = Var(X) + Var(Y). As variâncias se somam mesmo na diferença.

## Binomial e Poisson
Binomial(n, p): número de sucessos em n tentativas independentes, com p constante.
• P(X = k) = C(n,k)·p^k·(1 − p)^(n − k)
• Média np e variância np(1 − p), sempre menor que a média.

Poisson(λ): número de ocorrências em um intervalo de tempo ou espaço.
• P(X = k) = e^(−λ)·λ^k / k!
• Média e variância iguais a λ.
• λ acompanha o tamanho do intervalo: 6 por hora equivalem a 2 em 20 minutos.

Com n grande e p pequeno, a binomial se aproxima da Poisson com λ = np.

## Variável contínua e densidade
Na variável contínua, a probabilidade é a área sob a densidade f(x). A probabilidade de um valor exato é zero.

• A área total é 1. É assim que se acha a constante k.
• E(X) é a integral de x·f(x), e E(X²), a de x²·f(x).
• Var(X) = E(X²) − [E(X)]².

Exemplo: f(x) = k·x em 0 < x < 2. A área é 2k, logo k = 1/2. E(X) = (1/2)·(8/3) = 4/3.

A FGV dá a densidade com uma constante a achar e oferece, entre as alternativas, o valor de k e o de E(X²).

## Normal
Simétrica, definida por média e desvio padrão. Padronize: Z = (X − μ) / σ.

Valores úteis:
• 68% dos dados em ±1σ, 95% em ±1,96σ, 99,7% em ±3σ.
• P(Z > 1,28) ≈ 10%, P(Z > 1,645) = 5%, P(Z > 1,96) = 2,5%, P(Z > 2,33) ≈ 1%.

Combinação linear de normais independentes também é normal.

## Qui-quadrado e t de Student
Qui-quadrado com k graus de liberdade: soma dos quadrados de k normais padrão independentes. Só assume valores não negativos, é assimétrica à direita, tem média k e variância 2k. Aparece no intervalo para variância e nos testes de aderência e independência.

t de Student: surge quando se usa s no lugar de σ. É simétrica em torno de zero, com caudas mais pesadas que a normal. Com o aumento dos graus de liberdade, converge para a normal. Para a média de uma amostra, são n − 1 graus.

Caudas mais pesadas significam valor crítico maior e intervalo mais largo.

## Questões
Q: O resultado diário de uma mesa é modelado por R = 2X − Y, em que X e Y são variações de dois ativos. Sabe-se que Var(X) = 4, Var(Y) = 9 e Cov(X, Y) = −2. Um analista informou variância de 25, sob a justificativa de que “as variâncias se somam”. O valor correto da variância de R é
- 7. :: Subtrai 9 de 16. Variâncias não se subtraem.
- 17. :: Usou o termo cruzado com sinal errado: 25 − 8.
- 25. :: Só vale com covariância nula.
- 29. :: Esqueceu o fator 2 no termo cruzado.
+ 33. :: 4·4 + 9 + 2·2·(−1)·(−2) = 16 + 9 + 8.
E: Na diferença, covariância negativa aumenta a variância: os dois ativos se movem em sentidos opostos e o resultado amplia os dois movimentos.

Q: Em um segmento, 20% das instituições apresentam pendência cadastral. Cinco instituições são sorteadas de um universo muito grande, de modo que os sorteios podem ser tratados como independentes. A probabilidade de que exatamente duas tenham pendência é de aproximadamente
- 4,0%. :: É 0,2², sem considerar as outras três nem as combinações.
+ 20,5%. :: C(5,2) × 0,2² × 0,8³ = 10 × 0,04 × 0,512 = 0,2048.
- 2,0%. :: Faltou multiplicar pelas 10 combinações.
- 40,0%. :: É a proporção 2/5, que não é probabilidade do modelo.
- 26,3%. :: É a chance de duas ou mais: 1 − 0,3277 − 0,4096.
E: Número fixo de tentativas, dois resultados possíveis e p constante caracterizam a binomial.

Q: Uma central recebe, em média, 6 comunicações de incidente por hora, segundo um processo de Poisson. O plantonista ficará ausente por 20 minutos. Considerando e^(−2) ≈ 0,135 e e^(−6) ≈ 0,0025, a probabilidade de que chegue no máximo uma comunicação durante a ausência é de aproximadamente
- 1,7%. :: Usa λ = 6, taxa de uma hora inteira.
- 13,5%. :: É a chance de nenhuma comunicação.
- 27,0%. :: É a chance de exatamente uma: 2·e^(−2).
+ 40,5%. :: e^(−2)·(1 + 2) = 3 × 0,135.
- 59,5%. :: É a chance de duas ou mais, o evento contrário.
E: Ajuste a taxa ao intervalo: 6 por hora são 2 em 20 minutos. “No máximo uma” soma zero e uma.

Q: O tempo de processamento de um lote é aproximadamente normal, com média de 120 segundos e desvio padrão de 15 segundos. O acordo de nível de serviço considera violação todo lote com mais de 142,5 segundos. Sabendo que P(Z ≤ 1,5) = 0,9332, o número esperado de violações em 2.000 lotes é de aproximadamente
+ 134. :: z = 22,5/15 = 1,5. A cauda é 0,0668, e 2.000 × 0,0668 ≈ 134.
- 1.866. :: Conta os lotes dentro do prazo.
- 267. :: Somou as duas caudas. A violação ocorre só de um lado.
- 67. :: Dividiu a cauda por 2, embora ela já seja unilateral.
- 100. :: Usou 5%, que corresponde a z = 1,645.
E: Padronize, leia a cauda pedida e multiplique pelo total. O valor esperado não precisa ser exato no dia a dia.

Q: Uma equipe estima a média de um indicador com amostra de 10 observações de uma população normal de variância desconhecida. Um membro propõe usar o quantil 1,96 da normal padrão no intervalo de 95%. Outro defende a t de Student. Sobre a escolha, é correto afirmar que
- a normal é adequada, pois a população é normal. :: A normalidade dos dados não resolve o desconhecimento de σ.
- as duas dão o mesmo intervalo, pois ambas são simétricas em torno de zero. :: As caudas diferem, e muito, com 9 graus de liberdade.
- a t é adequada, com 10 graus de liberdade e quantil menor que 1,96. :: São 9 graus, e o quantil é maior (2,262).
+ a t é adequada, com 9 graus de liberdade, e o intervalo fica mais largo. :: Estimar σ por s acrescenta incerteza, refletida nas caudas pesadas.
- a qui-quadrado é adequada, por se tratar de variância desconhecida. :: Ela serve ao intervalo da variância, e não ao da média.
E: A t corrige o uso de s no lugar de σ. Com amostras grandes, a diferença em relação à normal desaparece.

Q: Sejam Z1, Z2, ..., Z8 variáveis normais padrão independentes, que representam desvios padronizados de oito indicadores. Um índice de alerta é definido por Q = Z1² + Z2² + ... + Z8². Sobre a distribuição de Q, é correto afirmar que ela
- é normal, com média 0 e variância 8, por ser soma de normais. :: Os termos estão ao quadrado, e Q nunca é negativo.
- é t de Student com 8 graus de liberdade. :: A t é razão entre uma normal e a raiz de uma qui-quadrado.
- é qui-quadrado, com média 8 e variância 8. :: Média igual à variância é propriedade da Poisson.
- é qui-quadrado simétrica, com média 7 e variância 14. :: Nada foi estimado, então são 8 graus, e a curva é assimétrica.
+ é qui-quadrado, com média 8 e variância 16. :: Com k graus de liberdade, média k e variância 2k.
E: A qui-quadrado nasce da soma de quadrados de normais padrão independentes. Os graus de liberdade contam os termos livres.

Q: Em um sistema de pagamentos, a probabilidade de uma transação ser rejeitada por erro de formato é 0,0015, de forma independente. Em um lote de 2.000 transações, deseja-se uma aproximação simples para a distribuição do número de rejeições. A opção mais adequada é
- normal com média 3 e desvio padrão 3. :: Com média tão baixa, a contagem é assimétrica, e o desvio seria cerca de 1,73.
- Poisson com parâmetro 0,0015. :: Esse é o p de uma transação, e não a média do lote.
+ Poisson com parâmetro 3. :: n grande, p pequeno e λ = 2.000 × 0,0015.
- binomial com n = 3 e p = 0,0015. :: Troca o número de tentativas pela média.
- qui-quadrado com 3 graus de liberdade. :: É contínua e não modela contagem.
E: A Poisson aproxima a binomial quando há muitas tentativas e o evento é raro. O parâmetro é a média np.

Q: A perda anual de uma operação, em milhares de reais, é 0 com probabilidade 0,90, 100 com probabilidade 0,07 e 500 com probabilidade 0,03. O relatório de risco deve apresentar a perda esperada e o desvio padrão. Os valores são, em milhares de reais, aproximadamente
- 22 e 7.716. :: 7.716 é a variância, em milhares ao quadrado.
- 200 e 216. :: 200 é a média simples dos três valores, sem as probabilidades.
+ 22 e 88. :: E = 7 + 15 = 22. E(X²) = 700 + 7.500 = 8.200. Variância 8.200 − 484 = 7.716, cuja raiz é 87,8.
- 22 e 91. :: É a raiz de 8.200. Faltou subtrair o quadrado da média.
- 0 e 88. :: Zero é o valor mais provável (moda), e não o esperado.
E: Perda esperada baixa pode esconder dispersão alta. Aqui o desvio é quatro vezes a média.

Q: O tempo X, em horas, que um lote de remessas leva para ser validado é modelado por uma variável aleatória contínua com função densidade de probabilidade f(x) = k·x², para 0 < x < 2, e f(x) = 0 nos demais casos, em que k é uma constante. O gestor precisa informar no acordo de nível de serviço o tempo médio de validação previsto pelo modelo. O valor esperado de X, em horas, é
- 0,375. :: É o valor da constante k = 3/8, e não o da média.
- 1,0. :: É o ponto médio do intervalo, que só seria a média se a densidade fosse simétrica.
+ 1,5. :: A área igual a 1 dá k = 3/8. A média é (3/8)·(2⁴/4) = 1,5.
- 2,4. :: É E(X²) = (3/8)·(2⁵/5), usado no cálculo da variância.
- 4,0. :: É a integral de x³ entre 0 e 2, sem multiplicar por k.
E: Primeiro se acha k, impondo área total igual a 1. Depois, E(X) é a integral de x·f(x). Como a densidade cresce, a média fica acima do meio do intervalo.

Q: Dois sistemas de liquidação processam o mesmo lote de forma independente. O tempo do sistema X segue distribuição normal com média 100 e variância 36, e o do sistema Y, distribuição normal com média 90 e variância 64, em segundos. Embora X seja mais lento em média, a área técnica quer saber com que frequência ele termina antes de Y.\nSe necessário, use P(Z > 0,71) = 0,24, P(Z > 1) = 0,16 e P(Z > 1,89) = 0,03.\nA probabilidade de o tempo de X ser menor que o de Y é, aproximadamente,
- 0,03. :: Subtrai as variâncias (64 − 36 = 28) e usa desvio padrão de 5,29.
+ 0,16. :: X − Y é normal com média 10 e variância 100. P(X − Y < 0) = P(Z < −1).
- 0,24. :: Soma os desvios padrão (6 + 8 = 14), em vez das variâncias.
- 0,50. :: Exigiria médias iguais nos dois sistemas.
- 0,84. :: É a probabilidade de X ser maior que Y.
E: Na diferença de normais independentes, as médias se subtraem e as variâncias se somam. O desvio padrão sai da raiz da soma das variâncias.

Q: Uma central de monitoramento recebe, em média, 2 notificações de incidente cibernético por hora, segundo um processo de Poisson. Ao retornar de um intervalo de 30 minutos, o plantonista viu a luz de aviso acesa, sinal de que pelo menos uma notificação chegou nesse período.\nSe necessário, use e^(−1) = 0,368 e e^(−2) = 0,135.\nA probabilidade de que tenham chegado pelo menos duas notificações no intervalo é, aproximadamente,
- 0,264. :: É a probabilidade de duas ou mais sem usar a informação da luz acesa.
- 0,368. :: É a probabilidade de não chegar nenhuma, ou de chegar exatamente uma, com média 1.
+ 0,418. :: Com média 1 em 30 minutos: 0,264 / 0,632.
- 0,632. :: É a probabilidade de chegar ao menos uma, isto é, da condição.
- 0,688. :: Usa média 2, que vale para uma hora inteira.
E: Ajusta-se a média ao intervalo (2 por hora viram 1 em 30 minutos) e aplica-se a condicional: P(X ≥ 2)/P(X ≥ 1), pois quem tem duas ou mais já tem pelo menos uma.

## Flashcards
F: Var(X − Y) com X e Y independentes?
V: Var(X) + Var(Y). As variâncias se somam.
F: Qual distribuição tem média igual à variância?
V: Poisson. Na binomial, a variância é menor que a média.
F: Média e variância da qui-quadrado com k graus de liberdade?
V: k e 2k.
F: Quando a binomial se aproxima da Poisson?
V: n grande e p pequeno, com λ = np.
F: Por que a t tem caudas mais pesadas que a normal?
V: Porque estima σ por s, o que acrescenta incerteza.
F: Fórmula prática da variância?
V: E(X²) − [E(X)]².
