# 23. Monitoramento e gestão

## Mapa da aula
Depois de criar recursos, é preciso acompanhá-los. Nesta aula:
• Amazon CloudWatch;
• AWS Health Dashboard;
• AWS Trusted Advisor;
• AWS Systems Manager;
• Service Quotas e outros;
• como diferenciar CloudWatch, CloudTrail e Config.

## Amazon CloudWatch
O Amazon CloudWatch acompanha recursos e aplicações. Seus componentes:
• métricas: números ao longo do tempo, como uso de CPU;
• alarmes: avisam ou agem quando um limite é passado;
• logs: registros de aplicações e serviços;
• painéis: gráficos em uma tela.

Exemplo: um alarme avisa por SNS quando a CPU passa de 80% por cinco minutos.

Atenção: o uso de memória de uma instância EC2 não aparece por padrão. É preciso instalar o agente do CloudWatch.

## CloudWatch, CloudTrail e Config
• CloudWatch: como está o desempenho? Métricas, logs e alarmes.
• CloudTrail: quem fez a ação? Auditoria.
• Config: como o recurso está configurado e o que mudou? Conformidade.

Se a questão fala em lentidão ou CPU, é CloudWatch. Se fala em descobrir quem apagou, é CloudTrail. Se fala em verificar se segue uma regra, é Config.

## AWS Health Dashboard
O AWS Health Dashboard informa eventos da AWS:
• a visão pública mostra a situação dos serviços em todas as Regiões;
• a visão da conta mostra eventos que afetam os seus recursos, como uma manutenção programada.

Dica: "a AWS está com problema em um serviço?" indica Health Dashboard.

## AWS Trusted Advisor
O AWS Trusted Advisor examina a conta e recomenda melhorias em categorias como:
• otimização de custos;
• performance;
• segurança;
• tolerância a falhas;
• limites de serviço;
• excelência operacional.

No plano de suporte básico, há um conjunto reduzido de verificações. A lista completa exige um plano pago que a inclua, como o Business Support+.

Exemplo de aviso: "há instâncias com pouco uso" ou "o usuário root está sem MFA".

## AWS Systems Manager
O AWS Systems Manager administra servidores na AWS e no local, em escala. Recursos:
• Session Manager: acesso ao servidor sem abrir portas nem usar chaves SSH;
• Patch Manager: aplica correções;
• Run Command: executa comandos em muitos servidores;
• Parameter Store: guarda configurações.

Palavras-chave: "aplicar correções em centenas de servidores", "acessar sem SSH".

## Service Quotas e AWS License Manager
Service Quotas: mostra os limites de cada serviço na conta e permite pedir aumento. Exemplo: quantidade de instâncias em uma Região.

AWS License Manager: acompanha licenças de software.

Se uma criação falha porque o limite foi atingido, a solução é pedir aumento da cota.

## AWS Compute Optimizer e Well-Architected Tool
AWS Compute Optimizer: recomenda tamanho e tipo de recursos com base no uso.

AWS Well-Architected Tool: avalia um sistema por meio de perguntas sobre os seis pilares.

Compare com o Trusted Advisor:
• Trusted Advisor: verificações automáticas da conta;
• Compute Optimizer: foco em dimensionamento;
• Well-Architected Tool: revisão guiada, respondida pela equipe.

## Resumo por pergunta
• Está lento? CloudWatch.
• Quem mudou? CloudTrail.
• Está conforme a regra? Config.
• A AWS tem um incidente? Health Dashboard.
• O que posso melhorar? Trusted Advisor.
• Como corrigir muitos servidores? Systems Manager.
• Atingi um limite? Service Quotas.

## Questões
Q: Uma equipe quer ser avisada quando a CPU de um servidor passar de 80%. Qual serviço usar?
- AWS CloudTrail
- AWS Artifact
- AWS Config
+ Amazon CloudWatch
E: O CloudWatch reúne métricas e alarmes.
Q: Qual serviço examina a conta e recomenda melhorias de custo, segurança e tolerância a falhas?
+ AWS Trusted Advisor
- Amazon Inspector
- AWS CodeBuild
- AWS Direct Connect
E: O Trusted Advisor compara a conta com boas práticas em várias categorias.
Q: Uma empresa precisa aplicar correções em 500 servidores de forma automática. Qual serviço ajuda?
- AWS Budgets
+ AWS Systems Manager
- Amazon Macie
- AWS Health Dashboard
E: O Patch Manager, do Systems Manager, aplica correções em escala.
Q: Uma instância será afetada por uma manutenção programada da AWS. Onde a empresa vê esse aviso?
- Amazon Athena
- IAM Access Analyzer
+ AWS Health Dashboard
- AWS Cost Explorer
E: A visão da conta mostra eventos que afetam os recursos do cliente.
Q: Não é possível criar mais instâncias porque o limite da Região foi atingido. O que a empresa deve fazer?
- Criar um novo security group
- Ativar o AWS Shield Advanced
- Trocar a senha do root
+ Pedir aumento em Service Quotas
E: O Service Quotas mostra os limites e recebe pedidos de aumento.
Q: Qual recurso permite acessar uma instância sem abrir a porta SSH?
- Amazon Route 53
+ Session Manager
- AWS WAF
- Amazon Connect
E: O Session Manager, do Systems Manager, usa permissões do IAM e registra as sessões.
Q: O que é preciso para acompanhar o uso de memória de uma instância EC2 no CloudWatch?
+ Instalar o agente do CloudWatch
- Contratar o AWS Shield Advanced
- Mover a instância para outra Região
- Criar uma trilha do CloudTrail
E: A memória é vista de dentro do sistema operacional, por isso depende do agente.
Q: Uma configuração mudou, e a equipe quer comparar o estado atual com o anterior. Qual serviço mostra o histórico de configuração?
- Amazon CloudWatch
- AWS Trusted Advisor
+ AWS Config
- AWS Compute Optimizer
E: O Config guarda o histórico das configurações dos recursos.
Q: Clientes de vários países relatam falhas, e a equipe suspeita de um problema da própria AWS. Onde verificar primeiro?
- AWS License Manager
- Amazon Detective
- AWS CloudFormation
+ AWS Health Dashboard
E: O painel mostra a situação dos serviços por Região.
Q: Qual ferramenta faz uma revisão guiada por perguntas baseada em seis pilares?
- AWS Trusted Advisor
+ AWS Well-Architected Tool
- AWS Systems Manager
- Service Quotas
E: O Well-Architected Tool registra as respostas da equipe e aponta riscos. O Trusted Advisor faz verificações automáticas.

## Flashcards
F: Para que serve o Amazon CloudWatch?
V: Métricas, logs, alarmes e painéis de recursos e aplicações.
F: CloudWatch, CloudTrail ou Config: quem fez a ação?
V: CloudTrail.
F: CloudWatch, CloudTrail ou Config: desempenho?
V: CloudWatch.
F: CloudWatch, CloudTrail ou Config: configuração e regras?
V: Config.
F: Para que serve o AWS Health Dashboard?
V: Informar eventos da AWS que afetam serviços e recursos.
F: Para que serve o AWS Trusted Advisor?
V: Recomendar melhorias de custo, segurança, performance e outras categorias.
F: Para que serve o AWS Systems Manager?
V: Administrar servidores em escala: correções, comandos e acesso.
F: O que é o Session Manager?
V: Acesso a servidores sem abrir portas nem usar chaves SSH.
F: Para que serve o Service Quotas?
V: Ver limites dos serviços e pedir aumento.
F: Como ver a memória do EC2 no CloudWatch?
V: Instalando o agente do CloudWatch.
