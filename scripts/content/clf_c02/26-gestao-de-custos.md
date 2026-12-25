# 26. Cobrança, orçamento e gestão de custos

## Mapa da aula
A AWS tem várias ferramentas de custo. A chave é saber em que momento usar cada uma:
• antes de criar: AWS Pricing Calculator;
• depois de usar: AWS Cost Explorer;
• para avisar: AWS Budgets;
• para detalhar: relatório de custo e uso.

Você também verá tags de alocação e fatura consolidada.

## AWS Pricing Calculator
A calculadora de preços estima o custo de uma solução antes de criá-la. Você escolhe serviços, quantidades e Região e recebe uma estimativa que pode ser compartilhada.

Palavras-chave: "estimar", "antes de migrar", "projeto novo".

## AWS Cost Explorer
O AWS Cost Explorer mostra gráficos de custos e uso já ocorridos. Você filtra por serviço, conta, Região ou tag.

Ele também faz previsões com base no histórico e recomenda Savings Plans e reservas.

Palavras-chave: "analisar gastos passados", "gráficos", "tendência", "previsão".

## AWS Budgets
O AWS Budgets permite definir um limite e receber avisos quando o valor real ou previsto se aproxima dele.

Tipos de orçamento: custo, uso e cobertura ou utilização de Savings Plans e reservas.

Com as ações do Budgets, é possível reagir automaticamente, por exemplo aplicando uma policy que impeça criar novos recursos.

Palavras-chave: "alerta", "limite", "avisar antes de estourar".

Atenção: por si só, um orçamento avisa. Ele não desliga recursos, a menos que você configure uma ação.

## Relatório de custo e uso
O AWS Cost and Usage Report (CUR) traz os dados mais detalhados de cobrança, até por hora e por recurso. O relatório é entregue em um bucket do S3 e pode ser analisado com o Amazon Athena ou o Amazon QuickSight.

Hoje ele faz parte do AWS Data Exports.

Palavras-chave: "mais detalhado", "por recurso", "por hora".

## Tags de alocação de custos
Uma tag é uma etiqueta com chave e valor, como Projeto = Loja. Com tags, você descobre quanto cada equipe ou projeto gasta.

Há dois tipos: geradas pela AWS e definidas pelo usuário. As duas precisam ser ativadas no console de cobrança para aparecer nos relatórios.

Elas valem a partir da ativação, por isso crie o padrão de tags cedo.

## Fatura consolidada
Com o AWS Organizations, todas as contas são pagas em uma única fatura.

Vantagens:
• um só pagamento;
• acompanhamento por conta;
• uso somado, o que ajuda a atingir faixas de desconto por volume;
• compartilhamento de Savings Plans e reservas entre as contas.

Não há custo adicional.

## Outras ferramentas
• AWS Billing Conductor: personaliza a apresentação da cobrança, útil para quem repassa custos a clientes ou áreas.
• AWS Cost Anomaly Detection: usa aprendizado de máquina para avisar sobre gastos fora do padrão.
• AWS Compute Optimizer: recomenda tamanhos.
• AWS Trusted Advisor: aponta recursos ociosos.

## Comparação final
• Quanto vai custar? Pricing Calculator.
• Quanto custou e qual é a tendência? Cost Explorer.
• Me avise se passar do limite: Budgets.
• Quero todos os detalhes: Cost and Usage Report.
• Quanto gastou cada projeto? Tags de alocação.
• Uma só fatura para todas as contas: Organizations.

## Questões
Q: Uma empresa quer estimar o custo de uma solução que ainda não existe. Qual ferramenta usar?
+ AWS Pricing Calculator
- AWS Cost Explorer
- AWS Budgets
- AWS CloudTrail
E: A calculadora estima antes da criação. O Cost Explorer analisa o que já foi usado.
Q: Uma equipe quer receber um aviso quando o gasto do mês chegar a 80% do limite. Qual serviço atende?
- AWS Artifact
- AWS Pricing Calculator
+ AWS Budgets
- AWS Config
E: O Budgets compara o gasto real ou previsto com o limite e envia alertas.
Q: Um gestor quer ver em gráficos quais serviços mais custaram nos últimos seis meses. O que deve usar?
- AWS Health Dashboard
+ AWS Cost Explorer
- AWS License Manager
- Service Quotas
E: O Cost Explorer mostra o histórico, com filtros e previsão.
Q: Qual opção traz os dados de cobrança mais detalhados, entregues no Amazon S3?
- AWS Budgets
- AWS Pricing Calculator
- AWS Trusted Advisor
+ AWS Cost and Usage Report
E: O CUR traz informações por recurso e até por hora.
Q: Como descobrir quanto cada projeto gasta dentro da mesma conta?
+ Com tags de alocação de custos ativadas
- Com um security group por projeto
- Com MFA para cada equipe
- Com um certificado para cada projeto
E: As tags identificam os recursos, e os relatórios agrupam por elas.
Q: Qual é um benefício da fatura consolidada do AWS Organizations?
- Eliminação de todos os impostos
- Suporte técnico gratuito
+ Soma do uso das contas para descontos por volume
- Criação automática de orçamentos
E: O uso combinado pode alcançar faixas de preço menores.
Q: Um orçamento do AWS Budgets foi ultrapassado e nenhuma ação foi configurada. O que acontece?
- Todos os recursos são desligados
- A conta é encerrada
- A fatura é dividida em parcelas
+ A equipe recebe o aviso, e os recursos continuam ligados
E: Sem uma ação configurada, o Budgets apenas alerta.
Q: Uma empresa quer ser avisada automaticamente de gastos fora do padrão, sem definir um limite fixo. Qual recurso ajuda?
- AWS Pricing Calculator
+ AWS Cost Anomaly Detection
- AWS Service Catalog
- Amazon Inspector
E: O serviço aprende o padrão de gastos e sinaliza anomalias.
Q: As tags foram criadas nos recursos, mas não aparecem nos relatórios de custo. O que falta?
- Contratar o Enterprise Support
- Mover os recursos para outra Região
+ Ativar as tags como tags de alocação de custos
- Criar um novo usuário root
E: As tags precisam ser ativadas no console de cobrança e valem a partir daí.
Q: Uma consultoria precisa apresentar a cada cliente uma cobrança personalizada. Qual serviço foi feito para isso?
- AWS Compute Optimizer
+ AWS Billing Conductor
- Amazon CloudWatch
- AWS Control Tower
E: O Billing Conductor permite definir regras e grupos de cobrança próprios.

## Flashcards
F: Para que serve o AWS Pricing Calculator?
V: Estimar custos antes de criar recursos.
F: Para que serve o AWS Cost Explorer?
V: Analisar custos passados, tendências e previsões.
F: Para que serve o AWS Budgets?
V: Definir limites e receber alertas de custo ou uso.
F: O que é o Cost and Usage Report?
V: O relatório mais detalhado de cobrança, entregue no S3.
F: Para que servem as tags de alocação?
V: Separar custos por projeto, equipe ou ambiente.
F: As tags aparecem nos relatórios sozinhas?
V: Não. Precisam ser ativadas no console de cobrança.
F: O que é fatura consolidada?
V: Uma só fatura para todas as contas do AWS Organizations.
F: Para que serve o AWS Cost Anomaly Detection?
V: Avisar sobre gastos fora do padrão.
F: Para que serve o AWS Billing Conductor?
V: Personalizar a apresentação da cobrança.
F: O Budgets desliga recursos?
V: Só se uma ação for configurada. Por padrão, ele avisa.
