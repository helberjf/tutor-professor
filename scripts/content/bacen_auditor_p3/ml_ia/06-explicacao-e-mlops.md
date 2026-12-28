# 06. Interpretabilidade, MLOps e monitoramento
@ 6 Interpretabilidade, SHAP, robustez e vieses; ciclo de vida, versionamento, implantação, deriva de dados e de conceito, MLflow e MLOps.

## Explicar
• Global: o que pesa no modelo todo. Local: por que este caso.
• SHAP: reparte a previsão entre as variáveis. A soma das contribuições mais o valor base dá a previsão.
• LIME: aproxima o modelo por um simples, perto do caso.
• Importância por permutação: embaralha a variável e mede a perda.

Explicar o modelo não prova causa.

## Vieses e robustez
Retirar a variável sensível não basta: CEP pode representar renda ou raça (variável substituta). Compare erros e aprovações entre grupos.

Ataques: evasão (altera a entrada), envenenamento (altera o treino), extração (copia o modelo por consultas).

## Em produção
• Deriva de dados: muda a entrada. Deriva de conceito: muda a relação entre entrada e alvo.
• MLflow: registra experimentos, versões e modelos.
• Sombra: roda sem decidir. Canário: pequena parte dos casos. A/B: compara grupos.
• Versione código, dados e modelo. Tenha volta à versão anterior.

## Questões
Q: Depois de uma mudança na lei, clientes com o mesmo perfil de antes passaram a pagar em dia com mais frequência. A distribuição das variáveis de entrada não mudou. O modelo sofre
- subajuste, pois o modelo ficou simples demais. :: O modelo é o mesmo, e o mundo mudou.
- vazamento, pois a lei era conhecida no treino. :: A lei é posterior.
- envenenamento, pois os dados foram atacados. :: Não houve ataque.
- deriva de dados, pois mudou a entrada do modelo. :: A distribuição das entradas não mudou.
+ deriva de conceito, pois mudou a relação com o alvo. :: Mesma entrada, resultado diferente.
E: Mudou X: dados. Mudou a ligação entre X e Y: conceito.

Q: Em um modelo de crédito, o valor base do SHAP é 0,20. Para um cliente, as contribuições são +0,15 (atraso), -0,05 (renda) e +0,10 (dívida). A previsão desse cliente é
- 0,20. :: É só o valor base.
+ 0,40. :: 0,20 + 0,15 - 0,05 + 0,10.
- 0,50. :: Ignorou o sinal negativo da renda.
- 0,25. :: Não inclui a contribuição da dívida.
- 0,30. :: Somou só atraso, renda e base.
E: Valor base mais contribuições é igual à previsão.

Q: Para evitar discriminação, a equipe retirou a variável raça do modelo de crédito, mas manteve o CEP. A avaliação correta é que
- a acurácia geral alta comprova a ausência de viés. :: A média pode esconder diferenças entre grupos.
- o viés foi eliminado, pois a variável não é mais usada. :: Outras variáveis podem carregar a informação.
- o CEP deve ter peso maior, para compensar a retirada. :: Pode ampliar o problema.
+ o CEP pode atuar como substituto, e é preciso medir os grupos. :: Correlação entre variáveis mantém o viés.
- o viés só existe se o modelo for uma rede neural. :: Pode ocorrer em qualquer modelo.
E: Não ver a variável não é o mesmo que não ter viés.

Q: Uma equipe quer comparar um novo modelo com o atual, em dados reais, sem que ele influencie qualquer decisão. A estratégia é a implantação
- canário, com decisão em uma pequena parte dos casos. :: Nela, o novo modelo já decide alguns casos.
- total, com substituição imediata do modelo atual. :: Expõe todos os casos ao risco.
+ em sombra, com previsões apenas registradas. :: O novo modelo recebe os casos, mas não decide.
- A/B, com metade dos clientes em cada modelo. :: O novo modelo decide para um grupo.
- azul e verde, com troca do ambiente completo. :: Depois da troca, o novo modelo decide tudo.
E: Sombra observa. Canário experimenta. A/B compara.

Q: Um golpista altera aos poucos o texto das mensagens para que o filtro, já em uso, deixe de reconhecê-las. Esse é um ataque de
+ evasão, feito na hora da previsão. :: Muda a entrada para enganar o modelo pronto.
- envenenamento, feito na fase de treinamento. :: Exigiria inserir dados no treino.
- inferência, feito para saber quem estava no treino. :: Não busca dados do treino.
- extração, feito para copiar o modelo por consultas. :: O objetivo não é copiar.
- negação de serviço, feito para derrubar o sistema. :: O sistema continua no ar.
E: Treino adversarial é uma das defesas.

Q: Seis meses depois, ninguém sabe qual versão dos dados e quais parâmetros geraram o modelo em produção. O recurso que evita essa situação é
+ o registro de experimentos e modelos, como no MLflow. :: Guarda parâmetros, métricas, versões e arquivos.
- a publicação do resultado em um painel. :: Mostra a saída, e não a origem.
- o uso de uma máquina com mais memória. :: Não registra nada.
- a troca do modelo a cada mês, sem registro. :: Agrava o problema.
- o aumento do número de árvores do modelo. :: Não cria rastreabilidade.
E: Sem versão de dados, código e modelo, não há auditoria.

Q: Um modelo explica bem a inadimplência, e o SHAP mostra que “ter telefone fixo” reduz o risco previsto. A diretoria propõe dar telefone fixo aos clientes para reduzir atrasos. O erro é
- considerar uma variável que reduz o risco. :: Contribuições negativas são normais.
- usar SHAP em um modelo que prevê inadimplência. :: O uso é adequado.
- aplicar uma explicação local a um só cliente. :: A proposta é para todos.
+ tratar associação aprendida pelo modelo como causa. :: O telefone pode só indicar estabilidade.
- supor que o SHAP mede a acurácia do modelo. :: Não foi essa a conclusão da diretoria.
E: Explicação mostra o que o modelo usa, e não o que causa o efeito.

Q: Sobre MLOps, avalie as afirmativas a seguir.\nI. O desempenho pode cair em produção mesmo sem mudança no código.\nII. Todo sinal de deriva exige troca imediata e automática do modelo.\nIII. O monitoramento deve incluir dados de entrada, previsões e resultado real.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: É preciso avaliar o impacto antes de trocar.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: O mundo muda, e o controle precisa cobrir todo o fluxo.
- II e III, apenas. :: A II é falsa.
E: O resultado real costuma chegar depois. Até lá, vigie a entrada.

## Flashcards
F: Deriva de dados ou de conceito?
V: Muda a entrada; muda a relação entre entrada e alvo.
F: O que o SHAP reparte?
V: A diferença entre o valor base e a previsão.
F: Sombra ou canário?
V: Sombra não decide. Canário decide uma pequena parte.
F: Evasão, envenenamento e extração?
V: Altera a entrada; altera o treino; copia o modelo.
