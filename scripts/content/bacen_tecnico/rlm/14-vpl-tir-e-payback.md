# 14. VPL, TIR e payback
@ RLM 7.5. Critérios de avaliação de investimentos e análise de fluxos de caixa: VPL, TIR, payback simples e descontado, e comparação entre projetos em cenários determinísticos ou condicionais.

## VPL
Valor Presente Líquido: traga as entradas para hoje, pela taxa mínima de atratividade, e subtraia o investimento.
• VPL > 0: rende mais que a taxa mínima. Aceite.
• VPL = 0: rende exatamente a taxa mínima.
• VPL < 0: rende menos. Rejeite.

Quanto maior a taxa, menor o VPL de um projeto comum (gasto hoje, entradas depois).

## TIR
Taxa Interna de Retorno é a taxa que zera o VPL. Aceite se a TIR superar a taxa mínima.
Para comparar projetos que se excluem, prefira o maior VPL. A TIR pode apontar para um projeto pequeno, de taxa alta e ganho baixo.

## Payback
• Simples: tempo para recuperar o investimento, sem considerar juros.
• Descontado: o mesmo, com as entradas trazidas a valor presente. É sempre maior que o simples, com taxa positiva.

O payback ignora o que entra depois da recuperação.

## Cenários
Com cenários e probabilidades, calcule o VPL de cada um e faça a média ponderada. Leia a condição: “se a demanda for alta” manda usar só aquele cenário.

## Questões
Q: Um projeto custa R$ 10.000,00 hoje e gera R$ 6.600,00 em um ano e R$ 6.050,00 em dois anos. Com taxa mínima de 10% ao ano, o VPL é de
- R$ 1.500,00 :: Descontou os dois fluxos por um só ano.
- R$ 2.650,00 :: Somou os fluxos sem descontar.
+ R$ 1.000,00 :: 6.000 + 5.000 − 10.000.
- R$ 11.000,00 :: Esqueceu de subtrair o investimento.
- R$ 0,00 :: Só ocorreria se a taxa mínima fosse igual à TIR.
E: Desconte cada entrada pelo seu prazo e subtraia o investimento.

Q: Um investimento de R$ 10.000,00 devolve R$ 12.100,00 em uma única parcela, depois de 2 anos. A taxa interna de retorno anual é de
- 21,0% :: É o ganho dos dois anos.
+ 10,0% :: 10.000 × (1 + i)² = 12.100, logo 1 + i = 1,1.
- 11,0% :: Tomou 1,21 por 1,11².
- 12,1% :: Leu a casa decimal do valor recebido como taxa.
- 10,5% :: Dividiu 21% por 2.
E: A TIR iguala o valor presente das entradas ao investimento.

Q: Um projeto exige R$ 20.000,00 e gera R$ 8.000,00, R$ 7.000,00 e R$ 10.000,00 ao fim dos anos 1, 2 e 3. Supondo entradas uniformes ao longo de cada ano, o payback simples é de
- 2,4 anos. :: Dividiu 20.000 pela média das entradas.
- 2,0 anos. :: Em 2 anos, só entraram 15.000.
- 1,3 ano. :: Dividiu 25.000 por 20.000.
+ 2,5 anos. :: Em 2 anos, recupera 15.000. Faltam 5.000 dos 10.000 do terceiro ano.
- 3,0 anos. :: Ignorou que parte do terceiro ano basta.
E: Some as entradas até cobrir o investimento e calcule a fração do ano.

Q: Um projeto custa R$ 10.000,00 e gera, ao fim de cada ano, R$ 5.500,00, R$ 6.050,00 e R$ 6.655,00. Com taxa de 10% ao ano e fluxos só no fim de cada ano, o payback descontado ocorre ao fim do
+ 2º ano. :: Os valores presentes são 5.000 e 5.000, que somam 10.000.
- 4º ano. :: O projeto nem tem quarto ano.
- 2º ano, com sobra de 1.550 a valor presente. :: A sobra de 1.550 existe só sem desconto.
- 3º ano. :: A recuperação já se completou antes.
- 1º ano. :: Só 5.000 foram recuperados.
E: No descontado, somam-se valores presentes.

Q: Dois projetos se excluem. O projeto X tem VPL de R$ 50 mil e TIR de 18%. O projeto Y tem VPL de R$ 90 mil e TIR de 15%. A taxa mínima é de 10%, igual nos dois cálculos. Pelo critério de maior geração de valor, deve-se escolher
+ Y, pois tem o maior VPL à taxa mínima. :: Entre projetos que se excluem, o VPL mede o ganho em dinheiro.
- os dois, pois ambos têm VPL positivo. :: Os projetos se excluem.
- nenhum, pois as TIR são diferentes. :: As duas superam a taxa mínima, e ambos são viáveis.
- X, pois tem a maior TIR. :: A TIR é percentual e ignora o tamanho do ganho.
- X, pois sua TIR supera mais a taxa mínima. :: Superar mais em percentual não significa maior valor.
E: Em conflito entre VPL e TIR, prefira o VPL.

Q: Um projeto terá VPL de R$ 300 mil se a demanda for alta e de − R$ 100 mil se for baixa. A chance de demanda alta é de 60%. O VPL esperado e o VPL na condição de demanda baixa são, respectivamente,
+ R$ 140 mil e − R$ 100 mil. :: 0,6 × 300 − 0,4 × 100 = 140. Na condição, usa-se o próprio cenário.
- R$ 180 mil e − R$ 40 mil. :: Usou só o cenário favorável no esperado.
- R$ 140 mil e − R$ 40 mil. :: Multiplicou o cenário pela probabilidade, mesmo já dada a condição.
- R$ 220 mil e − R$ 100 mil. :: Somou os 40 mil, em vez de subtrair.
- R$ 100 mil e − R$ 100 mil. :: Fez a média simples dos cenários.
E: Esperado pondera os cenários. Condicional olha um só.

## Flashcards
F: Quando aceitar pelo VPL?
V: Quando for positivo à taxa mínima de atratividade.
F: O que é TIR?
V: A taxa que torna o VPL igual a zero.
F: Payback simples ou descontado: qual é maior?
V: O descontado, com taxa positiva.
F: VPL e TIR em conflito, com projetos que se excluem?
V: Escolha pelo maior VPL.
F: Principal limite do payback?
V: Ignora os fluxos depois da recuperação.
