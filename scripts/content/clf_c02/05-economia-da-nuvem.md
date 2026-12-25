# 05. Economia da nuvem

## Mapa da aula
Esta aula explica por que a nuvem pode custar menos e quando isso acontece. Você verá:
• custos fixos e variáveis;
• custos do ambiente local que passam despercebidos;
• licenças de software na nuvem;
• dimensionamento correto (rightsizing);
• o ganho com automação e serviços gerenciados.

Os modelos de preço em detalhe ficam nas aulas 24 e 25.

## Custo fixo e custo variável
Custo fixo existe mesmo sem uso: aluguel do data center, servidores comprados, contrato de energia. Custo variável acompanha o consumo: horas de servidor, gigabytes guardados, requisições.

Na nuvem, a maior parte do custo é variável. Isso reduz o risco: se a demanda cair, a conta cai junto, desde que você ajuste os recursos.

Atenção à última parte. Um servidor ligado sem uso continua sendo cobrado. A economia depende de desligar ou reduzir o que sobra.

## Custo total de propriedade
Custo total de propriedade (TCO) é a soma de tudo o que se gasta para manter uma solução. No ambiente local, além dos servidores, entram:
• prédio, energia e refrigeração;
• equipamentos de rede e armazenamento;
• segurança física;
• licenças;
• horas da equipe para instalar, trocar peças e atualizar;
• renovação dos equipamentos a cada poucos anos.

Comparar apenas o preço do servidor com o preço de uma instância leva a conclusões erradas. Compare o TCO.

## Licenças: BYOL e licença incluída
Há duas formas de pagar por software comercial na AWS:
• licença incluída: o preço do serviço já traz a licença, como em uma instância com Windows Server;
• traga sua própria licença (BYOL): a empresa usa licenças que já comprou.

Algumas licenças antigas são contadas por soquete ou por núcleo do servidor físico. Nesse caso, o Amazon EC2 Dedicated Hosts ajuda, porque mostra o hardware físico.

O AWS License Manager acompanha o uso de licenças e evita passar do limite contratado.

## Dimensionamento correto
Dimensionamento correto, ou rightsizing, é escolher o tipo e o tamanho de recurso que atendem à necessidade sem sobra.

Exemplo: um servidor usa 8% da CPU há meses. Um tamanho menor faria o mesmo trabalho por menos.

O AWS Compute Optimizer analisa o uso real e recomenda tamanhos. O AWS Cost Explorer e o AWS Trusted Advisor também apontam oportunidades.

Faça isso antes de migrar e repita com regularidade, porque o uso muda.

## Automação
Automatizar reduz trabalho manual e erros. Exemplos:
• o AWS CloudFormation cria ambientes iguais a partir de um arquivo;
• o Auto Scaling ajusta a quantidade de servidores;
• rotinas desligam ambientes de teste fora do horário.

O ganho aparece em horas da equipe, menos falhas e menos recursos esquecidos.

## Serviços gerenciados
Em um serviço gerenciado, a AWS cuida de tarefas como instalar, atualizar, fazer backup e recuperar de falhas.

Compare manter um banco em um servidor EC2 com usar o Amazon RDS. No primeiro caso, a equipe instala, aplica correções e configura a réplica. No RDS, isso é configuração.

O preço por hora pode ser maior, mas o custo total costuma ser menor, porque a equipe se dedica ao que diferencia o negócio.

Exemplos: Amazon RDS, Amazon DynamoDB, Amazon ECS e Amazon EKS.

## Economia de escala e reduções de preço
A AWS atende muitos clientes e compra em grande volume. Isso reduz o custo por unidade, e a empresa já baixou preços diversas vezes.

Além disso, há descontos por volume em alguns serviços. No Amazon S3, por exemplo, o preço por gigabyte diminui em faixas maiores de uso.

## Palavras que levam à resposta
• "Usar licenças já compradas": BYOL.
• "Licença por soquete ou núcleo": Dedicated Hosts.
• "Servidores com pouco uso": rightsizing e Compute Optimizer.
• "Reduzir trabalho operacional": serviços gerenciados.
• "Comparar data center e nuvem": custo total de propriedade.
• "Criar ambientes iguais sem trabalho manual": automação com CloudFormation.

## Questões
Q: Uma empresa quer comparar o custo do data center com o da AWS de forma justa. O que ela deve considerar?
- Apenas o preço de compra dos servidores
- Apenas o preço por hora das instâncias
+ O custo total, incluindo energia, espaço, licenças e equipe
- Apenas o valor das licenças de software
E: O custo total de propriedade soma também os gastos indiretos, que costumam ser esquecidos.
Q: Uma empresa tem licenças de software cobradas por núcleo físico e quer usá-las na AWS. Qual opção atende melhor?
+ Amazon EC2 Dedicated Hosts
- Instâncias spot
- AWS Lambda
- Amazon Lightsail
E: O Dedicated Host dá visibilidade de soquetes e núcleos do servidor físico, necessária para esse tipo de licença.
Q: Vários servidores usam menos de 10% da CPU há meses. Qual prática reduz o custo sem prejudicar o serviço?
- Aumentar o tamanho das instâncias
- Contratar uma conexão dedicada
- Trocar de Região todos os meses
+ Dimensionar corretamente as instâncias
E: Rightsizing ajusta o tamanho ao uso real.
Q: Qual serviço analisa o uso e recomenda tamanhos adequados para instâncias EC2?
- AWS Artifact
+ AWS Compute Optimizer
- AWS CloudTrail
- Amazon Macie
E: O Compute Optimizer usa métricas históricas para recomendar configurações.
Q: Por que o Amazon RDS pode ter custo total menor do que um banco instalado em EC2, mesmo com preço por hora maior?
- Porque dispensa qualquer configuração de segurança
- Porque os dados ficam sem cobrança de armazenamento
+ Porque a AWS assume tarefas como atualização e backup
- Porque funciona apenas em horário comercial
E: O serviço gerenciado reduz as horas da equipe. A segurança dos dados e dos acessos continua sendo do cliente.
Q: O que significa BYOL?
+ Usar na nuvem licenças que a empresa já possui
- Comprar servidores para instalar no próprio data center
- Pagar a licença embutida no preço da instância
- Contratar suporte técnico por incidente
E: BYOL é "traga sua própria licença". Quando o preço já inclui o software, o modelo é de licença incluída.
Q: Qual serviço ajuda a acompanhar o uso de licenças e evitar que o limite contratado seja ultrapassado?
- AWS Budgets
- AWS Config
- AWS Organizations
+ AWS License Manager
E: O License Manager centraliza regras e contagem de licenças. O AWS Budgets acompanha custo e uso.
Q: Uma equipe cria ambientes manualmente, com erros frequentes. Qual serviço automatiza a criação de ambientes iguais?
- Amazon CloudWatch
+ AWS CloudFormation
- AWS Trusted Advisor
- Amazon GuardDuty
E: O CloudFormation cria recursos a partir de um modelo em arquivo, sempre da mesma forma.
Q: Uma empresa desligou metade dos servidores na nuvem, e a fatura caiu no mês seguinte. Que característica do custo na nuvem isso mostra?
- Custo fixo
- Despesa de capital
+ Custo variável
- Custo irrecuperável
E: Na nuvem, o custo acompanha o consumo. No data center próprio, servidores desligados já foram pagos.
Q: Qual item costuma ser custo de um data center próprio e deixa de ser pago diretamente pelo cliente ao usar a nuvem?
- Dados da empresa
- Desenvolvimento das aplicações
- Treinamento dos usuários
+ Refrigeração dos servidores
E: Energia, refrigeração e espaço físico passam a ser responsabilidade da AWS e fazem parte do preço dos serviços.

## Flashcards
F: O que é custo total de propriedade (TCO)?
V: A soma de todos os gastos para manter uma solução, inclusive prédio, energia, licenças e equipe.
F: O que é BYOL?
V: Usar na AWS licenças que a empresa já comprou.
F: O que é licença incluída?
V: O preço do serviço já contém a licença do software.
F: Quando usar o Dedicated Host por causa de licença?
V: Quando a licença é contada por soquete ou núcleo físico.
F: O que é rightsizing?
V: Escolher o tipo e o tamanho de recurso que atendem à necessidade sem sobra.
F: O que faz o AWS Compute Optimizer?
V: Recomenda tamanhos de recursos com base no uso real.
F: O que faz o AWS License Manager?
V: Acompanha e controla o uso de licenças.
F: Qual é a vantagem de um serviço gerenciado?
V: A AWS cuida de instalação, atualização, backup e recuperação, e a equipe foca no negócio.
F: Um servidor ligado sem uso é cobrado?
V: Sim. A economia depende de desligar ou reduzir o que sobra.
F: Como a automação reduz custos?
V: Diminui trabalho manual, erros e recursos esquecidos.
