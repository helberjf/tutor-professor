# 01. Tipos de aprendizado e preparação
@ 6 Aprendizado supervisionado, não supervisionado, semissupervisionado e por reforço; tarefas; preparação e divisão dos dados, codificação, seleção e vazamento.

## Tipos e tarefas
• Supervisionado: há rótulo. Classificação (categoria) e regressão (número).
• Não supervisionado: sem rótulo. Agrupamento, redução de dimensão, regras de associação.
• Semissupervisionado: poucos rótulos e muitos dados sem rótulo.
• Reforço: agente aprende por recompensa.

Recomendação: a filtragem colaborativa usa o comportamento de muitos usuários e sofre com novatos (partida a frio). A baseada em conteúdo usa as características do item.

## Codificar e escolher
• One-hot: uma coluna por categoria, sem criar ordem. Com muitas categorias, explode.
• Ordinal: só quando há ordem.
• Seleção mantém algumas variáveis. Redução (PCA) cria novas.

Distância e gradiente pedem escala comum. Árvores não precisam.

## Vazamento
O modelo usa no treino algo que não teria na hora de prever.
• Variável do futuro ou consequência do alvo.
• Escalar, imputar ou reamostrar antes de dividir.
• Mesma pessoa no treino e no teste.

Divida primeiro. Ajuste as transformações só no treino.

## Questões
Q: Para prever inadimplência, uma equipe incluiu a variável “número de cartas de cobrança enviadas”. O modelo acertou 99% no teste e falhou em produção. A causa mais provável é
- desbalanceamento, pois há poucos clientes em atraso. :: Isso não explica o acerto que some em produção.
- partida a frio, pois os clientes são todos novos. :: É problema de sistemas de recomendação.
+ vazamento, pois a cobrança é consequência do atraso. :: Na hora da previsão, essa informação ainda não existe.
- falta de escala, pois a contagem não foi padronizada. :: O efeito não seria esse.
- subajuste, pois o modelo tem variáveis de menos. :: O acerto no teste foi quase total.
E: Resultado bom demais pede busca por vazamento.

Q: Um analista padronizou toda a base e só depois separou treino e teste. O procedimento correto é
- padronizar apenas o teste, com a média geral. :: O treino ficaria em outra escala.
+ dividir e calcular média e desvio só no treino. :: O teste deve ser transformado com os valores do treino.
- dividir e calcular média e desvio em cada parte. :: As escalas ficariam diferentes.
- retirar a padronização de qualquer modelo linear. :: Ela pode ser útil, se ajustada no treino.
- padronizar duas vezes, antes e depois da divisão. :: Mantém o vazamento.
E: Tudo que aprende dos dados aprende só no treino.

Q: Uma variável indica a UF da instituição. Ao trocá-la por números de 1 a 27 em uma regressão, o modelo passa a
- reduzir o erro, pois números são mais precisos. :: O número não acrescenta informação.
- exigir que todas as UFs tenham a mesma frequência. :: Não há essa exigência.
- tratar cada UF como uma variável independente. :: Esse seria o efeito do one-hot.
+ supor uma ordem e uma distância que não existem. :: A UF é nominal, e o indicado é one-hot.
- ignorar a variável, por ela não ser contínua. :: O número é usado normalmente.
E: Sem ordem real, não use código com ordem.

Q: Há 2 milhões de mensagens de clientes, das quais só 3 mil foram classificadas por pessoas. A equipe quer usar as duas partes para treinar um classificador. A abordagem é
+ semissupervisionada, com poucos rótulos e muitos dados sem rótulo. :: Combina as duas fontes no treino.
- por reforço, com recompensa dada por cada mensagem. :: Não há agente nem ambiente.
- supervisionada, com todas as mensagens já rotuladas. :: A maior parte não tem rótulo.
- não supervisionada, com descarte das mensagens rotuladas. :: Os rótulos seriam desperdiçados.
- por associação, com regras entre as palavras. :: O objetivo é classificar.
E: O nome depende do que se tem de rótulo.

Q: Um sistema recomenda serviços com base no que usuários de comportamento parecido escolheram. Um serviço lançado ontem nunca é recomendado. O método e o problema são, respectivamente,
- regras de associação e vazamento de dados. :: Não há informação do futuro.
- filtragem por conteúdo e câmara de eco. :: A câmara de eco é a repetição de itens parecidos.
- filtragem por conteúdo e partida a frio. :: O método descrito usa outros usuários, e não o conteúdo.
- filtragem colaborativa e sobreajuste. :: O problema é a falta de histórico do item.
+ filtragem colaborativa e partida a frio. :: Sem interações, o item não entra na comparação.
E: Novo usuário ou novo item: falta histórico.

Q: Em uma base com várias transações por cliente, a divisão aleatória por linha colocou o mesmo cliente no treino e no teste. A consequência e a correção são, respectivamente,
+ avaliação otimista e divisão por cliente. :: O modelo reconhece o cliente, em vez de generalizar.
- avaliação otimista e aumento do teste. :: O tamanho não separa os clientes.
- avaliação neutra e exclusão dos clientes. :: O vazamento altera a avaliação.
- avaliação pessimista e divisão por linha. :: O resultado tende a parecer melhor do que é.
- avaliação pessimista e divisão por valor. :: O valor não identifica o cliente.
E: O que se repete deve ficar inteiro de um lado só.

Q: Uma regra de associação tem suporte de 4%, confiança de 60% e lift de 1,0. A interpretação correta é que
- os itens nunca aparecem juntos no mesmo registro. :: O suporte de 4% mostra que aparecem.
- a regra acerta em todos os casos em que se aplica. :: Acerta em 60%.
- os itens se repelem, pois o suporte é menor que 5%. :: Relação negativa teria lift menor que 1.
- os itens têm forte relação positiva, pela confiança de 60%. :: A confiança pode refletir só a frequência do segundo item.
+ os itens aparecem juntos tanto quanto se esperaria por acaso. :: Lift 1 indica independência.
E: Lift acima de 1: juntos mais do que o acaso.

Q: Sobre a preparação de dados, avalie as afirmativas a seguir.\nI. Árvores de decisão exigem variáveis na mesma escala.\nII. O PCA cria novas variáveis, combinações das originais.\nIII. Em séries temporais, o teste deve ser posterior ao treino.\nEstá correto o que se afirma em
- I, apenas. :: Árvores usam cortes e não dependem da escala.
- II, apenas. :: A III também é verdadeira.
- I e III, apenas. :: A I é falsa.
+ II e III, apenas. :: Componentes são combinações, e o futuro não pode treinar o passado.
- I, II e III. :: A I é falsa.
E: Distância e gradiente pedem escala. Corte, não.

## Flashcards
F: O que é vazamento de dados?
V: Usar no treino informação que não existe na hora de prever.
F: Onde ajustar a padronização?
V: Só no treino. Depois, aplicar ao teste.
F: One-hot ou ordinal?
V: One-hot: sem ordem. Ordinal: com ordem real.
F: Lift maior que 1 indica o quê?
V: Os itens aparecem juntos mais do que por acaso.
