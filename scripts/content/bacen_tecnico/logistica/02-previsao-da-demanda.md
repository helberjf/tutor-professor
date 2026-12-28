# 02. Previsão da demanda
@ Logística 4 Função suprimento: métodos de previsão da demanda.

## Qualitativos e quantitativos
• Qualitativos: opinião de especialistas, usuários ou vendedores. Úteis sem histórico, como item novo. O método Delphi consulta especialistas em rodadas anônimas.
• Quantitativos: usam dados do passado (séries temporais) ou relação com outra variável (causais, como regressão).

## Comportamento da demanda
• Constante: oscila em torno de uma média.
• Tendência: sobe ou desce ao longo do tempo.
• Sazonal: repete picos em períodos certos.
• Aleatória: variação sem padrão.

## Métodos numéricos
• Último período: a previsão é igual ao último consumo.
• Média móvel: média dos últimos n períodos.
• Média ponderada: períodos recentes pesam mais. Os pesos somam 1.
• Média exponencial: previsão nova = previsão anterior + α × (consumo real − previsão anterior).

Exemplo: previsão de 100, consumo de 120 e α = 0,2 → 100 + 0,2 × 20 = 104.
Quanto maior o α, mais a previsão segue o consumo recente.

## Erro
Erro = real − previsto. O desvio médio absoluto (MAD) é a média dos erros sem sinal. Previsão sempre erra: o objetivo é medir e reduzir.
Média móvel com muitos períodos fica estável, mas demora a reagir a uma tendência.

## Questões
Q: O consumo de um item foi de 90, 110, 100 e 120 unidades de janeiro a abril. A previsão para maio pela média móvel de três períodos é
- 105. :: É a média dos quatro meses.
- 330. :: É a soma, sem dividir.
- 100. :: Usa os três primeiros meses.
+ 110. :: (110 + 100 + 120) ÷ 3 = 110.
- 120. :: É o método do último período.
E: Média móvel usa os últimos períodos.

Q: Os consumos de março, abril e maio foram 200, 220 e 250. Com pesos 0,2, 0,3 e 0,5, do mais antigo para o mais recente, a previsão para junho é
- 216. :: Aplica os pesos em ordem inversa.
- 223,3. :: É a média simples.
- 229. :: Troca os pesos de março e abril.
- 250. :: É o último período.
+ 231. :: 40 + 66 + 125 = 231.
E: O maior peso vai para o mês mais recente.

Q: A previsão de um item para março era de 500 unidades, e o consumo real foi de 450. Com α = 0,3, a previsão para abril é
- 515. :: Soma o ajuste em vez de subtrair.
- 470. :: Usa α = 0,6.
- 465. :: Aplica o peso 0,7 ao erro.
+ 485. :: 500 + 0,3 × (450 − 500) = 485.
- 450. :: Repete o consumo real.
E: Consumo menor que o previsto puxa a previsão para baixo.

Q: Um órgão vai comprar um equipamento inédito, sem histórico de uso. O método mais adequado para prever a demanda de peças é
- média móvel. :: Exige histórico.
- média ponderada. :: Exige histórico.
- último período. :: Não há consumo anterior.
- média exponencial. :: Exige histórico.
+ consulta a especialistas. :: Sem dados passados, resta o julgamento qualificado.
E: Sem passado, pergunte a quem sabe.

Q: Um item tem consumo parecido o ano todo, mas dobra sempre em dezembro. O comportamento da demanda é
- constante. :: O pico quebra a constância.
- aleatório. :: Há padrão.
- de tendência decrescente. :: Não há queda contínua.
+ sazonal. :: O pico se repete em período certo.
- de tendência crescente. :: Não há alta contínua.
E: Repete todo ano no mesmo mês: sazonalidade.

Q: Sobre previsão da demanda, considere:\nI. Na média exponencial, um α maior faz a previsão reagir mais ao consumo recente.\nII. Aumentar o número de períodos da média móvel a deixa mais sensível a mudanças.\nIII. O método Delphi é qualitativo.\nEstá correto o que se afirma em
- I, apenas. :: A III também está certa.
- I, II e III. :: A II está errada.
- II e III, apenas. :: A II está errada.
- I e II, apenas. :: A II está invertida.
+ I e III, apenas. :: Mais períodos deixam a média mais estável e lenta.
E: Mais períodos: mais estabilidade e menos reação.

## Flashcards
F: Fórmula da média exponencial?
V: Previsão anterior + α × (real − previsão anterior).
F: Item novo, sem histórico: qual tipo de método?
V: Qualitativo, como opinião de especialistas.
F: Demanda sazonal?
V: Repete picos em períodos certos.
F: Pesos da média ponderada somam quanto?
V: 1, ou 100%.
F: O que é MAD?
V: Média dos erros de previsão, sem considerar o sinal.
