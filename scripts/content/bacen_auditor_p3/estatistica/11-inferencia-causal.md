# 11. Inferência causal com dados observacionais
@ Inferência causal: propensity score matching, diferenças-em-diferenças, regression discontinuity, synthetic control.

## O problema
Efeito causal é a diferença entre o que ocorreu com o tratado e o que teria ocorrido sem o tratamento (contrafactual), que nunca se observa. O grupo de controle serve para estimá-lo.

O inimigo é o viés de seleção: tratados e não tratados já eram diferentes. Cada método abaixo troca o sorteio por uma hipótese. A prova cobra o método e a hipótese dele.

## Propensity score matching (PSM)
O escore de propensão é a probabilidade de receber o tratamento, dadas as características observadas. Pareiam-se tratados e controles de escores próximos.

• Hipóteses: seleção apenas em variáveis observadas e suporte comum (existem controles comparáveis).
• Verifique o equilíbrio das covariáveis após o pareamento.
• Limite: não corrige fator não observado, como a motivação.

## Diferenças-em-diferenças (DiD)
Efeito = (tratado depois − tratado antes) − (controle depois − controle antes)

• Elimina diferenças fixas entre os grupos e choques comuns aos dois.
• Hipótese: tendências paralelas. Sem o tratamento, os grupos teriam variado igual. Não exige níveis iguais.
• Trajetórias semelhantes antes do tratamento dão apoio, mas não prova.
• Na regressão, o efeito é o coeficiente da interação tratado × depois.

## Regressão descontínua (RDD)
O tratamento é definido por um ponto de corte em uma variável, como porte acima de certo valor. Quem está logo acima é comparável a quem está logo abaixo.

• Hipótese: os demais fatores variam de forma contínua no corte, sem manipulação precisa da variável.
• O efeito é local: vale perto do corte.
• Nítida (sharp): o corte determina o tratamento. Difusa (fuzzy): o corte só muda a probabilidade, e o efeito é o salto no resultado dividido pelo salto na probabilidade de tratamento.
• Acúmulo de unidades de um lado do corte sugere manipulação (teste de McCrary).

## Controle sintético
Útil quando há uma ou poucas unidades tratadas, como um estado ou país. Constrói-se uma média ponderada de unidades não tratadas que reproduz a trajetória da tratada antes da intervenção. O efeito é a distância entre as duas depois dela.

• Exige bom ajuste em um período anterior longo e doadores não afetados pela intervenção.
• Inferência por placebos: repete-se o método em unidades não tratadas e compara-se o tamanho dos efeitos.

## Como escolher
• Há regra de corte: RDD.
• Há antes e depois, com grupo de controle: DiD.
• Uma única unidade agregada e série longa: controle sintético.
• Só um corte no tempo, com muitas covariáveis: PSM.

## Questões
Q: Uma norma passou a exigir atendimento digital apenas das instituições do segmento X. Antes dela, o índice médio de satisfação era 40 no segmento X e 38 no segmento Y, não alcançado pela norma. Depois, os índices passaram a 55 e 45. Supondo tendências paralelas, a estimativa de diferenças-em-diferenças para o efeito da norma é de
- 15 pontos. :: É a variação do segmento X e inclui o que mudaria de qualquer modo.
- 10 pontos. :: É a diferença entre os segmentos depois da norma e inclui a diferença inicial.
- 7 pontos. :: É a variação do segmento Y, usada como contrafactual.
- 17 pontos. :: Soma a diferença inicial de 2 em vez de descontar a variação do controle.
+ 8 pontos. :: (55 − 40) − (45 − 38) = 15 − 7.
E: A variação do controle estima o que teria acontecido com o grupo tratado sem a norma.

Q: Em um estudo de diferenças-em-diferenças sobre uma nova regra de crédito, um revisor critica: “o grupo tratado já tinha inadimplência maior que a do controle antes da regra, portanto o método é inválido”. A resposta tecnicamente correta é que
- a crítica procede, pois o método exige médias iguais antes da intervenção. :: O método admite diferença fixa de nível.
- a crítica procede, pois só o pareamento admite grupos com níveis diferentes. :: O pareamento é que busca aproximar as características dos grupos.
+ a crítica não procede, pois a hipótese é de tendências paralelas, e não de níveis iguais. :: A diferença constante é eliminada na subtração.
- a crítica não procede, pois o método dispensa hipóteses sobre o grupo de controle. :: A hipótese sobre a trajetória do controle é essencial.
- a crítica não procede, desde que as tendências após a regra sejam paralelas. :: Depois da regra, a divergência é o próprio efeito.
E: Diferença de nível é permitida. O problema seria uma trajetória diferente já antes da regra.

Q: Para avaliar um programa voluntário de capacitação de cooperativas, a equipe pareou participantes e não participantes por escore de propensão estimado com porte, região e idade da instituição. O equilíbrio dessas variáveis ficou excelente. Sabe-se que a motivação dos dirigentes, não medida, influencia tanto a adesão quanto o desempenho. É correto concluir que
- o viés foi eliminado, pois o equilíbrio das covariáveis equivale ao sorteio. :: O sorteio equilibra também o que não se mede.
+ o viés pela motivação pode persistir, pois o pareamento só trata variáveis observadas. :: Dois escores iguais podem esconder motivações diferentes.
- o viés seria eliminado com maior número de cooperativas pareadas. :: Mais dados não resolvem variável não observada.
- o escore deveria incluir o desempenho posterior, para captar a motivação. :: Usar resultado posterior ao tratamento distorce a comparação.
- o equilíbrio excelente prova que a motivação também está equilibrada. :: Não há garantia para variável fora do escore.
E: A hipótese do método é seleção em observáveis. Ela é argumentada, e não testada diretamente.

Q: Instituições com ativo total a partir de R$ 100 milhões ficam sujeitas a um relatório adicional. Um estudo compara o número de falhas em instituições com ativo pouco acima e pouco abaixo desse valor e encontra redução de 3 falhas. A diretoria quer aplicar a estimativa a bancos com ativo de R$ 50 bilhões. A objeção mais adequada é que
- a estimativa é inválida, pois não houve sorteio das instituições. :: O desenho dispensa sorteio quando não há manipulação no corte.
- o estudo deveria comparar a média de todas as instituições acima e abaixo do corte. :: Isso compararia instituições muito diferentes.
- a estimativa exige tendências paralelas antes da regra. :: Essa hipótese é de diferenças-em-diferenças.
- a estimativa só vale para instituições com ativo abaixo do corte. :: Ela se refere à vizinhança do corte, dos dois lados.
+ o efeito estimado é local e não se estende, sem outras hipóteses, a instituições longe do corte. :: A comparabilidade só é defensável perto do limite.
E: A regressão descontínua tem alta validade interna no corte e validade externa limitada.

Q: Um benefício regulatório é concedido a quem declara índice de no mínimo 70 pontos. Ao analisar os dados, a equipe encontra poucas instituições entre 68 e 69,9 e um grande acúmulo entre 70 e 71. Para o uso de regressão descontínua nesse corte, esse padrão sugere
+ manipulação do índice, o que ameaça a comparabilidade em torno do corte. :: Quem consegue ajustar o índice pode diferir de quem não consegue.
- descontinuidade difusa, que se corrige com a razão entre os saltos. :: Difusa se refere à adesão ao tratamento, e não à densidade da variável.
- efeito positivo do benefício, pois há mais instituições acima do corte. :: O acúmulo está na variável que define o acesso, e não no resultado.
- maior poder do teste, dada a concentração de dados perto do corte. :: O ganho de observações não compensa a perda de validade.
- violação das tendências paralelas, o que recomenda efeitos fixos. :: Essa hipótese não pertence a este desenho.
E: Salto na densidade da variável de corte é sinal de alerta. É o que o teste de McCrary investiga.

Q: O acesso a uma linha de apoio depende de pontuação mínima, mas nem todos os habilitados aderem, e alguns não habilitados entram por decisão administrativa. No ponto de corte, a adesão salta de 20% para 60%, e o resultado médio de interesse salta 4 pontos. O efeito local da adesão, estimado pelo desenho difuso, é de
- 4,0 pontos. :: É o efeito de cruzar o corte, e não o de aderir.
- 1,6 ponto. :: Multiplica o salto do resultado pelo da adesão.
- 6,7 pontos. :: Divide por 60% e ignora os 20% que já aderiam.
+ 10,0 pontos. :: 4 / (0,60 − 0,20) = 4 / 0,40.
- 20,0 pontos. :: Divide por 20%, a adesão abaixo do corte.
E: Só 40% mudaram de situação por causa do corte. O salto de 4 pontos se concentra neles, em quem a regra de fato alterou.

Q: Um único estado adotou uma política de educação financeira. Há dados anuais de 20 anos antes e 5 anos depois, para ele e para os demais estados, que não adotaram a política. Nenhum estado isolado acompanha bem sua trajetória anterior. O método mais adequado e a forma usual de inferência são:
- regressão descontínua, com teste de densidade no ano de adoção. :: Não há variável de corte que defina o tratamento entre as unidades.
- pareamento por escore de propensão, com erro padrão usual. :: Com uma unidade tratada, não há como estimar bem o escore.
+ controle sintético, com placebos aplicados aos estados não tratados. :: A combinação ponderada reproduz a trajetória anterior, e os placebos dão a referência.
- controle sintético, com teste t entre o estado e a média simples dos demais. :: A média simples não reproduz a trajetória, e o teste t não se sustenta com uma unidade.
- comparação antes e depois no próprio estado, com teste t pareado. :: Atribui à política tudo o que mudou no período.
E: Uma unidade tratada, muitos doadores e série anterior longa formam o caso típico de controle sintético.

Q: Após um ano de campanha obrigatória, dirigida só às 50 agências com pior desempenho no ano anterior, a média delas melhorou. O relatório atribui toda a melhora à campanha, com base na comparação antes e depois. Além de choques gerais do período, a principal explicação alternativa para a melhora é
- o viés de sobrevivência, pois só as piores agências foram avaliadas. :: Esse viés ocorre quando unidades desaparecem da base.
- a multicolinearidade entre campanha e desempenho. :: É problema entre regressores e não explica melhora.
- a violação de suporte comum no escore de propensão. :: Nenhum escore foi usado.
- a interferência entre agências tratadas e não tratadas. :: Não há indício no enunciado, e a comparação nem usa as não tratadas.
+ a regressão à média, pois resultados extremos tendem a ser seguidos por outros menos extremos. :: Parte do mau desempenho era azar daquele ano.
E: Selecionar pelo pior resultado garante alguma melhora aparente. Um grupo de controle com seleção igual revelaria isso.

Q: O efeito de uma norma sobre o índice de transparência das instituições foi estimado por diferenças-em-diferenças, com a regressão y = 50 + 4·T − 3·D + 6·(T × D), em que T vale 1 para as instituições alcançadas pela norma e D vale 1 para o período posterior a ela. Supõem-se tendências paralelas. O índice médio previsto para as instituições alcançadas, depois da norma, e a estimativa do efeito da norma são, respectivamente,
- 53 e 6. :: Omite o coeficiente de T na soma: 50 − 3 + 6.
- 54 e 4. :: É a média do grupo alcançado antes da norma, com a diferença inicial entre os grupos.
- 57 e 3. :: O 3 é a variação total do grupo alcançado, −3 + 6, sem descontar a do controle.
+ 57 e 6. :: 50 + 4 − 3 + 6 = 57, e o efeito é o coeficiente da interação.
- 57 e 10. :: Soma ao efeito a diferença que já existia entre os grupos, 4.
E: O coeficiente de T mede a diferença inicial entre os grupos, e o de D, a variação do controle. O da interação mede quanto o grupo tratado variou além do controle: é o efeito.

Q: Uma comissão avalia três propostas metodológicas para medir o efeito de um programa de regularização sem sorteio dos participantes: pareamento por escore de propensão, regressão descontínua e diferenças-em-diferenças.\nAvalie as afirmativas a seguir.\nI. O pareamento por escore de propensão corrige diferenças em características não observadas, desde que haja suporte comum.\nII. A regressão descontínua estima o efeito médio do programa para toda a população de instituições.\nIII. O método de diferenças-em-diferenças elimina diferenças não observadas entre os grupos que sejam constantes no tempo.\nEstá correto o que se afirma em
- I, apenas. :: O escore usa só variáveis observadas. Suporte comum não resolve o que não foi medido.
- II, apenas. :: O efeito da regressão descontínua é local, válido perto do corte.
+ III, apenas. :: A dupla diferença cancela o que é fixo em cada grupo, observado ou não.
- I e III, apenas. :: Inclui a I, que atribui ao pareamento uma correção que ele não faz.
- II e III, apenas. :: Inclui a II, que generaliza um efeito local.
E: Cada método tem uma hipótese própria: seleção em observáveis no pareamento, continuidade no corte na regressão descontínua e tendências paralelas em diferenças-em-diferenças.

Q: Três cooperativas participaram de um programa de capacitação e obtiveram índices de eficiência de 10, 14 e 12. Pelo escore de propensão, cada uma foi pareada com a cooperativa não participante mais semelhante, e os índices desses pares foram, na mesma ordem, 8, 13 e 9. No conjunto de todas as não participantes, o índice médio é 7. A estimativa do efeito médio do programa sobre as participantes, obtida pelo pareamento, é de
- 1,0. :: É a menor das diferenças, e não a média.
+ 2,0. :: Média das diferenças 2, 1 e 3 entre cada participante e seu par.
- 3,0. :: É a maior das diferenças, e não a média.
- 5,0. :: Compara com todas as não participantes, 12 − 7, sem usar o pareamento.
- 6,0. :: Soma as diferenças e não divide pelos três pares.
E: O pareamento compara cada tratado com um controle de características parecidas. A distância para a comparação simples, de 5 pontos, mostra quanto da diferença bruta vinha do perfil das participantes.

## Flashcards
F: Hipótese central de diferenças-em-diferenças?
V: Tendências paralelas na ausência do tratamento. Níveis podem ser diferentes.
F: Limite do propensity score matching?
V: Só corrige seleção em variáveis observadas.
F: O efeito da regressão descontínua vale para quem?
V: Para unidades próximas do corte (efeito local).
F: Fórmula do efeito na descontinuidade difusa?
V: Salto no resultado / salto na probabilidade de tratamento.
F: Quando usar controle sintético?
V: Uma ou poucas unidades tratadas, vários doadores e série anterior longa.
F: Acúmulo de unidades logo acima do corte sugere?
V: Manipulação da variável de corte.
