# 03. NumPy, pandas e bibliotecas de análise
@ 2 Python para dados: NumPy, pandas, SciPy, statsmodels e scikit-learn; leitura e gravação de arquivos; otimização.

## NumPy
Operações valem elemento a elemento. Broadcasting: compara as dimensões do fim para o começo. Servem se forem iguais ou se uma for 1.

axis=0 percorre as linhas e dá um resultado por coluna. axis=1 dá um por linha.

## pandas
• loc usa rótulo e inclui o fim. iloc usa posição e exclui o fim.
• merge(how='inner', 'left', 'right', 'outer') junta por chave. concat empilha.
• groupby().agg() resume. transform devolve o tamanho original.
• melt: de largo para longo. pivot_table: de longo para largo.
• isna, fillna, dropna, drop_duplicates.

Filtro com duas condições: df[(df.a > 1) & (df.b < 5)], com parênteses.

## Qual biblioteca
• SciPy: testes, distribuições, otimização.
• statsmodels: regressão com p-valor, intervalo e séries temporais.
• scikit-learn: previsão. fit aprende, predict prevê, transform transforma.

Vetorizar é mais rápido que apply ou laço. Tipo category reduz a memória de textos repetidos.

## Questões
Q: O DataFrame inst tem 500 instituições, e o DataFrame multas tem 1.200 multas, aplicadas a 90 delas. Para listar todas as instituições, com as multas de quem as tem e vazios nas demais, usa-se
- inst.merge(multas, on='cnpj', how='inner') :: Mantém só as 90 instituições com multa.
- inst.merge(multas, on='cnpj', how='right') :: Mantém todas as multas, sem as instituições sem multa.
+ inst.merge(multas, on='cnpj', how='left') :: Mantém todas as linhas da tabela da esquerda.
- pd.concat([inst, multas], axis=0) :: Empilha as linhas, sem casar as chaves.
- multas.drop_duplicates(subset='cnpj') :: Mostra uma multa por instituição, só das multadas.
E: Quer preservar a lista completa? Ela fica à esquerda, com left.

Q: Considere o código a seguir.\nimport numpy as np\na = np.array([[1, 2, 3], [4, 5, 6]])\nprint(a.sum(axis=0), a.sum(axis=1))\nA saída é
+ [5 7 9] [ 6 15] :: axis=0 soma por coluna, e axis=1, por linha.
- [ 6 15] [5 7 9] :: Os eixos estão trocados.
- [21] [21] :: Seria a soma total, sem eixo.
- [1 2 3] [4 5 6] :: São as linhas da matriz.
- [5 7 9] [15 6] :: A primeira linha soma 6.
E: O eixo informado é o que desaparece.

Q: Um DataFrame df tem índice de 0 a 9. As expressões df.loc[2:5] e df.iloc[2:5] devolvem, respectivamente,
- 4 e 4 linhas. :: iloc não inclui o fim.
- 3 e 4 linhas. :: As regras estão trocadas.
+ 4 e 3 linhas. :: loc inclui o rótulo 5, e iloc exclui a posição 5.
- 5 e 4 linhas. :: De 2 a 5 há quatro rótulos.
- 3 e 3 linhas. :: loc inclui o fim.
E: Rótulo inclui o fim. Posição, não.

Q: Uma equipe precisa do p-valor e do intervalo de confiança de cada coeficiente de uma regressão linear. A biblioteca Python mais direta para isso é
- pandas, com a matriz de correlação das colunas. :: Correlação não substitui a regressão.
- NumPy, com a média e o desvio de cada coluna. :: Descreve as variáveis, e não o modelo.
- Matplotlib, com o gráfico dos resíduos do modelo. :: Ajuda no diagnóstico visual.
+ statsmodels, com o resumo do modelo ajustado. :: summary() traz coeficientes, erros, p-valores e intervalos.
- scikit-learn, com o atributo coef_ do modelo. :: Traz os coeficientes, sem inferência.
E: Explicar: statsmodels. Prever: scikit-learn.

Q: Deseja-se criar, em cada linha de df, a média do valor da instituição daquela linha, mantendo o número de linhas. O comando é
- df.groupby('valor')['inst'].count() :: Agrupa pela coluna errada e conta.
+ df.groupby('inst')['valor'].transform('mean') :: Devolve um valor para cada linha original.
- df.groupby('inst')['valor'].mean() :: Devolve uma linha por instituição.
- df.sort_values('inst')['valor'].head() :: Só ordena e mostra as primeiras linhas.
- df['valor'].mean() :: Devolve a média geral, um único número.
E: transform mantém o tamanho. agg resume.

Q: Considere o código a seguir.\nimport numpy as np\na = np.ones((3, 1))\nb = np.ones((1, 4))\nprint((a + b).shape)\nA saída é
- (4, 3) :: A ordem das dimensões se mantém.
- (3, 1) :: A segunda dimensão é ampliada para 4.
- (1, 4) :: A primeira dimensão é ampliada para 3.
- erro de dimensões incompatíveis :: Tamanho 1 é compatível com qualquer outro.
+ (3, 4) :: Cada dimensão de tamanho 1 é esticada.
E: Compare do fim para o começo: 1 com 4, 3 com 1.

Q: Uma tabela tem uma linha por agência e doze colunas, uma para cada mês. Para fazer um gráfico de linha, a equipe quer três colunas: agência, mês e valor. A função é
+ melt, que passa do formato largo para o longo. :: As colunas de meses viram linhas.
- pivot_table, que passa do formato longo para o largo. :: Faz o caminho contrário.
- merge, que junta duas tabelas por uma chave comum. :: Há uma única tabela.
- drop_duplicates, que remove as linhas repetidas. :: Não muda o formato.
- fillna, que preenche os valores ausentes. :: Não muda o formato.
E: melt derrete colunas em linhas.

Q: Sobre análise de dados em Python, avalie as afirmativas a seguir.\nI. No scikit-learn, fit(X, y) treina e predict(X2) gera as previsões.\nII. Em geral, percorrer linhas com um laço é mais rápido que a operação vetorizada.\nIII. O filtro df[df.a > 1 & df.b < 5] precisa de parênteses em cada condição.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: O laço costuma ser bem mais lento.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Métodos corretos e precedência do operador &.
- II e III, apenas. :: A II é falsa.
E: O operador & é avaliado antes das comparações.

## Flashcards
F: loc ou iloc?
V: loc: rótulo, inclui o fim. iloc: posição, exclui o fim.
F: axis=0 dá o quê?
V: Um resultado por coluna.
F: agg ou transform?
V: agg resume por grupo. transform mantém o número de linhas.
F: melt ou pivot_table?
V: Largo para longo; longo para largo.
