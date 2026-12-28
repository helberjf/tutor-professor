# 07. DAX e tipos de painel
@ 5 Medidas e DAX; painéis operacionais, táticos, executivos e estratégicos; interatividade, filtros e detalhamento.

## Medida ou coluna calculada
• Coluna calculada: calculada linha a linha na atualização e guardada. Pode ser usada em filtro e eixo.
• Medida: calculada na hora, conforme os filtros. Não ocupa linhas.

Contexto de linha: a linha atual. Contexto de filtro: o que está selecionado.

## Funções que caem
• SUM soma uma coluna. SUMX percorre linhas e soma uma expressão.
• CALCULATE muda o contexto de filtro.
• ALL remove filtros: serve para percentual do total.
• DIVIDE evita erro de divisão por zero.
• TOTALYTD e SAMEPERIODLASTYEAR: tempo.
• RELATED busca valor no lado 1.

```dax
Participacao = DIVIDE(
  SUM(Op[Valor]),
  CALCULATE(SUM(Op[Valor]), ALL(Inst))
)
```

## Painéis e interação
• Operacional: agora, detalhe, atualização frequente.
• Tático: acompanha metas da área.
• Estratégico ou executivo: poucos indicadores, longo prazo.

Drill down: desce na hierarquia (ano, mês, dia). Drill through: vai a outra página com o detalhe do item. Segmentação (slicer): filtro visível na página.

## Questões
Q: Uma tabela Itens tem as colunas Quantidade e Preço. A receita total, soma de quantidade vezes preço de cada linha, é calculada corretamente por
- AVERAGE(Itens[Preço]) * COUNTROWS(Itens). :: Ignora as quantidades.
- SUMX(Itens, Itens[Preço]) + SUM(Itens[Quantidade]). :: Soma preço e quantidade.
+ SUMX(Itens, Itens[Quantidade] * Itens[Preço]). :: Multiplica em cada linha e depois soma.
- SUM(Itens[Quantidade] * Itens[Preço]). :: SUM recebe uma coluna, e não uma expressão.
- SUM(Itens[Quantidade]) * SUM(Itens[Preço]). :: Multiplica os totais, o que não é a soma dos produtos.
E: Conta por linha e depois total: funções terminadas em X.

Q: Observe a medida: DIVIDE(SUM(Op[Valor]), CALCULATE(SUM(Op[Valor]), ALL(Inst))). Em uma tabela com uma linha para cada instituição, ela mostra
- o valor de cada instituição, em reais. :: O resultado é uma razão.
+ a participação de cada instituição no total. :: O denominador ignora o filtro de instituição.
- a média dos valores das operações da instituição. :: O denominador é o total, e não a contagem.
- um erro, pois ALL não pode ser usada em CALCULATE. :: É um uso comum da função.
- o valor 100% em todas as linhas da tabela. :: Seria assim se o denominador mantivesse o filtro.
E: ALL no denominador retira o filtro e devolve o total.

Q: A diferença entre medida e coluna calculada no Power BI é que a medida
- ocupa mais memória, pois guarda um valor por linha. :: Quem guarda valores é a coluna.
- é escrita na linguagem M, dentro do Power Query. :: Medidas são escritas em DAX.
- só pode ser usada como eixo ou como segmentação. :: Eixo e segmentação usam colunas.
- é gravada linha a linha durante a atualização do modelo. :: Essa é a coluna calculada.
+ é avaliada conforme os filtros no momento da consulta. :: O resultado muda com o contexto de filtro.
E: Quer filtrar por ela? Coluna. Quer totalizar? Medida.

Q: Uma sala de monitoramento de pagamentos precisa ver falhas do minuto, com alertas e detalhe por sistema. A diretoria quer três indicadores por trimestre, comparados à meta. Os painéis adequados são, respectivamente,
+ operacional e estratégico. :: Ação imediata com detalhe e visão resumida de longo prazo.
- estratégico e operacional. :: Os usos estão trocados.
- estratégico e tático. :: A sala precisa de dado do minuto.
- operacional e tático. :: O tático acompanha a gestão da área, em prazo intermediário.
- tático e operacional. :: A diretoria não precisa de detalhe do momento.
E: Quem usa, com que frequência e para decidir o quê?

Q: Em um gráfico de crédito por ano, o usuário clica para ver os trimestres e, depois, os meses, no mesmo visual. Em outro momento, clica com o botão direito em uma instituição e abre uma página só com os dados dela. Os recursos são, respectivamente,
- drill through e drill down. :: Os conceitos estão trocados.
+ drill down e drill through. :: Descer na hierarquia do visual e ir à página de detalhe.
- drill down e segmentação de dados. :: A segunda ação abriu outra página, e não aplicou filtro visível.
- drill down e atualização incremental. :: A atualização trata da carga de dados.
- filtro cruzado e drill through. :: A primeira ação percorreu a hierarquia.
E: Down: mais fundo no mesmo visual. Through: atravessa para outra página.

Q: Uma medida divide processos aprovados por processos recebidos. Em meses sem recebimento, o visual apresenta erro ou infinito. A solução mais simples é
- trocar a medida por uma imagem com o valor. :: Perde o cálculo dinâmico.
- excluir os meses sem recebimento da base. :: Remove informação válida.
+ usar DIVIDE, que trata o denominador zero. :: Devolve vazio ou o valor alternativo informado.
- somar 1 ao número de processos recebidos. :: Altera o resultado de todos os meses.
- usar ALL no numerador e no denominador. :: Remove filtros e não evita a divisão por zero.
E: DIVIDE(numerador, denominador, alternativo).

Q: A medida CALCULATE([Total], Inst[UF] = "SP") foi colocada em uma tabela com uma linha para cada UF. Em todas as linhas aparece o mesmo valor, o de São Paulo. Isso ocorre porque
- a medida foi gravada como coluna calculada no modelo. :: Uma medida não é gravada por linha.
- a função CALCULATE ignora qualquer filtro que receba. :: Ela aplica os filtros recebidos.
- a tabela não tem relação com a dimensão de instituições. :: Sem relação, o valor seria o total, e não o de São Paulo.
+ o filtro escrito na medida substitui o da mesma coluna na linha. :: CALCULATE sobrescreve o filtro de UF vindo da tabela.
- todas as UFs têm exatamente o mesmo total de operações. :: É improvável e não explica a regra.
E: Para combinar com o filtro da linha em vez de substituir, use KEEPFILTERS.

Q: Sobre DAX e painéis, avalie as afirmativas a seguir.\nI. SAMEPERIODLASTYEAR depende de uma coluna de datas adequada.\nII. RELATED traz para a tabela do lado muitos um valor do lado 1.\nIII. Um painel executivo deve mostrar o maior número possível de indicadores.\nEstá correto o que se afirma em
- I, apenas. :: A II também é verdadeira.
- III, apenas. :: Painel executivo pede poucos indicadores.
+ I e II, apenas. :: Datas contínuas e busca pela relação N:1.
- I e III, apenas. :: A III é falsa.
- II e III, apenas. :: A III é falsa.
E: Mais indicadores não significam mais informação.

## Flashcards
F: Medida ou coluna calculada?
V: Medida: na consulta, conforme filtros. Coluna: na atualização, por linha.
F: SUM ou SUMX?
V: SUM soma uma coluna. SUMX soma uma expressão calculada em cada linha.
F: O que CALCULATE faz?
V: Avalia a expressão em um contexto de filtro modificado.
F: Drill down ou drill through?
V: Desce na hierarquia; abre a página de detalhe.
