# 07. Imagens de contêiner: Dockerfile, Amazon ECR, tags e lifecycle

## Mapa da aula
A DVA-C03 passou a citar a criação e a administração de imagens. Nesta aula:

• imagem, camada, tag e digest;
• um Dockerfile menor e mais seguro;
• autenticação e envio ao Amazon ECR;
• tags imutáveis e rastreio de versões;
• lifecycle policies;
• varredura de vulnerabilidades;
• permissões, outras contas e diagnóstico.

## Conceitos
• Imagem: pacote com a aplicação, as dependências e a configuração de execução.
• Contêiner: uma execução da imagem.
• Camada: resultado de uma instrução do Dockerfile. Camadas iguais são reaproveitadas.
• Registry e repositório: o ECR é o registry; cada repositório guarda as versões de uma imagem.
• Tag: nome dado a uma versão, como 1.4.2. Pode mudar de imagem, se a configuração permitir.
• Digest: identificador sha256 do conteúdo. Se o conteúdo muda, o digest muda.

Endereço de uma imagem no ECR privado: conta.dkr.ecr.região.amazonaws.com/repositório:tag. Para fixar o conteúdo exato, use @sha256 no lugar da tag.

## Um Dockerfile em etapas
O build em várias etapas (multi-stage) separa a compilação da execução. As ferramentas de compilação ficam na primeira etapa, e a imagem final recebe só o necessário.

Observe a ordem: os arquivos de dependências são copiados antes do código. Quando só o código muda, o Docker reaproveita a camada do npm ci, e o build fica mais rápido.

```dockerfile
FROM public.ecr.aws/docker/library/node:24-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY tsconfig.json ./
COPY src ./src
RUN npm run build && npm prune --omit=dev

FROM public.ecr.aws/docker/library/node:24-slim
WORKDIR /app
ENV NODE_ENV=production
COPY --from=build --chown=node:node /app/node_modules ./node_modules
COPY --from=build --chown=node:node /app/dist ./dist
USER node
EXPOSE 3000
CMD ["node", "dist/server.js"]
```

## Cuidados no Dockerfile
• Segredos: não use ARG ou ENV para senhas, nem copie o arquivo .env. Eles podem ficar nas camadas ou no histórico, mesmo que uma etapa posterior apague o arquivo.
• .dockerignore: exclua node_modules, .git, testes e arquivos locais.
• USER: evite executar como root.
• CMD em formato de lista: o processo recebe o SIGTERM diretamente e pode encerrar com cuidado.
• Imagem base: prefira uma versão definida e pequena, e atualize-a com frequência.
• EXPOSE: só documenta a porta. Não abre o security group nem publica o serviço.

Em execução, os segredos devem vir do Secrets Manager ou do Parameter Store.

## Enviar ao Amazon ECR
O envio tem quatro passos: autenticar o Docker, construir, marcar com a tag e enviar.

O comando get-login-password devolve uma senha temporária, válida por 12 horas. O usuário é sempre AWS.

A identidade precisa de ecr:GetAuthorizationToken, que usa Resource igual a *, e das ações de envio no repositório. Em uma etapa do CodeBuild com Docker comum, ative o modo privilegiado para construir imagens.

Este é um buildspec que usa o commit como tag.

```yaml
version: 0.2
env:
  variables:
    REPO: 111122223333.dkr.ecr.us-east-1.amazonaws.com/pedidos
phases:
  pre_build:
    commands:
      - aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 111122223333.dkr.ecr.us-east-1.amazonaws.com
      - TAG=$(echo "$CODEBUILD_RESOLVED_SOURCE_VERSION" | cut -c1-12)
  build:
    commands:
      - docker build -t "$REPO:$TAG" .
      - docker push "$REPO:$TAG"
```

## Estratégia de tags
A tag latest não tem função especial. Ela é só um nome, que pode apontar para imagens diferentes ao longo do tempo. Em produção, isso dificulta saber o que está em execução e voltar atrás.

Prefira:

• o hash do commit, que liga a imagem ao código;
• uma versão, como 2.3.1;
• a mesma imagem em teste e produção, mudando só a configuração.

O ECR permite tags imutáveis. Com essa opção, enviar outra imagem com uma tag já usada gera ImageTagAlreadyExistsException. A solução é criar uma tag nova, e não desativar a proteção.

Construa uma vez e promova a mesma imagem entre ambientes. Uma nova construção pode trazer dependências diferentes.

## Lifecycle policies
Cada build cria uma imagem, e o armazenamento é cobrado. Uma lifecycle policy remove imagens antigas de forma automática.

Critérios comuns:

• imageCountMoreThan: manter as N imagens mais recentes;
• sinceImagePushed: remover depois de N dias do envio;
• tagStatus: aplicar a imagens sem tag, com certas tags ou a todas.

Cada regra tem uma prioridade, e os números menores são avaliados primeiro. Uma imagem é removida por no máximo uma regra. Use a pré-visualização antes de ativar. Depois que a imagem atende ao critério, a remoção ocorre em até 24 horas.

Cuidado: a política não verifica se uma imagem ainda é usada pelo ECS ou pelo EKS. Mantenha versões suficientes para o rollback.

```json
{
  "rules": [
    {
      "rulePriority": 1,
      "description": "Remover imagens sem tag depois de 7 dias",
      "selection": { "tagStatus": "untagged", "countType": "sinceImagePushed", "countUnit": "days", "countNumber": 7 },
      "action": { "type": "expire" }
    },
    {
      "rulePriority": 2,
      "description": "Manter as 30 imagens mais recentes",
      "selection": { "tagStatus": "any", "countType": "imageCountMoreThan", "countNumber": 30 },
      "action": { "type": "expire" }
    }
  ]
}
```

## Procurar vulnerabilidades
O ECR oferece dois tipos de varredura:

• Básica: procura falhas conhecidas em pacotes do sistema operacional, no envio ou sob demanda.
• Avançada (enhanced): usa o Amazon Inspector, inclui pacotes de linguagens e pode reavaliar as imagens quando surgem novas falhas.

A varredura informa, mas não bloqueia a implantação sozinha. Para bloquear, o pipeline deve ler o resultado e falhar quando houver achados críticos.

Para corrigir, atualize a imagem base e as dependências, construa de novo e implante. Alterar um contêiner em execução não corrige a imagem.

## Permissões e outras contas
Quem baixa a imagem depende do serviço:

• ECS com Fargate: a task execution role;
• EKS com nós EC2: a role do nó;
• EKS com Fargate: a pod execution role;
• Lambda: o serviço precisa de acesso pela política do repositório, e o repositório deve estar na mesma Região da função.

Para outra conta usar a imagem, são necessárias duas partes: uma repository policy na conta de origem e a permissão do IAM na conta que baixa.

Em subnets privadas sem NAT, crie os interface endpoints ecr.api e ecr.dkr e o gateway endpoint do S3, porque as camadas ficam no S3. Para enviar logs ao CloudWatch, inclua o endpoint logs.

A replicação do ECR copia imagens para outras Regiões ou contas. O pull through cache guarda no ECR cópias de imagens de registries externos.

## Diagnóstico
• no basic auth credentials: falta fazer login, o token expirou ou a Região está errada.
• CannotPullContainerError: tag inexistente, permissão ou rede.
• exec format error: a imagem foi construída para outra arquitetura. Uma imagem ARM não roda em uma tarefa x86.
• ImageTagAlreadyExistsException: a tag é imutável e já foi usada.
• Imagem enorme: falta multi-stage ou .dockerignore.
• Mudança não aparece: a tarefa ainda usa a imagem anterior. Registre uma nova revisão com a nova tag.

Para escolher a arquitetura no build, use docker build --platform linux/amd64 ou linux/arm64.

## Pegadinhas frequentes
• Apagar um segredo em uma camada posterior não o remove da imagem.
• latest não é atualizada sozinha.
• Varredura do ECR não impede a implantação por conta própria.
• Lifecycle policy não sabe quais imagens estão em uso.
• O token de login vale 12 horas.
• Endpoints do ECR sem o do S3 não bastam para baixar as camadas.

## Resumo para revisão
• Multi-stage, .dockerignore, usuário comum e dependências antes do código.
• Tag única por versão; tag imutável; digest para fixar o conteúdo.
• Login: get-login-password, usuário AWS, 12 horas.
• Lifecycle: por quantidade ou idade, com prioridade.
• Varredura básica ou avançada, com o Amazon Inspector.
• Rede privada: ecr.api, ecr.dkr e S3.

## Questões

Q: Um repositório do ECR acumula centenas de imagens sem tag, e o custo cresce. A equipe quer remover as que têm mais de 7 dias, sem criar código. O que usar?
- Uma função Lambda diária que liste e apague cada imagem antiga.
+ Uma lifecycle policy para imagens untagged, com sinceImagePushed de 7 dias.
- Uma regra de S3 Lifecycle no bucket em que o ECR guarda as camadas.
- A varredura avançada do ECR, com remoção automática das imagens antigas.
E: A lifecycle policy do ECR faz isso sem código. O bucket das camadas é administrado pela AWS, e a varredura procura vulnerabilidades, sem apagar imagens por idade.

Q: Um build falha com ImageTagAlreadyExistsException ao enviar a imagem com a tag release. O repositório usa tags imutáveis. Qual é a melhor correção?
- Desativar a imutabilidade durante cada build e ativá-la no fim.
- Apagar todas as imagens do repositório antes de cada envio.
- Repetir o envio com backoff exponencial, até a tag ser aceita.
+ Usar uma tag única em cada build, como o hash do commit.
E: A tag imutável protege a versão publicada. Uma tag por commit mantém a rastreabilidade e permite voltar atrás. Repetir o envio traria o mesmo erro.

Q: Um Dockerfile copia um arquivo com uma senha, usa-o em um RUN e o apaga na instrução seguinte. A imagem é compartilhada com outra equipe. Qual é o problema?
+ A senha continua em uma camada anterior e pode ser recuperada.
- O arquivo volta a aparecer quando o contêiner recebe um SIGTERM.
- O ECR recusa imagens que tiveram arquivos apagados durante o build.
- A senha passa a ser uma tag pública no repositório da imagem.
E: Cada instrução cria uma camada, e apagar o arquivo depois não altera a anterior. Use segredos de build que não ficam na imagem e troque a senha exposta.

Q: Uma tarefa do Fargate x86 termina logo ao iniciar com "exec format error". A imagem foi construída em um computador ARM. O que corrigir?
- Aumentar a memória da tarefa e o período de carência do service.
- Dar à task role a permissão ecr:GetAuthorizationToken.
+ Construir a imagem para linux/amd64 ou configurar a tarefa para ARM64.
- Trocar o CMD por EXPOSE no fim do Dockerfile da aplicação.
E: A arquitetura da imagem precisa combinar com a da tarefa. A imagem já foi baixada, então não há falta de permissão, e memória não resolve um binário incompatível.

Q: Qualquer mudança no código faz o build repetir o npm ci, que demora 4 minutos. O Dockerfile tem COPY . . antes do npm ci. O que fazer?
- Executar o npm ci no início do contêiner, a cada inicialização.
+ Copiar os arquivos de dependências, executar npm ci e só depois copiar o código.
- Usar a tag latest na imagem base, para o Docker guardar as dependências.
- Remover o package-lock.json, para que a camada nunca seja invalidada.
E: O cache de uma camada é perdido quando os arquivos copiados antes dela mudam. Separar as dependências mantém o cache. Instalar na inicialização atrasa e torna a execução menos previsível.

Q: Tarefas do Fargate em subnets privadas sem NAT têm os endpoints ecr.api e ecr.dkr, mas falham ao baixar a imagem. As permissões estão corretas. O que falta?
- Um interface endpoint do AWS STS com acesso público habilitado.
- Um internet gateway anexado diretamente ao repositório do ECR.
- Uma repository policy que permita o acesso de qualquer conta.
+ Um gateway endpoint do Amazon S3 na tabela de rotas das subnets.
E: O ECR guarda as camadas no S3. Sem caminho para o S3, o download falha. Repositórios não recebem internet gateways, e liberar todas as contas criaria um risco.

Q: Uma empresa quer saber de novas vulnerabilidades em pacotes do npm em imagens já enviadas, sem novo push. O que configurar?
+ A varredura avançada do ECR, que usa o Amazon Inspector de forma contínua.
- A varredura básica do ECR, configurada para ocorrer somente no envio.
- Uma lifecycle policy que mantenha apenas as imagens mais recentes.
- Tags imutáveis, que impedem o uso de pacotes com vulnerabilidades.
E: A varredura avançada cobre pacotes de linguagens e reavalia imagens quando surgem novas falhas. A básica se concentra no sistema operacional. Lifecycle e imutabilidade têm outros objetivos.

Q: A conta A guarda uma imagem que tarefas da conta B precisam baixar. A execution role da conta B já tem as ações do ECR. O que mais é necessário?
- Uma cópia da chave de acesso do usuário root da conta A.
- Um peering entre as VPCs das duas contas, com DNS compartilhado.
+ Uma repository policy na conta A que permita o acesso da conta B.
- Um repositório público com o mesmo nome criado na conta B.
E: No acesso entre contas, a identidade e o recurso precisam permitir. O ECR não exige peering, e tornar a imagem pública daria acesso a todos.

Q: Produção apresentou um erro, e ninguém sabe qual commit está em execução, porque todas as tarefas usam a tag latest. Qual prática evita isso?
- Enviar a imagem duas vezes, para confirmar o conteúdo da tag latest.
+ Marcar cada imagem com o commit e usar essa tag na task definition.
- Guardar o nome do autor do commit na descrição do cluster.
- Construir a imagem de novo em cada ambiente, com o mesmo código.
E: Uma tag única liga a execução ao código e facilita o rollback. Reconstruir por ambiente pode gerar imagens diferentes com o mesmo código.

Q: A varredura encontra uma falha crítica, mas o pipeline publica a imagem mesmo assim. O que a equipe deve mudar?
- Esperar o ECR bloquear o download da imagem na próxima varredura.
- Corrigir o pacote dentro dos contêineres que estão em execução.
- Reduzir a quantidade de imagens mantidas pela lifecycle policy.
+ Acrescentar uma etapa que leia os achados e falhe acima do limite definido.
E: A varredura apenas informa. O pipeline precisa aplicar a regra. A correção deve ocorrer na imagem, com nova construção, porque contêineres são substituídos.

## Flashcards

F: Tag vs. digest de uma imagem
V: Tag é um nome, que pode mudar de imagem. Digest é o identificador sha256 do conteúdo exato.

F: O que é um build multi-stage?
V: Um Dockerfile com várias etapas: compila em uma e copia só o resultado para a imagem final.

F: Por que copiar package.json antes do código?
V: Para reaproveitar a camada das dependências quando só o código muda.

F: Quanto tempo vale o login do ECR?
V: 12 horas. Use aws ecr get-login-password e o usuário AWS no docker login.

F: Para que servem tags imutáveis?
V: Impedir que uma tag existente passe a apontar para outra imagem.

F: O que faz uma lifecycle policy do ECR?
V: Remove imagens por quantidade ou idade, com regras ordenadas por prioridade.

F: Varredura básica vs. avançada no ECR
V: Básica: pacotes do sistema operacional. Avançada: Amazon Inspector, com pacotes de linguagens e reavaliação contínua.

F: O que indica exec format error?
V: A imagem foi construída para uma arquitetura diferente da usada na execução.

F: Quais endpoints permitem baixar do ECR sem internet?
V: ecr.api, ecr.dkr e o gateway endpoint do S3. Inclua logs para o CloudWatch Logs.

F: Quem baixa a imagem em uma tarefa do ECS com Fargate?
V: A task execution role. A task role é usada pelo código da aplicação.
