# 35. Amazon EKS e verificações de saúde: manifests, probes e atualizações

## Mapa da aula
O guia da DVA-C03 cita os manifests do Amazon EKS e as verificações liveness e readiness. Você não precisa administrar clusters para a prova, mas precisa entender a implantação de uma aplicação. Nesta aula:

• os objetos básicos do Kubernetes;
• como ler um manifest de Deployment;
• startup, readiness e liveness probes;
• rolling update e rollback;
• permissões da AWS para pods;
• EKS com instâncias e com Fargate;
• verificações de saúde no ECS e no load balancer;
• diagnóstico dos erros mais comuns.

## EKS ou ECS?
Os dois serviços executam contêineres.

• Amazon ECS: orquestrador próprio da AWS, com task definitions e services. É mais simples para equipes que não usam Kubernetes.
• Amazon EKS: Kubernetes gerenciado. A AWS cuida do plano de controle. É indicado quando a equipe já usa Kubernetes ou precisa do seu ecossistema.
• ECS Express Mode: cria um serviço com Fargate, load balancer, TLS e escalabilidade a partir de uma imagem e poucas configurações.

O AWS Copilot aparece no guia, mas o suporte dele terminou em 12 de junho de 2026. Se ele aparecer em uma questão, lembre-se de que era uma CLI para criar aplicações e ambientes no ECS.

## Objetos do Kubernetes
• Pod: um ou mais contêineres que executam juntos.
• Deployment: mantém a quantidade desejada de pods e controla as atualizações.
• Service: endereço estável para um grupo de pods.
• Ingress: regras de entrada HTTP, normalmente ligadas a um load balancer.
• ConfigMap: configuração sem segredo.
• Secret: dado sensível, codificado em base64. Base64 não é criptografia.
• Namespace: divisão lógica do cluster.
• Service account: identidade usada pelos pods.

Uma comparação aproximada: a task definition do ECS lembra a definição do pod, e o service do ECS reúne funções do Deployment e do Service.

## Um manifest de Deployment
O manifest descreve o estado desejado em YAML. O comando kubectl apply envia esse estado, e o Kubernetes trabalha para alcançá-lo.

Observe no exemplo:

• replicas define a quantidade de pods;
• selector e labels ligam o Deployment aos pods; se não combinarem, a criação é recusada;
• image usa uma tag única por versão, e não latest;
• requests ajuda a escolher o nó, e limits define o teto;
• as probes verificam a saúde.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: pedidos
spec:
  replicas: 3
  selector:
    matchLabels: { app: pedidos }
  strategy:
    type: RollingUpdate
    rollingUpdate: { maxUnavailable: 0, maxSurge: 1 }
  template:
    metadata:
      labels: { app: pedidos }
    spec:
      serviceAccountName: pedidos
      containers:
        - name: api
          image: 111122223333.dkr.ecr.us-east-1.amazonaws.com/pedidos:3f2a91c
          ports: [{ containerPort: 3000 }]
          resources:
            requests: { cpu: 250m, memory: 256Mi }
            limits: { memory: 512Mi }
          startupProbe:
            httpGet: { path: /live, port: 3000 }
            periodSeconds: 5
            failureThreshold: 24
          readinessProbe:
            httpGet: { path: /ready, port: 3000 }
            periodSeconds: 5
          livenessProbe:
            httpGet: { path: /live, port: 3000 }
            periodSeconds: 10
            failureThreshold: 3
```

## As três probes
• Startup: a aplicação já iniciou? Enquanto ela não tem sucesso, as outras probes esperam. Se falhar além do limite, o contêiner é reiniciado.
• Readiness: a aplicação pode receber tráfego agora? Se falhar, o pod sai dos destinos do Service, mas continua em execução.
• Liveness: o processo está travado e precisa reiniciar? Se falhar além do limite, o contêiner é reiniciado.

Exemplo: uma aplicação que carrega um cache por 60 segundos precisa de startup ou readiness. Uma liveness agressiva a reiniciaria antes do fim da carga, em um ciclo sem fim.

## O que cada endpoint deve verificar
A verificação de liveness deve ser simples: o processo consegue responder? Não inclua o banco de dados. Se o banco cair, todas as réplicas seriam reiniciadas, sem resolver a causa.

A readiness pode considerar o que é indispensável para atender, como a configuração carregada. Tenha cuidado com dependências compartilhadas: se todas as réplicas ficarem indisponíveis ao mesmo tempo, o serviço para por completo.

Ao encerrar, a aplicação recebe SIGTERM. Ela deve parar de aceitar novas requisições, concluir as atuais e sair antes do fim do prazo.

```typescript
import { createServer } from "node:http";

let pronto = false;

const server = createServer((req, res) => {
  if (req.url === "/live") return res.writeHead(200).end("ok");
  if (req.url === "/ready") return res.writeHead(pronto ? 200 : 503).end();
  res.writeHead(200, { "content-type": "application/json" }).end(JSON.stringify({ ok: true }));
});

async function iniciar() {
  server.listen(3000);
  await carregarConfiguracao();
  pronto = true;
}

process.on("SIGTERM", () => {
  pronto = false;
  server.close(() => process.exit(0));
});

async function carregarConfiguracao(): Promise<void> { /* lê o Parameter Store */ }

void iniciar();
```

## Rolling update e rollback
Em um rolling update, o Deployment troca os pods aos poucos.

• maxUnavailable: quantos pods podem faltar durante a troca.
• maxSurge: quantos pods extras podem existir.

Com maxUnavailable 0 e maxSurge 1, a capacidade é mantida: um pod novo precisa ficar pronto antes de um antigo sair. A readiness probe é o que informa que ele está pronto. Sem ela, o tráfego pode chegar antes da hora.

Comandos úteis:

• kubectl rollout status deployment/pedidos: acompanha a atualização.
• kubectl rollout undo deployment/pedidos: volta à revisão anterior.

Em um processo com Git como fonte, reverta também o manifest. Caso contrário, a próxima implantação traz o erro de volta.

## Permissões da AWS para pods
Não use chaves de acesso em um Secret, nem dê todas as permissões à role do nó. Associe uma role a uma service account:

• EKS Pod Identity: associa a role à service account com um agente no nó. O principal da trust policy é pods.eks.amazonaws.com. É a opção mais simples em nós Linux com EC2.
• IAM Roles for Service Accounts (IRSA): usa um provedor OIDC e AssumeRoleWithWebIdentity. Funciona também em pods no Fargate.

O SDK encontra as credenciais temporárias pela cadeia padrão. Cada aplicação deve ter sua service account e sua role.

## Instâncias EC2 ou Fargate no EKS
• Nós EC2: mais controle, e também mais administração de capacidade e atualizações.
• Fargate: cada pod executa isolado, sem nós para administrar. Um perfil do Fargate define quais pods usam essa opção.

Limites do Fargate no EKS que ajudam a eliminar alternativas: sem DaemonSets, sem contêineres privilegiados, sem GPU e sem volumes EBS. O Amazon EFS é aceito.

## Saúde no ECS e no load balancer
As mesmas ideias existem fora do Kubernetes:

• Health check do contêiner no ECS: um comando na task definition. Se um contêiner essencial fica UNHEALTHY, o service substitui a tarefa.
• Health check do target group: o ALB envia tráfego só para destinos saudáveis. Em um service do ECS, a tarefa que falha nessa verificação também é substituída.
• healthCheckGracePeriodSeconds: dá tempo para a tarefa iniciar antes que as falhas do load balancer contem.
• Auto Scaling group: pode usar o health check do load balancer para substituir instâncias.

Se tarefas novas são encerradas e recriadas sem parar, compare o tempo de início com o período de carência e confira a porta, o caminho e o código esperado.

## Diagnóstico no EKS
• ImagePullBackOff: imagem ou tag errada, falta de permissão no ECR ou de caminho de rede.
• CrashLoopBackOff: o contêiner inicia e termina várias vezes. Veja os logs, inclusive da execução anterior, com kubectl logs --previous.
• OOMKilled: passou do limite de memória.
• Pending: falta capacidade, ou nenhuma regra permite agendar o pod.
• Pod em execução, mas fora do tráfego: readiness falhando, ou labels que não combinam com o Service.

O comando kubectl describe pod mostra os eventos. O CloudWatch Container Insights reúne métricas e logs do cluster.

## Pegadinhas frequentes
• Readiness não reinicia o contêiner; liveness reinicia.
• Início lento pede startup probe, e não uma liveness desligada.
• Base64 em um Secret não é criptografia.
• A tag latest dificulta saber qual versão está em execução e voltar atrás.
• No EKS com Fargate, use IRSA; o Pod Identity não é aceito nesses pods.
• O EKS gerencia o plano de controle, e não o código nem os manifests.

## Resumo para revisão
• Deployment mantém e atualiza pods; Service dá um endereço estável.
• Startup espera iniciar, readiness controla o tráfego e liveness reinicia.
• Rolling update: maxUnavailable, maxSurge e readiness.
• rollout undo volta à revisão anterior.
• Permissões: Pod Identity ou IRSA, por service account.
• ECS: health check do contêiner, do target group e período de carência.
• CrashLoopBackOff: logs da execução anterior.

## Questões

Q: Uma aplicação no EKS leva 90 segundos para iniciar. A liveness probe começa logo e reinicia o contêiner antes do fim. Qual é a melhor correção?
- Remover todas as probes do manifest.
+ Adicionar uma startup probe com prazo suficiente para o início.
- Aumentar a quantidade de réplicas, para que alguma termine de iniciar.
- Trocar o Service por um ConfigMap.
E: A startup probe adia as demais até a aplicação iniciar. Remover todas esconderia travamentos futuros. Mais réplicas teriam o mesmo problema, e um ConfigMap guarda configuração.

Q: Um pod perde temporariamente a capacidade de atender, mas se recupera sozinho em segundos. Ele deve sair do tráfego sem ser reiniciado. Qual verificação usar?
- Liveness probe com limite de uma falha, para reagir mais rápido ao problema.
- Startup probe, com período longo.
+ Readiness probe, que controla a entrada nos destinos do Service.
- Um limite menor de memória no contêiner.
E: Ao falhar, a readiness retira o pod do tráfego e o mantém em execução. A liveness reiniciaria o contêiner, e a startup atua somente no início.

Q: O banco de dados ficou fora do ar por dois minutos, e todos os pods da API foram reiniciados várias vezes, atrasando a recuperação. Qual configuração causou isso?
+ Uma liveness probe que verifica a conexão com o banco.
- Uma readiness probe que devolve 200 quando a API está pronta.
- Um Service do tipo ClusterIP.
- Um rolling update com maxUnavailable igual a zero.
E: A falha da dependência fez a liveness reiniciar processos saudáveis. A liveness deve verificar apenas o próprio processo.

Q: Uma equipe quer atualizar uma aplicação no EKS sem ficar com menos pods prontos do que o normal. Qual configuração atende?
- maxUnavailable 100% e maxSurge 0.
- maxUnavailable 1 e maxSurge 0, sem readiness probe.
- strategy Recreate, com três réplicas.
+ maxUnavailable 0 e maxSurge 1, com uma readiness probe.
E: Um pod extra é criado e precisa ficar pronto antes da saída de um antigo. Recreate encerra os pods atuais primeiro, e sem readiness o Kubernetes não sabe se a aplicação pode atender.

Q: Dois pods no mesmo nó EC2 usam serviços diferentes: um lê o S3 e o outro grava no DynamoDB. Como dar o acesso com menor privilégio?
- Anexar as duas permissões à role do nó.
+ Associar uma role a cada service account, com EKS Pod Identity.
- Guardar uma chave de acesso diferente em um Secret para cada pod.
- Colocar as credenciais na imagem do contêiner.
E: A role por service account separa as permissões. Na role do nó, os dois pods poderiam usar tudo. Chaves em Secrets ou imagens são credenciais permanentes que podem vazar.

Q: Um pod aparece como CrashLoopBackOff. O log atual está vazio, porque o contêiner acabou de reiniciar. O que ajuda a descobrir a causa?
- Aumentar o número de réplicas, para que os outros pods gerem logs mais completos.
- Apagar o namespace e criar o cluster novamente.
+ Usar kubectl logs --previous e verificar os eventos com kubectl describe.
- Trocar a readiness probe por uma regra do IAM.
E: A opção --previous mostra o log da execução encerrada, e os eventos trazem o motivo, como OOMKilled. As demais ações não investigam a falha.

Q: Um service do ECS com load balancer inicia tarefas que levam 80 segundos para responder. Elas são substituídas depois de 40 segundos, sem parar. A aplicação funciona localmente. O que ajustar?
- O número máximo de tarefas do service, para 20.
- A retenção do log group, para 90 dias.
- A task role, com acesso de administrador.
+ O healthCheckGracePeriodSeconds, para mais do que o tempo de início.
E: O período de carência faz o ECS ignorar falhas do health check do load balancer durante o início. Permissões e retenção não mudam esse prazo, e mais tarefas repetiriam o ciclo.

Q: Uma versão com erro foi publicada em um Deployment. O manifest fica no Git, e o pipeline o aplica a cada commit. Como voltar com segurança?
+ Executar o rollback e reverter também a mudança no Git.
- Apagar os pods, para que o Deployment escolha a versão antiga.
- Executar apenas kubectl rollout undo e manter o manifest novo no Git.
- Mudar a tag latest no ECR sem alterar o cluster.
E: Se o Git continuar com a versão defeituosa, o pipeline a aplicará de novo. Pods apagados são recriados com a mesma versão, e a tag latest não garante qual imagem será usada.

Q: Uma equipe quer executar pods no EKS sem administrar nós. Um dos componentes é um DaemonSet que precisa rodar em todos os nós. O que deve considerar?
- O Fargate executa DaemonSets, mas somente com GPU.
- O EKS não funciona com instâncias EC2.
+ O Fargate não aceita DaemonSets; esse componente precisa de nós EC2 ou de outra solução, como sidecar.
- O DaemonSet deve ser convertido em uma tag do ECR.
E: No Fargate não há um nó administrado pelo cliente para receber DaemonSets. Coletores de logs, por exemplo, podem ser adaptados para sidecars.

Q: Uma empresa sem experiência com Kubernetes quer publicar uma API em contêiner com HTTPS, balanceamento e escalabilidade, com o mínimo de configuração. Qual opção é a mais adequada?
- Amazon EKS com nós EC2 administrados pela equipe.
+ Amazon ECS Express Mode, a partir da imagem no Amazon ECR.
- Kubernetes instalado em instâncias EC2, com um Application Load Balancer.
- Amazon ECR com uma lifecycle policy.
E: O Express Mode cria o serviço no Fargate e os recursos em volta dele. O EKS e a instalação manual exigem conhecimento de Kubernetes, e o ECR apenas guarda imagens.

## Flashcards

F: O que acontece quando a readiness probe falha?
V: O pod sai dos destinos do Service, mas o contêiner continua em execução.

F: O que acontece quando a liveness probe falha além do limite?
V: O Kubernetes reinicia o contêiner.

F: Para que serve a startup probe?
V: Dar tempo para a aplicação iniciar. As outras probes esperam até ela ter sucesso.

F: Por que a liveness não deve verificar o banco de dados?
V: Uma falha do banco reiniciaria todas as réplicas saudáveis, sem resolver o problema.

F: maxUnavailable vs. maxSurge
V: maxUnavailable: pods que podem faltar. maxSurge: pods extras permitidos durante a atualização.

F: Como voltar à revisão anterior de um Deployment?
V: Com kubectl rollout undo. Reverta também o manifest na fonte de código.

F: Pod Identity vs. IRSA
V: Pod Identity: agente no nó e associação simples. IRSA: OIDC e AssumeRoleWithWebIdentity; funciona no Fargate.

F: O que indica ImagePullBackOff?
V: Falha ao baixar a imagem: nome ou tag errados, permissão no ECR ou rede.

F: O que indica CrashLoopBackOff?
V: O contêiner inicia e termina repetidamente. Veja kubectl logs --previous.

F: Para que serve healthCheckGracePeriodSeconds no ECS?
V: Ignorar falhas do health check do load balancer enquanto a tarefa inicia.
