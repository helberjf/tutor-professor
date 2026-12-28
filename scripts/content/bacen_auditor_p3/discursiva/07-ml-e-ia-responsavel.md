# 07. Proposta 6: modelo de fraude e uso responsável de IA
@ 6 e 7 Machine learning, métricas, monitoramento e IA responsável.

## Proposta
Escreva até 30 linhas, à mão, antes de abrir a resposta.

Um modelo de detecção de fraudes foi testado com 100.000 transações, das quais 500 eram fraudes. Ele emitiu 1.000 alertas, e 400 eram fraudes. O relatório destaca a acurácia de 99,3%. A equipe pretende bloquear contas de forma automática e usar um modelo de linguagem para escrever a justificativa enviada ao cliente.

a) Calcule a precisão e a revocação e explique por que a acurácia não é adequada ao caso. (8 pontos)

b) Indique duas ações para lidar com o desbalanceamento e o cuidado na validação. (5 pontos)

c) Aponte dois riscos do bloqueio e da justificativa automáticos e um controle para cada um. (7 pontos)

## Resposta modelo
a) A precisão é a parcela dos alertas que eram fraude: 400 / 1.000 = 40%. A revocação é a parcela das fraudes que foi encontrada: 400 / 500 = 80%. Logo, 600 clientes legítimos receberiam alerta, e 100 fraudes passariam. A acurácia engana porque as fraudes são só 0,5% dos casos. Um modelo que nunca emitisse alerta acertaria 99,5%, mais do que o modelo testado, sem encontrar fraude alguma. Por isso, convém usar precisão, revocação e a curva entre elas.

b) Podem-se dar pesos maiores à classe rara no treinamento e ajustar o corte de decisão conforme o custo de cada erro. Outra opção é a reamostragem, como o SMOTE. O cuidado é reamostrar apenas o conjunto de treino, depois da divisão dos dados. O teste deve manter a proporção real e ser posterior no tempo, para simular o uso.

c) O primeiro risco é bloquear clientes legítimos: com precisão de 40%, 6 em cada 10 alertas são falsos. O controle é a revisão humana antes do bloqueio, com informação e tempo para discordar, e um canal rápido de contestação. O segundo risco é a justificativa falsa, pois o modelo de linguagem pode criar motivos convincentes que não correspondem à decisão. O controle é gerar o texto só a partir dos fatores registrados pelo modelo de fraude, com formato fixo, conferência e guarda de versão, dados e resposta. Também se deve comparar a taxa de falsos alertas entre grupos de clientes, para identificar vieses.

## Grade de correção
Sugestão de grade, feita para estudo. A banca publica a sua própria.

• a) Precisão de 40% (2). Revocação de 80% (2). Explicação da acurácia com os números do caso (4).
• b) Duas ações (3). Reamostrar só o treino ou validação no tempo (2).
• c) Dois riscos ligados ao caso (4). Um controle para cada (3).

Erros que custam pontos: trocar precisão e revocação, responder “usar IA com ética”, sem controle concreto, e propor SMOTE em toda a base.

## Questões
Q: No caso, a acurácia de 99,3% resulta de
- 400 fraudes certas divididas por 500 fraudes. :: Essa é a revocação.
- 400 fraudes certas divididas por 1.000 alertas. :: Essa é a precisão.
+ 99.300 acertos: 400 fraudes e 98.900 legítimas. :: 99.500 legítimas menos 600 alertas falsos são 98.900.
- 99.500 acertos, todos em transações legítimas. :: Seria o modelo que nunca alerta.
- 99.000 transações que não receberam alerta. :: Entre elas há 100 fraudes.
E: Monte a matriz antes de calcular.

Q: Se cada fraude perdida custa R$ 5.000 e cada alerta falso custa R$ 50, o custo dos erros do modelo no teste é de
- R$ 500.000. :: Contou só as fraudes perdidas.
- R$ 30.000. :: Contou só os alertas falsos.
- R$ 2.030.000. :: Usou as 400 fraudes encontradas.
+ R$ 530.000. :: 100 x 5.000 + 600 x 50.
- R$ 3.005.000. :: Trocou os custos dos dois erros.
E: Fraudes perdidas: 500 - 400. Alertas falsos: 1.000 - 400.

Q: Com os custos de R$ 5.000 por fraude perdida e R$ 50 por alerta falso, o ajuste do corte de decisão deve, em princípio,
+ baixar o corte, para encontrar mais fraudes. :: Perder fraude custa cem vezes mais.
- elevar o corte, para reduzir os alertas falsos. :: Economiza no erro mais barato.
- manter o corte em 0,5, por ser o valor padrão. :: O padrão ignora os custos.
- retirar o corte, para bloquear todas as contas. :: Geraria quase 100 mil alertas.
- escolher o corte com a maior acurácia no teste. :: A acurácia favorece não alertar.
E: Compare o custo da fraude evitada com o dos alertas extras.

Q: A justificativa escrita pelo modelo de linguagem dizia “três compras no exterior”, mas o cliente não fez nenhuma. O problema e o controle são
- deriva de dados e novo treinamento mensal. :: O texto inventou um fato.
- sobreajuste e retirada de variáveis. :: Trata do ajuste de modelos.
- injeção de prompt e troca da senha do cliente. :: Não há ordem maliciosa no caso.
- desbalanceamento e uso de pesos na classe rara. :: Trata do treino do classificador.
+ alucinação e geração presa aos fatores registrados. :: O texto deve usar só fatos do sistema.
E: Justificativa precisa refletir a decisão real.

Q: Para mostrar que a revisão humana é efetiva, o melhor indicador é
- o número de alertas aprovados por minuto. :: Rapidez não prova análise.
+ a parcela de alertas revertidos, com motivo registrado. :: Mostra que o revisor discorda quando é o caso.
- a quantidade de revisores com acesso ao sistema. :: Mede recurso, e não análise.
- a presença de um botão de confirmação na tela. :: O botão pode ser só formal.
- a acurácia do modelo medida antes da sua entrada em uso. :: Mede o modelo, e não a revisão.
E: Reversão zero com 60% de alertas falsos é sinal de revisão formal.

Q: Seis meses depois, a precisão caiu de 40% para 22%, sem mudança no código. A primeira ação adequada é
- aumentar o número de contas bloqueadas. :: Ampliaria o dano aos clientes.
- retirar a métrica do relatório mensal. :: Esconde o problema.
+ investigar deriva nos dados e nas táticas de fraude. :: O mundo mudou, e é preciso saber como.
- voltar a destacar a acurácia de 99,3%. :: A acurácia não mostra o problema.
- trocar o modelo de linguagem da justificativa. :: Ele não define os alertas.
E: Diagnostique antes de treinar de novo.

## Flashcards
F: Por que a acurácia engana na fraude?
V: Porque prever “nunca é fraude” já acerta quase tudo.
F: Onde aplicar a reamostragem?
V: Só no treino, depois da divisão.
F: Como evitar justificativa inventada?
V: Gerar o texto só com os fatores registrados e conferir.
F: O que é revisão humana efetiva?
V: Com tempo, informação e poder para discordar.
