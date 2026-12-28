# 02. Valores ausentes, extremos, inválidos e duplicados
@ 5 Tratamento de valores ausentes, extremos, inválidos e duplicados; normalização e padronização.

## Ausentes
• MCAR: a falta é por acaso. Remover não cria viés, mas perde dados.
• MAR: a falta depende de outra variável observada. Use essa variável na imputação.
• MNAR: a falta depende do próprio valor. Quem ganha mais omite a renda. É o caso mais difícil.

A média preenche, mas reduz a variância e enfraquece correlações. A mediana resiste a extremos. Zero só serve se zero for a informação verdadeira.

## Extremos, inválidos e duplicados
Regra do boxplot: abaixo de Q1 - 1,5 x IQR ou acima de Q3 + 1,5 x IQR, com IQR = Q3 - Q1.

Extremo não é erro. Opções: manter, limitar (winsorizar), transformar com log ou analisar à parte.

Inválido viola regra (idade -3). Duplicado: confirme pela chave de negócio. Duas compras iguais podem ser reais.

## Escalas
• Normalização mín-máx: (x - mín) / (máx - mín). Vai de 0 a 1. Sensível a extremos.
• Padronização (z): (x - média) / desvio. Média 0 e desvio 1. Não muda a forma da distribuição.
• Escala robusta: usa mediana e IQR.

## Questões
Q: Em uma pesquisa, pessoas com renda mais alta deixaram o campo “renda” em branco com maior frequência, e nenhuma outra variável explica a omissão. Preencher os vazios com a média dos que responderam tende a
- aumentar a variância da renda na base final. :: Valores repetidos na média reduzem a variância.
- superestimar a renda média da população. :: Os valores que faltam são maiores que a média observada.
- não alterar a estimativa, pois a média é neutra. :: A média dos respondentes já está enviesada.
+ subestimar a renda média da população. :: Faltam justamente os valores altos, caso de ausência não aleatória.
- corrigir o viés, pois repõe os registros que faltavam. :: Repõe linhas, mas não a informação perdida.
E: A causa da falta importa mais que a técnica de preenchimento.

Q: Os quartis do valor de um conjunto de contratos são Q1 = 40 e Q3 = 60, em R$ mil. Pela regra do boxplot, são sinalizados como possíveis extremos os valores
- abaixo de 30 ou acima de 70. :: Usou meio IQR.
- abaixo de 40 ou acima de 60. :: São os quartis, que deixam metade dos dados de fora.
+ abaixo de 10 ou acima de 90. :: IQR = 20, e 1,5 x 20 = 30: limites 40 - 30 e 60 + 30.
- abaixo de 0 ou acima de 100. :: Usou 2 x IQR.
- abaixo de 20 ou acima de 80. :: Usou 1 x IQR.
E: Calcule o IQR, multiplique por 1,5 e abra a partir dos quartis.

Q: Em um painel de tempo de atendimento, um chamado ficou aberto por erro durante 900 dias. A escala mín-máx, usada para colorir as células, passou a mostrar quase todas as agências com a mesma cor clara. A explicação e o ajuste adequado são, respectivamente,
- a média subiu com o erro, e basta retirar o mínimo da fórmula. :: A fórmula mín-máx não usa a média, e o mínimo é necessário.
- as cores não aceitam números, e basta trocar dias por texto. :: Escala de cor funciona com números.
+ o máximo extremo comprime os demais, e cabe tratar o erro. :: O denominador, máximo menos mínimo, ficou dominado por um só registro.
- a escala virou normal, e basta elevar os valores ao quadrado. :: A técnica não muda a forma, e o quadrado aumentaria o problema.
- as agências são de fato iguais, e nenhum ajuste é necessário. :: A igualdade é efeito da escala.
E: Um único extremo define a escala inteira. Corrija o erro ou use escala robusta.

Q: Um valor de 130 pertence a uma variável com média 100 e desvio padrão 15. Depois da padronização, ele passa a valer
- 0,5. :: Inverteu a fração: 15 / 30.
- 8,7. :: Dividiu 130 por 15, sem subtrair a média.
+ 2,0. :: (130 - 100) / 15 = 2.
- 30,0. :: Não dividiu pelo desvio padrão.
- 1,3. :: Dividiu pela média.
E: O z diz a quantos desvios da média o valor está.

Q: Uma base de pagamentos tem duas linhas com o mesmo cliente, o mesmo valor e o mesmo dia, mas com identificadores de transação diferentes. Antes de remover uma delas, o analista deve considerar que
+ podem ser dois pagamentos reais, com identificadores próprios. :: A chave de negócio da transação é diferente.
- toda linha com cliente, valor e dia iguais é duplicada. :: Esses campos não identificam a transação.
- a remoção não altera as somas, pois os valores são iguais. :: A soma diminuiria.
- a duplicidade só existe quando os clientes são diferentes. :: É o contrário do conceito.
- o identificador deve ser ignorado em análises de qualidade. :: É ele que ajuda a decidir.
E: Defina a chave que identifica o evento antes de chamar algo de duplicado.

Q: Um campo “filhos” tem 12% de vazios. Um analista trocou todos por zero, sem consultar a área. O efeito mais provável é
- aumentar a média de filhos calculada na base. :: Zeros reduzem a média.
- melhorar a exatidão, pois não há mais campos vazios. :: Só a completude aparente aumentou.
- tornar o campo inválido, pois zero não é aceito. :: Zero é um valor possível.
- eliminar o viés causado pela falta de respostas. :: O viés permanece e fica escondido.
+ confundir “não informado” com “não tem filhos”. :: Zero é um valor com significado próprio.
E: Se imputar, marque em outra coluna o que foi imputado.

Q: Para reduzir a influência de 1% de valores muito altos sem excluir registros, a equipe substituiu tudo o que estava acima do percentil 99 pelo próprio valor desse percentil. A técnica é a
- interpolação. :: Estima valores ausentes entre pontos conhecidos.
- padronização. :: Centra na média e divide pelo desvio.
- discretização. :: Converte números em faixas.
+ winsorização. :: Limita os extremos a um valor de corte e mantém as linhas.
- deduplicação. :: Remove registros repetidos.
E: Limitar é diferente de excluir. Registre a escolha e o corte.

Q: Sobre o preparo de dados, avalie as afirmativas a seguir.\nI. A padronização transforma qualquer distribuição em normal.\nII. A imputação pela média reduz a variância da variável.\nIII. A escala robusta usa mediana e intervalo interquartil.\nEstá correto o que se afirma em
- I, apenas. :: A padronização muda a escala, e não a forma.
- II, apenas. :: A III também é verdadeira.
- I e II, apenas. :: A I é falsa.
- I e III, apenas. :: A I é falsa.
+ II e III, apenas. :: Valores repetidos na média diminuem o espalhamento, e a robusta resiste a extremos.
E: z-score não torna os dados normais.

## Flashcards
F: MCAR, MAR e MNAR?
V: Falta por acaso; ligada a outra variável observada; ligada ao próprio valor.
F: Limites do boxplot?
V: Q1 - 1,5 IQR e Q3 + 1,5 IQR.
F: Mín-máx ou z-score?
V: Mín-máx: de 0 a 1. z-score: média 0 e desvio 1.
F: Imputar a média causa o quê?
V: Reduz a variância e enfraquece correlações.
