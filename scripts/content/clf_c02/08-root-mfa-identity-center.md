# 08. Usuário root, MFA, IAM Identity Center e federação

## Mapa da aula
Nesta aula você aprenderá:
• o que é o usuário root e como protegê-lo;
• as tarefas que só ele pode fazer;
• como funciona a autenticação multifator (MFA);
• como dar acesso a muitas pessoas com o IAM Identity Center;
• a diferença entre Identity Center, Cognito e Directory Service.

## O usuário root
O usuário root nasce com a conta e usa o e-mail do cadastro. Ele tem acesso total, e uma policy do IAM não consegue limitá-lo.

Como protegê-lo:
• ative o MFA;
• use uma senha forte e exclusiva;
• não crie chaves de acesso para ele;
• não o use no dia a dia;
• mantenha atualizados o e-mail e os contatos da conta.

Para o trabalho diário, crie um acesso administrativo separado.

## Tarefas que exigem o root
A maioria das tarefas não precisa do root. Exemplos das que precisam:
• mudar o nome da conta, o e-mail ou a senha do root;
• encerrar a conta;
• restaurar permissões quando o único administrador perdeu o acesso;
• ativar o acesso do IAM às informações de cobrança;
• cadastrar-se como vendedor no Reserved Instance Marketplace;
• ativar o MFA Delete em um bucket do S3;
• inscrever-se no AWS GovCloud (US).

Criar usuários, instâncias ou buckets não exige root.

## MFA
Autenticação multifator exige duas provas de identidade: algo que você sabe, como a senha, e algo que você tem, como o celular ou uma chave física.

Se alguém descobrir a senha, ainda precisará do segundo fator.

Tipos aceitos na AWS:
• passkeys e chaves de segurança físicas;
• aplicativo autenticador no celular;
• token físico que gera códigos.

Ative primeiro no root e nos usuários com muitos poderes. A meta é que todos usem.

## AWS IAM Identity Center
O IAM Identity Center dá acesso único (single sign-on) a várias contas da AWS e a aplicativos de negócio.

A pessoa entra uma vez em um portal e vê as contas às quais tem acesso. As credenciais são temporárias.

Ele pode usar o próprio cadastro de usuários ou se conectar ao diretório da empresa, como o Microsoft Active Directory, o Okta ou o Microsoft Entra ID.

É a recomendação da AWS para o acesso de funcionários. Ele era chamado de AWS Single Sign-On (AWS SSO).

## Federação
Federação é usar uma identidade que já existe em outro lugar. O funcionário entra com a conta da empresa, e a AWS confia nesse login.

Benefícios:
• uma senha a menos para cada pessoa;
• quando alguém sai da empresa, basta desativar o acesso no diretório;
• não há usuários do IAM para manter.

Padrões comuns são SAML 2.0 e OpenID Connect. Para a prova, basta reconhecer os nomes.

## Amazon Cognito
O Amazon Cognito cuida do login de clientes em aplicativos web e de celular. Ele oferece cadastro, senha, MFA e login com contas sociais, como Google, Apple e Facebook.

Compare:
• funcionários acessando contas AWS: IAM Identity Center;
• clientes do seu aplicativo: Amazon Cognito.

## AWS Directory Service
O AWS Directory Service oferece o Microsoft Active Directory gerenciado na AWS. Ele atende sistemas que dependem do Active Directory, como servidores Windows que precisam ingressar em um domínio.

Com ele, a empresa pode manter o mesmo modelo de usuários e grupos que já utiliza.

## Guardar segredos e acessos temporários
Outros termos que aparecem:
• AWS Security Token Service (AWS STS): emite credenciais temporárias quando alguém assume uma role;
• AWS Secrets Manager: guarda senhas e chaves e pode trocá-las automaticamente;
• AWS Systems Manager Parameter Store: guarda configurações e valores secretos simples.

A aula 09 aprofunda os dois últimos.

## Questões
Q: Qual ação deve ser feita logo após criar uma conta AWS?
- Criar chaves de acesso para o usuário root
- Compartilhar a senha do root com a equipe
+ Ativar o MFA no usuário root
- Usar o root para as tarefas diárias
E: O root tem acesso total. Protegê-lo com MFA e evitar seu uso reduz o risco.
Q: Qual tarefa exige o usuário root?
- Criar um bucket do S3
+ Encerrar a conta AWS
- Iniciar uma instância EC2
- Criar um grupo no IAM
E: Encerrar a conta e mudar o e-mail do root são tarefas do root. As demais podem ser feitas por usuários com permissão.
Q: Uma empresa tem 30 contas AWS e quer que os funcionários entrem uma única vez com a conta corporativa. Qual serviço atende melhor?
+ AWS IAM Identity Center
- Amazon Cognito
- AWS Secrets Manager
- AWS Certificate Manager
E: O IAM Identity Center oferece acesso único a várias contas. O Cognito é para usuários de aplicativos.
Q: Um aplicativo de celular precisa permitir cadastro e login de clientes com contas sociais. Qual serviço usar?
- AWS Directory Service
- AWS IAM Identity Center
- IAM Access Analyzer
+ Amazon Cognito
E: O Cognito gerencia usuários de aplicativos web e móveis, inclusive com login social.
Q: Qual combinação é um exemplo de autenticação multifator?
- Senha e nome de usuário
- Duas senhas diferentes
+ Senha e código do aplicativo autenticador
- Nome de usuário e e-mail
E: MFA combina fatores de tipos diferentes: algo que se sabe e algo que se tem.
Q: Uma empresa tem servidores Windows na AWS que precisam ingressar em um domínio do Active Directory gerenciado. Qual serviço atende?
- Amazon Cognito
+ AWS Directory Service
- AWS Organizations
- Amazon Macie
E: O Directory Service oferece o Microsoft Active Directory gerenciado.
Q: Qual é a vantagem da federação de identidades para uma empresa?
+ Usar as contas corporativas já existentes para acessar a AWS
- Eliminar a necessidade de permissões
- Tornar públicos os recursos da conta
- Dispensar o MFA para administradores
E: Com a federação, a AWS confia no login do diretório da empresa. As permissões continuam sendo definidas.
Q: O que a AWS recomenda sobre chaves de acesso do usuário root?
- Trocá-las a cada semana
- Guardá-las no código da aplicação
- Criar duas, para ter uma reserva
+ Não criá-las
E: Uma chave do root daria acesso total a quem a obtivesse. Use roles ou identidades com permissões limitadas.
Q: Qual serviço emite credenciais temporárias quando uma role é assumida?
- AWS KMS
- AWS Artifact
+ AWS Security Token Service
- Amazon GuardDuty
E: O AWS STS gera credenciais com prazo de validade.
Q: Um funcionário deixou a empresa, que usa o IAM Identity Center ligado ao diretório corporativo. Qual é a forma mais simples de remover o acesso dele às contas AWS?
- Trocar a senha do root em cada conta
+ Desativar o usuário no diretório corporativo
- Excluir todas as roles das contas
- Encerrar as contas que ele usava
E: Como a identidade vem do diretório, desativá-la ali encerra o acesso de forma central.

## Flashcards
F: O que é o usuário root?
V: A identidade criada com a conta, com acesso total. Use só quando necessário.
F: Como proteger o root?
V: MFA, senha forte, nenhuma chave de acesso e uso raro.
F: Cite três tarefas que exigem o root.
V: Encerrar a conta, mudar o e-mail do root e ativar o acesso do IAM à cobrança.
F: O que é MFA?
V: Login com dois fatores de tipos diferentes, como senha e código do celular.
F: Para que serve o IAM Identity Center?
V: Acesso único de funcionários a várias contas AWS e aplicativos.
F: Para que serve o Amazon Cognito?
V: Cadastro e login de clientes em aplicativos web e móveis.
F: Para que serve o AWS Directory Service?
V: Oferecer o Microsoft Active Directory gerenciado na AWS.
F: O que é federação?
V: Usar uma identidade externa, como a conta da empresa, para acessar a AWS.
F: O que faz o AWS STS?
V: Emite credenciais temporárias.
F: Qual era o nome antigo do IAM Identity Center?
V: AWS Single Sign-On (AWS SSO).
