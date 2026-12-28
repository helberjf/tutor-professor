# 05. Observabilidade, resiliência e DataOps
@ 3 Observabilidade: logs, métricas, alertas e rastreamento; escalabilidade, disponibilidade e resiliência; DataOps.

## Observar
• Log: o que ocorreu, evento a evento.
• Métrica: número no tempo (taxa de erro, latência).
• Rastreamento: caminho de um pedido entre serviços.

O p99 é o tempo abaixo do qual ficam 99% dos pedidos. A média esconde a cauda.

• SLI: o que se mede. SLO: a meta interna. SLA: o acordo com consequência.

Em dados, vigie: atualização, volume, esquema, distribuição e linhagem.

## Aguentar
• Vertical: máquina maior. Horizontal: mais máquinas.
• Disponibilidade: 99,9% permite cerca de 8,8 horas fora por ano.
• Em série, as disponibilidades se multiplicam.
• RPO: quanto dado se aceita perder. RTO: em quanto tempo voltar.
• Circuit breaker: para de chamar o serviço que falha. Fila de mensagens com erro: separa para análise.

## DataOps
Aplica aos dados: versionamento, testes automáticos, CI/CD, monitoramento e volta à versão anterior.

## Questões
Q: Depois de uma mudança, a consulta de chaves de um sistema de pagamentos manteve a média de 120 ms, mas o percentil 99 passou de 250 ms para 1.800 ms. É correto concluir que
- todos os pedidos ficaram mais lentos na mesma proporção. :: A média teria subido.
- 99% dos pedidos levam mais de 1.800 ms para responder. :: É o contrário: 99% ficam abaixo desse valor.
+ uma pequena parcela dos pedidos ficou muito lenta. :: O percentil 99 mostra a cauda que a média esconde.
- a mudança melhorou o serviço, pois a média foi mantida. :: A cauda piorou muito.
- a medição está errada, pois média e percentil devem coincidir. :: As duas medidas podem divergir.
E: Média conta o comum. Percentil conta quem sofre.

Q: Um pedido passa por oito serviços e, às vezes, demora. Para saber em qual deles o tempo é gasto, usa-se
- o alerta de indisponibilidade do último serviço. :: Só avisa se ele parar.
- o log de acesso do primeiro serviço da sequência. :: Mostra só a entrada.
- o painel com o número total de pedidos do dia. :: Mostra volume, e não o caminho.
+ o rastreamento distribuído, com um identificador por pedido. :: Mostra a duração de cada trecho do caminho.
- a métrica de uso médio de CPU de todos os serviços. :: Não liga o tempo a um pedido específico.
E: Log: o quê. Métrica: quanto. Rastreamento: onde.

Q: Um sistema faz cópia de segurança a cada 6 horas e leva 2 horas para voltar a funcionar. No pior caso, a perda de dados e o tempo parado são
- 2 horas de dados e 6 horas parado. :: Os conceitos estão trocados.
- 6 horas de dados e 6 horas parado. :: O retorno leva 2 horas.
- 8 horas de dados e nenhuma parada. :: Somar os tempos não faz sentido.
+ 6 horas de dados e 2 horas parado. :: Limitam o RPO e o RTO possíveis.
- nenhuma perda de dados e 2 horas parado. :: O que mudou desde a última cópia se perde.
E: RPO: dado perdido. RTO: tempo para voltar.

Q: Um fluxo depende de dois serviços em série, com disponibilidades de 99% e 98%, independentes. A disponibilidade do conjunto é de, aproximadamente,
- 98,5%. :: É a média, que não se aplica a componentes em série.
- 98,0%. :: Considera só o pior dos dois.
+ 97,0%. :: 0,99 x 0,98 = 0,9702.
- 95,0%. :: Não corresponde ao produto.
- 99,98%. :: Seria o caso de serviços redundantes, em paralelo.
E: Em série, multiplique. Cada dependência reduz o total.

Q: Um pipeline terminou sem erro, mas carregou 3% do volume habitual, porque a origem enviou um arquivo parcial. O controle que teria avisado é o de
+ volume, com alerta para desvio do padrão. :: Compara a quantidade recebida com a esperada.
- acesso, com alerta para usuário desconhecido. :: Não houve acesso indevido.
- tempo de resposta, com alerta para lentidão. :: A carga foi mais rápida.
- sucesso da execução, com alerta para falhas. :: A execução terminou bem.
- uso de CPU, com alerta para excesso. :: O uso teria sido menor.
E: Verde no orquestrador não significa dado certo.

Q: Uma mudança no esquema de uma tabela exige alterar a transformação e poder voltar atrás com segurança. A combinação de práticas de DataOps é
- painel para o código, planilha para o esquema e decisão caso a caso sobre a volta. :: Não há automação nem rastreabilidade.
+ Git para o código, migrações versionadas para o esquema e CI/CD com reversão. :: Cobre código, estrutura e volta à versão anterior.
- Kubernetes para o código, modelo conceitual para o esquema e nova carga completa. :: Kubernetes orquestra contêineres, e não versiona código.
- catálogo para o código, esquema estrela para as versões e cópia manual do ambiente. :: Nenhum desses itens versiona ou reverte de forma controlada.
- glossário para o código, edição direta em produção e aviso por mensagem à equipe. :: Edição direta não deixa rastro confiável.
E: Código, esquema e entrega: os três com versão.

Q: Um serviço externo está fora do ar, e cada chamada espera 30 segundos até falhar, o que trava todo o sistema. O padrão que evita o travamento é o
- escalonamento vertical, que aumenta a memória da máquina. :: Não resolve a espera pelo serviço.
- backfill, que executa os períodos que já passaram. :: Trata de reprocessamento.
- sharding, que divide os dados entre vários servidores. :: Trata da distribuição dos dados.
- cache distribuído, que aumenta o número de chamadas. :: Cache reduz chamadas, e a descrição está errada.
+ circuit breaker, que suspende as chamadas por um tempo. :: Falha rápido e testa a volta mais tarde.
E: Abre o circuito, espera, testa e fecha.

Q: Sobre observabilidade e resiliência, avalie as afirmativas a seguir.\nI. O SLO é a meta interna, e o SLA é o acordo com o cliente.\nII. Escalar horizontalmente é trocar a máquina por outra maior.\nIII. Alertas em excesso podem levar a equipe a ignorar os importantes.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Trocar por máquina maior é escala vertical.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Meta e acordo são distintos, e há fadiga de alertas.
- II e III, apenas. :: A II é falsa.
E: Todo alerta deve pedir uma ação.

## Flashcards
F: Log, métrica e rastreamento?
V: Evento; número no tempo; caminho do pedido.
F: RPO ou RTO?
V: RPO: dado que se aceita perder. RTO: tempo para voltar.
F: SLI, SLO e SLA?
V: Medida; meta interna; acordo com consequência.
F: Disponibilidade em série?
V: Multiplique as disponibilidades.
