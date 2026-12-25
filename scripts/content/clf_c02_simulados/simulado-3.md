# CLF-C02 — Simulado 3

@ 1.1 | medium | whitepapers/latest/aws-overview/six-advantages-of-cloud-computing.html
Q: O diretor de uma varejista quer que a equipe técnica dedique mais tempo ao aplicativo de vendas e menos à troca de discos, cabos e servidores. Qual vantagem da nuvem apoia esse objetivo?
- Trocar despesa fixa por despesa variável :: Trata do modelo de gasto, não do foco da equipe.
+ Parar de investir na operação e manutenção de data centers :: A AWS assume a infraestrutura física, e a equipe se concentra no negócio.
- Ficar global em minutos :: Trata de implantar em novos lugares.
- Parar de estimar a capacidade :: Trata de não precisar prever o tamanho do ambiente.
E: O trabalho pesado que não diferencia a empresa fica com a AWS. O aplicativo, que gera valor, recebe mais atenção.

@ 1.1 | medium | wellarchitected/latest/reliability-pillar/availability.html
Q: Um sistema continuou atendendo os clientes, sem interrupção perceptível, quando um de seus componentes parou de funcionar. Qual característica ele demonstrou?
- Agilidade :: É a rapidez para criar e mudar ambientes.
- Escalabilidade vertical :: É aumentar o tamanho de um recurso.
- Portabilidade :: É a facilidade de mover o sistema entre ambientes.
+ Tolerância a falhas :: O sistema continua operando mesmo com a perda de um componente.
E: Alta disponibilidade busca reduzir o tempo parado. Tolerância a falhas é mais exigente: o serviço segue funcionando durante a falha.

@ 1.1 | medium | autoscaling/ec2/userguide/what-is-amazon-ec2-auto-scaling.html
Q: Uma empresa passou de 4 para 10 instâncias do mesmo tamanho para atender a mais clientes. Que tipo de escalabilidade ela usou?
+ Horizontal :: Acrescentou mais recursos do mesmo tipo.
- Vertical :: Seria trocar as instâncias por outras maiores.
- Diagonal :: Não é o termo que descreve somente o aumento da quantidade.
- Geográfica :: Seria expandir para outros locais.
E: A escalabilidade horizontal costuma melhorar também a disponibilidade, porque a carga fica dividida.

@ 1.1 | medium | whitepapers/latest/aws-overview/six-advantages-of-cloud-computing.html
Q: Quais situações mostram bem os benefícios da nuvem para o negócio? Selecione DUAS respostas.
- Comprar hoje os servidores que talvez sejam usados em cinco anos :: É o investimento antecipado que a nuvem ajuda a evitar.
+ Testar uma ideia por um dia e apagar o ambiente em seguida :: O custo e o risco do experimento são baixos.
- Aguardar a instalação de energia para ampliar a sala de servidores :: É uma limitação do ambiente próprio.
+ Atender uma promoção com mais recursos e reduzi-los no dia seguinte :: A capacidade acompanha a demanda.
- Manter a mesma capacidade paga em horários com e sem clientes :: Desperdiça a elasticidade da nuvem.
E: Agilidade e elasticidade permitem experimentar e crescer sem compromisso de longo prazo.

@ 1.2 | medium | wellarchitected/latest/operational-excellence-pillar/
Q: Depois de cada incidente, uma equipe analisa o que ocorreu, atualiza os procedimentos e compartilha o aprendizado. Qual pilar do AWS Well-Architected Framework essa rotina representa melhor?
- Sustentabilidade :: Trata do impacto ambiental.
- Otimização de custos :: Trata de gerar valor com o menor preço.
+ Excelência operacional :: Trata de operar bem, observar e melhorar continuamente.
- Eficiência de performance :: Trata do uso eficiente dos recursos.
E: Aprender com todos os eventos operacionais é um dos princípios desse pilar.

@ 1.2 | medium | wellarchitected/latest/security-pillar/security.html
Q: Qual princípio pertence ao pilar de segurança do AWS Well-Architected Framework?
- Aumentar ao máximo a utilização de cada servidor :: É um princípio ligado à sustentabilidade.
+ Aplicar proteção em todas as camadas :: A defesa em profundidade combina controles de rede, sistema, aplicação e dados.
- Adotar um modelo de pagamento por consumo :: É um princípio de otimização de custos.
- Ficar global em poucos minutos :: É um princípio de eficiência de performance.
E: Com várias camadas, a falha de um controle não deixa o sistema sem proteção.

@ 1.2 | medium | wellarchitected/latest/framework/definitions.html
Q: Quantos pilares tem o AWS Well-Architected Framework e qual lista contém apenas pilares dele?
- Cinco: segurança, custo, rede, dados e pessoas :: Rede, dados e pessoas não são pilares.
- Seis: negócios, pessoas, governança, plataforma, segurança e operações :: Essas são as perspectivas do AWS CAF.
- Quatro: computação, armazenamento, banco de dados e rede :: Essas são categorias de serviços.
+ Seis: entre eles, confiabilidade, segurança e sustentabilidade :: Os outros são excelência operacional, eficiência de performance e otimização de custos.
E: Não confunda os dois frameworks: o Well-Architected avalia sistemas, e o CAF orienta a adoção da nuvem pela empresa.

@ 1.2 | medium | wellarchitected/latest/reliability-pillar/design-principles.html
Q: Uma empresa simula a queda de servidores para verificar se o sistema se recupera como planejado. Qual pilar recomenda essa prática?
+ Confiabilidade :: Testar os procedimentos de recuperação é um de seus princípios.
- Otimização de custos :: Concentra-se em eliminar gastos desnecessários.
- Sustentabilidade :: Concentra-se em reduzir o impacto ambiental.
- Segurança :: Concentra-se em proteger dados e sistemas.
E: Um plano de recuperação que nunca foi testado pode falhar quando for necessário.

@ 1.3 | medium | whitepapers/latest/overview-aws-cloud-adoption-framework/foundational-capabilities.html
Q: Uma empresa quer criar um ambiente de nuvem escalável, com arquitetura padronizada, engenharia de dados e entrega contínua. Qual perspectiva do AWS CAF trata desses temas?
- Pessoas :: Trata de cultura, liderança e habilidades.
- Governança :: Trata de projetos, riscos e finanças da nuvem.
+ Plataforma :: Trata da construção técnica do ambiente e da modernização dos sistemas.
- Negócios :: Trata da relação entre a nuvem e os resultados da empresa.
E: Plataforma, Segurança e Operações formam o grupo de perspectivas técnicas.

@ 1.3 | medium | prescriptive-guidance/latest/large-migration-guide/migration-strategies.html
Q: Uma empresa vai mover seu banco MySQL de um servidor próprio para o Amazon RDS for MySQL, sem redesenhar a aplicação. Qual estratégia de migração descreve melhor essa mudança?
- Aposentar (retire) :: O sistema seria desligado.
- Reter (retain) :: O banco ficaria onde está.
- Recomprar (repurchase) :: O sistema seria trocado por outro produto.
+ Replataformar (replatform) :: Há uma melhoria pontual na migração, sem mudar a arquitetura principal.
E: A empresa ganha backups e correções gerenciadas sem reescrever o sistema. Re-hospedar seria instalar o mesmo banco em uma instância EC2.

@ 1.3 | medium | mgn/latest/ug/what-is-mgn.html
Q: Uma empresa quer re-hospedar 200 servidores na AWS, com replicação contínua e pouco tempo parado na virada. Qual serviço deve usar?
+ AWS Application Migration Service :: Replica os servidores e os converte para executar na AWS.
- AWS Database Migration Service :: Migra bancos de dados, não servidores inteiros.
- Amazon AppStream 2.0 :: Transmite aplicações de desktop para os usuários.
- AWS CodePipeline :: Automatiza a entrega de software.
E: O serviço automatiza o lift and shift e permite testar os servidores antes da virada.

@ 1.3 | medium | prescriptive-guidance/latest/large-migration-guide/migration-strategies.html
Q: Quais situações justificam a estratégia de reter um sistema no local atual por enquanto? Selecione DUAS respostas.
- O sistema não é usado e pode ser desligado :: Nesse caso, a estratégia é aposentar.
+ Uma lei ainda exige que o sistema permaneça nas instalações da empresa :: A restrição impede a migração neste momento.
- Existe um produto SaaS melhor e aprovado para substituí-lo já :: Nesse caso, a estratégia é recomprar.
- A empresa quer movê-lo agora, sem nenhuma alteração :: Nesse caso, a estratégia é re-hospedar.
+ O sistema depende de outro que só será migrado no próximo ano :: Convém esperar a dependência ser resolvida.
E: Reter é uma decisão temporária ou justificada. O sistema deve ser revisto em etapas futuras.

@ 1.4 | medium | whitepapers/latest/how-aws-pricing-works/key-principles.html
Q: Uma empresa compara manter um servidor próprio com usar a nuvem. O servidor é usado apenas 20% do tempo. Qual argumento econômico favorece a nuvem nesse caso?
- O servidor próprio não precisa de energia quando está ocioso :: Mesmo ocioso, ele consome energia e espaço.
- Na nuvem, todo recurso desligado continua com o mesmo custo :: Uma instância desligada deixa de gerar cobrança de computação.
+ Na nuvem, é possível pagar computação só pelo tempo em que ela é usada :: A empresa evita pagar pelos 80% de ociosidade.
- O preço por hora na nuvem é igual para todos os tamanhos :: O preço varia conforme o recurso.
E: Discos e outros recursos podem continuar sendo cobrados com a instância parada. Por isso, avalie todos os componentes.

@ 1.4 | medium | license-manager/latest/userguide/license-manager.html
Q: Uma empresa quer acompanhar quantas licenças de software usa na AWS e no ambiente local, para não ultrapassar o que contratou. Qual serviço ajuda?
- AWS Artifact :: Fornece relatórios e acordos.
+ AWS License Manager :: Controla o uso de licenças e pode aplicar limites.
- AWS Budgets :: Acompanha gastos, não a quantidade de licenças.
- Amazon Inspector :: Verifica vulnerabilidades.
E: O serviço ajuda principalmente no modelo de licença própria (BYOL). No modelo com licença incluída, ela já está no preço do serviço.

@ 1.4 | medium | whitepapers/latest/how-aws-pricing-works/key-principles.html
Q: Qual alternativa é um exemplo de despesa operacional (OpEx)?
- Construção de uma sala para novos servidores :: É um investimento de capital.
- Compra de equipamentos de rede com vida útil de cinco anos :: É um investimento de capital.
- Aquisição de geradores para o data center :: É um investimento de capital.
+ Fatura mensal pelo uso de serviços da AWS :: É um gasto recorrente ligado à operação.
E: CapEx é investir em bens antes de usá-los. OpEx é pagar pelo que a operação consome.

@ 1.4 | easy | AWSCloudFormation/latest/UserGuide/Welcome.html
Q: Como a automação da criação de ambientes contribui para a economia na nuvem?
+ Reduz o trabalho manual e os erros de configuração :: A equipe gasta menos tempo criando e corrigindo ambientes.
- Torna gratuitos todos os recursos que forem criados :: Os recursos continuam sendo cobrados.
- Dispensa a empresa de acompanhar os seus gastos :: O acompanhamento continua necessário.
- Garante desconto automático em todos os serviços :: Descontos dependem de volume ou de compromisso.
E: Ambientes padronizados também são mais fáceis de apagar quando deixam de ser necessários.

@ 2.1 | medium | lambda/latest/dg/lambda-security.html
Q: Uma empresa troca uma aplicação em Amazon EC2 por funções AWS Lambda. O que acontece com as suas responsabilidades de segurança?
- Deixam de existir, porque a Lambda é serverless :: Código, dados e permissões continuam com o cliente.
- Aumentam, porque ela passa a cuidar dos servidores da Lambda :: Os servidores são da AWS.
+ Diminuem, mas ela continua responsável pelo código e pelos acessos :: A AWS assume o sistema operacional e a infraestrutura.
- Ficam iguais, porque o modelo não depende do serviço usado :: A divisão muda conforme o serviço.
E: O modelo é sempre compartilhado. O ponto em que a responsabilidade se divide varia de um serviço para outro.

@ 2.1 | medium | https://aws.amazon.com/compliance/shared-responsibility-model/
Q: Qual é um exemplo de controle que o cliente herda totalmente da AWS?
- Treinamento dos funcionários do cliente :: O cliente treina as próprias equipes.
+ Controles físicos e ambientais dos data centers :: O cliente não precisa operá-los.
- Configuração do firewall das instâncias do cliente :: É tarefa do cliente.
- Definição das permissões das aplicações do cliente :: É tarefa do cliente.
E: Controles herdados são operados só pela AWS. Nos compartilhados, cada lado cuida de sua camada.

@ 2.1 | medium | AWSEC2/latest/UserGuide/ec2-security.html
Q: Quais tarefas são do cliente quando ele usa instâncias Amazon EC2? Selecione DUAS respostas.
- Substituir o hardware defeituoso do servidor físico :: É tarefa da AWS.
- Isolar as instâncias de clientes diferentes no mesmo servidor :: É tarefa da camada de virtualização, mantida pela AWS.
+ Definir quais portas ficam abertas no security group :: O cliente controla o tráfego das instâncias.
- Descartar com segurança os discos físicos antigos :: É tarefa da AWS.
+ Administrar os usuários e programas dentro da instância :: O sistema convidado é do cliente.
E: No EC2, tudo o que fica do sistema operacional convidado para cima é do cliente.

@ 2.1 | easy | https://aws.amazon.com/compliance/shared-responsibility-model/
Q: Quem é responsável por classificar os dados e decidir quais precisam de criptografia?
- A AWS, em todos os serviços :: A AWS oferece as ferramentas, mas não classifica os dados do cliente.
- O parceiro que vendeu o software :: Só participaria se isso fosse contratado, sem retirar a responsabilidade do cliente.
- O AWS Support, mediante um chamado :: O suporte orienta, sem assumir essa decisão.
+ O cliente, em todos os serviços :: Os dados são sempre do cliente.
E: Mesmo quando o serviço criptografa por padrão, cabe ao cliente avaliar se isso atende às suas exigências.

@ 2.2 | medium | cloudhsm/latest/userguide/introduction.html
Q: Uma norma exige que as chaves de criptografia fiquem em um módulo de hardware dedicado e controlado somente pela empresa. Qual serviço atende?
+ AWS CloudHSM :: Oferece módulos de hardware dedicados, com chaves controladas pelo cliente.
- AWS Certificate Manager :: Administra certificados TLS.
- AWS Secrets Manager :: Guarda senhas e outros segredos.
- Amazon Cognito :: Autentica usuários de aplicativos.
E: O AWS KMS atende a maioria dos casos com menos trabalho. A exigência de hardware dedicado é a pista para o CloudHSM.

@ 2.2 | medium | awscloudtrail/latest/userguide/cloudtrail-user-guide.html
Q: Um bucket foi apagado durante a noite. A equipe de segurança quer saber qual identidade fez isso e de qual endereço IP. Onde deve procurar?
- Nas métricas do Amazon CloudWatch :: Mostram desempenho, não a identidade de quem agiu.
- Nos relatórios do AWS Artifact :: Tratam da conformidade da AWS.
+ Nos eventos do AWS CloudTrail :: Registram ação, identidade, horário e IP de origem.
- Nos gráficos do AWS Cost Explorer :: Mostram custos e uso.
E: O histórico do CloudTrail guarda 90 dias de eventos de gerenciamento. Para guardar por mais tempo, crie uma trilha para o S3.

@ 2.2 | medium | https://aws.amazon.com/compliance/programs/
Q: Uma empresa usa serviços da AWS que têm certificação PCI DSS. O que isso significa para a conformidade dela?
- A aplicação dela já está certificada, sem nenhuma outra ação :: A certificação da AWS cobre só a parte da AWS.
+ Ela aproveita os controles da AWS, mas precisa comprovar os seus :: A conformidade também é compartilhada.
- Ela não pode guardar dados de cartões em nenhum serviço da AWS :: É possível, desde que as exigências sejam cumpridas.
- A AWS passa a responder pelas falhas do código da aplicação :: O código continua sendo do cliente.
E: Os relatórios da AWS ficam no AWS Artifact. O cliente deve verificar também se cada serviço usado está no escopo.

@ 2.2 | medium | config/latest/developerguide/WhatIsConfig.html
Q: Uma equipe quer saber como estava a configuração de um security group na semana passada e quando ela mudou. Qual serviço traz essa linha do tempo?
- Amazon GuardDuty :: Detecta comportamento malicioso.
- AWS Shield :: Protege contra ataques DDoS.
- AWS Trusted Advisor :: Mostra recomendações atuais, sem histórico de configuração do recurso.
+ AWS Config :: Guarda o histórico de configuração dos recursos.
E: Config mostra o que mudou; CloudTrail mostra quem mudou. Os dois juntos contam a história completa.

@ 2.2 | medium | AmazonS3/latest/userguide/UsingEncryption.html
Q: Quais afirmações sobre criptografia na AWS estão corretas? Selecione DUAS respostas.
+ A criptografia em repouso protege dados gravados em discos e buckets. :: Ela se aplica a dados armazenados.
- A criptografia substitui o controle de acesso aos dados. :: As duas proteções se complementam.
+ O TLS protege dados que estão trafegando pela rede. :: É a criptografia em trânsito.
- Somente a AWS pode decidir quais dados serão criptografados. :: O cliente configura a proteção de seus dados.
- Dados criptografados não podem ser guardados no Amazon S3. :: O S3 criptografa os novos objetos por padrão.
E: Uma boa estratégia protege os dados nos dois estados e limita quem pode usar as chaves.

@ 2.3 | medium | IAM/latest/UserGuide/id_root-user.html
Q: Uma empresa acabou de criar sua conta AWS. Qual é a primeira ação recomendada para proteger o usuário root?
- Criar uma chave de acesso do root para os desenvolvedores :: Aumenta o risco de vazamento do acesso total.
- Usar o root em todas as tarefas até contratar uma equipe :: O root deve ser usado apenas quando for indispensável.
+ Ativar a MFA e usar outra identidade no dia a dia :: Protege o acesso total e reduz sua exposição.
- Publicar a senha em um documento interno da empresa :: Expõe a credencial mais poderosa da conta.
E: Senha forte, MFA, nenhuma chave de acesso e uso raro são as recomendações principais.

@ 2.3 | medium | IAM/latest/UserGuide/access_policies.html
Q: No IAM, o que define quais ações são permitidas ou negadas em quais recursos?
+ Uma policy :: É o documento que descreve as permissões.
- Um grupo :: Reúne usuários; as permissões vêm das policies anexadas.
- Uma Região :: É uma área geográfica da infraestrutura.
- Uma tag de custo :: Identifica recursos nos relatórios de gastos.
E: Por padrão, tudo é negado. Uma permissão explícita libera a ação, e uma negação explícita sempre vence.

@ 2.3 | medium | IAM/latest/UserGuide/id_credentials_access-keys.html
Q: Uma pessoa precisa usar a AWS CLI em seu computador. Qual abordagem é a mais segura?
- Usar a chave de acesso do usuário root :: Dá acesso total e contraria as boas práticas.
- Usar a chave permanente de um colega :: Impede identificar quem fez cada ação.
- Publicar uma chave no repositório da equipe :: Qualquer pessoa com acesso ao código poderia usá-la.
+ Obter credenciais temporárias pelo IAM Identity Center :: Elas expiram e estão ligadas à identidade da pessoa.
E: Chaves permanentes devem ser evitadas. Quando não houver alternativa, limite as permissões e faça a troca periódica.

@ 2.3 | medium | IAM/latest/UserGuide/id_roles_common-scenarios_aws-accounts.html
Q: Um auditor de outra conta AWS precisa de acesso temporário de leitura à conta de uma empresa. O que a empresa deve criar?
- Um segundo usuário root para o auditor :: Uma conta tem somente um usuário root.
+ Uma role que a conta do auditor possa assumir :: Dá acesso temporário, sem criar senha ou chave permanente.
- Um bucket público com os dados da conta :: Exporia as informações a qualquer pessoa.
- Uma network ACL com o IP do auditor :: Controla tráfego de subnet, não permissões na conta.
E: O acesso entre contas usa uma role com política de confiança para a outra conta e uma policy com as permissões necessárias.

@ 2.3 | medium | IAM/latest/UserGuide/id_credentials_passwords_account-policy.html
Q: Uma empresa quer exigir que as senhas dos usuários do IAM tenham pelo menos 14 caracteres e expirem periodicamente. O que deve configurar?
- Uma regra do AWS WAF :: Filtra requisições web.
- Um alarme do AWS Budgets :: Acompanha gastos.
+ A política de senhas da conta no IAM :: Define tamanho, complexidade e expiração.
- Uma regra do Amazon Route 53 :: Controla a resolução de nomes.
E: A política de senhas dos usuários do IAM não se aplica ao usuário root. Use a MFA como proteção adicional.

@ 2.4 | medium | detective/latest/userguide/what-is-detective.html
Q: O Amazon GuardDuty apontou uma atividade suspeita. A equipe quer visualizar as relações entre usuários, endereços IP e recursos para entender a origem do problema. Qual serviço ajuda?
- AWS Artifact :: Fornece documentos de conformidade.
+ Amazon Detective :: Organiza os dados de registros para facilitar a investigação.
- AWS WAF :: Bloqueia requisições web, sem investigar o incidente.
- Amazon Macie :: Procura dados sensíveis no Amazon S3.
E: Sequência útil: o GuardDuty detecta, o Detective investiga e a equipe responde.

@ 2.4 | medium | vpc/latest/userguide/vpc-security-groups.html
Q: Uma instância Amazon EC2 de banco de dados deve aceitar conexões apenas dos servidores da aplicação. Qual recurso controla esse tráfego diretamente na instância?
+ Security group :: Funciona como um firewall virtual da instância.
- AWS Shield Standard :: Protege contra ataques DDoS comuns.
- AWS CloudTrail :: Registra ações na conta.
- Amazon CloudFront :: Entrega conteúdo com cache.
E: A regra pode usar como origem o security group dos servidores da aplicação, em vez de uma lista de endereços IP.

@ 2.4 | medium | waf/latest/developerguide/fms-chapter.html
Q: Uma organização com 50 contas quer aplicar as mesmas regras do AWS WAF e do AWS Shield Advanced em todas elas, a partir de um único lugar. Qual serviço deve usar?
- Amazon Inspector :: Verifica vulnerabilidades de recursos.
- AWS Artifact :: Fornece relatórios de conformidade.
- AWS Resource Access Manager :: Compartilha recursos, sem administrar regras de firewall.
+ AWS Firewall Manager :: Centraliza a administração dessas proteções em várias contas.
E: O serviço funciona com o AWS Organizations e pode proteger automaticamente contas e recursos novos.

@ 2.4 | medium | awssupport/latest/user/security-checks.html
Q: Onde uma pessoa encontra informações oficiais e respostas sobre segurança na AWS? Selecione DUAS respostas.
- AWS Pricing Calculator :: Estima custos.
+ AWS Knowledge Center :: Reúne respostas da AWS às dúvidas mais frequentes.
- Amazon EventBridge :: Encaminha eventos entre sistemas.
+ AWS Security Blog :: Publica anúncios, orientações e boas práticas de segurança.
- AWS Cost Explorer :: Analisa gastos.
E: A documentação de cada serviço também tem um capítulo de segurança, e os boletins trazem avisos sobre vulnerabilidades.

@ 2.4 | medium | guardduty/latest/ug/what-is-guardduty.html
Q: Uma empresa quer detectar o uso suspeito de credenciais da conta, com análise contínua dos registros e sem instalar agentes para isso. Qual serviço deve ativar?
- AWS Certificate Manager :: Emite e renova certificados TLS.
- Amazon Inspector :: Procura vulnerabilidades conhecidas em software e exposição de rede.
+ Amazon GuardDuty :: Analisa registros da conta e aponta comportamentos anormais.
- AWS License Manager :: Controla o uso de licenças de software.
E: O GuardDuty detecta e avisa. Para reagir automaticamente, o achado pode ser enviado ao Amazon EventBridge.

@ 3.1 | medium | AWSCloudFormation/latest/UserGuide/Welcome.html
Q: Uma empresa precisa criar um recurso uma única vez para conhecer um serviço novo. Depois, terá de recriar o ambiente completo todos os meses. Quais formas de acesso combinam com cada caso, nessa ordem?
- AWS CloudFormation e AWS Management Console :: A ordem está invertida para os dois casos.
+ AWS Management Console e AWS CloudFormation :: O console facilita a exploração, e o template garante a repetição.
- AWS Artifact e AWS Management Console :: O Artifact não cria recursos.
- AWS Health Dashboard e AWS Budgets :: Nenhum dos dois cria ambientes.
E: Para tarefas pontuais, a interface web é prática. Para processos repetidos, use infraestrutura como código.

@ 3.1 | easy | whitepapers/latest/aws-overview/types-of-cloud-computing.html
Q: Uma empresa que nasceu na internet mantém todos os seus sistemas na AWS e não tem servidores próprios. Qual é o modelo de implantação?
- Híbrido :: Haveria uma parte dos sistemas em ambiente próprio.
- Local (on-premises) :: Os sistemas estariam nas instalações da empresa.
+ Nuvem :: Todos os sistemas executam na nuvem.
- Colocation :: A empresa alugaria espaço para servidores próprios.
E: Os modelos de implantação são nuvem, híbrido e local. IaaS, PaaS e SaaS são modelos de serviço.

@ 3.1 | medium | vpc/latest/privatelink/what-is-privatelink.html
Q: Uma aplicação em uma subnet privada precisa acessar o Amazon S3 sem que o tráfego passe pela internet pública. O que a empresa deve usar?
- Internet gateway :: Dá acesso à internet pública.
- Amazon Route 53 :: Resolve nomes, sem criar o caminho privado.
- AWS Client VPN :: Conecta computadores de pessoas à rede.
+ VPC endpoint :: Cria um caminho privado entre a VPC e o serviço.
E: Os gateway endpoints do S3 e do DynamoDB não têm custo adicional. Outros serviços usam interface endpoints, com o AWS PrivateLink.

@ 3.2 | medium | local-zones/latest/ug/what-is-aws-local-zones.html
Q: Uma produtora de vídeo em uma grande cidade sem Região da AWS precisa de latência muito baixa para edição, sem instalar equipamentos próprios. Qual opção é a mais adequada?
+ AWS Local Zones :: Aproximam computação e armazenamento de grandes centros urbanos.
- AWS Outposts :: Instala equipamento da AWS no local do cliente.
- AWS Artifact :: Fornece documentos de conformidade.
- Amazon CloudFront :: Entrega conteúdo com cache, sem oferecer servidores para edição.
E: Local Zones ficam em instalações da AWS. O Outposts fica nas instalações do cliente, e o Wavelength fica em redes 5G.

@ 3.2 | medium | AWSEC2/latest/UserGuide/using-regions-availability-zones.html
Q: Qual destes itens é um recurso global, sem escolha de Região para ser criado?
- Uma instância do Amazon EC2 :: É criada em uma zona de disponibilidade de uma Região.
- Uma tabela comum do Amazon DynamoDB :: É criada em uma Região.
+ Um usuário do AWS IAM :: As identidades valem para a conta em todas as Regiões.
- Uma subnet da Amazon VPC :: Fica em uma zona de disponibilidade.
E: IAM, Route 53 e CloudFront são serviços globais. A maioria dos demais é regional.

@ 3.3 | medium | AWSEC2/latest/UserGuide/AMIs.html
Q: Uma equipe configurou uma instância com todos os programas necessários e quer criar outras iguais rapidamente. O que deve usar?
- Um grupo do IAM :: Organiza usuários e permissões.
+ Uma Amazon Machine Image (AMI) :: Serve de modelo, com o sistema e os programas instalados.
- Um NAT gateway :: Dá saída para a internet a subnets privadas.
- Uma tag de alocação de custos :: Identifica recursos nos relatórios.
E: A AMI padroniza as instâncias e também é usada pelo Amazon EC2 Auto Scaling para criar novas unidades.

@ 3.3 | medium | lightsail/latest/userguide/what-is-amazon-lightsail.html
Q: Um profissional autônomo quer publicar um blog simples, com um servidor pronto e preço mensal previsível, sem conhecer os detalhes da AWS. Qual serviço é o mais adequado?
- Amazon EKS :: Exige conhecimento de Kubernetes.
- AWS Batch :: Executa trabalhos em lote.
- Amazon EMR :: Processa grandes volumes de dados.
+ Amazon Lightsail :: Oferece planos simples com servidor, armazenamento e transferência.
E: Simplicidade e preço mensal previsível são as pistas para o Lightsail.

@ 3.3 | medium | lambda/latest/dg/configuration-timeout.html
Q: Um processamento executa sem parar por seis horas e não pode ser dividido. Uma equipe avalia usar uma função AWS Lambda comum. Qual é a melhor orientação?
+ Usar um contêiner ou uma instância, pois a função tem limite de duração :: Uma execução de seis horas ultrapassa o tempo máximo por chamada da função.
- Usar a Lambda, pois ela não tem limite de tempo por execução :: Cada execução tem um tempo máximo.
- Usar o Amazon S3, pois ele executa programas longos :: O S3 armazena objetos.
- Usar o Amazon Route 53, pois ele distribui o processamento :: O Route 53 oferece DNS.
E: Funções atendem bem tarefas curtas iniciadas por eventos. AWS Fargate, Amazon EC2 e AWS Batch atendem execuções longas.

@ 3.3 | medium | AmazonECS/latest/developerguide/Welcome.html
Q: Quais serviços fazem a orquestração de contêineres na AWS? Selecione DUAS respostas.
- Amazon ECR :: Guarda as imagens dos contêineres.
+ Amazon ECS :: É o orquestrador próprio da AWS.
- Amazon EFS :: É um sistema de arquivos compartilhado.
- Amazon SQS :: É um serviço de filas.
+ Amazon EKS :: É o serviço gerenciado de Kubernetes.
E: Os dois podem executar contêineres em instâncias Amazon EC2 ou no AWS Fargate.

@ 3.4 | medium | AmazonRDS/latest/UserGuide/USER_ReadRepl.html
Q: Os relatórios de uma empresa fazem muitas leituras e deixam lento o banco principal no Amazon RDS. O que ela deve criar para aliviar esse banco?
- Um segundo usuário administrador :: Não altera a carga de leitura.
- Um snapshot diário :: Serve para restaurar dados.
+ Uma réplica de leitura :: Recebe as consultas dos relatórios.
- Um security group adicional :: Controla o tráfego de rede.
E: A réplica melhora o desempenho de leitura. Para troca automática em caso de falha, o recurso é a implantação Multi-AZ.

@ 3.4 | medium | documentdb/latest/devguide/what-is.html
Q: Uma empresa usa MongoDB para guardar catálogos em formato de documentos JSON e quer um serviço gerenciado compatível na AWS. Qual é a opção?
- Amazon Neptune :: É um banco de grafos.
+ Amazon DocumentDB :: É um banco de documentos compatível com o MongoDB.
- Amazon Redshift :: É um data warehouse.
- Amazon Aurora :: É compatível com MySQL e PostgreSQL.
E: MongoDB no enunciado indica DocumentDB. O DynamoDB também aceita documentos, mas usa uma API própria.

@ 3.4 | medium | SchemaConversionTool/latest/userguide/CHAP_Welcome.html
Q: Uma empresa quer migrar de um banco Oracle para o Amazon Aurora PostgreSQL. O que ajuda a converter tabelas, visões e código do banco para o novo formato?
- AWS DataSync :: Transfere arquivos.
- AWS Glue DataBrew :: Limpa e prepara dados para análise.
- Amazon Athena :: Consulta arquivos no S3 com SQL.
+ AWS Schema Conversion Tool (AWS SCT) :: Converte o esquema entre bancos de tipos diferentes.
E: Migração entre bancos diferentes é chamada de heterogênea. O SCT converte o esquema, e o AWS DMS move os dados.

@ 3.5 | medium | global-accelerator/latest/dg/what-is-global-accelerator.html
Q: Um jogo on-line usa o protocolo UDP e tem jogadores no mundo todo. A empresa quer dois endereços IP fixos e um caminho mais rápido até os servidores. Qual serviço atende?
+ AWS Global Accelerator :: Usa a rede global da AWS e oferece IPs fixos para tráfego TCP e UDP.
- Amazon CloudFront :: É voltado à entrega de conteúdo web com cache.
- Amazon API Gateway :: Publica APIs.
- NAT gateway :: Dá saída para a internet a subnets privadas.
E: Conteúdo que pode ser copiado para cache indica CloudFront. UDP e IPs fixos indicam Global Accelerator.

@ 3.5 | medium | vpc/latest/peering/what-is-vpc-peering.html
Q: Uma empresa tem apenas duas VPCs e quer que seus recursos se comuniquem por endereços privados, da forma mais simples. O que deve usar?
- AWS Direct Connect :: Liga uma rede local à AWS.
- Internet gateway :: Liga uma VPC à internet.
+ VPC peering :: Cria uma conexão privada direta entre duas VPCs.
- Amazon CloudFront :: Entrega conteúdo a usuários.
E: Para muitas VPCs, o AWS Transit Gateway evita uma malha de conexões difícil de administrar.

@ 3.5 | medium | apigateway/latest/developerguide/welcome.html
Q: Uma empresa quer publicar uma API para parceiros, com controle de acesso, limite de requisições e ligação com funções AWS Lambda. Qual serviço deve usar?
- AWS Transit Gateway :: Conecta redes.
+ Amazon API Gateway :: Publica, protege e administra APIs.
- Amazon Route 53 :: Resolve nomes de domínio.
- AWS Storage Gateway :: Liga sistemas locais ao armazenamento da AWS.
E: API Gateway com Lambda é uma combinação comum para criar APIs sem administrar servidores.

@ 3.6 | medium | AmazonS3/latest/userguide/object-lifecycle-mgmt.html
Q: Uma empresa quer que os registros no Amazon S3 passem para uma classe mais barata após 90 dias e sejam apagados após cinco anos, sem trabalho manual. O que deve configurar?
- S3 Versioning :: Mantém versões anteriores dos objetos.
- S3 Block Public Access :: Impede o acesso público.
- S3 Transfer Acceleration :: Acelera envios a longa distância.
+ Regras de S3 Lifecycle :: Mudam a classe e apagam objetos conforme a idade.
E: O Lifecycle usa a idade do objeto. O Intelligent-Tiering, por outro lado, usa o padrão de acesso.

@ 3.6 | medium | fsx/latest/WindowsGuide/what-is.html
Q: Uma empresa quer mover para a AWS um compartilhamento de arquivos do Windows que usa o protocolo SMB e o Active Directory. Qual serviço é o mais adequado?
+ Amazon FSx for Windows File Server :: Oferece compartilhamento de arquivos nativo do Windows.
- Amazon EFS :: Usa o protocolo NFS e atende principalmente sistemas Linux.
- Amazon EBS :: Oferece volumes em blocos para instâncias.
- Amazon S3 Glacier Deep Archive :: Guarda arquivos de longo prazo.
E: SMB, Windows e Active Directory indicam FSx for Windows File Server. Linux e NFS indicam EFS.

@ 3.6 | medium | drs/latest/userguide/what-is-drs.html
Q: Uma empresa quer replicar continuamente seus servidores locais para a AWS e ligá-los na nuvem em minutos, caso o data center pare. Qual serviço foi feito para isso?
- Amazon S3 Transfer Acceleration :: Acelera o envio de objetos.
- AWS License Manager :: Controla licenças de software.
+ AWS Elastic Disaster Recovery :: Replica servidores e permite a recuperação rápida na AWS.
- Amazon Data Firehose :: Entrega fluxos de dados a destinos.
E: O AWS Backup atende cópias periódicas e retenção. Para reduzir o tempo de parada de servidores inteiros, use a recuperação de desastres.

@ 3.7 | medium | lexv2/latest/dg/what-is.html
Q: Uma companhia aérea quer criar um chatbot que entenda pedidos por texto e por voz para remarcar passagens. Qual serviço é o mais indicado?
- Amazon Polly :: Apenas converte texto em fala.
+ Amazon Lex :: Cria interfaces de conversa por voz e texto.
- Amazon Textract :: Extrai dados de documentos digitalizados.
- Amazon Kinesis Data Streams :: Coleta dados em tempo real.
E: O Lex reconhece a intenção do usuário. Ele pode ser combinado com o Amazon Connect em uma central de atendimento.

@ 3.7 | medium | quick/latest/userguide/what-is.html
Q: Diretores querem painéis interativos com gráficos de vendas, sem que a equipe precise administrar servidores. Qual serviço de inteligência de negócios da AWS atende?
- AWS Glue :: Prepara e integra dados.
- Amazon SageMaker AI :: Cria e treina modelos de aprendizado de máquina.
- Amazon OpenSearch Service :: Oferece busca e análise de registros.
+ Amazon Quick Sight :: Cria painéis e visualizações de dados.
E: O serviço ficou conhecido como Amazon QuickSight, nome que ainda pode aparecer em materiais de estudo.

@ 3.8 | medium | step-functions/latest/dg/welcome.html
Q: Um processo de cadastro tem várias etapas em ordem, com novas tentativas em caso de erro e decisões no caminho. Qual serviço coordena essas etapas visualmente?
+ AWS Step Functions :: Organiza as etapas em um fluxo de trabalho.
- Amazon SES :: Envia e-mails.
- Amazon SNS :: Envia uma mensagem a vários assinantes, sem controlar as etapas.
- AWS Amplify :: Ajuda a criar aplicações web e móveis.
E: O Step Functions registra o andamento de cada execução, o que facilita encontrar a etapa que falhou.

@ 3.8 | medium | eventbridge/latest/userguide/eb-what-is.html
Q: Uma empresa quer que eventos de vários serviços e aplicações sejam filtrados por regras e encaminhados aos destinos certos. Qual serviço faz isso?
- Amazon WorkSpaces :: Oferece desktops virtuais.
+ Amazon EventBridge :: Recebe eventos e os encaminha conforme regras.
- AWS CodeBuild :: Compila e testa código.
- Amazon Connect :: Oferece uma central de atendimento.
E: O EventBridge ajuda a criar arquiteturas orientadas a eventos, com partes pouco dependentes entre si. Ele também agenda tarefas.

@ 4.1 | medium | savingsplans/latest/userguide/what-is-savings-plans.html
Q: Uma empresa executa os mesmos servidores Amazon EC2 o dia todo e sabe que o uso vai continuar por três anos. Como pode reduzir o custo sem aceitar interrupções?
- Trocar tudo por instâncias spot :: Podem ser interrompidas pela AWS.
- Continuar somente com o preço sob demanda :: Funciona, mas sem o desconto disponível.
+ Assumir um compromisso com Savings Plans ou instâncias reservadas :: O uso constante permite obter o desconto.
- Transferir os servidores para Dedicated Hosts :: Atende a licenças e isolamento, e não é a forma de reduzir o preço.
E: O prazo é de 1 ou 3 anos. Compromissos mais longos e com pagamento antecipado tendem a ter desconto maior.

@ 4.1 | medium | AWSEC2/latest/UserGuide/capacity-reservation-overview.html
Q: Uma empresa precisa garantir que haverá capacidade para suas instâncias em uma zona específica durante um evento, sem compromisso de um ano. O que deve usar?
- Instâncias spot :: Dependem de capacidade ociosa e podem ser interrompidas.
+ On-Demand Capacity Reservations :: Reservam a capacidade na zona pelo tempo necessário.
- Compute Savings Plans :: Oferecem desconto, sem garantir capacidade.
- AWS Budgets :: Acompanha gastos.
E: A reserva é cobrada mesmo sem uso, então deve ser cancelada após o evento. Ela pode ser combinada com Savings Plans.

@ 4.1 | medium | lambda/latest/dg/welcome.html
Q: Como é feita a cobrança básica de uma função AWS Lambda?
- Por mês de servidor reservado, com ou sem uso :: Sem recursos adicionais contratados, não há cobrança por servidor ocioso.
- Por quantidade de desenvolvedores com acesso à função :: O número de pessoas não é cobrado.
- Por número de linhas de código da função :: O tamanho do código em linhas não define o preço.
+ Por quantidade de requisições e duração das execuções :: A duração considera a memória configurada.
E: Outros recursos usados pela função, como bancos e registros, são cobrados separadamente.

@ 4.2 | medium | organizations/latest/userguide/orgs_introduction.html
Q: Uma empresa quer separar produção, testes e finanças em contas AWS diferentes, com uma única fatura e regras centrais. Qual serviço deve usar?
+ AWS Organizations :: Agrupa contas, consolida a cobrança e aplica políticas.
- AWS Cost Explorer :: Analisa gastos, sem administrar contas.
- Amazon Cognito :: Autentica usuários de aplicativos.
- AWS Service Catalog :: Oferece produtos aprovados.
E: As contas podem ser reunidas em unidades organizacionais. As SCPs limitam as permissões de cada grupo.

@ 4.2 | medium | cost-management/latest/userguide/ce-what-is.html
Q: A fatura deste mês subiu 40%, e a empresa precisa descobrir qual serviço causou o aumento. Qual ferramenta deve abrir primeiro?
- AWS Pricing Calculator :: Estima soluções que ainda serão criadas.
- AWS License Manager :: Controla licenças de software.
+ AWS Cost Explorer :: Compara períodos e separa os gastos por serviço.
- AWS Artifact :: Fornece documentos de conformidade.
E: Para ser avisada antes da próxima surpresa, a empresa pode usar o AWS Budgets e a detecção de anomalias de custo.

@ 4.2 | medium | cost-management/latest/userguide/budgets-managing-costs.html
Q: Quais ações podem ser feitas com o AWS Budgets? Selecione DUAS respostas.
- Emitir certificados TLS para um site :: É função do AWS Certificate Manager.
+ Receber alerta quando a previsão de gasto ultrapassar o limite :: O serviço avisa com base no gasto real ou previsto.
- Pagar automaticamente a fatura com desconto :: O Budgets não efetua pagamentos nem dá descontos.
- Consultar quem apagou uma instância :: É função do AWS CloudTrail.
+ Acompanhar o uso de Savings Plans e reservas :: Há orçamentos de utilização e de cobertura.
E: Também é possível configurar ações, como aplicar uma policy restritiva quando o limite for atingido.

@ 4.3 | medium | https://aws.amazon.com/premiumsupport/plans/
Q: Uma empresa quer apenas ajuda com a conta e a cobrança, documentação e acesso à comunidade, sem pagar por suporte. Qual plano atende?
- Enterprise :: É pago e inclui um gerente técnico de contas.
- Business Support+ :: É pago e inclui atendimento técnico 24 horas.
- Unified Operations :: É pago e voltado a operações críticas.
+ Basic :: Está incluído em todas as contas, sem custo adicional.
E: O plano Basic não inclui casos de suporte técnico. Para isso, é preciso contratar um plano pago.

@ 4.3 | easy | https://repost.aws/
Q: Uma estudante quer fazer uma pergunta técnica à comunidade e receber respostas de outros usuários e de especialistas. Qual recurso gratuito da AWS deve usar?
- AWS Marketplace :: Vende softwares de terceiros.
+ AWS re:Post :: É a comunidade de perguntas e respostas da AWS.
- AWS Health Dashboard :: Informa eventos dos serviços.
- AWS Service Catalog :: Lista produtos aprovados pela empresa.
E: Evite publicar dados da conta ou credenciais. Para problemas urgentes em produção, use o AWS Support.
