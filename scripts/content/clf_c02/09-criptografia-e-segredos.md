# 09. Criptografia, chaves, certificados e segredos

## Mapa da aula
Esta aula mostra como a AWS ajuda a proteger dados. Você verá:
• criptografia em repouso e em trânsito;
• AWS KMS e AWS CloudHSM;
• AWS Certificate Manager;
• AWS Secrets Manager e Parameter Store;
• Amazon Macie.

## Em repouso e em trânsito
Criptografar é embaralhar o dado para que só quem tem a chave consiga ler.

• Em repouso: o dado está guardado, em um disco, bucket ou banco.
• Em trânsito: o dado está viajando pela rede. A proteção usa TLS, a mesma tecnologia do HTTPS.

Um sistema seguro usa as duas. Um exemplo: o site recebe o formulário por HTTPS (trânsito) e grava no banco criptografado (repouso).

## AWS KMS
O AWS Key Management Service cria e controla chaves de criptografia. Ele se integra a muitos serviços, como S3, EBS e RDS.

Tipos de chave:
• chaves pertencentes à AWS: usadas pelo serviço, sem aparecer na conta;
• chaves gerenciadas pela AWS: ficam na sua conta, criadas por um serviço;
• chaves gerenciadas pelo cliente: você define permissões e rotação.

O uso das chaves fica registrado no AWS CloudTrail, o que ajuda em auditorias.

Palavras-chave: "criar e controlar chaves", "integrado aos serviços", "gerenciado".

## AWS CloudHSM
Um HSM é um equipamento físico feito para guardar chaves. O AWS CloudHSM oferece HSMs dedicados ao cliente, dentro da nuvem.

O cliente controla sozinho as chaves e os usuários do HSM. A AWS cuida do equipamento, mas não acessa as chaves.

Escolha o CloudHSM quando uma norma exigir hardware dedicado de um só cliente. Nos demais casos, o KMS é mais simples.

## AWS Certificate Manager
O AWS Certificate Manager (ACM) cria, guarda e renova certificados TLS. Com eles, um site funciona em HTTPS.

Os certificados públicos usados com serviços integrados, como Elastic Load Balancing, CloudFront e API Gateway, não têm custo adicional. Com a validação por DNS, a renovação é automática.

Palavras-chave: "HTTPS", "certificado SSL/TLS", "renovação automática".

## AWS Secrets Manager
O AWS Secrets Manager guarda senhas de banco, chaves de API e outros segredos. A aplicação busca o segredo quando precisa, em vez de tê-lo no código.

O diferencial é a rotação automática: o serviço pode trocar a senha do banco de tempos em tempos.

Palavras-chave: "rotação automática de credenciais", "senha fora do código".

## Parameter Store
O Parameter Store faz parte do AWS Systems Manager. Ele guarda configurações, como endereços e opções, e também valores secretos criptografados.

Parâmetros padrão não têm cobrança de armazenamento. Ele não oferece rotação automática nativa como o Secrets Manager.

Comparação rápida:
• precisa trocar a senha automaticamente: Secrets Manager;
• precisa guardar configurações simples com baixo custo: Parameter Store.

## Amazon Macie
O Amazon Macie procura dados sensíveis no Amazon S3, como nomes, números de cartão e documentos. Ele usa aprendizado de máquina e correspondência de padrões.

Também avisa sobre buckets públicos ou sem criptografia.

Palavra-chave: "descobrir dados pessoais (PII) no S3".

## Criptografia nos serviços mais comuns
• Amazon S3: todo objeto novo é criptografado por padrão. O cliente pode escolher chaves do KMS.
• Amazon EBS: volumes e snapshots podem ser criptografados.
• Amazon RDS: a criptografia é escolhida ao criar o banco.
• Amazon DynamoDB: os dados são sempre criptografados em repouso.

Quem decide a chave e quem pode usá-la é o cliente. Isso faz parte da segurança na nuvem.

## Questões
Q: Qual serviço cria e controla chaves de criptografia integradas a serviços como S3 e EBS?
- AWS Certificate Manager
+ AWS Key Management Service
- Amazon Macie
- AWS Artifact
E: O AWS KMS gerencia chaves. O ACM gerencia certificados.
Q: Uma norma exige que as chaves fiquem em hardware dedicado, controlado só pelo cliente. Qual serviço atende?
+ AWS CloudHSM
- AWS Secrets Manager
- AWS Shield
- IAM Access Analyzer
E: O CloudHSM oferece módulos de hardware dedicados, com controle exclusivo do cliente sobre as chaves.
Q: Uma empresa quer que a senha do banco seja trocada automaticamente a cada 30 dias. Qual serviço usar?
- AWS Config
- AWS CloudTrail
- Amazon Inspector
+ AWS Secrets Manager
E: O Secrets Manager guarda segredos e oferece rotação automática.
Q: Um site precisa usar HTTPS com certificado renovado automaticamente. Qual serviço ajuda?
- AWS KMS
- Amazon Cognito
+ AWS Certificate Manager
- AWS WAF
E: O ACM emite e renova certificados TLS para serviços integrados.
Q: Qual serviço encontra dados pessoais guardados em buckets do Amazon S3?
- Amazon GuardDuty
+ Amazon Macie
- AWS CloudHSM
- AWS Direct Connect
E: O Macie descobre e classifica dados sensíveis no S3. O GuardDuty detecta ameaças.
Q: Dados viajam do navegador até o servidor protegidos por TLS. Que tipo de proteção é essa?
- Criptografia em repouso
- Rotação de chaves
- Menor privilégio
+ Criptografia em trânsito
E: O TLS protege o dado enquanto ele passa pela rede.
Q: Uma equipe quer guardar endereços e opções de configuração com baixo custo, sem precisar de rotação automática. Qual opção é a mais indicada?
+ AWS Systems Manager Parameter Store
- AWS CloudHSM
- Amazon Macie
- AWS Certificate Manager
E: O Parameter Store guarda configurações e segredos simples, sem cobrança de armazenamento nos parâmetros padrão.
Q: Onde é possível ver o registro de uso de uma chave do AWS KMS para uma auditoria?
- AWS Budgets
- AWS Compute Optimizer
+ AWS CloudTrail
- Amazon CloudFront
E: As chamadas ao KMS são registradas no CloudTrail, com quem usou a chave e quando.
Q: Uma desenvolvedora deixou a senha do banco escrita no código. Qual é a melhor correção?
- Traduzir a senha para outro idioma
+ Guardar a senha no Secrets Manager e buscá-la quando necessário
- Enviar a senha por e-mail à equipe
- Tornar o repositório somente leitura
E: O segredo sai do código e passa a ter acesso controlado e registrado.
Q: Qual opção é um exemplo de criptografia em repouso?
- Acesso a um site por HTTPS
- Uma VPN entre dois escritórios
- Login com autenticação multifator
+ Um volume do Amazon EBS criptografado
E: Em repouso significa que o dado está guardado, como em um disco. HTTPS e VPN protegem o dado em trânsito.

## Flashcards
F: O que é criptografia em repouso?
V: Proteção do dado guardado em disco, bucket ou banco.
F: O que é criptografia em trânsito?
V: Proteção do dado que passa pela rede, com TLS.
F: Para que serve o AWS KMS?
V: Criar e controlar chaves de criptografia integradas aos serviços da AWS.
F: Quando escolher o CloudHSM?
V: Quando for exigido hardware dedicado e controle exclusivo das chaves.
F: Para que serve o AWS Certificate Manager?
V: Emitir, guardar e renovar certificados TLS.
F: Qual é o diferencial do Secrets Manager?
V: Rotação automática de segredos.
F: Para que serve o Parameter Store?
V: Guardar configurações e valores secretos simples, com baixo custo.
F: Para que serve o Amazon Macie?
V: Descobrir dados sensíveis no Amazon S3.
F: O S3 criptografa objetos novos por padrão?
V: Sim.
F: Onde ver quem usou uma chave do KMS?
V: No AWS CloudTrail.
