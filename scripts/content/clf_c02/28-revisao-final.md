# 28. Revisão final para a CLF-C02

## Mapa da aula
Esta aula junta o que mais decide questões:
• frases curtas por serviço;
• pares que confundem;
• números que valem a pena guardar;
• estratégia para o dia da prova.

Se algum item parecer estranho, volte à aula indicada.

## Conceitos de nuvem em uma tela
Vantagens: despesa variável, economia de escala, capacidade sem adivinhação, agilidade, menos gasto com data centers, alcance global.

Pilares: excelência operacional, segurança, confiabilidade, eficiência de performance, otimização de custos, sustentabilidade.

CAF: Negócios, Pessoas, Governança, Plataforma, Segurança, Operações.

7 Rs: retirar, reter, realocar, re-hospedar, replataformar, recomprar, refatorar.

Volte às aulas 02, 03 e 04 se precisar.

## Segurança em uma tela
• AWS: prédios, hardware e infraestrutura. Cliente: dados, acessos e configuração.
• Sistema operacional: cliente no EC2, AWS no RDS e no Lambda.
• Quem fez: CloudTrail. Como está configurado: Config.
• Relatórios da AWS: Artifact.
• DDoS: Shield. Injeção de SQL: WAF.
• Ameaça em andamento: GuardDuty. Vulnerabilidade: Inspector. Investigação: Detective. Visão central: Security Hub.
• Dados pessoais no S3: Macie.
• Chaves: KMS. Hardware dedicado: CloudHSM. Senhas com rotação: Secrets Manager. Certificados: ACM.

## Computação e rede em uma tela
• Servidor com controle total: EC2.
• Código por evento: Lambda.
• Contêiner: ECS. Kubernetes: EKS. Contêiner sem servidor: Fargate. Imagens: ECR.
• Publicar código do site: Elastic Beanstalk. Site simples com preço fixo: Lightsail.
• Rede privada: VPC. Saída da subnet privada: NAT gateway.
• DNS: Route 53. CDN: CloudFront. IP fixo global: Global Accelerator.
• Conexão dedicada: Direct Connect. Túnel pela internet: VPN.

## Dados em uma tela
• Objetos: S3. Disco: EBS. Arquivo Linux: EFS. Arquivo Windows: FSx.
• Híbrido: Storage Gateway. Backup central: AWS Backup.
• Relacional: RDS e Aurora. Chave e valor: DynamoDB. Cache: ElastiCache. Grafos: Neptune. MongoDB: DocumentDB. Data warehouse: Redshift.
• SQL no S3: Athena. ETL: Glue. Tempo real: Kinesis. Painéis: QuickSight.
• Fila: SQS. Notificação: SNS. Eventos: EventBridge. Fluxo: Step Functions.

## Custos em uma tela
• Pode interromper: spot. Constante: Savings Plans ou reservada. Imprevisível: sob demanda.
• Licença por núcleo: Dedicated Host.
• Estimar: Pricing Calculator. Analisar: Cost Explorer. Alertar: Budgets. Detalhar: CUR.
• Entrada de dados: em geral grátis. Saída: cobrada.
• Várias contas em uma fatura: Organizations.
• TAM designado: Enterprise Support.

## Pares que mais confundem
• Elasticidade ajusta para cima e para baixo; alta disponibilidade mantém no ar.
• Multi-AZ é disponibilidade; réplica de leitura é desempenho.
• Security group é da instância e stateful; network ACL é da subnet e stateless.
• Trusted Advisor verifica a conta; Well-Architected Tool revisa por perguntas.
• Artifact traz documentos da AWS; Audit Manager junta evidências da sua empresa.
• IAM Identity Center é para funcionários; Cognito é para clientes do aplicativo.
• RTO é tempo para voltar; RPO é perda de dados aceitável.

## Números úteis
• Prova: 65 questões, 90 minutos, 700 pontos.
• S3: onze noves de durabilidade.
• Spot: até 90% de desconto e aviso de 2 minutos.
• Savings Plans e reservas: 1 ou 3 anos, até 72%.
• CloudTrail: 90 dias de histórico sem trilha.
• Glacier Deep Archive: recuperação em horas.
• Free Tier: até 200 dólares em créditos para contas novas.

Entender o motivo vale mais do que decorar a lista.

## Estratégia para o dia
Na semana anterior: revise os flashcards todos os dias e refaça as questões que errou.

Na prova:
1. Leia a pergunta final antes do cenário.
2. Procure a palavra que decide.
3. Elimine o que é de outra categoria.
4. Em múltipla resposta, confira quantas marcar.
5. Marque para rever e não fique preso.
6. Responda todas.

Em prova online, teste o equipamento antes e deixe a mesa livre. Leve um documento de identidade válido.

## Questões
Q: Uma empresa quer que os dados continuem disponíveis se uma zona falhar e usa Amazon RDS. O que deve ativar?
- Réplica de leitura na mesma zona
+ Multi-AZ
- AWS Shield Advanced
- S3 Transfer Acceleration
E: Multi-AZ mantém uma cópia em outra zona e troca automaticamente. A réplica de leitura visa desempenho.
Q: Quem deve aplicar correções no sistema operacional de instâncias EC2 e quem cuida do hardware?
- A AWS cuida dos dois
- O cliente cuida dos dois
+ O cliente aplica as correções, e a AWS cuida do hardware
- A AWS aplica as correções, e o cliente cuida do hardware
E: No EC2, o sistema operacional é do cliente, e a infraestrutura física é da AWS.
Q: Uma empresa precisa saber quem alterou uma regra de rede na semana passada. Qual serviço consultar?
+ AWS CloudTrail
- Amazon CloudWatch
- AWS Trusted Advisor
- AWS Artifact
E: O CloudTrail registra a identidade, a ação e o horário.
Q: Um site recebe tráfego imprevisível e a equipe não quer administrar servidores. Qual conjunto é serverless?
- Amazon EC2 e Amazon EBS
- Dedicated Hosts e Amazon RDS
- Amazon Lightsail e Amazon EMR
+ AWS Lambda e Amazon DynamoDB
E: Lambda e DynamoDB escalam sozinhos e não expõem servidores.
Q: Qual serviço reduz a latência de um site global guardando conteúdo perto dos usuários?
- AWS Direct Connect
- Amazon Route 53
+ Amazon CloudFront
- AWS Transit Gateway
E: O CloudFront é a CDN da AWS.
Q: Uma empresa quer impedir que as contas-membro usem um serviço, mesmo com administradores locais. O que usar?
- Um orçamento no AWS Budgets
+ Uma SCP no AWS Organizations
- Um grupo do IAM na conta principal
- Uma network ACL
E: A SCP define o limite máximo de permissões nas contas-membro.
Q: Uma carga de trabalho estável vai rodar por três anos em EC2 e Fargate. Qual opção dá desconto nos dois?
- Instâncias spot
- Capacity Reservations
- Instância reservada Standard
+ Compute Savings Plans
E: O Compute Savings Plans vale para EC2, Fargate e Lambda. A instância reservada não cobre o Fargate.
Q: Uma equipe quer consultar logs guardados no S3 com SQL, de vez em quando e sem servidores. Qual serviço usar?
+ Amazon Athena
- Amazon Aurora
- Amazon Neptune
- Amazon EFS
E: O Athena consulta o S3 diretamente e cobra pelos dados lidos.
Q: Um aplicativo precisa de login para clientes, com contas sociais. Os funcionários precisam de acesso único a várias contas AWS. Qual par atende, nessa ordem?
- IAM Identity Center e Amazon Cognito
- AWS KMS e AWS CloudHSM
+ Amazon Cognito e IAM Identity Center
- AWS RAM e AWS Directory Service
E: O Cognito atende clientes de aplicativos, e o Identity Center atende funcionários.
Q: Uma empresa em migração quer mover servidores sem alterações e depois avaliar melhorias. Qual estratégia aplica primeiro?
- Refatorar
+ Re-hospedar
- Recomprar
- Retirar
E: Re-hospedar é mover como está. A modernização pode vir depois.

## Flashcards
F: Quem fez a ação na conta?
V: AWS CloudTrail.
F: Serviço contra DDoS e serviço contra injeção de SQL?
V: AWS Shield e AWS WAF.
F: Multi-AZ ou réplica de leitura para alta disponibilidade?
V: Multi-AZ.
F: Estimar, analisar e alertar custos: quais ferramentas?
V: Pricing Calculator, Cost Explorer e Budgets.
F: Fila e notificação: quais serviços?
V: Amazon SQS e Amazon SNS.
F: Disco, arquivo e objeto: quais serviços?
V: EBS, EFS ou FSx, e S3.
F: Security group e network ACL: qual é stateful?
V: O security group.
F: Relatórios de conformidade da AWS?
V: AWS Artifact.
F: Contêineres sem administrar servidores?
V: AWS Fargate.
F: O que fazer com questões difíceis na prova?
V: Escolher a melhor opção, marcar para rever e seguir.
