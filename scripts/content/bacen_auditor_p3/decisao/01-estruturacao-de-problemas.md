# 01. Estruturação de problemas e perguntas analíticas
@ 8 Definição, estruturação e decomposição de problemas; tradução de necessidades de negócio em perguntas analíticas; hipóteses, premissas, restrições e incertezas.

## Do incômodo à pergunta
O pedido do gestor costuma vir como solução (“quero um painel”) ou queixa (“há muitas reclamações”). A primeira tarefa é achar a decisão que será tomada.

Uma boa pergunta analítica diz: o que medir, em quem, em que período, comparado com o quê e para decidir o quê.

Vaga: “As cooperativas estão bem?” Analítica: “Que cooperativas tiveram queda do índice de capital acima de 2 pontos em 12 meses, para priorizar inspeções?”

## Decompor
A árvore de problemas divide a questão em partes menores. As partes devem ser:
• sem sobreposição;
• completas no conjunto (critério conhecido como MECE).

Exemplo: receita = clientes x operações por cliente x tarifa média.

Sintoma, causa e efeito são coisas diferentes. Reclamação em alta é sintoma.

## Quatro palavras que se confundem
• Hipótese: resposta provisória, que será testada com dados.
• Premissa: o que se aceita como verdadeiro para prosseguir. Deve ser registrada.
• Restrição: limite que não se pode ultrapassar (prazo, lei, orçamento).
• Incerteza: o que não se sabe. Reduz-se com informação, mas nem sempre se elimina.

## Questões
Q: Um chefe de departamento pediu: “Façam um painel com todos os dados de reclamações”. Antes de escolher os gráficos, a equipe perguntou que decisão ele toma com essas informações e com que frequência. O objetivo dessa pergunta é
- adiar a entrega até que todos os dados estejam disponíveis. :: Não há relação com a disponibilidade dos dados.
- limitar o painel aos dados que a equipe já possui. :: O critério é a decisão, e não o que está à mão.
+ identificar a necessidade por trás da solução pedida. :: O painel é uma solução. A decisão mostra o que precisa ser respondido.
- comprovar que o pedido é desnecessário para o departamento. :: A pergunta esclarece o pedido, sem negá-lo.
- transferir ao chefe a escolha técnica dos gráficos do painel. :: A pergunta trata da decisão, e não do desenho.
E: Comece pela decisão. O produto analítico vem depois.

Q: Entre as perguntas a seguir, a que está formulada de modo mais adequado para orientar uma análise de dados é
- Por que o atendimento piorou tanto nas regiões mais afastadas do país? :: Já supõe a piora, sem tê-la medido.
+ Em quais UFs o tempo mediano de resposta subiu mais de 20% de 2024 para 2025? :: Define medida, recorte, período, comparação e limiar.
- O atendimento ao cidadão está satisfatório em todas as regiões do país? :: Não define o que é satisfatório nem o período.
- Como a tecnologia pode transformar o atendimento ao cidadão no futuro? :: É ampla demais para ser respondida com os dados.
- O que os dados de atendimento têm de interessante para mostrar à diretoria? :: Não delimita medida nem decisão.
E: Desconfie da pergunta que embute a resposta ou que não diz como medir.

Q: Em um estudo sobre a queda de depósitos, a equipe registrou: (1) “supõe-se que a base enviada pelos bancos esteja completa”; (2) “a queda pode ter sido causada pela alta da taxa básica”; (3) “o estudo deve terminar em 30 dias”. Esses registros são, respectivamente,
- incerteza, premissa e restrição. :: O primeiro item afirma algo aceito, e não algo desconhecido.
- restrição, hipótese e premissa. :: Os extremos estão trocados.
- hipótese, premissa e restrição. :: O primeiro é aceito sem teste, e o segundo será testado.
+ premissa, hipótese e restrição. :: Aceita-se o primeiro, testa-se o segundo e respeita-se o terceiro.
- premissa, restrição e hipótese. :: O prazo é limite, e a causa provável é hipótese.
E: Premissa se aceita, hipótese se testa, restrição se respeita.

Q: Para entender a queda da arrecadação de tarifas, a equipe dividiu o problema em: clientes pessoa física, clientes pessoa jurídica e clientes de alta renda. A falha dessa decomposição é que
+ as categorias se sobrepõem, e há cliente contado duas vezes. :: Clientes de alta renda também são pessoas físicas.
- a divisão por tipo de cliente é proibida pela legislação vigente. :: Não há proibição desse tipo de recorte.
- as categorias são poucas para explicar um problema financeiro. :: O número de partes não é o defeito.
- as categorias deveriam seguir a ordem alfabética do cadastro. :: A ordem não interfere na análise.
- a divisão deveria começar pelas causas externas à instituição. :: A escolha do ponto de partida é livre.
E: Partes sem sobreposição e que, juntas, cobrem o todo.

Q: Um órgão notou aumento de reclamações sobre demora. A direção concluiu que o problema era falta de servidores e abriu concurso. Meses depois, descobriu-se que o sistema retinha os pedidos por falha de triagem. O erro inicial foi
- medir o sintoma antes de identificar a causa do problema. :: Medir o sintoma é um passo legítimo.
- ouvir os cidadãos antes de consultar os sistemas internos. :: Ouvir o usuário não causou o erro.
- tratar uma restrição como se fosse uma premissa do estudo. :: Não havia limite envolvido.
- decompor o problema em um número excessivo de partes. :: Não houve decomposição.
+ tratar uma hipótese como causa confirmada. :: A falta de servidores não foi testada antes da decisão.
E: Liste as causas possíveis e teste-as antes de agir.

Q: Uma equipe decompôs o tempo total de análise de um pedido em tempo de espera e tempo de execução. Em média, o pedido leva 40 dias, dos quais 36 são de espera. A conclusão que orienta melhor a próxima investigação é que
+ o maior potencial de redução está na espera entre as etapas. :: Ela responde por 90% do tempo total.
- a redução da execução à metade cortaria metade do prazo total. :: Cortaria 2 dos 40 dias.
- o prazo de 40 dias é inevitável, pois depende da demanda. :: A decomposição não prova isso.
- os analistas precisam de treinamento para executar mais rápido. :: A execução representa só 10% do tempo.
- a espera deve ser excluída do cálculo por não agregar valor. :: Ela é parte do prazo sentido pelo cidadão.
E: Decompor serve para achar onde o esforço rende mais.

Q: Um estudo assumiu inflação de 4% no próximo ano para estimar o custo de um programa. Quanto ao tratamento dessa premissa, a equipe deve
- apresentá-la como fato, pois foi usada em todos os cálculos. :: O uso não transforma suposição em fato.
- trocá-la pelo valor que torna o programa mais barato. :: Seria manipular o resultado.
- eliminá-la, pois estudos sérios não trabalham com premissas. :: Projeções dependem de premissas.
- omiti-la do relatório, para não enfraquecer a recomendação. :: Esconde do decisor uma base do cálculo.
+ registrá-la e testar quanto o resultado muda se ela falhar. :: Documentar e verificar a sensibilidade dá transparência à conclusão.
E: Premissa oculta vira erro oculto.

Q: Sobre a formulação de problemas, avalie as afirmativas a seguir.\nI. Uma hipótese útil é aquela que os dados poderiam contrariar.\nII. Problema bem definido inclui o critério que dirá se ele foi resolvido.\nIII. Toda incerteza pode ser eliminada com mais dados.\nEstá correto o que se afirma em
- I, apenas. :: A II também é verdadeira.
- III, apenas. :: Parte da incerteza é própria do fenômeno.
+ I e II, apenas. :: Hipótese precisa ser testável, e problema precisa de critério de sucesso.
- I e III, apenas. :: A III é falsa.
- II e III, apenas. :: A III é falsa.
E: Se nenhum resultado contraria a hipótese, ela não está sendo testada.

## Flashcards
F: Hipótese ou premissa?
V: Hipótese se testa. Premissa se aceita e se registra.
F: O que é uma decomposição MECE?
V: Partes sem sobreposição que, juntas, cobrem o todo.
F: O que toda pergunta analítica define?
V: Medida, público, período, comparação e decisão.
F: Sintoma ou causa?
V: Sintoma é o que se vê. Causa é o que o produz.
