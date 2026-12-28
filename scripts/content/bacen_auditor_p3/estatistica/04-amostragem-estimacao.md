# 04. Amostragem, estimação pontual e intervalos de confiança
@ Amostragem, viés e erro amostral; estimação pontual e intervalar; intervalos de confiança.

## Planos de amostragem
• Aleatória simples: todas as amostras de tamanho n têm a mesma chance.
• Sistemática: um elemento a cada k. Cuidado com periodicidade na lista.
• Estratificada: divide em grupos homogêneos por dentro e sorteia em todos. Ganha precisão.
• Conglomerados: divide em grupos heterogêneos por dentro (agências, municípios), sorteia alguns grupos e examina seus elementos. Reduz custo, em geral com perda de precisão.
• Não probabilística (conveniência, cotas): não permite calcular erro amostral de forma rigorosa.

Diferença cobrada: na estratificada, todos os grupos entram. Nos conglomerados, só alguns.

## Erro amostral e viés
Erro amostral é a variação natural por observar só uma parte. Cai com o aumento de n.

Viés é erro sistemático: cadastro incompleto, não resposta, seleção por conveniência. Não cai com o aumento de n. Uma amostra enorme e enviesada dá uma resposta errada com muita precisão.

## Qualidade de um estimador
• Não viesado: E(estimador) = parâmetro. Dividir por n − 1 torna s² não viesada.
• Eficiente: menor variância entre os não viesados.
• Consistente: converge para o parâmetro quando n cresce.
• Erro quadrático médio: EQM = variância + viés².

Um estimador com pequeno viés e baixa variância pode ter EQM menor que um não viesado.

## Como se obtém um estimador
• Método dos momentos: iguale a média teórica à média amostral e isole o parâmetro.
• Máxima verossimilhança: escolha o parâmetro que torna a amostra observada mais provável. Some os logaritmos das densidades, derive, iguale a zero.

Resultados prontos: na Poisson, o estimador de λ é x̄. Na Bernoulli, o de p é p̂. Na normal, o de μ é x̄ e o de σ² usa divisor n, e por isso é viesado.

## Erro padrão e teorema central do limite
Erro padrão da média: σ / √n. Para cortar o erro pela metade, é preciso quadruplicar n.

Teorema central do limite: para n grande, a média amostral é aproximadamente normal, mesmo que os dados não sejam. É a distribuição da média que fica normal, e não a dos dados.

Em população finita sem reposição, multiplica-se o erro padrão por √[(N − n)/(N − 1)].

## Intervalos de confiança
• Média, σ conhecido: x̄ ± z·σ/√n.
• Média, σ desconhecido: x̄ ± t·s/√n, com n − 1 graus de liberdade.
• Proporção: p̂ ± z·√[p̂(1 − p̂)/n].

• Variância, população normal: de (n − 1)s²/χ² superior até (n − 1)s²/χ² inferior. Não é simétrico em torno de s².
Tamanho de amostra para proporção: n = z²·p(1 − p)/e², arredondado para cima. Sem informação prévia, use p = 0,5.

Interpretação: 95% dos intervalos construídos pelo método conteriam o parâmetro. Depois de calculado, o intervalo contém ou não contém o valor. Também não significa que 95% dos dados estão nele.

Mais confiança dá intervalo mais largo. Mais amostra dá intervalo mais estreito.

## Questões
Q: Uma pesquisa com 400 instituições, por amostragem aleatória simples, estimou o tempo médio de atendimento a clientes com erro padrão de 2 minutos. A diretoria pediu que o erro padrão caísse para 1 minuto, mantendo o plano amostral e supondo a mesma variabilidade e uma população muito maior que a amostra. O total de instituições a pesquisar é
- 800. :: Dobrar n divide o erro por √2, e chega a cerca de 1,41 minuto.
- 566. :: Multiplica n por √2, o que quase não altera o erro.
+ 1.600. :: O erro varia com 1/√n. Para cair à metade, n deve ser 4 vezes maior.
- 1.200. :: É o número de instituições adicionais, e não o total.
- 200. :: Reduzir a amostra aumenta o erro.
E: Precisão tem custo crescente: cada corte do erro pela metade exige quadruplicar a amostra.

Q: De uma população normal com desvio padrão conhecido de 12 pontos, extraiu-se amostra aleatória de 144 clientes, com nota média de satisfação igual a 52. Considerando o quantil 1,96, o intervalo de 95% de confiança para a média populacional é
- (28,48; 75,52). :: Usa σ = 12 no lugar do erro padrão.
+ (50,04; 53,96). :: Erro padrão 12/12 = 1. Margem 1,96.
- (51,84; 52,16). :: Divide σ por n, e não por √n.
- (50,36; 53,64). :: Usa 1,645, quantil do intervalo de 90%.
- (51,00; 53,00). :: Soma e subtrai um único erro padrão, cerca de 68% de confiança.
E: A margem é quantil vezes erro padrão, e o erro padrão da média é σ/√n.

Q: Um estudo publicou o intervalo de 95% de confiança (3,1%; 3,9%) para a taxa média de inadimplência de um segmento. Em reunião, cinco interpretações foram propostas. A única compatível com a inferência clássica é:
- há 95% de probabilidade de a taxa populacional estar entre 3,1% e 3,9%. :: O parâmetro é fixo. Esse enunciado é o de um intervalo de credibilidade bayesiano.
- 95% das operações têm inadimplência entre 3,1% e 3,9%. :: O intervalo trata da média, e não dos valores individuais.
- 95% das futuras médias amostrais cairão entre 3,1% e 3,9%. :: O intervalo observado não é a distribuição das médias futuras.
- a taxa de 3,5% tem 95% de probabilidade de estar correta. :: O ponto central não recebe probabilidade alguma.
+ o método, se repetido em muitas amostras, produziria intervalos que contêm a taxa em 95% das vezes. :: A confiança é propriedade do procedimento.
E: Na visão clássica, o que varia é o intervalo, de amostra em amostra. O parâmetro permanece fixo.

Q: Para estimar o valor médio de tarifas, o órgão dividiu as instituições em cinco grupos de porte, internamente parecidos e muito diferentes entre si, e sorteou instituições dentro de cada um dos cinco. Em outro estudo, sorteou 30 municípios e examinou todas as agências desses municípios. Os planos usados foram, respectivamente,
- por conglomerados e estratificado. :: Inverte os dois.
- estratificado e sistemático. :: O sistemático seleciona a cada k elementos de uma lista.
+ estratificado e por conglomerados. :: No primeiro, todos os grupos entram. No segundo, só os municípios sorteados.
- por cotas e por conglomerados. :: Cotas não usam sorteio dentro dos grupos.
- aleatório simples e estratificado. :: Nenhum dos dois sorteia diretamente do universo inteiro.
E: Estratos são homogêneos por dentro, e todos participam. Conglomerados são miniaturas da população, e só alguns são sorteados.

Q: Uma equipe quer estimar, com 95% de confiança e margem de erro máxima de 3 pontos percentuais, a proporção de usuários que conhecem determinado serviço. Não há estudo anterior, e a população é muito grande. Usando 1,96 como quantil, o tamanho mínimo da amostra aleatória simples é
+ 1.068. :: 1,96² × 0,25 / 0,03² = 1.067,1, arredondado para cima.
- 1.067. :: Arredonda para baixo e deixa a margem ligeiramente acima de 3 pontos.
- 752. :: Usa 1,645, que corresponde a 90%.
- 4.269. :: Trocou p(1 − p) = 0,25 por 1.
- 33. :: Esqueceu o quadrado da margem: 3,84 × 0,25 / 0,03.
E: Sem informação prévia, p = 0,5 maximiza p(1 − p) e protege contra o pior caso.

Q: Dois estimadores de um mesmo indicador de risco foram avaliados por simulação. O estimador M é não viesado, com variância 9. O estimador N tem viés de 1 unidade e variância 4. O critério de escolha definido é o menor erro quadrático médio. É correto afirmar que
- M deve ser escolhido, pois todo estimador não viesado tem menor erro quadrático médio. :: Ausência de viés não garante variância pequena.
+ N deve ser escolhido, com erro quadrático médio de 5, contra 9 de M. :: 4 + 1² = 5 e 9 + 0 = 9.
- N deve ser escolhido, com erro quadrático médio de 3, contra 9 de M. :: O viés ao quadrado se soma à variância.
- M deve ser escolhido, com erro quadrático médio de 3, contra 5 de N. :: Tirou a raiz só de um dos dois.
- os dois são equivalentes, pois o viés de N compensa a variância de M. :: 5 e 9 são diferentes, e não há compensação entre estimadores.
E: EQM = variância + viés². Aceitar um pouco de viés pode reduzir o erro total, ideia que também sustenta a regularização.

Q: Para medir a satisfação com um aplicativo, um órgão analisou 850 mil avaliações voluntárias deixadas na loja virtual. O relatório afirma que, “dado o tamanho da amostra, o resultado representa com altíssima precisão a opinião de todos os usuários”. A crítica mais adequada é que
- a amostra deveria ser ainda maior, para que o viés se aproximasse de zero. :: Viés não diminui com n.
- a margem de erro é alta, pois populações grandes exigem amostras proporcionais. :: O erro depende de n, e quase nada do tamanho da população.
- o teorema central do limite não vale para amostras voluntárias acima de 30. :: O problema não é a forma da distribuição da média.
- seria preciso apenas trocar a média pela mediana. :: Nenhuma estatística corrige quem ficou fora da amostra.
+ a autosseleção pode gerar viés que o tamanho da amostra não corrige. :: Quem avalia por vontade própria pode diferir de quem não avalia.
E: Amostra grande reduz o erro amostral, e não o viés de seleção.

Q: Uma amostra aleatória de 16 agências, de população aproximadamente normal, apresentou tempo médio de espera de 40 minutos e desvio padrão amostral de 8 minutos. A tabela traz: z(0,975) = 1,960; t(0,975; 15) = 2,131; t(0,975; 16) = 2,120. O intervalo de 95% de confiança para a média, em minutos, é de aproximadamente
- 40 ± 3,92. :: Usa a normal, embora σ seja desconhecido e n seja pequeno.
- 40 ± 4,24. :: Usa 16 graus de liberdade. O correto é n − 1.
- 40 ± 17,05. :: Multiplica t por s, sem dividir por √n.
+ 40 ± 4,26. :: 2,131 × 8/4.
- 40 ± 1,07. :: Divide s por n: 2,131 × 8/16.
E: Com σ desconhecido, a margem usa t com n − 1 = 15 graus de liberdade e erro padrão s/√n = 2.

Q: A proporção X de operações liquidadas no primeiro minuto é modelada pela densidade f(x) = θ·x^(θ − 1), para 0 < x < 1, com θ > 0 desconhecido. Nesse modelo, E(X) = θ/(θ + 1), e o logaritmo da verossimilhança de n observações é n·ln(θ) + (θ − 1)·Σln(xi). Uma amostra aleatória de 10 dias apresentou média 0,6 e soma dos logaritmos naturais igual a −6,25. As estimativas de θ pelo método dos momentos e pela máxima verossimilhança são, respectivamente,
- 0,6 e 1,6. :: Toma a própria média amostral como estimativa de θ, sem igualá-la a θ/(θ + 1).
- 1,5 e 0,625. :: Inverte a segunda estimativa: calcula 6,25/10, e não 10/6,25.
- 1,6 e 1,5. :: Traz os dois valores certos com os métodos trocados.
+ 1,5 e 1,6. :: 0,6 = θ/(θ + 1) dá 1,5. Derivar e igualar a zero dá θ = −n/Σln(xi) = 1,6.
- 2,5 e 1,6. :: Calcula 1/(1 − 0,6), que é θ + 1, e não θ.
E: O método dos momentos iguala a média teórica à amostral. A máxima verossimilhança escolhe o θ que torna os dados mais prováveis. Os dois podem dar valores diferentes na mesma amostra.

Q: A estabilidade do tempo de resposta de um sistema crítico será avaliada pela variância. Uma amostra aleatória de 10 medições, de população normal, apresentou desvio padrão de 4 milissegundos. O contrato exige que se reporte o intervalo de 95% de confiança para a variância populacional, com probabilidades iguais nas caudas.\nPara 9 graus de liberdade, os quantis da qui-quadrado são 2,700 (2,5% à esquerda) e 19,023 (2,5% à direita).\nO intervalo é, aproximadamente,
- (1,9; 13,3). :: Usa o desvio padrão, 4, no lugar da variância, 16.
- (2,8; 7,3). :: É o intervalo para o desvio padrão: as raízes dos limites corretos.
+ (7,6; 53,3). :: 9 × 16 = 144, dividido por 19,023 e por 2,700.
- (8,4; 59,3). :: Multiplica a variância amostral por n = 10, e não por n − 1 = 9.
- (13,5; 18,5). :: Soma e subtrai uma margem da normal, como se fosse intervalo para a média.
E: (n − 1)s²/σ² segue qui-quadrado com n − 1 graus. O maior quantil gera o limite inferior. O intervalo não é simétrico em torno de s², porque a qui-quadrado é assimétrica.

Q: Um órgão planeja uma pesquisa nacional sobre o uso de meios de pagamento, com amostra aleatória simples de 1.000 pessoas. Na reunião de planejamento, discutiram-se o tamanho da população, a recusa em responder e a escolha do estimador.\nAvalie as afirmativas a seguir.\nI. Mantida a amostra de 1.000 pessoas, a margem de erro seria praticamente a mesma em uma população de 1 milhão ou de 100 milhões de habitantes.\nII. O viés causado por recusas concentradas em um grupo de renda diminui à medida que se aumenta o tamanho da amostra.\nIII. Um estimador pode ser viesado em amostras finitas e, ainda assim, ser consistente.\nEstá correto o que se afirma em
- I, apenas. :: Descarta a III, verdadeira: o viés pode desaparecer quando n cresce.
- I e II, apenas. :: A II é falsa: viés é erro sistemático e não cai com mais observações do mesmo tipo.
+ I e III, apenas. :: A precisão depende de n, e não de N muito grande, e consistência não exige ausência de viés.
- II e III, apenas. :: Aceita a II, falsa, e rejeita a I, verdadeira.
- I, II e III. :: A II confunde erro amostral, que cai com n, com viés.
E: O erro padrão depende de n quando a população é muito maior que a amostra. O viés vem do processo de seleção ou de resposta. A variância com divisor n é exemplo de estimador viesado e consistente.

## Flashcards
F: Estratos ou conglomerados: em qual todos os grupos entram na amostra?
V: Estratos.
F: O que o aumento de n reduz: erro amostral ou viés?
V: Só o erro amostral.
F: Quanto aumentar n para cortar o erro padrão pela metade?
V: Quatro vezes.
F: Fórmula do erro quadrático médio?
V: Variância + viés².
F: O teorema central do limite fala da distribuição de quê?
V: Da média amostral, e não dos dados.
F: Qual p usar no tamanho de amostra sem informação prévia?
V: p = 0,5, que maximiza p(1 − p).
