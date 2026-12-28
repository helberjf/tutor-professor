# 09. Juros simples, juros compostos e equivalência de capitais
@ RLM 7.1. Regimes de capitalização e equivalência de capitais: juros simples e juros compostos; convenções linear e exponencial; datas focais e deslocamento de fluxos de caixa no tempo.

## Os dois regimes
• Simples: os juros incidem só sobre o capital. J = C × i × n e M = C × (1 + i × n).
• Compostos: os juros incidem sobre o saldo. M = C × (1 + i)^n.

Taxa e prazo precisam estar na mesma unidade. No primeiro período os dois montantes são iguais. Antes de completar um período, o simples dá mais. Depois, o composto dá mais.

## Prazo com fração
Quando o prazo não é inteiro, há duas convenções:
• linear: compostos na parte inteira e simples na fração;
• exponencial: compostos no prazo todo, com expoente fracionário.

A convenção linear dá montante maior, porque na fração o simples supera o composto.

## Data focal
Valores em datas diferentes não se somam. Leve todos para a mesma data, a data focal.
• Para o futuro: multiplique por (1 + i)^n.
• Para o presente: divida por (1 + i)^n.

Em juros compostos, a equivalência vale em qualquer data focal. Em juros simples, mudar a data focal muda o resultado.

## Questões
Q: Um servidor aplicou R$ 8.000,00 a juros simples de 1,5% ao mês, por 10 meses. O montante será de
- R$ 9.440,00 :: Usou 12 meses, em vez de 10.
+ R$ 9.200,00 :: Juros de 8.000 × 0,015 × 10 = 1.200.
- R$ 9.284,33 :: É o montante em juros compostos.
- R$ 1.200,00 :: É o valor dos juros, e não do montante.
- R$ 8.120,00 :: Contou os juros de um só mês.
E: Montante = capital + juros.

Q: Um capital de R$ 10.000,00 rende juros compostos de 10% ao ano. Depois de 3 anos, o montante será de
+ R$ 13.310,00 :: 10.000 × 1,1³ = 13.310.
- R$ 14.641,00 :: É o montante de 4 anos.
- R$ 3.310,00 :: É o valor dos juros.
- R$ 12.100,00 :: É o montante de 2 anos.
- R$ 13.000,00 :: É o resultado em juros simples.
E: No composto, a taxa incide sobre o saldo de cada período.

Q: Aplicam-se R$ 10.000,00 a juros compostos de 21% ao ano, por 1 ano e 6 meses. Sabe-se que a raiz quadrada de 1,21 é 1,1. A diferença entre os montantes nas convenções linear e exponencial é de
- R$ 1.270,50 :: É o juro da fração na convenção linear.
- R$ 0,00 :: As convenções só coincidem em prazo inteiro.
- R$ 605,00 :: Errou a casa decimal da diferença.
- R$ 160,00 :: Comparou o exponencial com juros simples no prazo todo, de 13.150.
+ R$ 60,50 :: Linear: 12.100 × 1,105 = 13.370,50. Exponencial: 12.100 × 1,1 = 13.310,00.
E: Linear usa juros simples na fração do período. Exponencial usa compostos.

Q: Sobre os regimes de capitalização, com a mesma taxa positiva e o mesmo capital, considere:\nI. Em prazo menor que um período, o montante simples supera o composto.\nII. Em prazo igual a um período, os montantes são iguais.\nIII. Em prazo maior que um período, o montante simples supera o composto.\nEstá correto o que se afirma em
+ I e II, apenas. :: Os montantes se cruzam no primeiro período. Depois dele, o composto fica acima.
- I e III, apenas. :: A III inverte a relação.
- II e III, apenas. :: Depois do primeiro período, o composto é maior.
- I, II e III. :: A III está errada.
- II, apenas. :: A I também está certa.
E: Antes de um período, o simples ganha. Depois, o composto.

Q: Uma empresa deve R$ 5.500,00, com vencimento em 1 mês, e R$ 12.100,00, com vencimento em 2 meses. Quer trocar as duas dívidas por um único pagamento hoje, a juros compostos de 10% ao mês. O valor do pagamento é de
- R$ 16.000,00 :: Descontou os dois valores por um só mês.
+ R$ 15.000,00 :: 5.500 ÷ 1,1 + 12.100 ÷ 1,21 = 5.000 + 10.000.
- R$ 17.600,00 :: Somou valores de datas diferentes.
- R$ 18.150,00 :: É o valor equivalente na data de 2 meses.
- R$ 16.500,00 :: É o valor equivalente na data de 1 mês.
E: Leve cada valor até a data focal antes de somar.

Q: A juros simples de 4% ao mês, um capital dobra em
- 24 meses. :: Renderia 96%, e não 100%.
- 50 meses. :: Seria o prazo para triplicar.
- 12 meses e meio. :: Renderia só metade do capital.
+ 25 meses. :: Dobrar é render 100%: 100 ÷ 4 = 25.
- 18 meses. :: É o prazo aproximado em juros compostos.
E: No simples, dobra quando i × n = 1.

## Flashcards
F: Montante em juros simples?
V: C × (1 + i × n).
F: Montante em juros compostos?
V: C × (1 + i)^n.
F: Diferença entre convenção linear e exponencial?
V: Na fração do período, a linear usa juros simples, e a exponencial, compostos.
F: O que é data focal?
V: A data para a qual se levam todos os valores antes de comparar ou somar.
F: Em prazo menor que um período, qual regime rende mais?
V: O simples.
