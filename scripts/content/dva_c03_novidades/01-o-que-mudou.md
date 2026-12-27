# 01. O que mudou da DVA-C02 para a DVA-C03

## Mapa da aula
Esta matéria reúne somente o que entrou na DVA-C03. Ela serve para quem já estudou para a DVA-C02 e quer completar a preparação. Se você está começando, faça antes o curso completo.

Nesta aula:

• os novos pesos dos domínios;
• os conteúdos que a AWS lista como adições;
• os serviços novos na lista oficial;
• o que apenas mudou de lugar;
• o que continua fora do escopo;
• uma ordem de estudo.

A base é a página oficial "Comparison of DVA-C02 and DVA-C03", do guia da prova.

## Datas e formato
A DVA-C02 foi usada até 30 de novembro de 2026. A DVA-C03 vale desde 1º de dezembro de 2026.

O formato continua conhecido: 65 questões em 130 minutos, nota de 100 a 1.000 e aprovação com 720. São 50 questões pontuadas e 15 sem pontuação, que não são identificadas.

## Os novos pesos
• Domínio 1, Desenvolvimento com serviços AWS: de 32% para 30%.
• Domínio 2, Segurança: continua com 26%.
• Domínio 3, antes Implantação e agora Teste e implantação: de 24% para 22%.
• Domínio 4, Solução de problemas e otimização: de 18% para 22%.

O maior aumento foi no domínio 4. Quem estudou pela C02 deve reservar mais tempo para logs, métricas, traces, desempenho e diagnóstico.

## Adição 1: segurança de serviços de IA
É a única tarefa totalmente nova, a 2.3. Ela tem cinco habilidades:

• pedir e administrar acesso a serviços de IA (aula 04);
• controlar a privacidade dos dados enviados, por exemplo com VPC endpoints (aula 04);
• filtrar entradas e saídas: conteúdo, dados pessoais, temas negados e prompt injection (aula 04);
• proteger agentes: autorização de ferramentas, isolamento de sessões e aprovação humana (aula 05);
• proteger conteúdo sensível nos logs (aula 05).

## Adição 2: IA no desenvolvimento e na aplicação
• Usar ferramentas de IA para gerar, revisar e otimizar código, inclusive a partir de especificações (aula 10).
• Integrar serviços de IA gerenciados às aplicações (aulas 02 e 03).

A C02 já citava o Amazon Q Developer para ajudar no desenvolvimento e gerar testes. A C03 trata o assunto de forma mais ampla e traz o Kiro na lista de serviços.

## Adição 3: IA em testes, entrega e operação
• Gerar testes e automatizar tarefas repetitivas de teste (aula 10).
• Apoiar o pipeline: aprovações, criação de ambientes e validação depois da implantação (aula 11).
• Analisar erros e sugerir soluções (aula 11).
• Encontrar oportunidades de otimização (aula 11).

## Adição 4: URLs pré-assinadas e contêineres
Nem tudo que entrou é IA. O guia também acrescentou:

• URLs pré-assinadas para acesso seguro e com prazo, no Amazon S3 e no Amazon CloudFront (aula 06);
• criação e administração de imagens de contêiner: Dockerfile, Amazon ECR, tags e lifecycle policies (aula 07);
• implantação de contêineres: task definitions do ECS e Fargate (aula 08), manifests do EKS (aula 09) e rolling updates (nas duas).

Esses temas já apareciam em materiais da C02, porque os serviços estavam na lista. A diferença é que agora são habilidades escritas no guia. O guia também passou a citar a liveness probe, enquanto o da C02 falava em health checks e readiness probes.

## Serviços novos na lista oficial
Entraram na lista de serviços do escopo:

• Amazon Bedrock;
• Amazon Bedrock AgentCore;
• Kiro;
• Amazon Quick;
• Amazon Data Firehose, AWS PrivateLink, AWS Private CA e Amazon S3 Glacier, agora com nome próprio na lista.

O Amazon Q Developer e o AWS AppSync não aparecem mais na lista da C03. A lista não é completa, segundo a própria AWS, então a ausência não garante que um serviço nunca será citado.

## O que apenas mudou de lugar
Estes conteúdos já existiam e foram para outra parte do guia:

• testes unitários com AWS SAM: do domínio 1 para o 3;
• ajuste de desempenho da Lambda: do domínio 1 para o 4;
• stages e domínios personalizados do API Gateway: da tarefa 3.4 para a 3.1;
• serialização de dados: da tarefa 1.3 para a 1.1.

Você não precisa estudá-los de novo por causa da troca. O DynamoDB, a criptografia e a observabilidade também foram reunidos em menos habilidades, sem perder importância, segundo a AWS.

## O que não é cobrado
O guia deixa fora do trabalho esperado do candidato:

• escolher modelos de base;
• fazer engenharia de prompts;
• desenhar arquiteturas RAG;
• criar a governança de IA.

O foco é o do desenvolvedor: integrar, proteger, testar, implantar e diagnosticar.

## Ordem de estudo
1. Aulas 02 e 03: a base do Amazon Bedrock.
2. Aulas 04 e 05: segurança de IA, a tarefa nova.
3. Aulas 06 a 09: URLs pré-assinadas e contêineres.
4. Aulas 10 e 11: ferramentas de IA para desenvolver e operar.
5. Um simulado completo da DVA-C03, para verificar o conjunto.

## Pegadinhas frequentes
• A C03 não é uma prova só de IA. A maior parte do conteúdo da C02 continua valendo.
• Mudança de domínio não significa conteúdo novo.
• O domínio de segurança manteve 26%, mas ganhou uma tarefa inteira de IA.
• Kiro aparece na lista da C03; Amazon Q Developer aparecia na da C02.
• Prompt engineering está fora do escopo; proteger o prompt contra injection está dentro.

## Resumo para revisão
• Pesos: 30%, 26%, 22% e 22%.
• Tarefa nova: 2.3, segurança no uso de serviços de IA.
• IA também entrou em desenvolvimento, testes, CI/CD, diagnóstico e otimização.
• Fora de IA: URLs pré-assinadas, imagens no ECR e implantação no ECS, EKS e Fargate.
• Serviços novos: Bedrock, AgentCore, Kiro e Quick.

## Questões

Q: Uma pessoa estudou para a DVA-C02 e tem pouco tempo até a DVA-C03. Qual domínio teve o maior aumento de peso e merece mais atenção?
- Segurança, que passou de 18% para 26% com a nova tarefa de IA.
+ Solução de problemas e otimização, que passou de 18% para 22%.
- Desenvolvimento com serviços AWS, que passou de 30% para 32%.
- Teste e implantação, que passou de 22% para 24%.
E: O domínio 4 subiu quatro pontos. Segurança manteve 26%, desenvolvimento caiu de 32% para 30%, e implantação caiu de 24% para 22%.

Q: Qual tarefa do guia da DVA-C03 é totalmente nova em relação à DVA-C02?
- Usar armazenamentos de dados no desenvolvimento de aplicações.
- Implementar autenticação e autorização em aplicações e serviços da AWS.
- Aplicar práticas de logs, monitoramento e observabilidade.
+ Identificar e reduzir riscos de segurança ao usar serviços de IA.
E: A tarefa 2.3 foi criada na C03 e tem cinco habilidades. As outras três já existiam, com habilidades reorganizadas.

Q: Um colega diz que a DVA-C03 cobra a escolha de modelos de base e o desenho de arquiteturas RAG. O que o guia oficial indica?
+ Essas atividades estão fora do que se espera do candidato; o foco é integrar e proteger os serviços.
- Elas formam uma tarefa própria, com o maior peso do domínio de segurança da prova.
- Elas são cobradas apenas nas 15 questões sem pontuação, que vêm identificadas na prova.
- Elas substituíram as habilidades de Lambda e DynamoDB no primeiro domínio.
E: O guia lista a escolha de modelos e o desenho de RAG entre as atividades fora do escopo. As questões sem pontuação não são identificadas, e Lambda e DynamoDB continuam na prova.

Q: Qual destas habilidades foi acrescentada ao guia da DVA-C03 e não trata de inteligência artificial?
- Assumir uma role do IAM para obter credenciais temporárias.
- Usar índices do DynamoDB para atender a padrões de consulta.
+ Usar URLs pré-assinadas para dar acesso seguro e com prazo.
- Emitir métricas personalizadas a partir do código da aplicação.
E: As URLs pré-assinadas entraram na tarefa 2.1, com S3 e CloudFront como exemplos. As outras habilidades já constavam do guia da C02.

Q: O ajuste de desempenho de funções Lambda aparece no domínio 4 da DVA-C03. Quem já estudou o tema para a C02 deve fazer o quê?
- Ignorar o tema, porque a AWS o retirou da prova nova.
- Estudar tudo do zero, porque o conteúdo foi substituído por IA.
- Trocar o estudo de Lambda pelo de instâncias Amazon EC2.
+ Revisar normalmente, porque o conteúdo só mudou de domínio.
E: A comparação oficial lista esse item como recategorização: o alcance é o mesmo, em outro lugar do guia. Lambda continua sendo um serviço central.

Q: Qual conjunto traz somente serviços que entraram na lista de escopo da DVA-C03?
- Amazon Bedrock, AWS Lambda e Amazon SQS.
+ Amazon Bedrock, Amazon Bedrock AgentCore e Kiro.
- Kiro, Amazon Cognito e AWS Step Functions.
- Amazon Quick, Amazon DynamoDB e Amazon API Gateway.
E: Bedrock, AgentCore, Kiro e Quick são novidades da lista. Lambda, SQS, Cognito, Step Functions, DynamoDB e API Gateway já estavam na C02.

Q: Uma equipe decide preparar a DVA-C03 estudando apenas Amazon Bedrock e Kiro. Qual é o problema desse plano?
+ A maior parte da prova continua cobrindo serviços como Lambda, IAM e DynamoDB.
- Os dois serviços foram retirados do escopo antes do início da prova.
- A prova passou a cobrar somente contêineres e URLs pré-assinadas.
- O domínio de segurança deixou de fazer parte da pontuação da prova.
E: As novidades se somam ao conteúdo que permaneceu. Esta matéria complementa a preparação da C02 e não substitui o curso completo.

Q: O guia da DVA-C03 cita aprovação humana para ações sensíveis. Em qual assunto essa habilidade aparece?
- Na criação de imagens de contêiner para o Amazon ECR.
- Na escolha de chaves de partição do Amazon DynamoDB.
+ Na proteção das interações com agentes de IA.
- Na configuração de cache no Amazon CloudFront.
E: A habilidade 2.3.4 cita autorização de ferramentas, isolamento de sessões e aprovação humana. A aula 05 trata desses controles.

Q: Quais itens sobre contêineres foram escritos como adições no guia da DVA-C03?
- Somente a administração de nós e atualizações do plano de controle do Kubernetes.
+ Criar e administrar imagens e implantar com ECS, EKS e Fargate.
- Somente a migração de contêineres para instâncias de banco de dados.
- Criar clusters de treinamento para modelos de base em contêineres.
E: As adições estão nas tarefas 3.1 e 3.3: imagens, tags, lifecycle policies, task definitions, manifests, Fargate e rolling updates. Administrar o plano de controle não é o foco do desenvolvedor.

Q: Um material antigo cita o Amazon Q Developer na lista da prova. Como interpretar isso para a DVA-C03?
- O serviço passou a valer sozinho todo o domínio de testes.
- O material está certo, porque a lista de serviços não mudou.
- As ferramentas de IA para desenvolvimento saíram do guia da prova.
+ A lista nova traz o Kiro, e o uso de IA no desenvolvimento ficou mais amplo.
E: O Q Developer estava na lista da C02 e não aparece na da C03, que inclui o Kiro. As habilidades com IA aumentaram, em vez de sair.

## Flashcards

F: Quais são os pesos dos domínios da DVA-C03?
V: Desenvolvimento 30%, Segurança 26%, Teste e implantação 22%, Solução de problemas e otimização 22%.

F: Qual domínio mais cresceu da C02 para a C03?
V: Solução de problemas e otimização, de 18% para 22%.

F: Qual tarefa é totalmente nova na DVA-C03?
V: A 2.3: identificar e reduzir riscos de segurança ao usar e integrar serviços de IA.

F: Quais são as cinco habilidades da tarefa 2.3?
V: Acesso a serviços de IA, privacidade dos dados, filtros de entrada e saída, segurança de agentes e proteção dos logs.

F: Quais serviços de IA entraram na lista da DVA-C03?
V: Amazon Bedrock, Amazon Bedrock AgentCore, Kiro e Amazon Quick.

F: Quais adições da DVA-C03 não são de IA?
V: URLs pré-assinadas, imagens de contêiner e implantação com ECS, EKS e Fargate.

F: Em quais etapas a C03 cobra o uso de ferramentas de IA?
V: Escrever e revisar código, testar, apoiar CI/CD, analisar erros e encontrar otimizações.

F: O que está fora do escopo em IA?
V: Escolher modelos, engenharia de prompts, desenhar arquiteturas RAG e criar a governança de IA.

F: Para onde foi o ajuste de desempenho da Lambda?
V: Do domínio 1 para o domínio 4, com o mesmo alcance.

F: Desde quando vale a DVA-C03?
V: Desde 1º de dezembro de 2026. A DVA-C02 foi usada até 30 de novembro de 2026.
