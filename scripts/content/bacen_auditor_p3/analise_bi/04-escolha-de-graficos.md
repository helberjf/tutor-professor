# 04. Percepção visual e escolha de gráficos
@ 5 Princípios de percepção e representação visual; seleção de gráficos, escalas, eixos, cores, rótulos e destaques; visualizações estatísticas, temporais e geográficas.

## O olho compara melhor
Do mais preciso ao menos preciso: posição em eixo comum, comprimento, ângulo, área, intensidade de cor. Por isso barras vencem pizza.

Gestalt: o que está próximo, parecido ou dentro da mesma área é lido como grupo.

## Pergunta e gráfico
• Comparar categorias: barras.
• Evolução no tempo: linha.
• Distribuição: histograma, boxplot, densidade.
• Relação entre duas numéricas: dispersão.
• Parte do todo: barras empilhadas 100%. Pizza só com poucas fatias.
• Dois eixos categóricos e um valor: mapa de calor.
• Como se chega de um valor a outro: cascata.
• Lugar: mapa coroplético para taxas, símbolos proporcionais para quantidades.

## Cores e destaques
• Sequencial: do pouco ao muito.
• Divergente: dois lados de um ponto central, como zero.
• Qualitativa: categorias sem ordem.

Use cor forte só no que importa. Escreva o rótulo junto da linha, no lugar de legenda distante.

## Questões
Q: Um relatório compara a quantidade de reclamações de 14 instituições em um único mês. O gráfico mais adequado é o de
- dispersão, com o nome da instituição no eixo horizontal. :: Serve à relação entre duas variáveis numéricas.
- linhas, com um ponto para cada instituição do mês. :: Linha sugere continuidade entre categorias sem ordem.
+ barras horizontais, ordenadas do maior para o menor valor. :: Compara comprimentos em eixo comum e acomoda nomes longos.
- radar, com um eixo para cada instituição avaliada. :: Dificulta a comparação e distorce a área.
- pizza, com uma fatia e uma cor para cada instituição. :: São ângulos demais, difíceis de comparar.
E: Categorias com nomes longos: barras deitadas e ordenadas.

Q: Um mapa pinta os estados com tons mais escuros conforme o número total de reclamações. São Paulo aparece sempre mais escuro. Para comparar a incidência entre estados, o ajuste adequado é
- retirar São Paulo do mapa para equilibrar as cores. :: Esconde dado, sem corrigir a medida.
+ usar a taxa por cem mil habitantes ou por cliente. :: O total acompanha o tamanho da população.
- trocar os tons por uma cor diferente em cada estado. :: Perde a ordem do menos para o mais.
- usar uma escala logarítmica com o mesmo total. :: Continua medindo tamanho, e não incidência.
- aumentar a área dos estados com poucas reclamações. :: Distorce a geografia e não corrige a medida.
E: Mapa coroplético pede taxa. Total vai em símbolos proporcionais.

Q: Um painel mostra a variação do crédito por setor, de -12% a +15%, com o zero como referência. A paleta de cores mais adequada é a
- única, com a mesma cor em todos os setores. :: Não comunica diferença alguma.
- qualitativa, com uma cor sem ordem para cada setor. :: Não representa o valor da variação.
- arco-íris, com o maior número possível de cores. :: Cria saltos visuais que não estão nos dados.
+ divergente, com tom neutro no zero e cores opostas nas pontas. :: Mostra a direção e a intensidade a partir do centro.
- sequencial, com o tom mais claro no valor mais negativo. :: Não destaca a passagem pelo zero.
E: Há um centro com significado? Use a divergente.

Q: O objetivo é mostrar como o orçamento saiu de R$ 100 milhões e chegou a R$ 92 milhões, com três aumentos e quatro cortes no caminho. O gráfico mais indicado é o
- de pizza, com uma fatia para cada aumento e cada corte. :: Não representa valores negativos.
- boxplot, com os quartis das sete alterações feitas. :: Resume a dispersão, sem explicar o caminho.
- histograma, com as frequências dos aumentos e dos cortes. :: Mostra distribuição, e não composição da mudança.
- de linha, com um ponto para o início e outro para o fim. :: Omite as sete alterações.
+ de cascata, com as parcelas que somam e subtraem. :: Mostra a contribuição de cada passo entre o início e o fim.
E: “Como chegamos de A até B” é pergunta de cascata.

Q: Uma equipe quer comparar a distribuição do tempo de análise em 8 regionais, com destaque para mediana, dispersão e valores extremos. O gráfico mais adequado é o
- de área empilhada, com os tempos acumulados. :: Serve à evolução de partes no tempo.
- de barras, com o tempo médio de cada regional. :: Esconde a dispersão e os extremos.
+ boxplot, com uma caixa para cada regional. :: Resume mediana, quartis e extremos lado a lado.
- de linha, com as regionais em ordem alfabética. :: Sugere uma sequência que não existe.
- de pizza, com a soma dos tempos de cada regional. :: Mostra a parte do todo, e não a distribuição.
E: Distribuição de vários grupos lado a lado: boxplot.

Q: Um gráfico tem 9 linhas com cores vivas, uma para cada banco. A mensagem do texto trata só do banco Alfa. A mudança que mais ajuda o leitor é
+ destacar Alfa e deixar as outras linhas em cinza. :: A cor passa a apontar para a mensagem.
- colocar uma legenda maior na página seguinte. :: Afasta a informação do gráfico.
- acrescentar efeito tridimensional às nove linhas. :: Atrapalha a leitura dos valores.
- aumentar o número de cores e a espessura de todas. :: Sem contraste, nada se destaca.
- transformar as linhas em nove gráficos de pizza. :: Perde a evolução no tempo.
E: Contraste só funciona se for raro.

Q: Uma variável varia de 10 a 10 milhões, e o interesse está no crescimento percentual ao longo do tempo. A escala mais adequada para o eixo vertical é a
- invertida, com os valores maiores na parte de baixo do eixo. :: Confunde a leitura e não ajuda no percentual.
+ logarítmica, em que distâncias iguais representam a mesma razão. :: Crescimento percentual constante aparece como reta.
- dupla, com o mesmo dado repetido nos dois lados. :: Não resolve a amplitude dos valores.
- linear, que mostra com clareza as variações nos valores baixos. :: Os valores baixos ficariam achatados junto ao zero.
- categórica, com uma classe para cada valor observado. :: Perde a distância entre os valores.
E: Avise ao leitor que a escala é logarítmica.

Q: Sobre representação visual, avalie as afirmativas a seguir.\nI. O olho compara comprimentos com mais precisão do que áreas.\nII. O gráfico de linha é adequado para categorias sem ordem entre si.\nIII. No histograma, a largura das classes pode mudar a forma percebida.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Linha sugere continuidade ou ordem.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Precisão da percepção e efeito da escolha das classes.
- II e III, apenas. :: A II é falsa.
E: Teste mais de uma largura de classe antes de concluir.

## Flashcards
F: Qual codificação visual é mais precisa?
V: Posição em eixo comum, seguida do comprimento.
F: Mapa coroplético deve usar total ou taxa?
V: Taxa.
F: Quando usar paleta divergente?
V: Quando há um ponto central com significado, como zero.
F: Para que serve o gráfico de cascata?
V: Mostrar as parcelas que levam de um valor a outro.
