# 01. Análise exploratória de dados
@ 5 Análise exploratória: distribuições, relações, padrões, tendências, segmentações, anomalias e análise temporal.

## O que se procura
• Distribuição: forma, centro, espalhamento e extremos.
• Relação: duas variáveis andam juntas? Em que forma?
• Tendência: direção no longo prazo.
• Sazonalidade: padrão que se repete em período fixo.
• Segmento: grupo com comportamento próprio.
• Anomalia: ponto que foge do padrão.

Explorar gera hipóteses. Não as confirma: a confirmação pede outros dados ou um teste planejado.

## Leituras que decidem
• Média maior que a mediana sugere cauda à direita, como em renda.
• Correlação de Pearson mede só relação linear. Uma curva em U pode dar correlação perto de zero.
• Paradoxo de Simpson: a relação do total se inverte dentro dos grupos.

## Tempo
Compare com o mesmo mês do ano anterior para reduzir o efeito sazonal. Média móvel suaviza o ruído, mas reage com atraso.

## Questões
Q: O valor médio das transferências de um banco é R$ 1.900, e a mediana é R$ 180. Sem outras informações, a leitura mais adequada é que a distribuição
- tem cauda longa à esquerda, com muitas transferências de valor bem baixo. :: Cauda à esquerda tende a deixar a média abaixo da mediana.
- tem duas modas, uma em R$ 180 e outra em R$ 1.900. :: As duas medidas não informam as modas.
+ tem cauda longa à direita, com poucas transferências muito altas. :: Valores extremos puxam a média, e a mediana quase não se altera.
- é normal, com desvio padrão de cerca de R$ 1.720 em torno da média. :: Na normal, média e mediana são iguais.
- é simétrica, e a diferença entre as medidas se deve apenas ao arredondamento. :: Uma diferença de dez vezes não é arredondamento.
E: Média muito acima da mediana: procure poucos valores muito grandes.

Q: A taxa de aprovação de crédito do banco X é maior que a do banco Y no total. Separando por porte do cliente, porém, Y aprova mais que X tanto entre os pequenos quanto entre os grandes. A explicação é que
- o porte do cliente não tem relação com a taxa de aprovação. :: Se não tivesse, a inversão não ocorreria.
+ os bancos têm proporções diferentes de clientes pequenos e grandes. :: É o paradoxo de Simpson: a composição altera a taxa total.
- houve erro de cálculo, pois o total deve seguir os grupos. :: O total é média ponderada e pode inverter a relação.
- X aprova mais clientes de porte médio, que não foram citados. :: O enunciado fala em dois grupos.
- a amostra de Y é pequena demais para qualquer comparação. :: O enunciado não informa isso.
E: Antes de comparar totais, compare os grupos e os seus pesos.

Q: Um analista calculou correlação de Pearson de 0,02 entre a idade e o número de reclamações e concluiu que as variáveis não têm relação. O gráfico de dispersão mostra uma curva em forma de U. A conclusão está
- errada, pois Pearson só se aplica a variáveis categóricas. :: Ele se aplica a variáveis numéricas.
- certa, pois o gráfico não deve ser usado com o coeficiente. :: O gráfico revela o que o número esconde.
- certa, pois o coeficiente próximo de zero indica independência. :: Correlação nula não garante independência.
+ errada, pois o coeficiente mede apenas relação linear. :: Há relação clara, mas não em linha reta.
- errada, pois 0,02 já indica relação linear forte. :: O valor é quase nulo.
E: Sempre olhe o gráfico antes de confiar no coeficiente.

Q: As operações de um meio de pagamento em dezembro foram 30% maiores que em novembro. Isso ocorre todos os anos. Para avaliar se houve crescimento de fato, a comparação mais adequada é com
+ dezembro do ano anterior. :: Mantém o mesmo efeito sazonal nos dois períodos.
- janeiro do ano seguinte. :: É outro momento do ciclo sazonal.
- a média de novembro e outubro. :: São meses sem o efeito de fim de ano.
- o mês de menor movimento do ano. :: Exagera o crescimento.
- o maior dia de dezembro. :: Compara um dia com um mês.
E: Mesmo mês contra mesmo mês reduz a sazonalidade.

Q: Durante a exploração de uma base, um analista testou 60 recortes e achou um em que a inadimplência é bem maior. Ele quer publicar o achado como conclusão. A orientação correta é
- descartá-lo, pois análise exploratória não tem utilidade. :: Ela é útil para levantar hipóteses.
- publicá-lo sem informar os outros 59 recortes testados. :: Esconde do leitor o risco de acaso.
- publicá-lo, pois o recorte foi encontrado nos próprios dados. :: A mesma base não serve para gerar e confirmar a hipótese.
- testar outros 60 recortes para reforçar a conclusão. :: Aumenta a chance de achados por acaso.
+ tratá-lo como hipótese e verificá-lo em dados novos. :: Com muitos recortes, algum se destaca por acaso.
E: Explorar levanta suspeitas. Confirmar exige outro teste.

Q: Uma série diária de saques tem muito ruído. A equipe usa média móvel de 30 dias para ver a tendência. Uma limitação dessa técnica é que ela
+ demora a mostrar mudanças bruscas recentes. :: A média ainda carrega os valores dos dias anteriores.
- só pode ser usada em séries sem tendência. :: Ela é usada justamente para ver a tendência.
- transforma a série em dados independentes. :: Valores vizinhos da média móvel compartilham dados.
- aumenta a variação aparente entre dias seguidos. :: O efeito é o contrário: suaviza.
- exige que os dados sigam a distribuição normal. :: Não há essa exigência.
E: Quanto maior a janela, mais suave e mais atrasada a linha.

Q: Um histograma do tempo de atendimento mostra dois picos, um em 3 minutos e outro em 25. A média é 14 minutos. A próxima ação mais útil na análise é
- remover um dos picos como se fosse erro de medição. :: Pico é concentração de casos, e não erro.
- aplicar um teste que supõe distribuição normal. :: A forma dos dados contraria essa suposição.
- aumentar o tamanho das classes até sobrar um só pico. :: Esconde a informação relevante.
- informar a média, que resume bem o tempo típico. :: Quase nenhum atendimento dura 14 minutos.
+ investigar se há dois tipos de atendimento misturados. :: Dois picos sugerem grupos com comportamentos diferentes.
E: Duas modas pedem segmentação.

Q: Sobre análise exploratória, avalie as afirmativas a seguir.\nI. O boxplot mostra mediana, quartis e possíveis valores extremos.\nII. O gráfico de dispersão é indicado para ver a relação entre duas variáveis numéricas.\nIII. Correlação alta entre duas variáveis prova que uma causa a outra.\nEstá correto o que se afirma em
- I, apenas. :: A II também é verdadeira.
- III, apenas. :: Correlação não prova causa.
+ I e II, apenas. :: As duas descrevem corretamente os gráficos.
- I e III, apenas. :: A III é falsa.
- II e III, apenas. :: A III é falsa.
E: Uma terceira variável pode explicar as duas.

## Flashcards
F: Média muito maior que a mediana indica o quê?
V: Cauda à direita, com poucos valores muito altos.
F: O que é o paradoxo de Simpson?
V: A relação do total se inverte dentro dos grupos.
F: Como reduzir o efeito sazonal na comparação?
V: Compare com o mesmo período do ano anterior.
F: Pearson perto de zero significa ausência de relação?
V: Não. Significa ausência de relação linear.
