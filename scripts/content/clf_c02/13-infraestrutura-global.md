# 13. Infraestrutura global da AWS

## Mapa da aula
A AWS opera data centers no mundo todo. Nesta aula você aprenderá:
• Regiões, zonas de disponibilidade e pontos de presença;
• como escolher uma Região;
• quando usar várias zonas ou várias Regiões;
• Local Zones, Wavelength e Outposts.

## Regiões
Uma Região é uma área geográfica com um conjunto de data centers. Exemplos: São Paulo (sa-east-1) e Norte da Virgínia (us-east-1).

As Regiões são isoladas entre si. Um problema em uma não deve afetar as outras.

Os dados ficam na Região escolhida, a não ser que o cliente configure uma cópia para outra.

## Zonas de disponibilidade
Uma zona de disponibilidade (AZ) é formada por um ou mais data centers com energia, rede e conexão próprias.

Cada Região tem várias zonas, no mínimo três nas Regiões atuais. Elas ficam separadas para que um incêndio ou falta de energia não atinja todas, mas próximas o bastante para ter comunicação rápida.

As zonas não compartilham pontos únicos de falha. Essa é uma frase cobrada na prova.

## Pontos de presença
Pontos de presença (edge locations) ficam em muitas cidades, perto dos usuários. Há mais pontos de presença do que Regiões.

Eles são usados por serviços como:
• Amazon CloudFront, que guarda cópias de conteúdo;
• Amazon Route 53, que responde consultas de DNS;
• AWS Global Accelerator, que recebe o tráfego perto do usuário.

Objetivo: reduzir a latência.

## Como escolher uma Região
Quatro critérios:
1. Conformidade: a lei exige que o dado fique em algum país?
2. Proximidade: onde estão os usuários?
3. Serviços disponíveis: o serviço desejado existe nessa Região?
4. Preço: os valores variam entre Regiões.

Se houver exigência legal, ela vem primeiro.

## Várias zonas de disponibilidade
Usar mais de uma zona é a forma padrão de obter alta disponibilidade.

Exemplo: dois servidores em zonas diferentes, atrás de um balanceador, e um banco Amazon RDS com cópia em outra zona (Multi-AZ).

Se uma zona falhar, a outra continua atendendo.

## Várias Regiões
Use mais de uma Região quando precisar de:
• recuperação de desastres, caso uma Região inteira fique indisponível;
• baixa latência para usuários em continentes diferentes;
• atendimento a leis sobre onde os dados ficam;
• continuidade do negócio.

Custa mais e exige copiar dados. Para resistir à falha de um data center, várias zonas já bastam.

## Local Zones, Wavelength e Outposts
• AWS Local Zones: levam computação e armazenamento para perto de grandes cidades. Úteis para latência muito baixa, como em jogos e edição de vídeo.
• AWS Wavelength: coloca recursos dentro de redes 5G das operadoras.
• AWS Outposts: equipamentos da AWS instalados no data center do cliente, com os mesmos serviços e ferramentas.

Dica: "no meu próprio data center" indica Outposts. "Rede 5G" indica Wavelength.

## Serviços globais, regionais e zonais
• Globais: IAM, Amazon Route 53, Amazon CloudFront.
• Regionais: Amazon S3, Amazon DynamoDB, AWS Lambda.
• Zonais: uma instância EC2 e um volume EBS ficam em uma única zona.

Se um recurso é zonal, a alta disponibilidade depende de você criar cópias em outras zonas. Em serviços regionais, a AWS já distribui o trabalho.

## Questões
Q: O que é uma zona de disponibilidade?
- Um escritório comercial da AWS
- Um conjunto de Regiões do mesmo continente
+ Um ou mais data centers isolados dentro de uma Região
- Um ponto de cache de conteúdo
E: Cada zona tem energia e rede próprias. O ponto de cache é a edge location.
Q: Uma lei exige que os dados de cidadãos fiquem no país. Qual critério deve vir primeiro na escolha da Região?
+ Conformidade
- Preço
- Número de pontos de presença
- Idioma do console
E: Exigências legais têm prioridade sobre preço e latência.
Q: Uma aplicação precisa continuar funcionando se um data center falhar. Qual é a abordagem padrão?
- Usar uma instância maior
- Fazer backup mensal
- Usar somente uma zona com mais discos
+ Distribuir em várias zonas de disponibilidade
E: Zonas diferentes não compartilham pontos únicos de falha.
Q: Qual recurso da infraestrutura entrega conteúdo em cache perto dos usuários?
- Zona de disponibilidade
+ Ponto de presença (edge location)
- Dedicated Host
- Subnet privada
E: O CloudFront usa pontos de presença para reduzir a latência.
Q: Uma fábrica precisa executar serviços da AWS dentro do próprio data center. Qual serviço atende?
- AWS Wavelength
- AWS Local Zones
+ AWS Outposts
- Amazon Lightsail
E: O Outposts leva equipamentos e serviços da AWS para o local do cliente.
Q: Uma empresa quer se recuperar mesmo se uma Região inteira ficar indisponível. O que ela deve planejar?
- Várias subnets na mesma zona
+ Uma cópia do ambiente em outra Região
- Um security group adicional
- Um volume EBS maior
E: Contra a falha de uma Região, é preciso ter dados e recursos em outra.
Q: Qual destes serviços é global?
- Amazon EC2
- Amazon EBS
- Amazon RDS
+ Amazon Route 53
E: Route 53, IAM e CloudFront são globais. Instâncias e volumes ficam em uma zona.
Q: Uma operadora quer aplicações com latência mínima para celulares na rede 5G. Qual opção é a indicada?
+ AWS Wavelength
- AWS Backup
- AWS Outposts
- AWS Storage Gateway
E: O Wavelength coloca recursos da AWS na borda das redes 5G.
Q: Por que os preços de um mesmo serviço podem aparecer diferentes para duas empresas brasileiras?
- Porque o preço depende do idioma da conta
- Porque a AWS define preços por setor
+ Porque elas podem usar Regiões diferentes
- Porque o preço muda a cada hora do dia
E: Os preços variam por Região. Vale comparar, considerando também latência e leis.
Q: O que acontece com os dados guardados em uma Região se o cliente não configurar cópias?
- São copiados para todas as Regiões
+ Permanecem na Região escolhida
- São movidos para a Região mais barata
- São apagados após um ano
E: O cliente controla onde os dados ficam. Cópias entre Regiões dependem de configuração.

## Flashcards
F: O que é uma Região da AWS?
V: Área geográfica com várias zonas de disponibilidade, isolada das outras Regiões.
F: O que é uma zona de disponibilidade?
V: Um ou mais data centers com energia e rede próprias dentro de uma Região.
F: O que é uma edge location?
V: Ponto de presença perto dos usuários, usado por CloudFront e Route 53.
F: Quais são os quatro critérios para escolher uma Região?
V: Conformidade, proximidade dos usuários, serviços disponíveis e preço.
F: O que traz alta disponibilidade dentro de uma Região?
V: Usar várias zonas de disponibilidade.
F: Quando usar várias Regiões?
V: Recuperação de desastres, usuários em outros continentes e leis sobre dados.
F: Para que serve o AWS Outposts?
V: Executar serviços da AWS no data center do cliente.
F: Para que serve o AWS Wavelength?
V: Baixíssima latência em redes 5G.
F: Para que servem as Local Zones?
V: Levar computação e armazenamento para perto de grandes cidades.
F: Cite três serviços globais.
V: IAM, Route 53 e CloudFront.
