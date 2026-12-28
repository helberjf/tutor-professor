# 03. Pesquisa operacional, otimização e simulação
@ 8 Pesquisa operacional, otimização, simulação e análises preditiva e prescritiva.

## Quatro tipos de análise
• Descritiva: o que aconteceu?
• Diagnóstica: por que aconteceu?
• Preditiva: o que deve acontecer?
• Prescritiva: o que devo fazer?

A previsão de demanda por cédulas é preditiva. A decisão de quanto enviar a cada cidade é prescritiva.

## Programação linear
Partes do modelo:
• variáveis de decisão: o que se escolhe;
• função objetivo: o que se maximiza ou minimiza;
• restrições: os limites.

Função e restrições são lineares. A região viável reúne as soluções permitidas. Se há solução ótima e a região tem vértices, pelo menos um vértice é ótimo.

Preço-sombra: quanto o objetivo melhora com uma unidade a mais do recurso. Recurso que sobra tem preço-sombra zero.

Programação inteira: variáveis inteiras. Arredondar a solução linear pode dar resultado inviável ou pior.

## Simulação
Monte Carlo sorteia valores das variáveis incertas, calcula o resultado e repete milhares de vezes. Entrega uma distribuição, e não um número só.

Otimização procura a melhor decisão. Simulação mostra o que acontece com uma decisão. As duas podem ser usadas juntas.

Mais repetições reduzem o erro do sorteio, mas não corrigem distribuição mal escolhida.

## Questões
Q: Um sistema prevê a demanda por cédulas em cada cidade. Um segundo sistema usa essa previsão e define quantas cédulas enviar a cada uma, com o menor custo. Um terceiro mostra o consumo dos últimos anos. As análises são, respectivamente,
- descritiva, prescritiva e diagnóstica. :: O primeiro olha para o futuro, e o terceiro não busca causas.
+ preditiva, prescritiva e descritiva. :: Prever, recomendar a ação e relatar o passado.
- prescritiva, preditiva e descritiva. :: O primeiro prevê, e o segundo recomenda.
- diagnóstica, prescritiva e preditiva. :: O primeiro não explica causas, e o terceiro relata o passado.
- preditiva, diagnóstica e descritiva. :: O segundo define a ação, sem investigar causas.
E: Passado, causa, futuro, ação: descritiva, diagnóstica, preditiva, prescritiva.

Q: Uma equipe faz x inspeções presenciais e y remotas por mês. Cada presencial vale 5 pontos de cobertura, e cada remota, 3. A presencial consome 4 dias, e a remota, 2, com até 40 dias. O total não pode passar de 16 inspeções. O valor máximo de cobertura é
+ 56 pontos. :: No vértice x = 4 e y = 12: 4(4) + 2(12) = 40 dias, 16 inspeções e 20 + 36 = 56.
- 50 pontos. :: É o vértice x = 10 e y = 0, que não é o melhor.
- 48 pontos. :: É o vértice x = 0 e y = 16, que também não é o melhor.
- 60 pontos. :: Supõe 20 remotas, acima do limite de 16 inspeções.
- 80 pontos. :: Supõe 16 presenciais, que exigiriam 64 dias.
E: Calcule o objetivo em cada vértice da região viável e compare.

Q: Na solução ótima de um problema de alocação, o preço-sombra das horas de analista é R$ 120, e o das horas de sala é zero. A interpretação correta é que, dentro da faixa de validade,
- as salas estão totalmente ocupadas e limitam o resultado. :: Preço-sombra zero costuma indicar folga.
- cada hora de analista custa R$ 120 na folha de pagamento. :: Preço-sombra não é o custo contábil do recurso.
+ uma hora a mais de analista melhora o resultado em R$ 120. :: O preço-sombra mede o ganho marginal do recurso escasso.
- uma hora a mais de sala reduziria o resultado a zero. :: O zero indica que o resultado não mudaria.
- a contratação de analistas deixou de ser vantajosa. :: O valor positivo indica que mais horas melhoram o resultado.
E: Recurso escasso tem preço-sombra positivo. Recurso com sobra tem zero.

Q: Um modelo linear indicou abrir 3,6 postos de atendimento. O gestor arredondou para 4, o que ultrapassou o orçamento. A lição correta é que
- a função objetivo deveria ser trocada por uma restrição. :: Não corrige a natureza inteira da variável.
- a programação linear não serve para problemas públicos. :: O defeito é o tipo da variável, e não o setor.
- o orçamento deveria ter sido retirado das restrições. :: O limite é real e deve ser respeitado.
+ o problema pedia programação inteira desde o início. :: Postos são indivisíveis, e arredondar pode violar as restrições.
- o arredondamento deve ser sempre para o inteiro superior. :: Foi o que causou o estouro do orçamento.
E: Arredondar para baixo pode ser viável e, ainda assim, não ser o ótimo.

Q: Para estimar o custo de um projeto, a equipe sorteou 10 mil combinações de prazo, câmbio e salário, segundo as distribuições de cada um, e obteve a distribuição do custo total. O 90º percentil foi R$ 12 milhões. Isso significa que, segundo o modelo,
- o custo máximo possível do projeto é de R$ 12 milhões. :: Ainda há 10% das simulações acima.
+ há 10% de chance de o custo passar de R$ 12 milhões. :: Noventa por cento das simulações ficaram até esse valor.
- o custo esperado do projeto é de R$ 12 milhões. :: O percentil não é a média da distribuição.
- o custo será 90% maior do que o previsto no orçamento. :: O percentil não mede variação sobre o orçamento.
- há 90% de chance de o custo ser exatamente R$ 12 milhões. :: O percentil é um limite, e não um valor pontual provável.
E: Percentil 90: até esse valor em 90% dos casos, acima dele em 10%.

Q: Uma simulação de Monte Carlo assumiu que inadimplência e desemprego são independentes, embora na realidade subam juntos. Os analistas aumentaram as repetições de mil para um milhão. O resultado
- ficará exato, pois um milhão equivale à população. :: Simular não é observar a população.
- ficará correto, pois o número de repetições é grande. :: O volume reduz só o erro do sorteio.
- passará a refletir a correlação de forma automática. :: O modelo só reproduz o que foi especificado.
- deixará de depender das distribuições escolhidas. :: As distribuições continuam definindo o resultado.
+ continuará subestimando os cenários ruins. :: Mais repetições não corrigem a hipótese errada de independência.
E: Muitas repetições de um modelo errado dão um erro muito preciso.

Q: Um órgão quer decidir quantos guichês abrir. A equipe criou um modelo que imita chegadas e atendimentos e testou 5, 6 e 7 guichês, comparando o tempo de fila. A técnica usada foi
+ simulação, com comparação de alternativas definidas. :: O modelo mostra o efeito de cada opção testada.
- programação linear, com busca do vértice de maior valor. :: Não houve função objetivo linear nem busca do ótimo.
- análise de regressão, com estimativa de coeficientes. :: Não se ajustou relação entre variáveis.
- análise multicritério, com pesos para cada guichê. :: Só um resultado, o tempo de fila, foi comparado.
- agrupamento, com separação dos cidadãos por perfil. :: Não houve formação de grupos.
E: Simular responde “o que acontece se”. Otimizar responde “qual é o melhor”.

Q: Sobre programação linear, avalie as afirmativas a seguir.\nI. A função objetivo pode ser de maximização ou de minimização.\nII. Uma solução viável é aquela que atende a todas as restrições.\nIII. Todo problema de programação linear tem uma única solução ótima.\nEstá correto o que se afirma em
- I, apenas. :: A II também é verdadeira.
- II, apenas. :: A I também é verdadeira.
+ I e II, apenas. :: As duas descrevem corretamente o modelo.
- I e III, apenas. :: A III é falsa.
- II e III, apenas. :: Pode haver várias ótimas, nenhuma viável ou objetivo ilimitado.
E: Quando duas soluções de vértices vizinhos empatam, todo o segmento entre elas é ótimo.

## Flashcards
F: Preditiva ou prescritiva?
V: Preditiva: o que deve acontecer. Prescritiva: o que fazer.
F: Quais são as partes de um modelo de programação linear?
V: Variáveis de decisão, função objetivo e restrições.
F: O que é preço-sombra?
V: Ganho no objetivo com uma unidade a mais do recurso.
F: O que Monte Carlo entrega?
V: Uma distribuição de resultados, a partir de sorteios.
F: Mais repetições corrigem um modelo errado?
V: Não. Reduzem só o erro do sorteio.
