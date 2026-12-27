# 08. Implantar contêineres no ECS: task definitions, Fargate e rolling updates

## Mapa da aula
A DVA-C03 acrescentou a implantação de contêineres com os serviços de orquestração da AWS. Esta aula trata do Amazon ECS, e a próxima, do Amazon EKS. Nesta aula:

• cluster, task definition, task e service;
• Fargate, EC2 e capacity providers;
• como ler uma task definition;
• as duas roles;
• rolling update e circuit breaker;
• blue/green;
• diagnóstico de implantações.

## As peças do ECS
• Cluster: agrupamento lógico onde as tarefas executam.
• Task definition: modelo em JSON com imagem, CPU, memória, portas, roles e logs.
• Task: uma execução da task definition.
• Service: mantém a quantidade desejada de tarefas, substitui as que falham e faz as implantações.

Use um service para uma API ou um consumidor que fica sempre ativo. Para um trabalho que termina, execute uma task avulsa ou agendada com o EventBridge Scheduler.

## Fargate ou EC2
• Fargate: você define CPU e memória por tarefa. Não há instâncias para administrar.
• EC2: você administra as instâncias. Serve para GPU, tipos específicos de instância ou controle do host.
• Fargate Spot: usa capacidade ociosa com desconto. A tarefa recebe um aviso de dois minutos antes de ser interrompida.

No Fargate, o modo de rede é awsvpc: cada tarefa tem sua própria interface de rede e security group. Com um load balancer, o target group deve usar o tipo ip.

Na prova, "contêineres sem gerenciar servidores" aponta para Fargate.

## Ler uma task definition
Campos importantes:

• family: o nome. Cada registro cria uma revisão, como pedidos:12.
• cpu e memory: no Fargate, só algumas combinações são aceitas.
• executionRoleArn e taskRoleArn: as duas roles.
• essential: se um contêiner essencial para, a tarefa inteira para.
• secrets: valores buscados no Secrets Manager ou Parameter Store.
• logConfiguration: destino dos logs.
• healthCheck: comando que verifica o contêiner.

Uma revisão não pode ser editada. Para mudar a imagem, registre uma nova revisão e atualize o service.

```json
{
  "family": "pedidos",
  "requiresCompatibilities": ["FARGATE"],
  "networkMode": "awsvpc",
  "cpu": "512",
  "memory": "1024",
  "executionRoleArn": "arn:aws:iam::111122223333:role/pedidos-execution",
  "taskRoleArn": "arn:aws:iam::111122223333:role/pedidos-task",
  "containerDefinitions": [{
    "name": "api",
    "image": "111122223333.dkr.ecr.us-east-1.amazonaws.com/pedidos:3f2a91c",
    "essential": true,
    "portMappings": [{ "containerPort": 3000 }],
    "secrets": [{
      "name": "DB_SENHA",
      "valueFrom": "arn:aws:secretsmanager:us-east-1:111122223333:secret:prod/pedidos-AbCdEf"
    }],
    "logConfiguration": {
      "logDriver": "awslogs",
      "options": {
        "awslogs-group": "/ecs/pedidos",
        "awslogs-region": "us-east-1",
        "awslogs-stream-prefix": "api"
      }
    }
  }]
}
```

## Task execution role e task role
Esta é a distinção mais cobrada:

• Task execution role: usada pelo ECS para preparar a tarefa. Baixa a imagem do ECR, grava logs e busca os valores de secrets.
• Task role: usada pelo código da aplicação. Lê o S3, grava no DynamoDB, envia ao SQS.

Pergunta útil: a falha ocorreu antes de o código iniciar? Verifique a execution role. O código iniciou e recebeu AccessDenied? Verifique a task role.

Um segredo injetado como variável é lido no início da tarefa. Se ele for trocado, inicie novas tarefas para usar o valor novo.

## Rolling update
É a forma padrão de implantação do service. O ECS inicia tarefas novas e encerra as antigas aos poucos, dentro de dois limites:

• minimumHealthyPercent: o mínimo de tarefas saudáveis durante a troca.
• maximumPercent: o máximo de tarefas, somando novas e antigas.

Exemplo com 4 tarefas desejadas:

• mínimo 100% e máximo 200%: pode chegar a 8 tarefas e nunca fica abaixo de 4;
• mínimo 50% e máximo 100%: encerra 2, inicia 2 e repete. Usa menos recursos, mas reduz a capacidade.

Com mínimo 100% e máximo 100%, não há espaço para iniciar nem para encerrar, e a implantação não avança.

## Detectar falha e voltar
Sem proteção, o ECS pode continuar tentando iniciar tarefas de uma versão com defeito.

• Deployment circuit breaker: detecta que as tarefas novas não chegam a um estado estável. Com rollback ativado, volta para a última implantação concluída.
• Alarmes do CloudWatch: detectam problemas de funcionamento, como aumento de erros 5xx, e também podem iniciar o rollback.

Os dois se completam. Uma versão que inicia bem, mas calcula preços errados, não aciona o circuit breaker. É preciso ter testes e alarmes.

```typescript
import { Duration, type Stack } from "aws-cdk-lib";
import * as cloudwatch from "aws-cdk-lib/aws-cloudwatch";
import * as ecs from "aws-cdk-lib/aws-ecs";

export function criarServico(
  stack: Stack, cluster: ecs.ICluster, taskDefinition: ecs.FargateTaskDefinition, erros: cloudwatch.Alarm,
) {
  return new ecs.FargateService(stack, "Pedidos", {
    cluster,
    taskDefinition,
    desiredCount: 4,
    minHealthyPercent: 100,
    maxHealthyPercent: 200,
    healthCheckGracePeriod: Duration.seconds(90),
    circuitBreaker: { rollback: true },
    deploymentAlarms: {
      alarmNames: [erros.alarmName],
      behavior: ecs.AlarmBehavior.ROLLBACK_ON_ALARM,
    },
  });
}
```

## Blue/green no ECS
No blue/green, a versão nova inicia em um segundo target group, sem receber o tráfego de produção. Depois dos testes, o tráfego é trocado. A versão antiga fica disponível por um tempo, e o retorno é rápido.

Há duas formas:

• recurso próprio do ECS, com estratégias blue/green, canary e linear;
• AWS CodeDeploy, com um arquivo AppSpec que informa a task definition, o contêiner e a porta.

Compare: o rolling update é mais simples e usa menos recursos extras. O blue/green permite testar antes da troca e voltar rápido, mas mantém dois ambientes por algum tempo.

## Publicar uma nova versão
O fluxo no pipeline:

1. Construir a imagem com uma tag única e enviá-la ao ECR.
2. Registrar uma nova revisão da task definition.
3. Atualizar o service para usar a revisão.
4. Esperar a estabilização e executar testes.

No CodePipeline, a ação padrão do ECS usa um arquivo imagedefinitions.json, com o nome do contêiner e o endereço da imagem. O nome precisa ser igual ao da task definition.

Quem atualiza o service precisa de iam:PassRole para as duas roles. Sem essa permissão, o registro da task definition falha com AccessDenied.

## Escalar o service
O Service Auto Scaling muda a quantidade de tarefas. Opções:

• target tracking: mantém uma métrica perto de um valor, como 60% de CPU ou requisições por destino;
• step scaling: reage a faixas de um alarme;
• agendado: prepara a capacidade para horários conhecidos.

Para consumidores do SQS, use uma métrica ligada à fila, como mensagens por tarefa. CPU baixa não significa que a fila está vazia.

## Diagnóstico
• CannotPullContainerError: imagem, execution role ou rede.
• ResourceInitializationError: falha ao preparar a tarefa, como buscar um segredo ou chegar ao ECR.
• Essential container in task exited: o processo terminou. Veja o código de saída e os logs.
• Código 137: o processo foi encerrado à força, muitas vezes por falta de memória.
• Failed ELB health checks: porta, caminho, security group ou tempo de início.
• Tarefa em PENDING no modo EC2: falta CPU, memória ou porta nas instâncias.

Comece pelos eventos do service e pelo motivo de parada da tarefa. O ECS Exec abre um comando dentro do contêiner em execução, e exige permissões do SSM na task role.

## Pegadinhas frequentes
• Execution role prepara; task role é do código.
• Atualizar a imagem no ECR não atualiza o service.
• Revisão da task definition não é editável.
• Mínimo 100% com máximo 100% trava a implantação.
• O circuit breaker não encontra erros de regra de negócio.
• No Fargate, o target group é do tipo ip.
• Um contêiner essencial que termina encerra a tarefa.

## Resumo para revisão
• Task definition: modelo com revisões. Service: mantém e atualiza tarefas.
• Fargate: sem servidores, modo awsvpc.
• Rolling update: minimumHealthyPercent e maximumPercent.
• Circuit breaker com rollback e alarmes.
• Blue/green: dois target groups e retorno rápido.
• Antes de iniciar: execution role. Depois de iniciar: task role.
• Código 137: verifique a memória.

## Questões

Q: Uma tarefa do Fargate não inicia e mostra ResourceInitializationError ao buscar um segredo do Secrets Manager listado em secrets. A rede está correta. O que ajustar?
- A task role, com a permissão secretsmanager:GetSecretValue.
+ A task execution role, com acesso ao segredo e à chave do KMS usada.
- A role do pipeline, com a permissão iam:PassRole para o segredo.
- O security group do load balancer, com a porta 443 de entrada.
E: O ECS busca os valores de secrets antes de iniciar o código, com a execution role. A task role só seria usada se o próprio código chamasse o Secrets Manager.

Q: Um service com 4 tarefas usa minimumHealthyPercent 100 e maximumPercent 100. A implantação não avança. Qual ajuste mantém a capacidade durante a troca?
- Reduzir a quantidade desejada para zero antes de cada implantação.
- Mudar o mínimo para 0% e manter o máximo em 100%.
- Remover o health check, para as tarefas ficarem saudáveis mais cedo.
+ Aumentar maximumPercent para 200%, mantendo o mínimo em 100%.
E: Com os dois em 100%, o ECS não pode criar uma tarefa extra nem encerrar uma atual. O máximo de 200% permite iniciar as novas antes. As outras opções reduzem a capacidade ou escondem falhas.

Q: Uma nova versão falha ao iniciar, e o service continua criando tarefas sem parar. A equipe quer voltar automaticamente à versão anterior. O que ativar?
+ O deployment circuit breaker, com a opção de rollback.
- O Service Auto Scaling, com um limite máximo maior de tarefas.
- A tag latest na imagem, para o ECS escolher a versão boa.
- O Fargate Spot, para substituir as tarefas que falharam.
E: O circuit breaker reconhece que a implantação não se estabiliza e volta à última concluída. Mais tarefas, Spot ou uma tag mutável não corrigem a versão.

Q: A equipe enviou uma imagem corrigida ao ECR com a tag 1.0.8, mas o service continua com a 1.0.7. O que falta fazer?
- Editar a revisão atual da task definition e salvar com a nova tag.
- Reiniciar o repositório do ECR para notificar os clusters.
+ Registrar uma nova revisão com a tag 1.0.8 e atualizar o service.
- Aguardar o ECS verificar o repositório, o que ocorre uma vez por dia.
E: O service usa a revisão configurada nele. Revisões não são editáveis, e o envio ao ECR não inicia uma implantação por conta própria.

Q: O código de uma tarefa inicia normalmente, mas recebe AccessDenied ao gravar no DynamoDB. Qual role deve receber a permissão?
- A task execution role, que o ECS usa para iniciar a tarefa.
+ A task role, que fornece as credenciais ao código da aplicação.
- A role vinculada ao serviço do load balancer que recebe o tráfego.
- A role do CodeBuild, que construiu a imagem da aplicação.
E: O código já está em execução, então a falha é da task role. A execution role cuida da imagem, dos logs e dos segredos injetados.

Q: Uma empresa quer testar a versão nova em produção, sem tráfego de clientes, e depois trocar tudo com retorno rápido. Qual estratégia atende?
- Rolling update, com mínimo de 50% e máximo de 100%.
- Encerrar todas as tarefas antigas e iniciar as novas em seguida.
- Aumentar a quantidade desejada e usar a mesma tag da imagem.
+ Blue/green, com dois target groups e um período antes de remover a versão antiga.
E: O blue/green mantém os dois ambientes, permite validar o novo e devolve o tráfego rapidamente. No rolling update, as versões atendem clientes ao mesmo tempo durante a troca.

Q: Uma tarefa para com o código de saída 137 nos horários de pico. O que investigar primeiro?
+ O uso de memória em relação ao limite da tarefa ou do contêiner.
- A validade do certificado TLS instalado no load balancer.
- O nome do contêiner no arquivo imagedefinitions.json do pipeline.
- A quantidade de revisões antigas da task definition.
E: O código 137 indica encerramento forçado, frequentemente por falta de memória. Confirme no motivo de parada e nas métricas antes de aumentar o limite, pois pode haver vazamento.

Q: Um consumidor do SQS no ECS escala por CPU. A fila cresce, mas a CPU fica em 15%, porque o código espera uma API externa. Qual métrica é mais adequada?
- O uso de memória do load balancer associado ao service.
- O número de revisões registradas da task definition.
+ A quantidade de mensagens pendentes por tarefa em execução.
- A quantidade de imagens guardadas no repositório do ECR.
E: O trabalho pendente aparece na fila, e não na CPU. Confira também se a API externa suporta mais chamadas ao mesmo tempo antes de aumentar as tarefas.

Q: Uma tarefa de processamento de arquivos roda uma vez por noite por 40 minutos e termina. A equipe criou um service, que a reinicia sem parar. O que usar?
- O mesmo service, com um health check que sempre devolve sucesso.
+ Uma task avulsa iniciada pelo EventBridge Scheduler, sem service.
- O mesmo service, com o circuit breaker desativado durante a noite.
- Um segundo contêiner essencial que mantenha a tarefa ativa.
E: O service mantém a quantidade desejada e substitui tarefas que terminam. Um trabalho com início e fim deve ser uma task avulsa ou agendada.

Q: O pipeline tem permissão para ecs:RegisterTaskDefinition e ecs:UpdateService, mas recebe AccessDenied que cita iam:PassRole. O que corrigir?
- Dar à task role da aplicação acesso de administrador na conta.
- Remover as duas roles da task definition para evitar a verificação.
- Criar uma chave de acesso para o usuário root e usá-la no pipeline.
+ Permitir iam:PassRole no pipeline apenas para as roles usadas na tarefa.
E: Entregar uma role a um serviço exige iam:PassRole, que deve ser limitada aos ARNs necessários. Sem as roles, a tarefa perderia os acessos de que precisa.

## Flashcards

F: O que faz um service do ECS?
V: Mantém a quantidade desejada de tarefas, substitui as que falham e executa as implantações.

F: Task execution role vs. task role
V: Execution role: o ECS prepara a tarefa (imagem, logs, segredos). Task role: o código acessa serviços da AWS.

F: Como mudar a imagem de um service?
V: Registre uma nova revisão da task definition e atualize o service.

F: minimumHealthyPercent vs. maximumPercent
V: Mínimo de tarefas saudáveis durante a troca vs. máximo de tarefas novas e antigas somadas.

F: O que faz o deployment circuit breaker?
V: Detecta que a implantação não se estabiliza e, com rollback ativado, volta à última concluída.

F: Quando o circuit breaker não ajuda?
V: Quando a tarefa inicia bem, mas a aplicação tem um erro de funcionamento. Use testes e alarmes.

F: Qual tipo de target group usar com Fargate?
V: ip, porque cada tarefa tem sua própria interface de rede no modo awsvpc.

F: O que pode indicar o código de saída 137?
V: Processo encerrado à força, muitas vezes por falta de memória.

F: Para que serve imagedefinitions.json?
V: Informar à ação do ECS no CodePipeline o nome do contêiner e o endereço da imagem.

F: Qual é o aviso antes de interromper uma tarefa do Fargate Spot?
V: Dois minutos.
