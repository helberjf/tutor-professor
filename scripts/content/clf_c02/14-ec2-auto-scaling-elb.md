# 14. Amazon EC2, Auto Scaling e balanceamento de carga

## Mapa da aula
O Amazon EC2 oferece servidores virtuais. Nesta aula você verá:
• o que forma uma instância;
• as famílias de instância;
• como o Auto Scaling ajusta a quantidade;
• como o Elastic Load Balancing distribui o tráfego;
• quando escolher Lightsail e AWS Batch.

Os modelos de compra (sob demanda, spot, Savings Plans) ficam na aula 24.

## O que é uma instância EC2
Uma instância é um servidor virtual. Ao criá-la, você escolhe:
• a AMI, imagem com o sistema operacional e os programas;
• o tipo, que define CPU, memória e rede;
• a rede (VPC e subnet);
• o armazenamento;
• o security group, que controla o tráfego;
• a role do IAM, se ela acessar outros serviços.

Você tem controle total sobre o sistema operacional. Em troca, cuida das atualizações dele.

## Famílias de instância
• Uso geral: equilíbrio entre CPU, memória e rede. Sites e aplicações comuns.
• Otimizada para computação: muita CPU. Processamento em lote, jogos, modelagem científica.
• Otimizada para memória: muita memória. Bancos grandes e análise em memória.
• Computação acelerada: usa GPU. Aprendizado de máquina e gráficos.
• Otimizada para armazenamento: leitura e escrita intensas em discos locais. Data warehouses e bancos com muito acesso a disco.

A questão costuma descrever o gargalo. "Processa grandes conjuntos de dados em memória" indica otimizada para memória.

## Armazenamento da instância
• Amazon EBS: disco de rede que permanece quando a instância é parada.
• Instance store: disco físico do servidor, muito rápido, mas temporário. O dado se perde quando a instância é parada ou encerrada.

A aula 19 detalha os dois.

## Amazon EC2 Auto Scaling
O Auto Scaling mantém a quantidade certa de instâncias. Você define mínimo, desejado e máximo.

Ele:
• acrescenta instâncias quando a demanda sobe;
• remove quando a demanda cai;
• substitui instâncias com problema.

Isso é elasticidade, com escala horizontal. O serviço não tem custo próprio: você paga pelas instâncias.

Tipos de escala: por métrica (dinâmica), por horário (agendada) e por previsão (preditiva).

## Elastic Load Balancing
O balanceador recebe o tráfego e distribui entre os destinos saudáveis, em várias zonas.

Tipos:
• Application Load Balancer: HTTP e HTTPS. Encaminha por caminho ou domínio.
• Network Load Balancer: TCP e UDP, com altíssimo desempenho e IP fixo por zona.
• Gateway Load Balancer: distribui tráfego para equipamentos virtuais de segurança, como firewalls.

Se uma instância parar de responder, o balanceador deixa de enviar tráfego a ela.

## Auto Scaling e balanceador juntos
O balanceador distribui, e o Auto Scaling ajusta a quantidade.

Exemplo: em uma promoção, a CPU passa de 60%. O Auto Scaling cria três instâncias, e o balanceador passa a usá-las. À noite, as três são removidas.

O par oferece alta disponibilidade, quando há várias zonas, e elasticidade.

## Amazon Lightsail e AWS Batch
Amazon Lightsail: servidores simples, com preço mensal previsível. Bom para sites pequenos, blogs e quem está começando.

AWS Batch: executa trabalhos em lote, como processar milhares de arquivos. Ele cria a capacidade necessária e organiza a fila de trabalhos.

## Como escolher
• Controle total do servidor: EC2.
• Site simples com preço fixo: Lightsail.
• Publicar código sem cuidar do ambiente: Elastic Beanstalk.
• Muitos trabalhos em lote: AWS Batch.
• Código curto acionado por eventos: Lambda (aula 15).

## Questões
Q: Uma aplicação precisa de controle total sobre o sistema operacional do servidor. Qual serviço usar?
- AWS Lambda
+ Amazon EC2
- Amazon DynamoDB
- AWS Fargate
E: No EC2, o cliente administra o sistema operacional. Lambda e Fargate escondem os servidores.
Q: Um sistema analisa grandes conjuntos de dados mantidos na memória. Qual família de instância é a mais adequada?
- Otimizada para computação
- Otimizada para armazenamento
+ Otimizada para memória
- Computação acelerada
E: A característica que decide é o volume de dados em memória.
Q: Qual recurso acrescenta e remove instâncias conforme a demanda?
+ Amazon EC2 Auto Scaling
- Elastic Load Balancing
- Amazon Machine Image
- AWS CloudTrail
E: O Auto Scaling muda a quantidade. O balanceador distribui o tráfego entre as instâncias existentes.
Q: Uma loja quer dividir o tráfego HTTP entre servidores de duas zonas e encaminhar por caminho da URL. Qual recurso usar?
- Network Load Balancer
- Gateway Load Balancer
- AWS Direct Connect
+ Application Load Balancer
E: O Application Load Balancer entende HTTP e pode encaminhar por caminho ou domínio.
Q: O que é uma AMI?
- Um tipo de disco temporário
+ Uma imagem usada para criar instâncias
- Um plano de desconto
- Um firewall de aplicação
E: A Amazon Machine Image contém o sistema operacional e os programas iniciais.
Q: Um pequeno negócio quer hospedar um site simples com preço mensal previsível. Qual serviço é o mais indicado?
- AWS Batch
- AWS Outposts
+ Amazon Lightsail
- Amazon EMR
E: O Lightsail reúne servidor, armazenamento e rede em planos simples.
Q: Uma instância de um Auto Scaling group parou de funcionar. O que o serviço faz?
- Envia a fatura final
- Aguarda uma ação manual
- Muda a aplicação de Região
+ Substitui a instância por uma nova
E: O Auto Scaling verifica a saúde das instâncias e mantém a quantidade desejada.
Q: Uma empresa precisa processar toda noite milhares de arquivos em trabalhos em lote. Qual serviço foi feito para isso?
+ AWS Batch
- Amazon Route 53
- Amazon Lightsail
- Elastic Load Balancing
E: O AWS Batch organiza a fila de trabalhos e cria a capacidade de computação necessária.
Q: Qual família de instância é a mais indicada para treinar modelos de aprendizado de máquina com GPU?
- Uso geral
+ Computação acelerada
- Otimizada para memória
- Otimizada para armazenamento
E: Instâncias de computação acelerada têm GPUs ou outros aceleradores.
Q: O que acontece com os dados de um instance store quando a instância é encerrada?
- São copiados para o S3
- Ficam guardados por 90 dias
+ São perdidos
- Passam para outra instância
E: O instance store é temporário. Para dados que precisam permanecer, use EBS, EFS ou S3.

## Flashcards
F: O que é uma instância EC2?
V: Um servidor virtual na AWS, com controle do sistema operacional pelo cliente.
F: O que é uma AMI?
V: Imagem com sistema operacional e programas usada para criar instâncias.
F: Quando usar instância otimizada para computação?
V: Quando o trabalho depende de muita CPU.
F: Quando usar instância otimizada para memória?
V: Quando há grandes volumes de dados em memória.
F: O que faz o EC2 Auto Scaling?
V: Ajusta a quantidade de instâncias e substitui as que falham.
F: O que faz o Elastic Load Balancing?
V: Distribui o tráfego entre destinos saudáveis.
F: Quando usar o Application Load Balancer?
V: Para tráfego HTTP e HTTPS.
F: Quando usar o Network Load Balancer?
V: Para TCP e UDP com altíssimo desempenho.
F: Para que serve o Amazon Lightsail?
V: Sites e aplicações simples com preço mensal previsível.
F: Para que serve o AWS Batch?
V: Executar trabalhos em lote.
