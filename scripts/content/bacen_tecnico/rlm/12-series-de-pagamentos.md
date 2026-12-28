# 12. Séries de pagamentos
@ RLM 7.3. Fluxos de caixa e séries de pagamentos: séries uniformes, variáveis, postecipadas, antecipadas e diferidas; valor presente, valor futuro e determinação de taxa ou prazo por equivalência financeira.

## Tipos de série
• Uniforme: parcelas iguais. Variável: parcelas diferentes.
• Postecipada: a primeira parcela vem no fim do primeiro período (sem entrada).
• Antecipada: a primeira vem no início (com entrada).
• Diferida: há carência antes da primeira.

## Valor presente e valor futuro
Série uniforme postecipada, com parcela P:
• VP = P × [1 − (1 + i)^(−n)] ÷ i
• VF = P × [(1 + i)^n − 1] ÷ i

Antecipada: multiplique o VP da postecipada por (1 + i).
Diferida: ache o VP um período antes da primeira parcela e desconte até hoje.

Com poucas parcelas, é mais rápido descontar uma a uma.

## Achar taxa ou prazo
Iguale os valores na mesma data. Em compra à vista por 1.000 ou em 2 parcelas de 525, a primeira no ato, o financiado é 1.000 − 525 = 475. Quem paga 525 depois de um mês por 475 paga 10,5% ao mês. Dividir 50 por 1.000 dá 5%, que é a resposta errada mais comum.

## Questões
Q: Um equipamento será pago em 3 parcelas anuais de R$ 1.331,00, a primeira daqui a um ano, com juros compostos de 10% ao ano. O valor à vista é de
- R$ 3.000,00 :: Descontou as três por 3 anos.
+ R$ 3.310,00 :: 1.331 ÷ 1,1 + 1.331 ÷ 1,21 + 1.331 ÷ 1,331 = 1.210 + 1.100 + 1.000.
- R$ 3.641,00 :: É o valor com a primeira parcela no ato.
- R$ 3.009,09 :: Descontou um ano a mais.
- R$ 3.993,00 :: Somou as parcelas sem descontar.
E: Desconte cada parcela pelo seu próprio prazo.

Q: Uma pessoa deposita R$ 1.000,00 ao fim de cada ano, por 3 anos, a juros compostos de 10% ao ano. Logo após o terceiro depósito, terá
- R$ 3.300,00 :: Aplicou 10% uma só vez sobre 3.000.
- R$ 3.000,00 :: Ignorou os juros.
- R$ 3.641,00 :: Supôs depósitos no início de cada ano.
+ R$ 3.310,00 :: 1.210 + 1.100 + 1.000.
- R$ 3.993,00 :: Rendeu os três depósitos por 3 anos.
E: O último depósito não rende: acabou de ser feito.

Q: Um financiamento tem 3 parcelas mensais de R$ 1.464,10, com vencimento em 2, 3 e 4 meses, e juros compostos de 10% ao mês. O valor presente é de
- R$ 3.009,09 :: Descontou um mês a mais.
- R$ 4.005,10 :: É o valor na data da primeira parcela.
- R$ 4.392,30 :: Somou as parcelas.
+ R$ 3.310,00 :: 1.464,10 ÷ 1,1² + ÷ 1,1³ + ÷ 1,1⁴ = 1.210 + 1.100 + 1.000.
- R$ 3.641,00 :: É o valor na data de 1 mês, sem descontar a carência.
E: Na série diferida, a carência também é descontada.

Q: Uma loja vende um aparelho por R$ 1.000,00 à vista ou em 2 parcelas de R$ 525,00, a primeira no ato e a segunda em 30 dias. A taxa mensal cobrada é de, aproximadamente,
+ 10,5% :: Financia 475 e paga 525: 50 ÷ 475.
- 9,5% :: Dividiu 50 por 525.
- 2,5% :: Repartiu os 5% por duas parcelas.
- 5,0% :: Dividiu o acréscimo pelo preço total.
- 7,5% :: Fez uma média entre 5% e 10%, sem base na operação.
E: A entrada reduz o valor financiado.

Q: Um projeto exige pagamentos de R$ 1.100,00, R$ 2.420,00 e R$ 3.993,00 ao fim do 1º, do 2º e do 3º ano. A juros compostos de 10% ao ano, o valor presente é de
- R$ 5.644,63 :: Descontou todos por 3 anos.
- R$ 7.513,00 :: Somou os valores sem descontar.
- R$ 6.830,00 :: Descontou todos por um só ano.
+ R$ 6.000,00 :: 1.000 + 2.000 + 3.000.
- R$ 6.600,00 :: É o valor na data de 1 ano.
E: Série variável: desconte termo a termo.

Q: Duas séries têm a mesma taxa positiva, o mesmo número de parcelas e o mesmo valor de parcela. A série X é antecipada, e a Y, postecipada. É correto afirmar que
+ o valor presente de X é igual ao de Y multiplicado por (1 + i). :: Cada parcela de X está um período mais perto de hoje.
- o valor presente de X é menor, pois se paga antes. :: Pagar antes aumenta o valor presente.
- os valores presentes são iguais, pois as parcelas são iguais. :: As datas são diferentes.
- o valor presente de Y é igual ao de X multiplicado por (1 + i). :: Inverte a relação.
- a diferença entre os valores presentes é sempre uma parcela. :: A diferença depende da taxa.
E: Antecipar um período equivale a multiplicar por (1 + i).

## Flashcards
F: Série postecipada e antecipada?
V: Postecipada: primeira parcela no fim do período. Antecipada: no início, com entrada.
F: VP da série uniforme postecipada?
V: P × [1 − (1 + i)^(−n)] ÷ i.
F: VP da antecipada a partir da postecipada?
V: Multiplique por (1 + i).
F: Compra com entrada: qual valor é financiado?
V: O preço à vista menos a entrada.
F: O que é série diferida?
V: A que tem carência antes da primeira parcela.
