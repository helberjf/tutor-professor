# 10. Proteção de rede e detecção de ameaças

## Mapa da aula
A AWS tem vários serviços de segurança com nomes parecidos. Esta aula dá a cada um uma frase e mostra como diferenciá-los:
• proteção: AWS WAF, AWS Shield, AWS Firewall Manager, security groups e network ACLs;
• detecção: GuardDuty, Inspector, Detective e Security Hub.

## AWS WAF
O AWS WAF é um firewall para aplicações web. Ele examina as requisições HTTP e bloqueia as suspeitas.

Exemplos do que bloqueia: injeção de SQL, cross-site scripting (XSS), endereços IP indesejados e excesso de requisições.

Funciona com o Amazon CloudFront, o Application Load Balancer e o Amazon API Gateway, entre outros.

Palavras-chave: "aplicação web", "injeção de SQL", "XSS", "regras HTTP".

## AWS Shield
O AWS Shield protege contra ataques DDoS, em que muitas máquinas enviam tráfego para derrubar um sistema.

• Shield Standard: automático e sem custo, para todos os clientes.
• Shield Advanced: pago, com proteção ampliada, apoio da equipe de resposta da AWS e ajuda contra custos causados pelo ataque.

Palavra-chave: "DDoS".

## AWS Firewall Manager
O AWS Firewall Manager administra regras de proteção em várias contas da organização: regras do WAF, proteções do Shield Advanced e security groups.

Se a questão falar em aplicar as mesmas regras de firewall a muitas contas, a resposta é ele.

## Security group e network ACL
São os firewalls dentro da rede virtual (VPC).

Security group:
• protege a instância;
• tem apenas regras de permissão;
• é stateful: a resposta a um tráfego permitido sai automaticamente.

Network ACL:
• protege a subnet;
• tem regras de permitir e de negar;
• é stateless: entrada e saída precisam de regras próprias.

Para bloquear um endereço IP específico, use a network ACL, porque o security group não tem regra de negação.

## Amazon GuardDuty
O Amazon GuardDuty detecta ameaças de forma contínua. Ele analisa registros do CloudTrail, da rede e de DNS com aprendizado de máquina.

Exemplos de achados: uma instância minerando criptomoeda, uma credencial usada de um lugar incomum.

Não é preciso instalar nada para a detecção básica. Ele avisa, e a ação fica com o cliente ou com uma automação.

Palavras-chave: "detecção inteligente de ameaças", "atividade maliciosa".

## Amazon Inspector
O Amazon Inspector procura vulnerabilidades em instâncias EC2, imagens de contêiner no Amazon ECR e funções Lambda.

Exemplo de achado: um pacote desatualizado com falha conhecida, ou uma porta exposta à internet.

Diferença essencial:
• Inspector encontra a fraqueza antes de ela ser usada;
• GuardDuty encontra o comportamento suspeito acontecendo.

## Amazon Detective
O Amazon Detective ajuda a investigar. Ele organiza dados de várias fontes em gráficos e mostra a causa de um incidente.

Fluxo típico: o GuardDuty avisa, e o Detective ajuda a entender o que aconteceu.

Palavra-chave: "investigar a causa raiz".

## AWS Security Hub
O AWS Security Hub reúne em um só lugar os achados de segurança de vários serviços e contas, como GuardDuty, Inspector e Macie. Também compara a conta com padrões de segurança, função hoje chamada de Security Hub CSPM.

Palavras-chave: "visão central", "painel único de segurança", "padrões e boas práticas".

## Onde encontrar ajuda de segurança
• AWS Trusted Advisor: aponta problemas de configuração, inclusive de segurança.
• AWS Security Center e AWS Security Blog: orientações e notícias.
• AWS Knowledge Center: respostas a dúvidas frequentes.
• AWS Marketplace: produtos de segurança de outras empresas, como firewalls.
• Equipe AWS Trust & Safety: recebe denúncias de uso abusivo de recursos da AWS, como spam.

## Questões
Q: Uma aplicação web sofre tentativas de injeção de SQL. Qual serviço ajuda a bloquear essas requisições?
- AWS Shield Standard
- Amazon Detective
+ AWS WAF
- Amazon Inspector
E: O WAF filtra requisições HTTP com regras contra injeção de SQL e XSS. O Shield trata de DDoS.
Q: Qual proteção contra DDoS é aplicada automaticamente a todos os clientes, sem custo?
+ AWS Shield Standard
- AWS Shield Advanced
- AWS Firewall Manager
- Amazon GuardDuty
E: O Shield Standard já vem ativo. O Advanced é pago e amplia a proteção.
Q: Qual serviço detecta de forma contínua atividades maliciosas, como uma credencial usada em local incomum?
- AWS Certificate Manager
- AWS Config
- Amazon Inspector
+ Amazon GuardDuty
E: O GuardDuty analisa registros e sinaliza comportamento suspeito.
Q: Uma equipe quer saber se há programas com falhas conhecidas em suas instâncias EC2. Qual serviço usar?
- Amazon Macie
+ Amazon Inspector
- AWS Shield
- Amazon Detective
E: O Inspector procura vulnerabilidades em instâncias, imagens de contêiner e funções Lambda.
Q: Depois de um alerta, a equipe precisa investigar a causa raiz com gráficos que ligam os eventos. Qual serviço ajuda?
- AWS WAF
- AWS Secrets Manager
+ Amazon Detective
- AWS Budgets
E: O Detective organiza os dados para a investigação de incidentes.
Q: Uma empresa quer ver em um único painel os achados do GuardDuty, do Inspector e do Macie. O que deve usar?
- Amazon CloudFront
+ AWS Security Hub
- AWS Artifact
- AWS Direct Connect
E: O Security Hub centraliza achados de segurança de vários serviços e contas.
Q: Como bloquear um endereço IP específico na entrada de uma subnet?
- Com uma regra de negação no security group
- Com uma policy do IAM no usuário
- Com um certificado do ACM
+ Com uma regra de negação na network ACL
E: A network ACL aceita regras de negação. O security group só tem regras de permissão.
Q: Qual característica descreve um security group?
+ É stateful e protege a instância
- É stateless e protege a subnet
- Bloqueia ataques DDoS em toda a conta
- Aceita regras de negação por país
E: Por ser stateful, a resposta de um tráfego permitido sai sem regra adicional.
Q: Uma organização com 50 contas precisa aplicar as mesmas regras do AWS WAF em todas. Qual serviço simplifica a tarefa?
- Amazon Cognito
- AWS CodeBuild
+ AWS Firewall Manager
- Amazon Route 53
E: O Firewall Manager administra regras de proteção de forma central na organização.
Q: Onde uma empresa pode encontrar soluções de segurança de outros fornecedores prontas para usar na AWS?
- AWS Health Dashboard
+ AWS Marketplace
- AWS Cost Explorer
- AWS Outposts
E: O Marketplace é o catálogo de software de terceiros para uso na AWS.

## Flashcards
F: Para que serve o AWS WAF?
V: Filtrar requisições web e bloquear ataques como injeção de SQL e XSS.
F: Para que serve o AWS Shield?
V: Proteger contra ataques DDoS. O Standard é automático e gratuito.
F: Para que serve o Amazon GuardDuty?
V: Detectar ameaças e atividade maliciosa de forma contínua.
F: Para que serve o Amazon Inspector?
V: Encontrar vulnerabilidades em EC2, imagens de contêiner e Lambda.
F: Para que serve o Amazon Detective?
V: Investigar a causa de incidentes de segurança.
F: Para que serve o AWS Security Hub?
V: Reunir achados de segurança e comparar com padrões.
F: Para que serve o AWS Firewall Manager?
V: Aplicar regras de proteção em várias contas.
F: Security group: stateful ou stateless?
V: Stateful. Protege a instância e só tem regras de permissão.
F: Network ACL: stateful ou stateless?
V: Stateless. Protege a subnet e aceita regras de permitir e negar.
F: Como diferenciar Inspector de GuardDuty?
V: Inspector acha fraquezas. GuardDuty acha comportamento suspeito.
