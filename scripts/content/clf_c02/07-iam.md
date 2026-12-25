# 07. IAM: usuários, grupos, roles e policies

## Mapa da aula
O AWS Identity and Access Management (IAM) controla quem pode fazer o quê na conta. Ele é gratuito e global.

Você verá:
• usuários, grupos, roles e policies;
• autenticação e autorização;
• o princípio do menor privilégio;
• chaves de acesso e como evitá-las;
• relatórios que ajudam a revisar acessos.

## Autenticação e autorização
Autenticação responde "quem é você?". Exemplos: senha, MFA, chave de acesso.

Autorização responde "o que você pode fazer?". Ela é definida por policies.

Uma pessoa pode entrar com a senha certa e, mesmo assim, não conseguir apagar um bucket. Ela foi autenticada, mas não autorizada.

## Usuários e grupos
Um usuário do IAM representa uma pessoa ou aplicação, com credenciais de longa duração.

Um grupo reúne usuários com a mesma função. As permissões dadas ao grupo valem para todos os membros. Exemplo: o grupo Financeiro pode ver a fatura.

Pontos de prova:
• um usuário pode estar em vários grupos;
• um grupo não contém outro grupo;
• ninguém faz login como grupo;
• não compartilhe o mesmo usuário entre pessoas, porque isso impede saber quem fez o quê.

## Roles
Uma role é uma identidade com permissões, mas sem senha ou chave fixa. Quem assume a role recebe credenciais temporárias.

Use roles para:
• dar acesso a um serviço, como uma instância EC2 que lê arquivos no S3;
• permitir acesso entre contas;
• receber usuários que entram pelo diretório da empresa.

Dica: se a questão diz "uma aplicação no EC2 precisa acessar o S3 com segurança", a resposta é uma role do IAM.

## Policies
Uma policy é um documento em JSON que lista permissões. Os elementos principais são:
• Effect: permite (Allow) ou nega (Deny);
• Action: a ação, como s3:GetObject;
• Resource: o recurso ao qual se aplica.

Regras de decisão:
1. Por padrão, tudo é negado.
2. Um Allow libera.
3. Um Deny explícito vence sempre.

Há policies gerenciadas pela AWS, prontas para uso, e policies gerenciadas pelo cliente, feitas sob medida.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::relatorios-da-empresa/*"
    }
  ]
}
```

## Menor privilégio
Menor privilégio é dar somente as permissões necessárias para a tarefa, e nada além.

Comece com pouco e acrescente quando houver necessidade. Revise com frequência e remova o que não é usado.

Exemplo: quem só lê relatórios recebe permissão de leitura naquele bucket, sem poder apagar nem ver outros.

## Chaves de acesso
Para usar a AWS CLI ou o SDK, um usuário do IAM pode ter uma chave de acesso: um ID e uma chave secreta.

Boas práticas:
• prefira credenciais temporárias, com roles ou IAM Identity Center;
• nunca grave a chave no código nem em repositórios;
• troque e remova chaves antigas;
• se uma chave vazar, desative-a imediatamente.

A chave secreta aparece uma única vez, na criação. Se for perdida, crie outra.

## Ferramentas para revisar acessos
• Relatório de credenciais (credential report): lista os usuários da conta e a situação de senhas, chaves e MFA.
• Último acesso: mostra quais serviços um usuário ou role usou e quando.
• IAM Access Analyzer: aponta recursos compartilhados com fora da conta e ajuda a reduzir permissões.
• Política de senhas: define tamanho mínimo, tipos de caractere e validade.

## Resumo para a prova
• Pessoa com acesso duradouro: usuário, ou melhor, acesso federado.
• Mesmas permissões para muitas pessoas: grupo.
• Serviço ou acesso temporário: role.
• Documento de permissões: policy.
• IAM é global: não se escolhe Região.
• Permitido e negado ao mesmo tempo: vale o negado.

## Questões
Q: Uma aplicação em uma instância EC2 precisa ler arquivos do Amazon S3. Qual é a forma mais segura de dar o acesso?
- Gravar uma chave de acesso no código
- Tornar o bucket público
+ Associar uma role do IAM à instância
- Usar as credenciais do usuário root
E: A role entrega credenciais temporárias, sem segredo gravado na aplicação.
Q: Vinte pessoas do financeiro precisam das mesmas permissões. Qual recurso do IAM simplifica a administração?
+ Grupo
- Role de serviço
- Chave de acesso
- Relatório de credenciais
E: As permissões do grupo valem para todos os membros. Quem entra ou sai da área é incluído ou removido do grupo.
Q: Uma policy permite apagar objetos e outra nega explicitamente a mesma ação para o mesmo usuário. O que acontece?
- A ação é permitida, porque o Allow vem primeiro
- A decisão depende da Região
- O usuário precisa confirmar a operação
+ A ação é negada, porque o Deny explícito prevalece
E: No IAM, um Deny explícito vence qualquer Allow.
Q: O que é o princípio do menor privilégio?
- Dar acesso total e registrar o uso
+ Dar apenas as permissões necessárias para a tarefa
- Dar o mesmo acesso a todos os usuários
- Remover a senha dos usuários comuns
E: O objetivo é limitar o dano possível em caso de erro ou credencial roubada.
Q: Um administrador precisa de uma lista de todos os usuários do IAM com a situação de senhas, chaves e MFA. O que deve usar?
- AWS Cost Explorer
- Amazon Inspector
+ Relatório de credenciais do IAM
- AWS Health Dashboard
E: O credential report mostra o estado das credenciais de todos os usuários da conta.
Q: Um usuário digitou a senha correta, mas recebeu uma mensagem de acesso negado ao abrir um serviço. O que falhou?
- A autenticação
+ A autorização
- A criptografia
- A federação
E: Ele foi identificado corretamente, mas não tem permissão para a ação.
Q: Em que Região um usuário do IAM precisa ser criado para acessar recursos em São Paulo e na Irlanda?
- Somente em São Paulo
- Nas duas Regiões
- Na Região mais próxima do usuário
+ Em nenhuma específica, porque o IAM é global
E: Usuários, grupos, roles e policies do IAM valem para a conta toda.
Q: Uma empresa descobre que uma chave de acesso foi publicada na internet. Qual deve ser a primeira ação?
+ Desativar a chave imediatamente
- Aguardar a próxima fatura
- Aumentar o tamanho da senha do usuário
- Criar um novo grupo no IAM
E: Desativar interrompe o uso indevido. Depois, crie outra credencial se necessário e investigue as ações no CloudTrail.
Q: Qual elemento descreve, em JSON, as ações permitidas ou negadas?
- Grupo
- MFA
+ Policy
- Usuário
E: A policy reúne Effect, Action e Resource e pode ser anexada a usuários, grupos e roles.
Q: Qual recurso identifica buckets e roles que podem ser acessados de fora da conta?
- AWS Budgets
+ IAM Access Analyzer
- AWS Shield
- Amazon Route 53
E: O IAM Access Analyzer encontra acessos externos e ajuda a refinar permissões.

## Flashcards
F: O que é o IAM?
V: Serviço global e gratuito que controla quem pode fazer o quê na conta AWS.
F: Qual é a diferença entre autenticação e autorização?
V: Autenticação confirma quem é. Autorização define o que pode fazer.
F: Quando usar uma role?
V: Para serviços, acesso entre contas e acessos temporários.
F: O que é uma policy?
V: Documento JSON com permissões: Effect, Action e Resource.
F: O que vence: Allow ou Deny explícito?
V: Deny explícito.
F: Qual é o padrão do IAM quando nada foi definido?
V: Tudo é negado.
F: O que é menor privilégio?
V: Dar só as permissões necessárias para a tarefa.
F: O que o relatório de credenciais mostra?
V: Usuários da conta e a situação de senhas, chaves e MFA.
F: O que faz o IAM Access Analyzer?
V: Aponta acessos externos a recursos e ajuda a reduzir permissões.
F: Um grupo pode conter outro grupo?
V: Não. Grupos contêm apenas usuários.
