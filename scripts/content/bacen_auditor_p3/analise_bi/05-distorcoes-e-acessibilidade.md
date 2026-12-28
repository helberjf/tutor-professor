# 05. Distorções visuais e acessibilidade
@ 5 Acessibilidade e prevenção de distorções.

## Distorções comuns
• Barra com eixo cortado: exagera a diferença. Em barras, comece em zero.
• Linha com eixo cortado: aceitável, se estiver claro.
• Dois eixos verticais: sugerem relação que depende da escala escolhida.
• 3D e perspectiva: alteram tamanhos.
• Recorte de período: esconde a tendência.
• Área ou ícone: dobrar a altura e a largura quadruplica a área.
• Acumulado: sempre sobe. Não mostra a queda do ritmo.

## Fator de mentira
Efeito mostrado no gráfico dividido pelo efeito nos dados. O ideal é 1.

## Acessibilidade
• Não use só a cor para informar: some rótulo, forma ou textura.
• Cuidado com vermelho e verde, por causa do daltonismo.
• Contraste mínimo para texto comum: 4,5 para 1. Para texto grande: 3 para 1 (WCAG, nível AA).
• Texto alternativo com a mensagem do gráfico.
• Navegação por teclado em painéis interativos.
• Tabela com os dados, quando possível.

## Questões
Q: Um gráfico de barras mostra aprovação de 82% e 85%, com eixo vertical que começa em 80%. A segunda barra tem 2,5 vezes a altura da primeira. Para evitar a distorção, deve-se
- manter o eixo e colorir a segunda barra com tom mais forte. :: Reforçaria a impressão errada.
- começar o eixo em 81%, para mostrar melhor a diferença. :: Aumentaria ainda mais a distorção.
- manter o eixo e aplicar efeito tridimensional nas barras. :: Acrescentaria outra distorção.
- retirar os valores do eixo, para não confundir o leitor. :: O leitor perderia a referência para perceber o corte.
+ começar o eixo em zero, pois a barra é lida pelo comprimento. :: O corte transforma 3 pontos em uma diferença visual enorme.
E: Barra cortada mente. Linha cortada precisa de aviso.

Q: Um painel sinaliza a situação de cada sistema apenas com círculos verdes e vermelhos. A mudança que mais melhora a acessibilidade é
- trocar os círculos por quadrados das mesmas cores. :: Todos teriam a mesma forma, e nada mudaria.
- aumentar o tamanho dos círculos na mesma cor. :: A cor continua sendo o único sinal.
- fazer os círculos vermelhos piscarem rapidamente. :: Pode causar desconforto e até crises em pessoas sensíveis.
+ acrescentar texto ou ícone diferente para cada situação. :: A informação deixa de depender só da cor.
- escurecer o tom do verde e o tom do vermelho. :: Pode piorar a distinção para daltônicos.
E: Se imprimir em cinza, ainda dá para entender?

Q: Para mostrar que um gasto dobrou, um infográfico usou o desenho de uma moeda com o dobro da altura e o dobro da largura. O leitor percebe uma moeda
- duas vezes maior, o que representa bem o aumento. :: Só a altura e a largura dobraram. A área quadruplicou.
- oito vezes maior, o que exagera muito o aumento. :: Seria o caso do volume de um objeto tridimensional.
- menor do que deveria, o que esconde parte do aumento. :: O efeito é de exagero.
+ quatro vezes maior, o que exagera o aumento. :: A área cresce com o quadrado da dimensão.
- do mesmo tamanho, pois a forma não mudou. :: A mudança de tamanho é visível.
E: Se usar área, faça a área acompanhar o valor.

Q: Um órgão divulgou o gráfico do total acumulado de atendimentos, que sobe todos os meses, e concluiu que a demanda está crescendo. A crítica correta é que
- o acumulado só pode ser mostrado em gráfico de pizza. :: Linha ou área são adequadas para acumulado.
- o acumulado esconde os meses com maior demanda, por ser menor. :: O valor acumulado é maior, e não menor.
+ o acumulado sobe mesmo quando o número mensal cai. :: Só ficaria parado se não houvesse atendimento algum.
- o acumulado exige escala logarítmica para ser lido. :: Não há essa exigência.
- o acumulado deve começar pelo mês com maior demanda. :: A ordem deve ser a do tempo.
E: Para ver o ritmo, mostre o valor de cada mês.

Q: Um gráfico com dois eixos verticais mostra juros e desemprego quase sobrepostos. O autor conclui que eles têm forte relação. O problema dessa leitura é que
+ a sobreposição depende das escalas escolhidas para cada eixo. :: Mudando os limites, as linhas se afastam ou se cruzam.
- a relação deveria ser mostrada com valores acumulados. :: O acumulado criaria tendência artificial.
- a escala dupla só é permitida em gráficos de pizza. :: Pizza não tem eixos.
- dois indicadores econômicos não podem aparecer em um gráfico. :: Podem, com cuidado na escala e na leitura.
- as linhas sobrepostas provam que o desemprego causa os juros. :: Coincidência visual não prova causa.
E: Prefira dispersão ou dois gráficos alinhados.

Q: Uma figura mostra um aumento visual de 60% para dados que cresceram 20%. O fator de mentira é
- 12. :: Multiplicou as duas porcentagens.
+ 3. :: 60% / 20% = 3, um exagero de três vezes.
- 1,33. :: Dividiu 1,60 por 1,20.
- 0,33. :: A fração está invertida.
- 40. :: É a diferença em pontos percentuais.
E: Acima de 1, exagera. Abaixo de 1, esconde.

Q: Um texto alternativo adequado para um gráfico publicado em portal do governo é
- “Clique aqui para visualizar a imagem completa em alta resolução no portal.” :: É instrução, e não descrição.
- “Arquivo grafico_final_v2 exportado do sistema de painéis em formato PNG.” :: Descreve o arquivo, e não o conteúdo.
- “Imagem de um gráfico colorido produzido pela equipe de dados do órgão.” :: Não transmite a informação.
- “Gráfico 3.” :: Só identifica a posição.
+ “Linha mostra queda das reclamações, de 900 em janeiro para 400 em junho.” :: Informa o tipo, a mensagem e os valores principais.
E: Descreva o que quem vê o gráfico aprende com ele.

Q: Sobre distorções e acessibilidade, avalie as afirmativas a seguir.\nI. O gráfico de linha deve sempre começar em zero, sem exceção.\nII. O recorte do período pode inverter a impressão sobre uma tendência.\nIII. Texto comum deve ter contraste de pelo menos 4,5 para 1 no nível AA da WCAG.\nEstá correto o que se afirma em
- I, apenas. :: Em linhas, o corte é aceitável quando fica claro.
- II, apenas. :: A III também é verdadeira.
- I e II, apenas. :: A I é falsa.
- I e III, apenas. :: A I é falsa.
+ II e III, apenas. :: Recorte engana, e a norma fixa esse contraste.
E: A regra do zero é para barras, lidas pelo comprimento.

## Flashcards
F: Que gráfico deve começar em zero?
V: O de barras, lido pelo comprimento.
F: O que é o fator de mentira?
V: Efeito no gráfico dividido pelo efeito nos dados. O ideal é 1.
F: Como não depender da cor?
V: Acrescente rótulo, forma ou textura.
F: Contraste mínimo AA para texto comum?
V: 4,5 para 1.
