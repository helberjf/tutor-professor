# 11. Governança, conformidade e auditoria

## Mapa da aula
Governança é definir regras e garantir que sejam seguidas. Conformidade é comprovar que leis e normas são atendidas.

Você verá:
• AWS Artifact;
• AWS CloudTrail e AWS Config;
• AWS Organizations e políticas de controle de serviço;
• AWS Control Tower;
• AWS Audit Manager e outros nomes úteis.

## AWS Artifact
O AWS Artifact é o portal de documentos de conformidade da AWS. Nele você baixa relatórios de auditoria, como SOC, ISO e PCI, e aceita acordos com a AWS.

Se um auditor pedir a prova de que os data centers da AWS seguem uma norma, o caminho é o Artifact.

Palavras-chave: "relatórios de conformidade da AWS", "sob demanda".

## AWS CloudTrail
O AWS CloudTrail registra as ações feitas na conta: quem fez, o quê, quando e de onde.

Exemplo: alguém apagou um bucket ontem. O CloudTrail mostra a identidade, o horário e o endereço IP.

O histórico de eventos guarda 90 dias de eventos de gerenciamento, sem configuração. Para guardar por mais tempo, crie uma trilha (trail), que envia os registros a um bucket do S3.

Palavras-chave: "auditoria", "quem fez", "chamadas de API".

## AWS Config
O AWS Config registra a configuração dos recursos ao longo do tempo e avalia se ela segue as regras definidas.

Exemplo de regra: "todo volume EBS deve estar criptografado". O Config mostra quais não estão.

Diferença:
• CloudTrail: quem fez a ação;
• Config: como o recurso está e como estava antes;
• CloudWatch: como está o desempenho.

## AWS Organizations
O AWS Organizations administra várias contas juntas. As contas são agrupadas em unidades organizacionais (OUs).

Benefícios:
• fatura consolidada;
• criação de contas de forma automatizada;
• políticas aplicadas a grupos de contas.

As políticas de controle de serviço (SCPs) definem o máximo de permissões nas contas-membro. Elas limitam até administradores e o root dessas contas, mas não concedem acesso.

Exemplo: uma SCP impede o uso de Regiões fora do Brasil.

## AWS Control Tower
O AWS Control Tower cria e governa um ambiente com várias contas, seguindo boas práticas. Esse ambiente inicial se chama landing zone.

Ele usa o Organizations e outros serviços por baixo e aplica controles, também chamados de guardrails.

Dica:
• agrupar contas e aplicar SCPs: Organizations;
• montar do zero, com rapidez, um ambiente de várias contas bem configurado: Control Tower.

## Outros serviços de governança
• AWS Audit Manager: coleta evidências para auditorias da sua empresa.
• AWS Service Catalog: oferece um catálogo de produtos de TI aprovados para as equipes criarem sozinhas.
• AWS Resource Access Manager (AWS RAM): compartilha recursos entre contas.
• AWS License Manager: controla licenças.
• AWS Health Dashboard: mostra eventos da AWS que afetam seus recursos.

## Conformidade varia por serviço e por lugar
Nem todo serviço está coberto por todos os programas de conformidade. A página "AWS Services in Scope" mostra quais serviços estão em cada um.

As leis também variam. Dados pessoais no Brasil seguem a LGPD, e na União Europeia, o GDPR. O cliente escolhe a Região em que guarda os dados, e a AWS não os move para outra Região sem que o cliente peça ou configure isso.

A AWS estar em conformidade não torna o sistema do cliente automaticamente conforme. É a responsabilidade compartilhada de novo.

## Registros para auditoria e monitoramento
• Amazon CloudWatch Logs: guarda registros de aplicações e serviços.
• VPC Flow Logs: registra o tráfego de rede.
• Logs de acesso do S3: registram pedidos feitos a um bucket.
• AWS CloudTrail: registra ações na conta.

Guarde os registros em uma conta separada e com acesso restrito. Assim, quem administra um sistema não consegue apagar as provas do que fez.

## Questões
Q: Um auditor pede o relatório SOC dos data centers da AWS. Onde a empresa o encontra?
- AWS Config
+ AWS Artifact
- Amazon Inspector
- AWS Trusted Advisor
E: O Artifact oferece relatórios de conformidade da AWS sob demanda.
Q: Uma instância EC2 foi encerrada, e a equipe quer saber quem fez isso. Qual serviço mostra?
+ AWS CloudTrail
- Amazon CloudWatch
- AWS Budgets
- Amazon Macie
E: O CloudTrail registra as ações na conta, com identidade, horário e origem.
Q: Uma empresa precisa verificar continuamente se todos os volumes estão criptografados. Qual serviço avalia essa regra?
- AWS Artifact
- AWS Shield
- Amazon Detective
+ AWS Config
E: O Config registra a configuração dos recursos e avalia regras de conformidade.
Q: Uma organização quer impedir que qualquer conta-membro use determinadas Regiões, inclusive por administradores locais. O que deve usar?
- Um grupo do IAM em cada conta
- Um security group por Região
+ Uma política de controle de serviço (SCP)
- Um alerta do AWS Budgets
E: SCPs do AWS Organizations limitam o máximo de permissões nas contas-membro.
Q: Uma empresa vai criar um ambiente com várias contas e quer partir de uma configuração recomendada, com controles prontos. Qual serviço usar?
- AWS CloudHSM
+ AWS Control Tower
- AWS CodePipeline
- Amazon Lightsail
E: O Control Tower monta e governa uma landing zone com boas práticas.
Q: Qual é a diferença entre AWS CloudTrail e AWS Config?
- O CloudTrail mede a CPU, e o Config envia e-mails
- O CloudTrail guarda senhas, e o Config guarda chaves
- Os dois fazem exatamente a mesma tarefa
+ O CloudTrail registra ações, e o Config registra configurações
E: CloudTrail responde quem fez. Config responde como o recurso está e como estava.
Q: Uma empresa quer que as equipes criem apenas produtos de TI aprovados, escolhidos em uma lista. Qual serviço atende?
+ AWS Service Catalog
- Amazon Route 53
- AWS X-Ray
- Amazon Kinesis
E: O Service Catalog oferece produtos aprovados e padronizados.
Q: Qual serviço ajuda a coletar evidências para auditorias da própria empresa?
- AWS Global Accelerator
- AWS Compute Optimizer
+ AWS Audit Manager
- Amazon Connect
E: O Audit Manager reúne evidências do uso da AWS. O Artifact entrega relatórios sobre a própria AWS.
Q: Por quanto tempo o histórico de eventos do CloudTrail fica disponível sem criar uma trilha?
- 24 horas
+ 90 dias
- 1 ano
- 7 anos
E: O histórico cobre 90 dias de eventos de gerenciamento. Para guardar por mais tempo, crie uma trilha com destino no S3.
Q: A AWS tem certificação para uma norma de segurança. O que isso significa para um sistema criado por um cliente?
- O sistema já está certificado automaticamente
- O cliente não precisa mais controlar acessos
- A norma deixa de valer para o cliente
+ O cliente ainda precisa configurar e comprovar a sua parte
E: A conformidade também é compartilhada. A AWS comprova a infraestrutura, e o cliente, o próprio sistema.

## Flashcards
F: Para que serve o AWS Artifact?
V: Baixar relatórios de conformidade da AWS e gerenciar acordos.
F: Para que serve o AWS CloudTrail?
V: Registrar quem fez o quê, quando e de onde na conta.
F: Para que serve o AWS Config?
V: Registrar configurações de recursos e avaliar regras.
F: Para que serve o AWS Organizations?
V: Administrar várias contas, com fatura consolidada e políticas.
F: O que é uma SCP?
V: Política que define o máximo de permissões nas contas-membro. Não concede acesso.
F: Para que serve o AWS Control Tower?
V: Montar e governar um ambiente de várias contas com boas práticas.
F: Para que serve o AWS Audit Manager?
V: Coletar evidências para auditorias da empresa.
F: Para que serve o AWS Service Catalog?
V: Oferecer às equipes um catálogo de produtos de TI aprovados.
F: Para que serve o AWS RAM?
V: Compartilhar recursos entre contas.
F: Quem escolhe a Região em que os dados ficam?
V: O cliente.
