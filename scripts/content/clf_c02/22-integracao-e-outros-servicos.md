# 22. Integração, desenvolvimento e outros serviços

## Mapa da aula
Aqui estão os serviços das categorias menores do guia:
• integração: SQS, SNS, EventBridge e Step Functions;
• ferramentas de desenvolvimento;
• frontend e celular;
• IoT;
• atendimento e e-mail;
• computação para usuários finais.

## Amazon SQS
O Amazon Simple Queue Service é uma fila de mensagens. Um sistema coloca a mensagem, e outro busca quando puder.

Vantagem: baixo acoplamento. Se o sistema que recebe parar, as mensagens esperam na fila.

Exemplo: o site grava o pedido na fila, e o estoque processa no próprio ritmo.

Palavras-chave: "fila", "desacoplar", "processar depois".

## Amazon SNS
O Amazon Simple Notification Service envia notificações. Uma mensagem publicada em um tópico chega a todos os inscritos: e-mail, SMS, filas, funções Lambda.

Compare:
• SQS: a mensagem espera em uma fila até ser buscada;
• SNS: a mensagem é enviada a vários destinos de uma vez.

Eles podem ser usados juntos: o SNS distribui para várias filas SQS.

## Amazon EventBridge e AWS Step Functions
Amazon EventBridge: recebe eventos de serviços da AWS, de aplicações e de parceiros e os encaminha conforme regras. Também agenda tarefas.

AWS Step Functions: coordena várias etapas em um fluxo visual, com ordem, decisões e repetição em caso de erro.

Dica: "reagir a eventos com regras" indica EventBridge. "Fluxo de trabalho com etapas" indica Step Functions.

## Ferramentas de desenvolvimento
• AWS CodeBuild: compila e testa o código.
• AWS CodePipeline: automatiza as etapas até a publicação (CI/CD).
• AWS X-Ray: acompanha uma requisição entre serviços e mostra onde há lentidão ou erro.
• AWS CLI: comandos no terminal.

CI/CD significa integrar e entregar mudanças de forma automática e frequente.

## Frontend e celular
AWS Amplify: ajuda a criar e publicar aplicações web e de celular, com hospedagem e recursos prontos, como login.

Palavras-chave: "desenvolvedor frontend", "aplicativo web e móvel", "publicar rapidamente".

## Internet das Coisas
AWS IoT Core: conecta dispositivos, como sensores e equipamentos, à nuvem com segurança. Recebe as mensagens e encaminha a outros serviços.

Exemplo: sensores de temperatura de uma estufa enviam dados ao IoT Core, que aciona um alerta.

## Atendimento e e-mail
• Amazon Connect: central de atendimento na nuvem, com telefone e chat.
• Amazon Simple Email Service (Amazon SES): envia e-mails em grande quantidade, como confirmações e campanhas.

Compare SES e SNS: o SES é para e-mails completos aos clientes; o SNS é para notificações curtas a inscritos.

## Computação para usuários finais
• Amazon WorkSpaces: desktop virtual completo para cada pessoa.
• Amazon AppStream 2.0, hoje chamado WorkSpaces Applications: envia um aplicativo de desktop para o navegador, sem instalar.
• Amazon WorkSpaces Secure Browser: acesso a sites internos por um navegador protegido.

Dica: "desktop inteiro" indica WorkSpaces. "Apenas um aplicativo" indica AppStream 2.0.

## Questões
Q: Uma loja quer que os pedidos esperem com segurança se o sistema de entrega ficar fora do ar. Qual serviço usar entre os dois sistemas?
- Amazon Connect
- AWS X-Ray
+ Amazon SQS
- Amazon WorkSpaces
E: A fila guarda as mensagens até que o sistema volte a processá-las.
Q: Um alerta precisa chegar ao mesmo tempo por e-mail, SMS e a uma função Lambda. Qual serviço atende?
+ Amazon SNS
- Amazon SQS
- AWS CodeBuild
- AWS IoT Core
E: O SNS envia uma mensagem a vários inscritos de um tópico.
Q: Um processo de aprovação de crédito tem cinco etapas com decisões e novas tentativas. Qual serviço coordena o fluxo?
- Amazon SES
- AWS Amplify
- Amazon Athena
+ AWS Step Functions
E: O Step Functions organiza etapas em um fluxo de trabalho visual.
Q: Uma empresa quer montar uma central de atendimento por telefone e chat na nuvem. Qual serviço usar?
- Amazon Lex
+ Amazon Connect
- Amazon SNS
- AWS Step Functions
E: O Amazon Connect é a central de atendimento. O Lex pode complementar com um chatbot.
Q: Funcionários remotos precisam de um desktop Windows completo, acessado de qualquer lugar. Qual serviço atende?
- AWS Amplify
- Amazon AppStream 2.0
+ Amazon WorkSpaces
- AWS CloudShell
E: O WorkSpaces oferece desktops virtuais. O AppStream 2.0 entrega aplicativos individuais.
Q: Milhares de sensores precisam se conectar com segurança à AWS. Qual serviço é o indicado?
- Amazon Route 53
+ AWS IoT Core
- AWS CodePipeline
- Amazon SES
E: O IoT Core conecta dispositivos e encaminha seus dados.
Q: Uma equipe quer automatizar as etapas de compilar, testar e publicar. Qual serviço coordena esse processo?
- Amazon EventBridge
- AWS X-Ray
- AWS Artifact
+ AWS CodePipeline
E: O CodePipeline automatiza o caminho até a publicação. O CodeBuild executa a compilação e os testes.
Q: Uma empresa precisa enviar milhões de e-mails de confirmação a clientes. Qual serviço é o mais adequado?
+ Amazon SES
- Amazon SQS
- AWS IoT Core
- Amazon WorkSpaces
E: O SES é o serviço de envio de e-mails em grande escala.
Q: Uma requisição passa por vários serviços e está lenta. Qual ferramenta mostra em qual deles está a demora?
- AWS CodeBuild
- Amazon Connect
+ AWS X-Ray
- AWS Budgets
E: O X-Ray acompanha a requisição e mostra o tempo de cada etapa.
Q: Qual serviço recebe eventos de vários serviços e os encaminha conforme regras?
- Amazon WorkSpaces
+ Amazon EventBridge
- Amazon EFS
- AWS CloudHSM
E: O EventBridge liga origens de eventos a destinos por meio de regras.

## Flashcards
F: Para que serve o Amazon SQS?
V: Fila de mensagens que desacopla sistemas.
F: Para que serve o Amazon SNS?
V: Enviar uma mensagem a vários inscritos de uma vez.
F: Para que serve o Amazon EventBridge?
V: Encaminhar eventos conforme regras e agendar tarefas.
F: Para que serve o AWS Step Functions?
V: Coordenar etapas em um fluxo de trabalho.
F: Para que serve o AWS CodeBuild?
V: Compilar e testar código.
F: Para que serve o AWS CodePipeline?
V: Automatizar as etapas até a publicação.
F: Para que serve o AWS X-Ray?
V: Acompanhar requisições entre serviços e achar lentidão ou erros.
F: Para que serve o AWS Amplify?
V: Criar e publicar aplicações web e móveis.
F: Para que serve o Amazon Connect?
V: Central de atendimento na nuvem.
F: WorkSpaces ou AppStream 2.0: qual é o desktop completo?
V: WorkSpaces. O AppStream 2.0 entrega aplicativos.
