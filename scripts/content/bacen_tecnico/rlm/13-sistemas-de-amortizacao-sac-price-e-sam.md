# 13. Sistemas de amortização: SAC, Price e SAM
@ RLM 7.4. Sistemas de amortização de empréstimos e financiamentos: SAC, Sistema Francês (Tabela Price) e Sistema de Amortização Misto (SAM).

## O que vale para todos
Prestação = amortização + juros.
Juros = taxa × saldo devedor anterior.
Saldo novo = saldo anterior − amortização.

Só a amortização reduz a dívida.

## SAC, Price e SAM
• SAC: amortização constante, igual a dívida ÷ n. Juros e prestação caem em progressão aritmética.
• Price: prestação constante. Os juros caem, e a amortização cresce.
• SAM: cada prestação é a média das prestações do SAC e do Price.

A prestação do Price é P = dívida × i ÷ [1 − (1 + i)^(−n)].

## Comparação
• A primeira prestação do SAC é maior que a do Price. A última é menor.
• O total de juros é menor no SAC, porque a dívida cai mais cedo.
• O SAM fica entre os dois.
• No primeiro mês, os juros são iguais nos três, pois o saldo é o mesmo.

## Atalho do SAC
Depois de k pagamentos, o saldo é dívida − k × amortização. Para achar os juros da 5ª prestação, use o saldo depois de 4. Usar o saldo depois de 5 é o erro típico.

## Questões
Q: Um empréstimo de R$ 12.000,00 será pago pelo SAC em 12 prestações mensais, com juros de 2% ao mês. O valor da 5ª prestação é de
- R$ 1.134,72 :: É aproximadamente a prestação do Price.
- R$ 1.240,00 :: É a primeira prestação.
+ R$ 1.160,00 :: Amortização de 1.000 e juros de 2% sobre 8.000.
- R$ 1.140,00 :: Usou o saldo depois da 5ª, de 7.000.
- R$ 1.180,00 :: Usou o saldo de 9.000, da 4ª prestação.
E: Para a prestação k, use o saldo depois de k − 1 pagamentos.

Q: Um financiamento de R$ 12.000,00 pela Tabela Price, a 2% ao mês, tem prestação mensal de R$ 1.134,72. A amortização contida na primeira prestação é de
- R$ 1.134,72 :: É a prestação inteira.
- R$ 1.374,72 :: Somou os juros à prestação.
- R$ 1.000,00 :: É a amortização do SAC.
- R$ 240,00 :: São os juros do primeiro mês.
+ R$ 894,72 :: 1.134,72 − 240,00 de juros.
E: Amortização = prestação − juros.

Q: Com os dados de um empréstimo de R$ 12.000,00 em 12 meses, a 2% ao mês, a primeira prestação seria de R$ 1.240,00 no SAC e de R$ 1.134,72 no Price. No SAM, a primeira prestação é de
- R$ 1.240,00 :: É a do SAC.
+ R$ 1.187,36 :: É a média: (1.240,00 + 1.134,72) ÷ 2.
- R$ 2.374,72 :: Somou e esqueceu de dividir por 2.
- R$ 1.120,00 :: Usou a média dos juros sobre a amortização do SAC.
- R$ 1.134,72 :: É a do Price.
E: SAM é a média aritmética das prestações dos dois sistemas.

Q: Para um mesmo empréstimo, com a mesma taxa e o mesmo prazo, é correto afirmar que, comparado ao Price, o SAC tem
+ primeira prestação maior e total de juros menor. :: Amortiza mais no começo, e o saldo cai mais depressa.
- última prestação maior e total de juros menor. :: A última do SAC é a menor de todas.
- primeira prestação maior e total de juros maior. :: Com saldo menor, paga-se menos juros.
- primeira prestação menor e total de juros menor. :: A primeira do SAC é maior.
- prestações iguais e amortizações crescentes. :: Essa é a descrição do Price.
E: Quem amortiza antes paga menos juros.

Q: No SAC, um empréstimo de R$ 12.000,00 em 12 prestações mensais, a 2% ao mês, gera um total de juros de
- R$ 1.320,00 :: Deixou de fora os juros do primeiro mês.
- R$ 1.616,58 :: É o total aproximado do Price.
+ R$ 1.560,00 :: Juros de 240, 220, …, 20: (240 + 20) × 12 ÷ 2.
- R$ 2.880,00 :: Cobrou 240 em todos os meses.
- R$ 1.440,00 :: Usou a metade de 2.880 e esqueceu a última parcela.
E: No SAC, os juros formam uma progressão aritmética.

Q: Avalie as afirmativas sobre a Tabela Price, com taxa positiva, e assinale (V) ou (F).\n( ) As prestações são iguais.\n( ) Os juros de cada prestação são decrescentes.\n( ) Na metade do prazo, metade da dívida já foi paga.\nAs afirmativas são, respectivamente,
- V, F e V. :: Os juros caem, e a metade da dívida demora mais.
- V, F e F. :: O saldo cai, e os juros também.
- V, V e V. :: A última valeria para o SAC.
+ V, V e F. :: A amortização cresce, então na metade do prazo ainda se deve mais da metade.
- F, V e F. :: A prestação do Price é constante.
E: No Price, amortiza-se pouco no começo e muito no fim.

## Flashcards
F: O que é constante no SAC? E no Price?
V: SAC: a amortização. Price: a prestação.
F: Como se calcula a prestação do SAM?
V: Média das prestações do SAC e do Price.
F: Sobre o que incidem os juros de cada prestação?
V: Sobre o saldo devedor anterior.
F: Qual sistema paga menos juros no total: SAC ou Price?
V: SAC.
F: Os juros do primeiro mês diferem entre os sistemas?
V: Não. O saldo inicial é o mesmo.
