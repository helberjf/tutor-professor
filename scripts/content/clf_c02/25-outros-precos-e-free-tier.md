# 25. Preços de armazenamento, rede, banco e Free Tier

## Mapa da aula
Além da computação, você precisa saber o que é cobrado em outros serviços:
• armazenamento;
• transferência de dados;
• bancos e serverless;
• AWS Free Tier;
• serviços sem custo próprio.

Não decore valores. Entenda o que faz a conta subir.

## Preço do Amazon S3
O custo do S3 depende de:
• quantidade guardada;
• classe de armazenamento;
• número e tipo de requisições;
• recuperação de dados, em classes de acesso raro;
• transferência para fora;
• recursos adicionais, como replicação.

Classes mais baratas para guardar costumam cobrar para recuperar e ter prazo mínimo. Por isso, colocar dados muito acessados em uma classe de arquivo pode sair mais caro.

## Preço do EBS e do EFS
Amazon EBS: você paga pelo espaço reservado, mesmo vazio, e pelos snapshots. Um volume esquecido continua sendo cobrado depois que a instância é encerrada, se não for apagado.

Amazon EFS: você paga pelo espaço usado e pelas leituras e gravações, conforme a configuração.

## Transferência de dados
A regra geral:
• entrada da internet para a AWS: em geral, sem cobrança;
• saída da AWS para a internet: cobrada, com 100 GB gratuitos por mês somando os serviços;
• entre Regiões: cobrada;
• entre zonas de disponibilidade: cobrada em muitos casos;
• do S3 para o CloudFront: sem cobrança.

A frase mais útil: entrar costuma ser grátis, sair custa.

## Preço de serviços serverless e de bancos
• AWS Lambda: requisições e tempo de execução.
• Amazon DynamoDB: leituras, gravações e armazenamento.
• Amazon SQS e SNS: quantidade de requisições ou mensagens.
• Amazon RDS: horas da instância, armazenamento, backups adicionais e transferência.
• Amazon Athena: dados lidos nas consultas.

## AWS Free Tier
O Free Tier permite experimentar. As contas novas recebem créditos: 100 dólares no cadastro e até mais 100 dólares ao concluir atividades.

Ao criar a conta, escolhe-se um plano:
• plano gratuito: termina em 6 meses ou quando os créditos acabam, o que vier antes;
• plano pago: acesso completo, com cobrança do que passar dos créditos.

Há também ofertas sempre gratuitas, com limite mensal, como 1 milhão de requisições do Lambda.

Materiais antigos falam em "12 meses grátis", modelo das contas criadas antes de julho de 2025.

## Serviços sem custo próprio
Alguns serviços não cobram pelo uso em si:
• AWS IAM;
• AWS Organizations e a fatura consolidada;
• Amazon VPC, mas o NAT gateway e outros componentes são cobrados;
• AWS CloudFormation, Elastic Beanstalk e Auto Scaling, em que você paga pelos recursos criados.

A prova gosta da ideia: "a ferramenta não custa, os recursos que ela cria custam".

## O que faz a conta subir sem perceber
• Volumes EBS e snapshots esquecidos.
• Instâncias ligadas fora do horário.
• NAT gateway processando muito tráfego.
• Endereços IPv4 públicos, que são cobrados por hora.
• Dados saindo para a internet ou para outra Região.
• Logs guardados para sempre.

Um alerta no AWS Budgets ajuda a descobrir cedo.

## Como resolver questões de preço
1. Identifique o serviço.
2. Pergunte o que ele mede: tempo, espaço, requisições ou dados transferidos.
3. Em transferência, veja a direção.
4. Em armazenamento, veja a frequência de acesso e o prazo de guarda.
5. Desconfie de opções que prometem "sempre grátis" para recursos como instâncias e discos.

## Questões
Q: Qual transferência de dados costuma ser gratuita?
- Da AWS para a internet, sem limite
+ Da internet para a AWS
- Entre duas Regiões
- Do S3 para um computador no escritório, sem limite
E: A entrada costuma não ser cobrada. A saída é cobrada após a faixa gratuita.
Q: Uma instância foi encerrada, mas o volume EBS permaneceu. O que acontece com a cobrança?
+ O volume continua sendo cobrado
- Toda a cobrança termina
- O volume vira um objeto do S3
- A cobrança passa para o AWS Backup
E: O EBS cobra pelo espaço reservado enquanto o volume existir.
Q: Como o AWS Lambda é cobrado?
- Por servidor contratado por mês
- Por número de desenvolvedores
- Por quantidade de Regiões na conta
+ Por requisições e tempo de execução
E: Além disso, a memória configurada influencia o preço do tempo.
Q: Qual fator influencia o custo do Amazon S3?
- O número de usuários do IAM
- A cor da interface do console
+ A classe de armazenamento escolhida
- O número de contas na organização
E: O custo considera quantidade, classe, requisições, recuperação e transferência.
Q: Uma equipe usa o AWS CloudFormation para criar instâncias EC2. O que será cobrado?
- Uma taxa por linha do modelo
+ As instâncias criadas
- O CloudFormation, e não as instâncias
- Nada, porque a criação foi automática
E: O CloudFormation em geral não tem custo próprio; os recursos têm.
Q: Uma conta nova escolheu o plano gratuito do Free Tier. Quando ele termina?
- Após 12 meses, sempre
- Após a primeira instância
- Nunca
+ Em 6 meses ou quando os créditos acabarem
E: Vale o que ocorrer primeiro. Depois, é preciso mudar para o plano pago para continuar.
Q: Qual serviço de gestão de contas não tem custo adicional?
+ AWS Organizations
- Amazon Redshift
- AWS Shield Advanced
- Amazon EC2
E: O Organizations e a fatura consolidada não têm custo próprio.
Q: Uma empresa quer reduzir o custo de saída de dados de imagens do S3 para usuários no mundo todo. Qual mudança ajuda?
- Trocar o S3 por volumes EBS
- Copiar as imagens para todas as Regiões
+ Entregar as imagens pelo Amazon CloudFront
- Desligar o versionamento do bucket
E: A transferência do S3 para o CloudFront não é cobrada, e o cache reduz os pedidos à origem.
Q: Dados acessados todos os dias foram colocados em uma classe de arquivamento do S3, e a conta subiu. Por quê?
- Porque classes de arquivo proíbem leitura
+ Porque a recuperação de dados é cobrada
- Porque o S3 cobra por usuário
- Porque a durabilidade diminuiu
E: Classes de acesso raro têm armazenamento barato e recuperação cobrada.
Q: Qual item costuma gerar custo sem ser percebido?
- Um grupo do IAM
- Uma unidade organizacional
- Uma VPC sem recursos
+ Um NAT gateway ligado sem necessidade
E: O NAT gateway cobra por hora e por dados processados. Os demais não têm custo próprio.

## Flashcards
F: Entrada ou saída de dados: qual costuma ser cobrada?
V: Saída para a internet.
F: Quanto de saída para a internet é gratuito por mês?
V: 100 GB, somando os serviços da AWS.
F: O EBS cobra pelo espaço usado ou reservado?
V: Reservado.
F: Do que depende o preço do S3?
V: Quantidade, classe, requisições, recuperação e transferência.
F: Quais créditos uma conta nova recebe?
V: 100 dólares no cadastro e até mais 100 ao concluir atividades.
F: Quando termina o plano gratuito do Free Tier?
V: Em 6 meses ou quando os créditos acabam.
F: O que são ofertas sempre gratuitas?
V: Uso mensal limitado sem cobrança, como 1 milhão de requisições do Lambda.
F: O CloudFormation é cobrado?
V: Em geral não. Você paga pelos recursos criados.
F: A transferência do S3 para o CloudFront é cobrada?
V: Não.
F: Como o Athena é cobrado?
V: Pelos dados lidos nas consultas.
