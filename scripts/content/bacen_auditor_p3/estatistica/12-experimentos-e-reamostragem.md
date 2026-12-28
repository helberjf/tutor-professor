# 12. Experimentos, testes A/B, reamostragem e comunicação da incerteza
@ Desenho de experimentos, testes A/B, métodos de reamostragem, associação, interpretação crítica e comunicação de incertezas.

## Por que sortear
O sorteio do tratamento torna os grupos comparáveis, em média, inclusive no que não foi medido. Por isso o experimento é a referência para causalidade.

Não confunda:
• sorteio da amostra: permite generalizar para a população (validade externa);
• sorteio do tratamento: permite concluir causa (validade interna).

Princípios: aleatorização, repetição e blocagem (agrupar unidades parecidas e sortear dentro do bloco, para reduzir ruído).

## Teste A/B bem feito
1. Defina antes a métrica principal, o efeito mínimo relevante, α e poder.
2. Calcule n. Ele é proporcional a 1/(efeito)²: detectar metade do efeito exige 4 vezes mais.
3. Sorteie na unidade certa. Se usuários influenciam uns aos outros, sorteie grupos.
4. Analise na unidade sorteada e só no prazo planejado.
5. Analise todos conforme o sorteio (intenção de tratar), mesmo quem não aderiu.

Erros comuns: olhar todo dia e parar quando fica significativo (infla o erro tipo I), testar muitas métricas e destacar uma, e ignorar divisão desigual não prevista entre os grupos.

## Reamostragem
• Bootstrap: sorteia com reposição amostras de mesmo tamanho n, a partir dos dados. Estima erro padrão e intervalo de quase qualquer estatística, como a mediana.
• Teste de permutação: embaralha os rótulos dos grupos para simular H0. Gera p-valor.
• Jackknife: recalcula a estatística retirando uma observação por vez.

O bootstrap não corrige amostra enviesada nem cria informação nova. O usual supõe observações independentes. Séries temporais pedem reamostragem em blocos.

## Associação não é causa
Variáveis associadas podem ter causa comum (confundimento), causalidade reversa ou seleção.

Paradoxo de Simpson: a relação no total se inverte dentro dos grupos, porque a composição deles é diferente. Decida pela estrutura causal se o certo é agregar ou separar.

## Como comunicar incerteza
• Informe estimativa, intervalo e tamanho do efeito, e não só "significativo".
• Prefira frequências naturais: "15 em cada 100 alertas são fraudes".
• Dê os números absolutos com os relativos: passar de 1 para 2 em 10 mil é "dobrar".
• Diga as limitações e o que mudaria a conclusão.

## Questões
Q: Um teste A/B sorteou 1.000 usuários para cada versão de um formulário. A conclusão do cadastro foi de 10% na versão atual e de 12% na nova. O erro padrão da diferença, sob a hipótese de igualdade, é de cerca de 1,4 ponto percentual. Com nível de 5% bilateral e quantil 1,96, a conclusão adequada é que
- a nova versão é superior, pois elevou a conclusão em 20%. :: O ganho relativo não informa se ele é compatível com o acaso.
- as versões são equivalentes, pois a hipótese nula não foi rejeitada. :: Não rejeitar não prova equivalência.
- a nova versão é superior, pois 2 supera 1,96. :: Compara pontos percentuais com o quantil, sem dividir pelo erro padrão.
- a diferença é significativa, com z próximo de 14. :: Desloca uma casa decimal: 2/1,4 é 1,43.
+ a diferença não é significativa, e efeitos relevantes ainda são compatíveis com os dados. :: z ≈ 1,43. O intervalo vai de cerca de −0,7 a 4,7 pontos.
E: O intervalo mostra mais que o veredito: ele inclui zero e também ganhos importantes. O teste é inconclusivo.

Q: Uma equipe planejou um teste A/B de quatro semanas, mas consultou o p-valor todos os dias. No nono dia, ele chegou a 0,04, e a equipe encerrou o teste e declarou vitória. Não havia regra de parada sequencial. A consequência estatística dessa prática é
- redução do poder, sem efeito sobre o erro tipo I. :: O principal dano é ao erro tipo I.
+ erro tipo I real acima dos 5% nominais. :: Cada consulta é uma nova chance de falso positivo.
- erro tipo I real abaixo dos 5%, por haver menos dados. :: O erro nominal só vale para uma análise no prazo fixado.
- nenhuma, pois o p-valor ficou abaixo do nível fixado. :: O p-valor usual supõe uma única análise planejada.
- viés de seleção na divisão dos usuários entre os grupos. :: O sorteio continua válido. O problema é a regra de parada.
E: Se for preciso acompanhar o teste, use métodos sequenciais, que corrigem o limite a cada consulta.

Q: Em um planejamento, 4.000 usuários por grupo bastam para detectar aumento de 2 pontos percentuais em uma taxa, com 5% de significância e 80% de poder. A diretoria decide que o efeito mínimo de interesse passa a ser de 1 ponto percentual, com os demais parâmetros praticamente iguais. O tamanho necessário por grupo será de aproximadamente
- 2.000. :: Detectar efeito menor exige mais dados, e não menos.
- 5.657. :: Multiplica por √2.
- 8.000. :: Supõe relação linear entre n e o efeito.
+ 16.000. :: n é proporcional a 1/efeito². Metade do efeito, quatro vezes mais.
- 64.000. :: Eleva o fator 4 mais uma vez ao quadrado.
E: O efeito mínimo relevante é a escolha que mais pesa no custo do experimento.

Q: A distribuição do valor das perdas em uma amostra de 80 eventos é muito assimétrica, e a equipe precisa de um intervalo de confiança para a mediana. Um membro sugere bootstrap. A descrição correta do procedimento é
- sortear, sem reposição, amostras de 80 eventos da própria amostra. :: Sem reposição, toda reamostra seria idêntica à original.
- sortear, com reposição, amostras de 10 eventos e somar as medianas. :: O tamanho padrão é o da amostra, e as medianas não se somam.
+ sortear, com reposição, muitas amostras de 80 eventos e usar a distribuição das medianas. :: Essa distribuição aproxima a variação amostral da mediana.
- embaralhar os rótulos dos grupos e recalcular a diferença de medianas. :: Descreve o teste de permutação.
- retirar um evento por vez e ajustar uma normal às perdas. :: Mistura jackknife com suposição desnecessária.
E: O bootstrap trata a amostra como se fosse a população e repete a coleta por simulação.

Q: No total, o canal A resolveu 80% das demandas e o canal B, 70%. Separando por complexidade, B teve desempenho melhor que A tanto nas demandas simples quanto nas complexas. O canal B recebe a maioria das demandas complexas, encaminhadas por regra que independe do canal preferido pelo cliente. Para comparar a qualidade dos canais, é correto afirmar que
+ a comparação por complexidade é mais adequada, pois ela influencia o canal e o resultado. :: Complexidade é fator de confusão, e o total mistura composições diferentes.
- os dados têm erro, pois um canal não pode vencer nos dois grupos e perder no total. :: É possível, quando os pesos dos grupos diferem.
- a comparação total é mais adequada, pois usa mais observações. :: Mais dados não corrigem a diferença de composição.
- os canais são equivalentes, pois as duas comparações se anulam. :: Elas respondem a perguntas diferentes, e uma é mais adequada.
- a comparação total é adequada, desde que a diferença seja significativa. :: Significância não elimina confundimento.
E: É o paradoxo de Simpson. B parece pior no total porque fica com os casos difíceis.

Q: Um teste avaliará um recurso de divisão de pagamentos entre amigos. Se um usuário recebe o recurso, seus contatos também passam a usá-lo, mesmo estando no grupo de controle. Para reduzir esse problema, o desenho mais adequado é
- sortear usuários individualmente e aumentar o tamanho da amostra. :: Mais usuários mantêm o contágio entre os grupos.
- sortear usuários individualmente e excluir os que usaram o recurso no controle. :: Excluir após o sorteio quebra a comparabilidade.
- comparar quem escolheu usar o recurso com quem não escolheu. :: Troca o experimento por autosseleção.
- aplicar o recurso a todos e comparar com o mês anterior. :: Sem controle, mistura o efeito com outras mudanças.
+ sortear grupos de usuários conectados e analisar os dados considerando esses grupos. :: Mantém o contágio dentro do mesmo braço do teste.
E: Quando há interferência, a unidade de sorteio deve conter a rede de influência. A análise precisa respeitar essa unidade.

Q: Um instituto sorteou 2.000 pessoas da população e perguntou se usam planilha de gastos e se têm dívidas em atraso. Entre usuários de planilha, o atraso é bem menor. A manchete proposta é “usar planilha reduz o atraso”. Sobre o que o desenho permite afirmar, é correto dizer que
- a manchete é válida, pois a amostra foi sorteada. :: O sorteio da amostra sustenta generalização, e não causalidade.
+ a associação pode ser generalizada à população, mas o efeito causal não está demonstrado. :: O uso da planilha não foi sorteado.
- nem a associação pode ser generalizada, pois não houve experimento. :: Generalizar depende da amostra, que é probabilística.
- a manchete é válida se a diferença tiver p-valor abaixo de 1%. :: p-valor pequeno não elimina confundimento.
- o efeito causal existe, mas no sentido inverso, do atraso para a planilha. :: É uma possibilidade, e o desenho também não a comprova.
E: Sorteio da amostra e sorteio do tratamento respondem a perguntas diferentes.

Q: Uma nota ao público dirá que um novo procedimento “dobra o risco” de falha. O risco passou de 1 para 2 casos em 10 mil operações, com intervalo de 95% para o aumento entre 0,2 e 1,8 caso em 10 mil. A redação que melhor comunica o achado e sua incerteza é:
- “o procedimento dobra o risco de falha, resultado estatisticamente significativo”. :: Omite que o risco absoluto é muito baixo e esconde o intervalo.
- “o procedimento aumenta o risco de falha em 100%, com 95% de certeza”. :: Interpreta mal a confiança e só traz o número relativo.
- “o procedimento não altera o risco de falha, pois a mudança é pequena”. :: O intervalo não inclui zero. Pequeno não é nulo.
+ “estima-se 1 falha a mais em 10 mil operações, valor que pode estar entre 0,2 e 1,8”. :: Traz efeito absoluto, base de comparação e incerteza.
- “o procedimento causará exatamente 1 falha a mais em cada 10 mil operações”. :: Apresenta a estimativa como certeza.
E: Risco relativo sem risco absoluto assusta ou tranquiliza sem informar.

Q: Um teste A/B comparou duas versões de uma página de consulta de valores a receber. Cada versão foi sorteada para 2.000 usuários. Concluíram a consulta 200 usuários na versão atual e 250 na nova. O erro padrão da diferença de proporções, sob a hipótese de igualdade, é 0,01. Para o teste bilateral, os valores críticos são 1,96 (5%) e 2,576 (1%). A estatística e a decisão são
- z = 0,025; não se rejeita a igualdade a 5% nem a 1%. :: É a diferença de proporções, sem dividir pelo erro padrão.
- z = 1,25; não se rejeita a igualdade a 5% nem a 1%. :: É a razão entre as proporções, 0,125/0,10.
+ z = 2,5; rejeita-se a igualdade a 5%, mas não a 1%. :: (0,125 − 0,100)/0,01 = 2,5, entre 1,96 e 2,576.
- z = 2,5; rejeita-se a igualdade a 5% e a 1%. :: O cálculo está certo, mas 2,5 não supera 2,576.
- z = 5,0; rejeita-se a igualdade a 5% e a 1%. :: Resulta de dividir a diferença por metade do erro padrão informado.
E: A estatística é a diferença entre as proporções dividida pelo erro padrão. A mesma evidência pode bastar a 5% e não a 1%, e por isso o nível deve ser fixado antes do teste.

Q: Para estimar a incerteza da mediana das perdas em uma amostra de 120 eventos e comparar dois grupos de instituições, uma equipe usou bootstrap e teste de permutação.\nAvalie as afirmativas a seguir e assinale (V) para a verdadeira e (F) para a falsa.\n( ) Em uma amostra bootstrap, um mesmo evento original pode aparecer mais de uma vez.\n( ) Aumentar o número de reamostragens corrige o viés de uma amostra original mal selecionada.\n( ) O teste de permutação embaralha os rótulos dos grupos para reproduzir o que se esperaria sob a hipótese nula.\nAs afirmativas são, respectivamente,
- V – V – V. :: A segunda é falsa: reamostrar uma amostra enviesada reproduz o viés.
- V – V – F. :: Aceita a segunda, falsa, e rejeita a terceira, que descreve bem a permutação.
+ V – F – V. :: Há reposição no bootstrap, o viés permanece e a permutação simula a hipótese nula.
- F – V – F. :: Erra as três. Sem reposição, toda reamostra de 120 seria igual à original.
- F – F – V. :: A primeira é verdadeira, porque o sorteio é com reposição.
E: Mais reamostragens reduzem só o erro da simulação. A informação disponível continua sendo a da amostra original, com seus defeitos.

Q: Um órgão convidou servidores voluntários para avaliar uma nova ferramenta de análise. Entre os 300 inscritos, sorteou-se quem usaria a ferramenta e quem manteria a atual, dentro de blocos definidos pelo tempo de experiência. Alguns sorteados para a ferramenta nova não a usaram.\nAvalie as afirmativas a seguir.\nI. O sorteio do tratamento sustenta conclusão causal para os participantes, mas a adesão voluntária limita a generalização a todos os servidores.\nII. A formação de blocos por experiência busca reduzir a variação não explicada na comparação entre os grupos.\nIII. Na análise por intenção de tratar, os sorteados que não usaram a ferramenta devem ser excluídos.\nEstá correto o que se afirma em
- I, apenas. :: Descarta a II, verdadeira: essa é a finalidade da blocagem.
+ I e II, apenas. :: Validade interna pelo sorteio, limite externo pelo voluntariado e blocos para reduzir ruído.
- I e III, apenas. :: A III é falsa: por intenção de tratar, todos são analisados no grupo em que foram sorteados.
- II e III, apenas. :: Aceita a III, falsa, e rejeita a I, verdadeira.
- I, II e III. :: Excluir quem não aderiu desfaz a comparabilidade criada pelo sorteio.
E: Sorteio de tratamento dá validade interna, e sorteio da amostra dá validade externa. Quem não adere costuma ser diferente, e sua exclusão reintroduz viés de seleção.

## Flashcards
F: Sorteio da amostra ou do tratamento: qual sustenta causalidade?
V: O do tratamento. O da amostra sustenta generalização.
F: Metade do efeito mínimo exige quantas vezes mais amostra?
V: Quatro vezes.
F: Por que não parar o teste assim que p < 0,05?
V: Porque consultas repetidas inflam o erro tipo I.
F: Bootstrap ou permutação: qual simula H0?
V: Permutação. O bootstrap estima a variação amostral da estatística.
F: O que é o paradoxo de Simpson?
V: A relação do total se inverte dentro dos grupos, por diferença de composição.
F: O que é intenção de tratar?
V: Analisar todos no grupo sorteado, mesmo quem não aderiu.
