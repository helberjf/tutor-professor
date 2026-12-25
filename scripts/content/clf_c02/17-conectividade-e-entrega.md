# 17. Conectividade e entrega de conteúdo

## Mapa da aula
Esta aula reúne os serviços que ligam pessoas e empresas à AWS:
• Amazon Route 53;
• Amazon CloudFront e AWS Global Accelerator;
• AWS VPN e AWS Direct Connect;
• Amazon API Gateway.

O foco é diferenciar pares parecidos.

## Amazon Route 53
O Amazon Route 53 é o serviço de DNS. Ele traduz um nome, como exemplo.com, para o endereço do servidor.

Também permite:
• registrar domínios;
• verificar a saúde de um destino;
• direcionar o tráfego conforme regras.

Algumas políticas de roteamento:
• simples: um destino;
• ponderada: divide por porcentagem;
• por latência: envia para a Região com menor latência;
• failover: usa um destino reserva em caso de falha;
• por geolocalização: decide pelo local do usuário.

## Amazon CloudFront
O Amazon CloudFront é a rede de entrega de conteúdo (CDN). Ele guarda cópias de arquivos nos pontos de presença.

Na primeira visita, o arquivo vem da origem, como um bucket do S3. Nas seguintes, vem do ponto mais próximo.

Benefícios: menos latência, menos carga na origem e integração com AWS WAF e AWS Shield.

Palavras-chave: "conteúdo em cache", "vídeos e imagens para usuários no mundo todo", "CDN".

## AWS Global Accelerator
O AWS Global Accelerator recebe o tráfego no ponto de presença mais próximo e o leva pela rede da AWS até a aplicação. Oferece dois endereços IP fixos.

Ele não guarda conteúdo em cache.

Compare:
• CloudFront: conteúdo web, com cache;
• Global Accelerator: aplicações TCP ou UDP, IP fixo e troca rápida entre Regiões.

## AWS VPN
• AWS Site-to-Site VPN: liga a rede da empresa à VPC por um túnel criptografado na internet.
• AWS Client VPN: liga o computador de cada pessoa à rede, útil no trabalho remoto.

É rápida de configurar e tem custo menor. O desempenho depende da internet.

## AWS Direct Connect
O AWS Direct Connect é uma conexão física dedicada entre a empresa e a AWS.

Vantagens: desempenho estável, tráfego fora da internet pública e bom custo para grandes volumes.

Limites: leva mais tempo para instalar e não criptografa por padrão. Uma VPN pode ser usada sobre ele ou como reserva.

Compare:
• rápido e barato, pela internet: VPN;
• desempenho constante e privado: Direct Connect.

## Amazon API Gateway
O Amazon API Gateway cria e administra APIs. É a porta de entrada de aplicações, muito usada com o AWS Lambda.

Ele controla acesso, limita a quantidade de requisições e acompanha o uso.

Exemplo: o aplicativo de celular chama a API, e o API Gateway aciona uma função Lambda.

## Juntando as peças
Um site global pode funcionar assim:
1. O Route 53 traduz o domínio.
2. O CloudFront entrega imagens e páginas perto do usuário.
3. O AWS WAF filtra pedidos suspeitos.
4. O API Gateway recebe chamadas do aplicativo.
5. O escritório acessa o sistema interno por VPN ou Direct Connect.

## Palavras que decidem
• "Nome de domínio" ou "DNS": Route 53.
• "Cache perto do usuário": CloudFront.
• "IP fixo global" ou "UDP": Global Accelerator.
• "Túnel criptografado pela internet": VPN.
• "Conexão física dedicada": Direct Connect.
• "Criar e publicar APIs": API Gateway.

## Questões
Q: Uma empresa quer registrar um domínio e direcionar usuários para seu site. Qual serviço usar?
+ Amazon Route 53
- Amazon CloudFront
- AWS Direct Connect
- Amazon API Gateway
E: O Route 53 registra domínios e responde consultas de DNS.
Q: Usuários de vários países reclamam da demora ao carregar imagens de um site hospedado em uma única Região. Qual serviço ajuda mais?
- AWS Client VPN
- Amazon EBS
+ Amazon CloudFront
- AWS Transit Gateway
E: O CloudFront guarda cópias nos pontos de presença, perto dos usuários.
Q: Um banco precisa de conexão com a AWS com desempenho constante e sem passar pela internet pública. O que deve contratar?
- AWS Site-to-Site VPN
- Internet gateway
- Amazon Route 53
+ AWS Direct Connect
E: O Direct Connect é uma ligação física dedicada. A VPN passa pela internet.
Q: Uma empresa precisa ligar o escritório à VPC ainda esta semana, com criptografia e baixo custo. Qual opção é a mais adequada?
- AWS Direct Connect
+ AWS Site-to-Site VPN
- AWS Outposts
- Amazon CloudFront
E: A VPN é rápida de configurar e usa a internet com criptografia. O Direct Connect leva mais tempo.
Q: Funcionários em casa precisam acessar com segurança a rede privada na AWS a partir de seus computadores. Qual serviço atende?
- Amazon Route 53
- AWS Global Accelerator
+ AWS Client VPN
- NAT gateway
E: O Client VPN liga dispositivos individuais. O Site-to-Site liga redes inteiras.
Q: Um jogo online usa UDP e precisa de endereços IP fixos e baixa latência global. Qual serviço é o mais indicado?
+ AWS Global Accelerator
- Amazon S3
- Amazon API Gateway
- AWS Artifact
E: O Global Accelerator oferece IPs fixos e leva o tráfego TCP e UDP pela rede da AWS.
Q: Qual serviço cria e administra APIs que acionam funções Lambda?
- Amazon Redshift
- Elastic IP
- AWS Config
+ Amazon API Gateway
E: O API Gateway é a porta de entrada das APIs, com controle de acesso e de volume.
Q: Qual política do Route 53 envia o usuário para um destino reserva quando o principal falha?
- Ponderada
+ Failover
- Geolocalização
- Simples
E: O failover usa verificações de saúde para mudar o destino.
Q: Qual é a principal diferença entre CloudFront e Global Accelerator?
- O CloudFront só funciona no Brasil
- O Global Accelerator registra domínios
+ O CloudFront guarda conteúdo em cache
- Os dois exigem uma VPN
E: O Global Accelerator melhora o caminho do tráfego, sem cache.
Q: Onde o CloudFront guarda as cópias dos arquivos?
- Em volumes EBS do cliente
- No data center do cliente
- Em uma subnet privada
+ Nos pontos de presença
E: Os pontos de presença ficam em muitas cidades e reduzem a distância até o usuário.

## Flashcards
F: Para que serve o Amazon Route 53?
V: DNS, registro de domínios e direcionamento de tráfego.
F: Para que serve o Amazon CloudFront?
V: Entregar conteúdo com cache perto dos usuários (CDN).
F: Para que serve o AWS Global Accelerator?
V: Levar tráfego TCP e UDP pela rede da AWS, com IPs fixos e sem cache.
F: O que é a AWS Site-to-Site VPN?
V: Túnel criptografado pela internet entre a rede da empresa e a VPC.
F: O que é a AWS Client VPN?
V: Acesso seguro de computadores individuais à rede.
F: O que é o AWS Direct Connect?
V: Conexão física dedicada entre a empresa e a AWS.
F: VPN ou Direct Connect: qual fica pronta mais rápido?
V: VPN.
F: Para que serve o Amazon API Gateway?
V: Criar, publicar e controlar APIs.
F: O que faz o roteamento por latência no Route 53?
V: Envia o usuário para a Região com menor latência.
F: O que é uma CDN?
V: Rede de servidores que entrega conteúdo a partir de locais próximos dos usuários.
