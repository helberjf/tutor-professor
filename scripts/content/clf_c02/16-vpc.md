# 16. Amazon VPC: a rede na nuvem

## Mapa da aula
A Amazon Virtual Private Cloud (VPC) é a sua rede privada na AWS. Você verá:
• VPC, subnets e tabelas de rotas;
• internet gateway e NAT gateway;
• security groups e network ACLs;
• VPC endpoints e AWS PrivateLink;
• peering e AWS Transit Gateway.

## VPC e subnets
A VPC é uma rede isolada, em uma Região, com uma faixa de endereços IP escolhida por você.

A subnet é uma parte da VPC e fica em uma única zona de disponibilidade.

Para alta disponibilidade, crie subnets em zonas diferentes e distribua os recursos entre elas.

## Subnet pública e subnet privada
• Pública: tem uma rota para a internet. Abriga recursos que recebem visitantes, como o balanceador de carga.
• Privada: não tem rota direta para a internet. Abriga bancos e sistemas internos.

O que torna uma subnet pública é a tabela de rotas com caminho para um internet gateway.

Exemplo clássico: balanceador na subnet pública; servidores e banco na privada.

## Internet gateway e NAT gateway
Internet gateway: conecta a VPC à internet, nos dois sentidos.

NAT gateway: permite que recursos de uma subnet privada iniciem conexões com a internet, por exemplo para baixar atualizações, sem que a internet inicie conexões com eles.

Dica: "sair sem ser acessado de fora" indica NAT gateway.

## Tabela de rotas
A tabela de rotas diz para onde vai o tráfego. Cada subnet é associada a uma tabela.

Exemplo: o tráfego para a internet vai ao internet gateway; o tráfego interno permanece na VPC.

Se um recurso não consegue acessar a internet, verifique a rota, o endereço IP público e as regras de segurança.

## Security group e network ACL
Dois níveis de proteção:
• security group: na instância, stateful, só regras de permissão;
• network ACL: na subnet, stateless, permite e nega.

Padrão de um security group novo: nenhuma entrada permitida e toda saída permitida.

Os dois podem ser usados juntos. Na prática, o security group é o controle principal.

## VPC endpoints e AWS PrivateLink
Um VPC endpoint permite acessar serviços da AWS sem passar pela internet pública.

• Gateway endpoint: para Amazon S3 e Amazon DynamoDB.
• Interface endpoint: para muitos outros serviços, usando o AWS PrivateLink.

O AWS PrivateLink também permite acessar serviços de outras empresas ou contas de forma privada.

Palavras-chave: "acesso privado a um serviço", "sem internet pública".

## Ligar várias redes
• VPC peering: liga duas VPCs diretamente. Não é transitivo: se a rede 1 fala com a 2, e a 2 com a 3, a 1 não fala com a 3.
• AWS Transit Gateway: funciona como um ponto central que liga muitas VPCs e redes locais.

Poucas VPCs: peering. Muitas VPCs e conexões: Transit Gateway.

## VPC Flow Logs e resumo
O VPC Flow Logs registra informações sobre o tráfego de rede: origem, destino, porta e se foi aceito ou recusado. Ajuda a investigar problemas e acessos suspeitos.

Resumo:
• rede privada: VPC;
• parte da rede em uma zona: subnet;
• porta para a internet: internet gateway;
• saída segura da subnet privada: NAT gateway;
• acesso privado a serviços: VPC endpoint;
• ponto central entre redes: Transit Gateway.

## Questões
Q: Servidores em uma subnet privada precisam baixar atualizações da internet sem receber conexões de fora. O que usar?
- Internet gateway diretamente nos servidores
- VPC peering
+ NAT gateway
- AWS Shield
E: O NAT gateway permite conexões iniciadas de dentro e impede as iniciadas de fora.
Q: O que torna uma subnet pública?
+ Uma rota para um internet gateway
- O uso de instâncias maiores
- A presença de um banco de dados
- Um certificado TLS
E: A tabela de rotas com caminho para o internet gateway define a subnet pública.
Q: Uma empresa tem 60 VPCs e várias redes locais e quer um ponto central de conexão. Qual serviço usar?
- NAT gateway
- Amazon CloudFront
- VPC peering entre todas
+ AWS Transit Gateway
E: O Transit Gateway reduz a quantidade de ligações, que seria enorme com peering.
Q: Uma aplicação em subnet privada precisa acessar o Amazon S3 sem usar a internet pública. Qual recurso atende?
- Internet gateway
+ VPC endpoint
- Elastic IP
- Amazon Route 53
E: O gateway endpoint oferece um caminho privado para o S3 e o DynamoDB.
Q: Onde uma empresa deve colocar o banco de dados de um site para reduzir a exposição?
- Em uma subnet pública
- Em um ponto de presença
+ Em uma subnet privada
- Fora da VPC, com acesso aberto
E: O banco não precisa receber visitantes da internet; apenas os servidores da aplicação falam com ele.
Q: Em quantas zonas de disponibilidade fica uma subnet?
- Em todas as da Região
+ Em uma
- Em duas
- Em três
E: A VPC abrange a Região, e cada subnet fica em uma única zona.
Q: Qual recurso registra o tráfego de rede aceito e recusado na VPC?
- AWS Artifact
- AWS CloudTrail
- Amazon Macie
+ VPC Flow Logs
E: O Flow Logs mostra origem, destino, porta e resultado. O CloudTrail registra ações na conta.
Q: Qual serviço permite acessar de forma privada um serviço oferecido por outra empresa na AWS?
+ AWS PrivateLink
- AWS Direct Connect
- Amazon Lightsail
- AWS Snowball Edge
E: O PrivateLink cria um ponto de acesso privado na sua VPC, sem usar a internet pública.
Q: A VPC 1 tem peering com a VPC 2, e a VPC 2 com a VPC 3. O que é verdade?
- A VPC 1 acessa a VPC 3 automaticamente
- As três formam uma única VPC
+ A VPC 1 não acessa a VPC 3 por esse caminho
- O peering deixa de funcionar
E: O peering não é transitivo. Seria preciso outra ligação ou um Transit Gateway.
Q: Um security group acabou de ser criado, sem alterações. Qual é o comportamento padrão dele?
- Permite toda entrada e bloqueia toda saída
+ Bloqueia toda entrada e permite toda saída
- Permite todo o tráfego
- Bloqueia todo o tráfego
E: É preciso criar regras para liberar a entrada desejada.

## Flashcards
F: O que é uma VPC?
V: Rede privada e isolada na AWS, criada em uma Região.
F: O que é uma subnet?
V: Parte da VPC que fica em uma única zona de disponibilidade.
F: O que é um internet gateway?
V: Componente que liga a VPC à internet.
F: O que é um NAT gateway?
V: Permite que a subnet privada acesse a internet sem receber conexões iniciadas de fora.
F: O que é um VPC endpoint?
V: Acesso privado a serviços da AWS, sem internet pública.
F: Quais serviços usam gateway endpoint?
V: Amazon S3 e Amazon DynamoDB.
F: O que é VPC peering?
V: Ligação direta entre duas VPCs, não transitiva.
F: Para que serve o AWS Transit Gateway?
V: Ponto central que liga muitas VPCs e redes locais.
F: Para que serve o VPC Flow Logs?
V: Registrar informações do tráfego de rede.
F: Onde colocar bancos de dados: subnet pública ou privada?
V: Privada.
