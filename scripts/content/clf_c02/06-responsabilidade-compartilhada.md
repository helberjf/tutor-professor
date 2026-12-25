# 06. Modelo de responsabilidade compartilhada

## Mapa da aula
Segurança na AWS é dividida entre a AWS e o cliente. Este é um dos temas mais cobrados na prova.

Ao terminar, você saberá:
• separar o que é da AWS e o que é do cliente;
• explicar por que a divisão muda conforme o serviço;
• reconhecer controles herdados, compartilhados e específicos do cliente.

## Segurança da nuvem e segurança na nuvem
A frase que resolve quase tudo:
• a AWS cuida da segurança DA nuvem;
• o cliente cuida da segurança NA nuvem.

Da nuvem: prédios, energia, hardware, rede global e o software que faz os serviços funcionarem.

Na nuvem: o que o cliente coloca e configura, como dados, acessos, senhas, regras de rede e criptografia.

Pense em um prédio de apartamentos. O condomínio cuida da portaria e da estrutura. Você cuida da chave da sua porta e do que há dentro.

## O que é sempre da AWS
• Segurança física dos data centers.
• Hardware de computação, armazenamento, banco e rede.
• Camada de virtualização.
• Regiões, zonas de disponibilidade e pontos de presença.
• Descarte seguro de discos antigos.

Nenhum cliente visita um data center da AWS para auditar. Em vez disso, ele consulta relatórios no AWS Artifact.

## O que é sempre do cliente
• Os dados e a classificação deles.
• Quem tem acesso: usuários, permissões e MFA.
• A configuração dos serviços que usa.
• A decisão de criptografar e o controle de quem usa as chaves.
• A proteção dos computadores e das senhas da equipe.

Se um bucket do S3 for aberto ao público por engano, a responsabilidade é do cliente. A infraestrutura funcionou; a configuração é que estava errada.

## Como muda no Amazon EC2
O EC2 é infraestrutura, então o cliente faz mais:
• atualiza o sistema operacional;
• instala e atualiza programas;
• configura o firewall, com security groups;
• protege os dados e os acessos.

A AWS cuida do servidor físico e da virtualização.

## Como muda no Amazon RDS
O RDS é um serviço gerenciado. A AWS também:
• instala e atualiza o sistema operacional;
• aplica correções ao banco, na janela de manutenção escolhida pelo cliente;
• executa os backups automáticos configurados.

O cliente continua com os dados, os usuários do banco, as regras de rede e a escolha de criptografar.

## Como muda no AWS Lambda e no Amazon S3
Em serviços mais abstratos, o cliente faz menos.

No Lambda, a AWS cuida de servidores, sistema operacional e ambiente de execução. O cliente cuida do código, das permissões da função e dos dados.

No S3, a AWS cuida de toda a infraestrutura. O cliente define quem acessa os objetos, o versionamento, o ciclo de vida e as opções de criptografia.

Regra: quanto mais gerenciado o serviço, menor a parte do cliente. Dados e acessos nunca saem da parte dele.

## Controles herdados, compartilhados e do cliente
• Herdados: o cliente recebe prontos da AWS. Exemplos: controles físicos e ambientais.
• Compartilhados: os dois lados fazem, cada um na sua camada. Exemplos: aplicação de correções, gestão de configuração e treinamento.
• Específicos do cliente: dependem só dele. Exemplo: escolher em que zona ou Região os dados ficam conforme suas regras.

Na aplicação de correções, a AWS atualiza a infraestrutura, e o cliente atualiza o sistema operacional das suas instâncias EC2. Cada lado também treina a própria equipe.

## Como resolver a questão
Faça três perguntas:
1. É algo físico ou da infraestrutura? É da AWS.
2. É dado, senha, permissão ou configuração? É do cliente.
3. É sistema operacional? No EC2, é do cliente. No RDS e no Lambda, é da AWS.

Cuidado com as palavras "correção" e "atualização": a resposta depende do serviço citado.

## Questões
Q: Quem é responsável por aplicar correções no sistema operacional de uma instância Amazon EC2?
- A AWS, em todos os casos
+ O cliente
- O fabricante do hardware
- O AWS Trusted Advisor
E: No EC2, o sistema operacional é do cliente. No RDS e no Lambda, essa tarefa é da AWS.
Q: Qual tarefa é responsabilidade da AWS?
+ Controlar o acesso físico aos data centers
- Definir as permissões dos usuários
- Classificar os dados dos clientes
- Configurar os security groups
E: A AWS cuida da infraestrutura física. Permissões, dados e regras de rede são do cliente.
Q: Um bucket do Amazon S3 com dados de clientes foi deixado público por engano. De quem é a responsabilidade pela configuração?
- Da AWS, porque o S3 é gerenciado
- Do provedor de internet
- Da AWS e do fabricante dos discos
+ Do cliente
E: Mesmo em serviços gerenciados, o controle de acesso aos dados é do cliente.
Q: No Amazon RDS, qual tarefa fica com a AWS?
- Escolher quem acessa o banco
- Definir quais dados serão guardados
+ Atualizar o sistema operacional do servidor
- Criar os usuários da aplicação
E: No RDS, a AWS administra o servidor e o sistema operacional. Dados e acessos continuam com o cliente.
Q: Qual controle é compartilhado entre a AWS e o cliente?
- Segurança física do prédio
+ Treinamento e conscientização das equipes
- Descarte dos discos do data center
- Classificação dos dados do cliente
E: Cada lado treina a própria equipe. Correções e gestão de configuração também são controles compartilhados.
Q: Ao usar AWS Lambda, o que continua sendo responsabilidade do cliente?
- Atualizar o sistema operacional
- Trocar servidores com defeito
- Manter o ambiente de execução
+ Proteger o código e definir as permissões da função
E: No serverless, a AWS cuida dos servidores e do ambiente, e o cliente cuida de código, dados e permissões.
Q: Como se chama um controle que o cliente recebe inteiramente da AWS, como a proteção ambiental do data center?
+ Controle herdado
- Controle compartilhado
- Controle específico do cliente
- Controle detectivo
E: Controles físicos e ambientais são herdados: o cliente se beneficia sem executá-los.
Q: Em qual destes serviços o cliente tem mais tarefas de segurança?
- Amazon DynamoDB
- AWS Lambda
+ Amazon EC2
- Amazon S3
E: No EC2, o cliente também cuida do sistema operacional e dos programas instalados.
Q: Quem decide se os dados guardados em um volume do Amazon EBS serão criptografados com uma chave própria?
- A equipe física do data center
+ O cliente
- O AWS Support
- A AWS, sem opção de escolha
E: A AWS oferece as ferramentas de criptografia; o cliente decide como usá-las e quem acessa as chaves.
Q: Qual frase resume o modelo de responsabilidade compartilhada?
- A AWS cuida de tudo quando o cliente contrata suporte
- O cliente cuida da nuvem inteira, inclusive do hardware
- A responsabilidade passa para a AWS após a migração
+ A AWS protege a nuvem, e o cliente protege o que coloca nela
E: Segurança da nuvem é da AWS, e segurança na nuvem é do cliente. O plano de suporte não muda essa divisão.

## Flashcards
F: O que significa segurança DA nuvem?
V: A parte da AWS: prédios, hardware, rede e a infraestrutura dos serviços.
F: O que significa segurança NA nuvem?
V: A parte do cliente: dados, acessos, configurações e criptografia.
F: Quem atualiza o sistema operacional no EC2?
V: O cliente.
F: Quem atualiza o sistema operacional no RDS?
V: A AWS.
F: O que nunca deixa de ser do cliente?
V: Os dados e o controle de quem os acessa.
F: O que é um controle herdado?
V: O cliente recebe pronto da AWS, como a segurança física.
F: Cite três controles compartilhados.
V: Correções, gestão de configuração e treinamento das equipes.
F: No Lambda, o que é do cliente?
V: Código, permissões e dados.
F: Um security group mal configurado é responsabilidade de quem?
V: Do cliente.
F: Como o serviço gerenciado muda a divisão?
V: Quanto mais gerenciado, menos tarefas ficam com o cliente.
