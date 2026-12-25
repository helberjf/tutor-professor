# 12. Formas de acessar, implantar e operar na AWS

## Mapa da aula
Há várias maneiras de criar e administrar recursos. A prova pede que você escolha a mais adequada.

Você verá:
• console, CLI, SDK e APIs;
• infraestrutura como código;
• AWS CloudFormation e AWS CDK;
• operações repetíveis e operações únicas;
• opções de conexão com a AWS.

## Tudo passa por APIs
Uma API é a porta de entrada de um serviço. Toda ação na AWS, como criar um servidor, é um pedido a uma API.

Console, CLI e SDK são formas diferentes de fazer o mesmo pedido. Por isso, as permissões do IAM valem para todas.

## AWS Management Console
É o site da AWS, usado com o navegador. É bom para aprender, consultar informações e fazer tarefas pontuais.

Há também o aplicativo de celular, útil para acompanhar alarmes e custos.

Limite: tarefas manuais são lentas e difíceis de repetir da mesma forma muitas vezes.

## AWS CLI e AWS CloudShell
A AWS CLI permite executar comandos no terminal. Com ela, você escreve scripts e automatiza tarefas.

O AWS CloudShell é um terminal dentro do console, com a CLI pronta e já autenticado com o seu acesso.

O comando a seguir lista os buckets do S3 da conta.

```bash
aws s3 ls
```

## AWS SDKs
Um SDK é um conjunto de bibliotecas para usar a AWS em uma linguagem de programação, como TypeScript, Java ou Python.

Use o SDK quando a própria aplicação precisa falar com a AWS. Exemplo: um site que grava uma foto no S3.

Você não precisa escrever código na prova. O exemplo mostra apenas a ideia: o programa pede a lista de buckets.

```typescript
import { S3Client, ListBucketsCommand } from "@aws-sdk/client-s3";

const s3 = new S3Client({ region: "sa-east-1" });
const resposta = await s3.send(new ListBucketsCommand({}));
console.log(resposta.Buckets?.map((bucket) => bucket.Name));
```

## Infraestrutura como código
Infraestrutura como código (IaC) é descrever os recursos em arquivos, em vez de clicar no console.

Vantagens:
• ambientes iguais em teste e produção;
• histórico de mudanças;
• criação e remoção rápidas;
• menos erros manuais.

Palavras-chave: "repetível", "consistente", "modelo", "automatizar a criação de recursos".

## AWS CloudFormation e AWS CDK
O AWS CloudFormation lê um modelo em YAML ou JSON e cria os recursos. O conjunto criado se chama stack. O serviço não tem custo próprio na maioria dos usos; você paga pelos recursos.

O AWS CDK permite descrever a infraestrutura em uma linguagem de programação. Ele gera um modelo do CloudFormation.

O exemplo cria um bucket com versionamento usando o CDK em TypeScript.

```typescript
import { Stack, type StackProps } from "aws-cdk-lib";
import { Bucket } from "aws-cdk-lib/aws-s3";
import type { Construct } from "constructs";

export class ArquivosStack extends Stack {
  constructor(scope: Construct, id: string, props?: StackProps) {
    super(scope, id, props);
    new Bucket(this, "Arquivos", { versioned: true });
  }
}
```

## AWS Elastic Beanstalk
O Elastic Beanstalk publica uma aplicação web a partir do código. Ele cria instâncias, balanceador, escala e monitoramento.

Você mantém acesso aos recursos criados e pode ajustá-los.

Diferença: o CloudFormation cria qualquer infraestrutura descrita; o Beanstalk é focado em publicar aplicações com pouca configuração.

## Operação única ou repetível
Pergunte: isso será feito uma vez ou muitas?

• Consulta ou teste rápido: console.
• Tarefa repetida em script: CLI.
• Ação feita por um programa: SDK.
• Ambientes criados várias vezes: CloudFormation ou CDK.

## Formas de conexão
• Internet pública: simples, usada na maioria dos acessos.
• AWS VPN: túnel criptografado pela internet.
• AWS Direct Connect: conexão física dedicada entre a empresa e a AWS, sem passar pela internet pública.

A aula 17 compara essas opções em detalhe.

## Questões
Q: Uma equipe precisa criar o mesmo ambiente em cinco Regiões, sem diferenças entre eles. Qual abordagem é a mais adequada?
- Criar cada ambiente pelo console
+ Usar infraestrutura como código com o AWS CloudFormation
- Pedir a criação ao AWS Support
- Copiar os servidores por e-mail
E: Um modelo do CloudFormation cria ambientes iguais quantas vezes forem necessárias.
Q: Uma aplicação em TypeScript precisa gravar arquivos no Amazon S3. O que o desenvolvedor deve usar?
+ AWS SDK
- AWS Management Console
- AWS Artifact
- AWS CloudShell
E: O SDK permite que o programa chame os serviços da AWS.
Q: Uma administradora quer automatizar tarefas com comandos em scripts no terminal. Qual ferramenta é a indicada?
- AWS Health Dashboard
- Amazon QuickSight
- AWS Budgets
+ AWS CLI
E: A CLI executa ações da AWS por linha de comando e pode ser usada em scripts.
Q: Qual serviço publica uma aplicação web a partir do código e cria sozinho instâncias, balanceador e escala?
- AWS CloudTrail
- Amazon EBS
+ AWS Elastic Beanstalk
- AWS Direct Connect
E: O Elastic Beanstalk cuida do ambiente e mantém os recursos acessíveis ao cliente.
Q: Uma pessoa iniciante quer explorar os serviços visualmente pelo navegador. Qual opção ela deve usar?
- AWS SDK
+ AWS Management Console
- AWS CDK
- AWS CloudFormation
E: O console é a interface web da AWS.
Q: Qual ferramenta permite descrever infraestrutura em uma linguagem de programação e gera modelos do CloudFormation?
- AWS Config
- Amazon Inspector
- AWS CodeBuild
+ AWS CDK
E: O CDK usa linguagens como TypeScript e Java e implanta pelo CloudFormation.
Q: Qual é uma vantagem da infraestrutura como código?
+ Ambientes consistentes e com histórico de mudanças
- Eliminação de todas as permissões do IAM
- Isenção de cobrança dos recursos criados
- Garantia de que nenhuma falha acontecerá
E: Os arquivos podem ser versionados e reutilizados. Os recursos continuam sendo cobrados e protegidos por permissões.
Q: Uma pessoa precisa executar um comando da AWS CLI sem instalar nada no computador. O que pode usar?
- AWS Outposts
- Amazon WorkSpaces
+ AWS CloudShell
- AWS Artifact
E: O CloudShell é um terminal no navegador, com a CLI pronta.
Q: Uma empresa quer uma conexão privada e física com a AWS, sem usar a internet pública. Qual opção atende?
- AWS Site-to-Site VPN
+ AWS Direct Connect
- Internet gateway
- Amazon CloudFront
E: O Direct Connect é uma ligação dedicada. A VPN é criptografada, mas passa pela internet.
Q: O que console, CLI e SDK têm em comum?
- Todos exigem saber programar
- Todos funcionam apenas no navegador
- Todos ignoram as permissões do IAM
+ Todos fazem pedidos às APIs da AWS
E: São formas diferentes de chamar as mesmas APIs, sujeitas às mesmas permissões.

## Flashcards
F: O que é a AWS CLI?
V: Ferramenta de linha de comando para usar a AWS e automatizar com scripts.
F: O que é um AWS SDK?
V: Bibliotecas para usar a AWS dentro de um programa.
F: O que é infraestrutura como código?
V: Descrever recursos em arquivos para criá-los de forma repetível.
F: Para que serve o AWS CloudFormation?
V: Criar recursos a partir de um modelo em YAML ou JSON.
F: O que é uma stack?
V: O conjunto de recursos criado e administrado por um modelo do CloudFormation.
F: O que é o AWS CDK?
V: Ferramenta para definir infraestrutura em linguagem de programação, gerando CloudFormation.
F: Para que serve o AWS Elastic Beanstalk?
V: Publicar aplicações web a partir do código, com o ambiente criado pela AWS.
F: O que é o AWS CloudShell?
V: Terminal no navegador com a AWS CLI pronta.
F: Quando o console é a melhor escolha?
V: Para aprender, consultar e fazer tarefas pontuais.
F: O que é uma API?
V: A porta de entrada por onde programas pedem ações a um serviço.
