# 08. Storytelling e avaliação crítica
@ 5 Storytelling com dados; comunicação de resultados, riscos, limitações e incertezas para públicos técnicos e executivos; avaliação crítica de estudos, painéis e produtos analíticos.

## História com dados
Contexto, conflito, evidência e ação. Comece pela conclusão se o público for executivo.

O título deve dizer a mensagem: “Fraudes caíram 30% após a dupla checagem”, e não “Fraudes por mês”.

## Público
• Executivo: decisão, impacto, risco e próximo passo.
• Técnico: método, dados, premissas e limitações.
• Cidadão: linguagem simples e exemplo.

O conteúdo se adapta. Os fatos não mudam.

## Incerteza e crítica
Mostre a faixa: “entre 4% e 8%”, e não só “6%”. Diga o que o dado não permite concluir.

Ao avaliar um estudo, pergunte:
• quem foi medido e quem ficou de fora?
• comparado com o quê?
• qual é o tamanho do efeito, e não só se é significativo?
• risco relativo ou absoluto? Dobrar de 1 para 2 em 10 mil é pouco.
• quem financiou e o que foi omitido?

## Questões
Q: Uma equipe apresentará à diretoria o resultado de um estudo sobre golpes, em dez minutos, para decidir sobre um novo limite de transferência. A estrutura mais adequada começa com
- o histórico completo da equipe e das ferramentas usadas. :: Não ajuda a decidir.
- a descrição detalhada do tratamento de valores ausentes. :: É informação para anexo ou público técnico.
- a lista de todas as bases consultadas, em ordem de data. :: Atrasa a mensagem principal.
- o código da análise, para garantir a transparência. :: O código pode ser anexado, mas não abre a apresentação.
+ a recomendação e o impacto esperado, seguidos da evidência. :: O executivo precisa logo da decisão e do que a sustenta.
E: Conclusão primeiro, detalhe depois, método no anexo.

Q: Entre os títulos a seguir, o que melhor comunica a mensagem de um gráfico é
- Veja o que aconteceu com as reclamações neste ano. :: Cria expectativa sem informar.
+ Reclamações caíram pela metade depois do novo canal. :: Diz o que mudou, quanto e em que contexto.
- Evolução mensal do número de reclamações recebidas. :: Descreve o conteúdo, sem dizer a mensagem.
- Gráfico de linhas com dados da ouvidoria do órgão. :: Descreve o tipo de gráfico e a fonte.
- Reclamações: análise dos dados de janeiro a dezembro. :: Informa o período, mas não o achado.
E: Quem ler só o título deve sair com a conclusão.

Q: Uma notícia afirma: “Novo sistema dobra o risco de bloqueio indevido”. O estudo mostra que o risco passou de 1 para 2 em cada 10 mil operações. A leitura crítica correta é que
+ o risco relativo dobrou, mas o aumento absoluto é pequeno. :: São 1 caso a mais em 10 mil operações.
- o aumento é grande, pois atinge 100% das operações. :: O 100% é a variação relativa do risco.
- a notícia é falsa, pois o risco não chegou a dobrar. :: De 1 para 2, ele dobrou.
- o risco não mudou, pois 1 e 2 são números pequenos. :: Mudou, embora o valor seja baixo.
- o risco absoluto dobrou, mas o aumento relativo é pequeno. :: Os termos estão trocados.
E: Peça sempre a base: dobrou de quanto para quanto?

Q: Um estudo com 2 milhões de clientes concluiu que uma mensagem aumenta a poupança, com p-valor de 0,0001. O aumento médio foi de R$ 0,40 por ano. A avaliação crítica correta é que o efeito é
- incerto, pois faltou calcular a média dos clientes. :: O enunciado informa o aumento médio.
- relevante na prática, pois o p-valor é muito pequeno. :: O p-valor não mede o tamanho do efeito.
+ estatisticamente significativo, mas irrelevante na prática. :: Amostras enormes detectam diferenças mínimas.
- não significativo, pois a amostra é grande demais. :: Amostra grande não anula a significância.
- inexistente, pois R$ 0,40 é um valor muito baixo. :: O efeito existe, mas é pequeno.
E: Significância responde “existe?”. Tamanho responde “importa?”.

Q: Um modelo estima inflação de 4,2%, com intervalo de 95% entre 3,1% e 5,3%. No resumo à diretoria, a forma mais adequada de comunicar é
- “A inflação ficará com certeza entre 3,1% e 5,3%.” :: O intervalo não é garantia.
- “A inflação será de 4,2%, conforme o modelo estatístico.” :: Esconde a incerteza.
- “A inflação será de 5,3%, por prudência da equipe técnica.” :: Troca a estimativa pelo limite superior.
- “Não é possível estimar a inflação, pois há incerteza.” :: A incerteza foi medida e pode ser informada.
+ “A estimativa é 4,2%, com faixa provável entre 3,1% e 5,3%.” :: Dá o valor central e a incerteza em linguagem direta.
E: Incerteza informada aumenta a confiança. Incerteza escondida a destrói.

Q: Uma empresa divulgou que 95% dos usuários aprovam o seu aplicativo. A pesquisa foi respondida por 200 dos 80 mil usuários, por meio de um aviso exibido só a quem usa o aplicativo todos os dias. A principal falha é
- o tamanho da amostra, que nunca pode ser menor que 10%. :: Não há essa regra. O problema é quem respondeu.
- o uso de porcentagem, que não se aplica a pesquisas de opinião. :: Porcentagens são adequadas.
- o excesso de respostas, que reduz a precisão da estimativa. :: Mais respostas aumentam a precisão.
+ o viés de seleção, pois usuários frequentes tendem a gostar mais. :: Quem abandonou o aplicativo não foi ouvido.
- a falta de gráfico, que é obrigatório em pesquisas de opinião. :: O gráfico não corrige a amostra.
E: Antes do número, pergunte quem ficou de fora.

Q: Ao apresentar um painel, o analista percebeu que os dados de dois estados estão incompletos desde março. A conduta adequada é
- comunicar só à equipe técnica que mantém o painel. :: Quem decide também precisa saber.
+ avisar no próprio painel e explicar o efeito na leitura. :: O usuário decide sabendo da limitação.
- omitir o fato, para não reduzir a confiança no painel. :: O erro descoberto depois destrói a confiança.
- retirar os dois estados do painel, sem aviso algum. :: O total mudaria sem explicação.
- completar os dados com a média, sem informar os usuários. :: Esconde uma alteração relevante.
E: Limitação conhecida deve estar onde o dado é lido.

Q: Sobre comunicação de resultados, avalie as afirmativas a seguir.\nI. Adaptar a linguagem ao público autoriza a omitir resultados desfavoráveis.\nII. O mesmo achado pode exigir níveis de detalhe diferentes conforme o público.\nIII. Um painel visualmente atraente dispensa a verificação dos cálculos.\nEstá correto o que se afirma em
- I, apenas. :: Adaptar a forma não autoriza esconder fatos.
+ II, apenas. :: Executivos e técnicos têm necessidades diferentes.
- III, apenas. :: Aparência não garante exatidão.
- I e II, apenas. :: A I é falsa.
- II e III, apenas. :: A III é falsa.
E: Muda o detalhe. Não muda a verdade.

## Flashcards
F: Como deve ser o título de um gráfico?
V: Deve dizer a mensagem, e não só o assunto.
F: Risco relativo ou absoluto?
V: Variação proporcional; diferença em casos. Peça sempre a base.
F: p-valor pequeno indica efeito grande?
V: Não. Indica que o efeito dificilmente é acaso.
F: O que vem primeiro para o público executivo?
V: A conclusão e a decisão pedida.
