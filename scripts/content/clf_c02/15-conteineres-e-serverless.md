# 15. Contêineres e serverless

## Mapa da aula
Nem toda aplicação precisa de um servidor administrado por você. Nesta aula:
• o que é um contêiner;
• Amazon ECR, Amazon ECS e Amazon EKS;
• AWS Fargate;
• o que é serverless e como funciona o AWS Lambda;
• como escolher a opção de computação.

## O que é um contêiner
Um contêiner empacota a aplicação com tudo de que ela precisa para rodar. Ele funciona igual no computador do desenvolvedor e na nuvem.

Comparado a uma máquina virtual, é mais leve e inicia mais rápido, porque compartilha o sistema operacional do servidor.

A imagem é o modelo; o contêiner é a imagem em execução.

## Amazon ECR
O Amazon Elastic Container Registry (ECR) guarda imagens de contêiner. Pense nele como uma biblioteca de imagens.

O fluxo é: criar a imagem, enviar ao ECR e executar com ECS, EKS ou Lambda.

## Amazon ECS e Amazon EKS
Quando há muitos contêineres, é preciso decidir onde cada um roda e o que fazer quando algum falha. Isso se chama orquestração.

• Amazon ECS: orquestrador da própria AWS, mais simples de aprender.
• Amazon EKS: Kubernetes gerenciado. Bom para quem já usa Kubernetes ou quer usar ferramentas de código aberto.

Dica: a palavra "Kubernetes" na questão leva ao EKS.

## AWS Fargate
ECS e EKS precisam de um lugar para executar os contêineres. Há duas opções principais:
• instâncias EC2, que o cliente administra;
• AWS Fargate, em que a AWS cuida dos servidores.

O Fargate não é um orquestrador. Ele é o modo serverless de executar contêineres do ECS ou do EKS.

Palavras-chave: "contêineres sem gerenciar servidores".

## O que é serverless
Serverless não significa que não existem servidores. Significa que você não os vê nem administra.

Características:
• nenhum servidor para configurar;
• escala automática;
• pagamento pelo uso;
• alta disponibilidade já incluída.

Exemplos: AWS Lambda, AWS Fargate, Amazon S3, Amazon DynamoDB, Amazon SQS e Amazon SNS.

## AWS Lambda
O AWS Lambda executa código em resposta a eventos. Você envia a função, e a AWS cuida do resto.

Exemplos de evento: um arquivo chegou ao S3, uma requisição chegou à API, um horário foi atingido.

A cobrança considera o número de requisições e o tempo de execução, conforme a memória configurada. Se a função não executa, não há cobrança de computação.

Cada execução tem um tempo máximo, hoje de 30 minutos. Por muito tempo o limite foi de 15 minutos, e materiais de estudo ainda citam esse número. Para trabalhos longos e contínuos, contêineres ou EC2 são mais adequados.

O exemplo mostra uma função pequena em TypeScript.

```typescript
export const handler = async (evento: { nome: string }) => {
  return { mensagem: "Olá, " + evento.nome };
};
```

## Como escolher a computação
• Preciso controlar o sistema operacional: EC2.
• Tenho contêineres e quero simplicidade: ECS.
• Uso Kubernetes: EKS.
• Quero contêineres sem servidores: Fargate.
• Código curto, acionado por eventos: Lambda.
• Só quero enviar o código do site: Elastic Beanstalk.

Leia a questão procurando "contêiner", "Kubernetes", "evento" e "sem gerenciar servidores".

## Exemplo completo
Um site de fotos funciona assim:
1. A pessoa envia uma foto ao Amazon S3.
2. O envio gera um evento.
3. Uma função Lambda cria a miniatura.
4. Os dados da foto vão para o Amazon DynamoDB.

Nenhum servidor é administrado, e o custo acompanha a quantidade de fotos.

## Questões
Q: Uma equipe quer executar código quando um arquivo chega ao S3, pagando só pela execução. Qual serviço usar?
- Amazon EC2
+ AWS Lambda
- Amazon Lightsail
- AWS Outposts
E: O Lambda executa código em resposta a eventos e cobra por requisições e duração.
Q: Uma empresa já usa Kubernetes e quer uma versão gerenciada na AWS. Qual serviço atende?
- Amazon ECR
- AWS Batch
+ Amazon EKS
- AWS Elastic Beanstalk
E: O EKS é o Kubernetes gerenciado da AWS.
Q: Qual opção executa contêineres sem que o cliente administre servidores?
+ AWS Fargate
- Amazon EBS
- Instâncias EC2 sob demanda
- Amazon WorkSpaces
E: O Fargate fornece a computação para tarefas do ECS e do EKS sem expor servidores.
Q: Onde uma equipe deve guardar suas imagens de contêiner na AWS?
- Amazon Route 53
- AWS Artifact
- Amazon Redshift
+ Amazon ECR
E: O Elastic Container Registry guarda e distribui imagens.
Q: O que significa serverless?
- A aplicação roda sem usar computadores
+ O cliente não administra os servidores
- O código roda somente no navegador
- O serviço funciona apenas em contêineres
E: Os servidores existem, mas são administrados pela AWS.
Q: Qual é uma vantagem dos contêineres?
- Dispensam qualquer sistema operacional
- São sempre gratuitos
+ Funcionam da mesma forma em ambientes diferentes
- Substituem o controle de acesso
E: A aplicação é empacotada com suas dependências, o que reduz diferenças entre ambientes.
Q: Qual destes serviços é serverless?
- Amazon EC2
- Dedicated Hosts
- Amazon Lightsail
+ Amazon DynamoDB
E: No DynamoDB, não há servidores para administrar. EC2, Dedicated Hosts e Lightsail envolvem servidores.
Q: Uma função Lambda não foi executada durante o mês. Qual é a cobrança de computação dela?
+ Nenhuma
- Uma taxa mensal por servidor
- O valor do pico do mês anterior
- O mesmo valor de uma instância ligada
E: Sem execução, não há cobrança de computação. Recursos opcionais, como simultaneidade provisionada, têm preço próprio.
Q: Qual é o papel do Amazon ECS?
- Guardar objetos com alta durabilidade
- Registrar ações na conta
+ Orquestrar contêineres
- Traduzir nomes de domínio
E: O ECS decide onde os contêineres executam e mantém a quantidade desejada.
Q: Uma aplicação legada exige instalar um driver no sistema operacional e rodar sem parar. Qual opção é a mais adequada?
- AWS Lambda
+ Amazon EC2
- Amazon SNS
- AWS Fargate
E: O controle do sistema operacional e a execução contínua apontam para o EC2.

## Flashcards
F: O que é um contêiner?
V: Um pacote com a aplicação e suas dependências, leve e portátil.
F: Para que serve o Amazon ECR?
V: Guardar imagens de contêiner.
F: Para que serve o Amazon ECS?
V: Orquestrar contêineres com a solução própria da AWS.
F: Para que serve o Amazon EKS?
V: Executar Kubernetes gerenciado.
F: O que é o AWS Fargate?
V: Computação serverless para contêineres do ECS e do EKS.
F: O que é serverless?
V: Modelo em que a AWS administra os servidores, com escala automática e pagamento pelo uso.
F: Para que serve o AWS Lambda?
V: Executar código em resposta a eventos.
F: Como o Lambda é cobrado?
V: Pelo número de requisições e pelo tempo de execução, conforme a memória.
F: Contêiner ou máquina virtual: qual inicia mais rápido?
V: Contêiner, porque compartilha o sistema operacional do servidor.
F: Cite quatro serviços serverless.
V: Lambda, Fargate, DynamoDB e S3.
