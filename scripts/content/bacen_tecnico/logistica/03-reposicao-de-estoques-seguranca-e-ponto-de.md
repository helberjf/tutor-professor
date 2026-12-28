# 03. Reposição de estoques: segurança e ponto de pedido
@ Logística 4 Reposição de estoques: estoque de segurança e sistema ponto de pedido.

## Conceitos
• Estoque de segurança (mínimo): reserva contra atraso ou consumo acima do previsto.
• Tempo de reposição: do pedido até o item estar disponível. Inclui emitir, preparar, transportar e receber.
• Lote: quantidade comprada por vez.
• Ruptura: falta do item quando há demanda.

## Fórmulas
Ponto de pedido = consumo médio × tempo de reposição + estoque de segurança.
Estoque máximo = estoque de segurança + lote de compra.
Estoque médio = estoque de segurança + lote ÷ 2.

As unidades devem ser iguais: consumo por dia com tempo em dias.

## Exemplo
Consumo de 20 por dia, reposição em 10 dias, segurança de 50 e lote de 400.
Ponto de pedido: 20 × 10 + 50 = 250.
Máximo: 450. Médio: 50 + 200 = 250.
Quando o saldo chega a 250, faz-se novo pedido. Se tudo correr bem, o lote chega quando restam 50.

## Dois sistemas
• Ponto de pedido (revisão contínua): quantidade fixa, intervalo variável. Exige acompanhar o saldo sempre.
• Revisão periódica: intervalo fixo, quantidade variável, até completar o máximo.

Pedido em andamento conta: compara-se o ponto de pedido com o saldo físico mais o que já foi pedido.

## Indicadores
Giro = consumo do período ÷ estoque médio. Cobertura = estoque médio ÷ consumo médio por dia: por quantos dias o estoque dura.

## Questões
Q: Um item tem consumo de 600 unidades por mês de 30 dias, tempo de reposição de 12 dias e estoque de segurança de 100. O ponto de pedido é
- 140. :: Subtrai a segurança em vez de somar.
+ 340. :: 20 por dia × 12 + 100 = 340.
- 240. :: Esquece o estoque de segurança.
- 7.300. :: Multiplica o consumo mensal por dias.
- 700. :: Soma o consumo de um mês à segurança.
E: Primeiro iguale as unidades. Depois some a segurança.

Q: Com estoque de segurança de 80 e lote de compra de 500, os estoques máximo e médio são, respectivamente,
- 580 e 290. :: Divide o máximo por dois.
- 580 e 250. :: Ignora a segurança no médio.
- 420 e 330. :: Subtrai a segurança do lote.
+ 580 e 330. :: 80 + 500, e 80 + 250.
- 500 e 250. :: Ignora a segurança.
E: No médio, só o lote é dividido por dois.

Q: O ponto de pedido de um item é 300. O saldo físico é 220, e há um pedido de 150 a caminho. O gestor deve
- comprar, pois o saldo físico está abaixo de 300. :: Ignora o pedido em andamento.
- comprar 150 unidades, por precaução. :: Geraria excesso.
- cancelar o pedido, pois há excesso. :: Sem ele, o saldo ficaria abaixo do ponto.
- comprar 80 unidades, para completar 300. :: O pedido a caminho já cobre.
+ aguardar, pois a posição é de 370. :: Saldo mais pedido em andamento supera o ponto de pedido.
E: Compare o ponto de pedido com físico mais pendente.

Q: Um item crítico tem fornecedor que passou a atrasar, e o consumo ficou mais instável. A medida coerente é
- zerar o estoque de segurança. :: Deixaria o item sem proteção.
+ aumentar o estoque de segurança. :: Ele protege contra as duas variações.
- reduzir o ponto de pedido. :: Aumentaria o risco de falta.
- reduzir o tempo de reposição no cadastro. :: Mudar o registro não muda a realidade.
- comprar só depois da ruptura. :: O item é crítico.
E: Mais incerteza, mais segurança.

Q: Em um órgão, o setor A pede sempre 300 unidades quando o saldo atinge certo nível. O setor B pede toda primeira segunda-feira do mês o que falta para completar o máximo. Os sistemas são, respectivamente,
- ponto de pedido nos dois casos. :: O setor B se guia pela data.
- revisão periódica nos dois casos. :: O setor A se guia pelo saldo.
+ ponto de pedido e revisão periódica. :: Quantidade fixa em um caso, intervalo fixo no outro.
- previsão qualitativa e ponto de pedido. :: Nenhum dos casos trata de opinião.
- revisão periódica e ponto de pedido. :: Inverte os sistemas.
E: Olha o saldo: ponto de pedido. Olha o calendário: revisão periódica.

Q: Um item teve consumo anual de 2.400 unidades e estoque médio de 200. Considerando ano de 360 dias, o giro e a cobertura foram, respectivamente, de
- 12 vezes e 200 dias. :: A cobertura é o ano dividido pelo giro.
- 30 vezes e 12 dias. :: Inverte os indicadores.
+ 12 vezes e 30 dias. :: 2.400 ÷ 200 = 12, e 360 ÷ 12 = 30.
- 12 vezes e 12 dias. :: Repete o giro.
- 6 vezes e 60 dias. :: Dobra o estoque médio.
E: Cobertura = dias do período ÷ giro.

## Flashcards
F: Fórmula do ponto de pedido?
V: Consumo médio × tempo de reposição + estoque de segurança.
F: Fórmula do estoque médio?
V: Estoque de segurança + lote ÷ 2.
F: Para que serve o estoque de segurança?
V: Cobrir atraso na entrega e consumo acima do previsto.
F: Ponto de pedido: quantidade ou intervalo fixo?
V: Quantidade fixa.
F: Fórmula do giro?
V: Consumo do período ÷ estoque médio.
