# CLF-C02 — Simulado 2

@ 1.1 | medium | whitepapers/latest/aws-overview/six-advantages-of-cloud-computing.html
Q: Uma startup leva seis semanas para comprar e instalar um servidor a cada novo experimento. Na AWS, ela passa a criar o ambiente em minutos e o descarta depois do teste. Qual vantagem da nuvem isso demonstra?
- Economia de escala :: Explica preços menores pelo volume somado dos clientes, não a rapidez.
+ Mais velocidade e agilidade :: O tempo para obter recursos cai de semanas para minutos.
- Alcance global em minutos :: Trata de implantar em várias Regiões, o que não aparece no caso.
- Fim da estimativa de capacidade :: Trata de não precisar prever o tamanho do ambiente.
E: Agilidade reduz o custo e o tempo de experimentar. Se o teste falhar, os recursos são apagados e a cobrança deles termina.

@ 1.1 | medium | whitepapers/latest/aws-overview/six-advantages-of-cloud-computing.html
Q: Uma empresa brasileira de jogos quer lançar seu produto na Europa e na Ásia no mesmo mês, sem construir instalações nesses locais. Qual vantagem da nuvem torna isso possível?
- Trocar despesa fixa por despesa variável :: Trata da forma de pagamento, não do alcance geográfico.
- Parar de gastar com a operação de data centers :: Reduz trabalho de infraestrutura, mas não explica o alcance global.
- Aproveitar a economia de escala da AWS :: Trata do preço por unidade.
+ Implantar em várias Regiões em poucos minutos :: A empresa usa a infraestrutura que a AWS já mantém nesses lugares.
E: A AWS chama essa vantagem de "go global in minutes". Usar Regiões próximas dos jogadores também reduz a latência.

@ 1.1 | medium | wellarchitected/latest/reliability-pillar/design-principles.html
Q: Uma empresa costuma errar a previsão de demanda: ora compra servidores demais, ora faltam recursos. Qual prática na nuvem resolve esse problema?
+ Ajustar a capacidade automaticamente conforme a demanda medida :: O sistema acompanha o uso real, sem depender de uma previsão exata.
- Comprar capacidade para o dobro do maior pico já registrado :: Mantém o desperdício e ainda depende de uma previsão.
- Manter a capacidade fixa e limitar o acesso dos clientes no pico :: Prejudica os clientes e não resolve a falta de recursos.
- Transferir os servidores atuais para uma sala com mais espaço :: Muda o local, sem dar flexibilidade.
E: Parar de adivinhar a capacidade é um dos princípios do pilar de confiabilidade e uma das vantagens da nuvem.

@ 1.1 | medium | wellarchitected/latest/reliability-pillar/availability.html
Q: Quais afirmações descrevem corretamente alta disponibilidade e elasticidade? Selecione DUAS respostas.
- Alta disponibilidade é a redução automática do preço em horários de pouco uso. :: Disponibilidade não trata de preço.
+ Alta disponibilidade é manter o sistema acessível mesmo quando um componente falha. :: Redundância é o meio mais comum de conseguir isso.
- Elasticidade é a cópia dos dados em uma fita guardada fora da empresa. :: Isso descreve um tipo de backup.
- Elasticidade é a garantia de que nenhum dado gravado será perdido. :: Isso se aproxima do conceito de durabilidade.
+ Elasticidade é aumentar e reduzir recursos conforme a necessidade do momento. :: O ajuste acontece nos dois sentidos.
E: Os conceitos são diferentes, mas se combinam: um Auto Scaling group em várias zonas pode oferecer os dois.

@ 1.2 | medium | wellarchitected/latest/security-pillar/security.html
Q: Uma empresa passa a criptografar dados em trânsito e em repouso, registra todas as ações e aplica o menor privilégio. Em qual pilar do AWS Well-Architected Framework essas práticas se encaixam?
- Confiabilidade :: Concentra-se em funcionar corretamente e se recuperar de falhas.
- Excelência operacional :: Concentra-se em operar, observar e melhorar os processos.
+ Segurança :: Reúne proteção de dados, rastreabilidade e controle de identidade.
- Eficiência de performance :: Concentra-se no uso adequado dos recursos de computação.
E: O pilar de segurança também recomenda proteger todas as camadas, automatizar controles e se preparar para incidentes.

@ 1.2 | medium | wellarchitected/latest/cost-optimization-pillar/design-principles.html
Q: Qual prática segue o pilar de otimização de custos?
+ Desligar os ambientes de teste fora do horário de trabalho :: A empresa paga somente pelo consumo necessário.
- Replicar todos os sistemas em três Regiões por precaução :: Pode ser útil para resiliência, mas aumenta o custo sem uma necessidade definida.
- Escolher sempre a maior instância disponível em cada família :: Gera capacidade paga e sem uso.
- Deixar de identificar qual equipe gerou cada despesa :: Sem atribuir os custos, fica difícil reduzi-los.
E: O pilar também recomenda medir a eficiência, atribuir despesas e adotar um modelo de consumo.

@ 1.2 | medium | wellarchitected/latest/reliability-pillar/design-principles.html
Q: Uma equipe substitui um servidor muito grande por vários servidores pequenos, para que a falha de um deles tenha pouco impacto. Qual princípio de design está sendo aplicado?
- Fazer análise de gastos por departamento :: É um princípio de otimização de custos.
- Manter as pessoas longe dos dados :: É um princípio de segurança.
- Democratizar tecnologias avançadas :: É um princípio de eficiência de performance.
+ Escalar horizontalmente para aumentar a disponibilidade :: A carga é dividida, e a falha de uma parte afeta menos o todo.
E: Escalar horizontalmente é acrescentar recursos. Escalar verticalmente é trocar o recurso por outro maior.

@ 1.2 | medium | wellarchitected/latest/userguide/
Q: Uma arquiteta quer comparar um sistema com as boas práticas dos pilares do AWS Well-Architected Framework e obter um plano de melhorias, sem custo adicional. O que ela deve usar?
- AWS Artifact :: Fornece relatórios e acordos de conformidade.
+ AWS Well-Architected Tool :: Conduz a revisão por perguntas e aponta riscos e melhorias.
- AWS Service Catalog :: Oferece produtos de TI aprovados para uso interno.
- AWS Pricing Calculator :: Estima o custo de uma solução planejada.
E: A ferramenta está no console da AWS. O Trusted Advisor é diferente: analisa automaticamente os recursos da conta.

@ 1.3 | medium | whitepapers/latest/overview-aws-cloud-adoption-framework/foundational-capabilities.html
Q: Uma empresa precisa garantir que os investimentos em nuvem apoiem suas metas de crescimento e gerem retorno mensurável. Qual perspectiva do AWS CAF trata principalmente dessa questão?
- Plataforma :: Trata da construção de um ambiente de nuvem escalável.
- Operações :: Trata da entrega dos serviços no nível necessário ao negócio.
+ Negócios :: Trata de alinhar os investimentos em nuvem aos resultados da empresa.
- Segurança :: Trata da confidencialidade, integridade e disponibilidade dos dados.
E: Governança é próxima, mas foca em conduzir a transformação, controlar riscos e maximizar benefícios.

@ 1.3 | medium | prescriptive-guidance/latest/large-migration-guide/migration-strategies.html
Q: Uma empresa decide abandonar seu sistema próprio de atendimento e contratar um produto SaaS equivalente. Qual estratégia de migração é essa?
+ Recomprar (repurchase) :: O sistema atual é trocado por outro produto, geralmente em SaaS.
- Re-hospedar (rehost) :: Move o mesmo sistema, sem alterações.
- Refatorar (refactor) :: Redesenha o próprio sistema para usar recursos da nuvem.
- Reter (retain) :: Mantém o sistema onde está por enquanto.
E: Também chamada de "drop and shop". Exige migrar dados e treinar as pessoas no produto novo.

@ 1.3 | medium | datasync/latest/userguide/what-is-datasync.html
Q: Uma empresa precisa mover arquivos de um servidor local para o Amazon S3 pela rede, com agendamento, verificação de integridade e repetição das cópias. Qual serviço da AWS foi feito para isso?
- AWS Schema Conversion Tool :: Converte esquemas de banco de dados.
- AWS Migration Hub :: Acompanha o andamento de migrações, sem copiar os arquivos.
- Amazon Data Firehose :: Entrega fluxos de dados contínuos a destinos de análise.
+ AWS DataSync :: Automatiza e acelera a transferência de arquivos entre locais e a AWS.
E: Quando a rede é lenta demais para o volume, existem opções físicas de transferência de dados, conforme a disponibilidade.

@ 1.3 | medium | prescriptive-guidance/latest/large-migration-guide/migration-strategies.html
Q: No levantamento para a migração, uma empresa encontra 30 sistemas que ninguém usa há dois anos. O que deve fazer com eles?
- Refatorá-los para uma arquitetura serverless :: Gasta esforço em sistemas sem uso.
- Re-hospedá-los em instâncias Amazon EC2 :: Gera custo sem trazer benefício.
+ Desativá-los, depois de confirmar que não são necessários :: É a estratégia de aposentar (retire), que reduz custo e escopo.
- Recomprá-los em versões SaaS equivalentes :: Criaria uma assinatura para algo que ninguém usa.
E: Aposentar sistemas diminui a migração e a superfície de ataque. Dados com guarda obrigatória devem ser arquivados antes.

@ 1.4 | medium | whitepapers/latest/how-aws-pricing-works/key-principles.html
Q: Qual exemplo representa um custo fixo do ambiente próprio que tende a virar custo variável na nuvem?
+ Compra de servidores para os próximos cinco anos :: Na nuvem, a capacidade é paga conforme o uso.
- Pagamento de horas de computação pelo consumo do mês :: Já é um custo variável.
- Cobrança por gigabyte armazenado em cada dia :: Já é um custo variável.
- Tarifa por número de requisições feitas a uma API :: Já é um custo variável.
E: Custos fixos não mudam com o uso no curto prazo. Na nuvem, também é possível assumir compromissos para obter desconto.

@ 1.4 | medium | whitepapers/latest/how-aws-pricing-works/key-principles.html
Q: Como o uso de serviços gerenciados, como o Amazon RDS e o Amazon DynamoDB, pode reduzir o custo total de uma empresa?
- Eliminando a cobrança pelo armazenamento de dados :: O armazenamento continua sendo cobrado.
+ Diminuindo as horas gastas com instalação, correções e backups :: A AWS assume tarefas operacionais que ocupavam a equipe.
- Garantindo que o preço por hora seja o menor de todas as opções :: O preço unitário pode até ser maior; a economia está no trabalho evitado.
- Transferindo à AWS a responsabilidade pelo conteúdo dos dados :: Os dados continuam sob responsabilidade do cliente.
E: Compare o custo total, e não só o preço do recurso. O tempo da equipe pode ser dedicado ao produto.

@ 1.4 | medium | whitepapers/latest/introduction-devops-aws/infrastructure-as-code.html
Q: Quais ações de automação ajudam a reduzir custos na nuvem? Selecione DUAS respostas.
- Manter uma pessoa para criar cada servidor manualmente :: É lento, caro e sujeito a erros.
+ Remover automaticamente recursos de teste ao fim do uso :: Evita pagar por recursos esquecidos.
- Aumentar a capacidade todos os meses, sem medir o uso :: Cresce o custo sem relação com a necessidade.
+ Criar ambientes padronizados com infraestrutura como código :: Reduz o trabalho manual e os erros de configuração.
- Desativar os alertas de orçamento para reduzir e-mails :: A empresa perderia o aviso sobre gastos inesperados.
E: A automação economiza horas de trabalho e recursos ociosos ao mesmo tempo.

@ 1.4 | easy | whitepapers/latest/aws-overview/types-of-cloud-computing.html
Q: Uma empresa mantém parte dos sistemas no data center próprio e parte na AWS, com os dois ambientes conectados. Qual é esse modelo de implantação?
- Nuvem pública :: Todos os sistemas estariam na nuvem.
- Software como serviço :: É um modelo de serviço, não de implantação.
+ Nuvem híbrida :: Combina a infraestrutura local com a nuvem.
- Implantação local :: Todos os sistemas estariam no data center próprio.
E: O modelo híbrido é comum durante migrações ou quando há exigências de latência e de localização dos dados.

@ 2.1 | medium | https://aws.amazon.com/compliance/shared-responsibility-model/
Q: Uma empresa executa um site em instâncias Amazon EC2. De quem é a responsabilidade de instalar as atualizações de segurança do sistema operacional das instâncias?
- Da AWS, porque ela é dona dos servidores físicos :: A AWS cuida do hardware e da virtualização, não do sistema convidado.
- Da AWS, desde que a empresa tenha um plano de suporte pago :: O plano de suporte não altera a divisão de responsabilidades.
- De ninguém, porque as instâncias se atualizam sozinhas :: As atualizações precisam ser configuradas e acompanhadas.
+ Da empresa, porque o sistema convidado é administrado pelo cliente :: No EC2, o cliente cuida do sistema operacional e dos programas.
E: O AWS Systems Manager Patch Manager pode automatizar as correções, mas quem precisa configurá-lo é o cliente.

@ 2.1 | medium | https://aws.amazon.com/compliance/shared-responsibility-model/
Q: Quais itens são responsabilidade da AWS? Selecione DUAS respostas.
+ Proteção física dos data centers :: Faz parte da segurança da nuvem.
- Definição das senhas dos usuários do IAM :: O cliente administra suas identidades.
- Escolha dos dados que devem ser criptografados :: O cliente classifica e protege seus dados.
+ Manutenção da camada de virtualização do Amazon EC2 :: A AWS administra o que fica abaixo do sistema convidado.
- Regras de acesso ao conteúdo dos buckets do cliente :: As permissões são configuradas pelo cliente.
E: A AWS protege hardware, software de base, rede e instalações. O cliente protege o que coloca e configura na nuvem.

@ 2.1 | medium | AmazonS3/latest/userguide/security.html
Q: Um arquivo confidencial no Amazon S3 ficou acessível ao público porque um funcionário alterou a configuração do bucket. Segundo o modelo de responsabilidade compartilhada, de quem era a tarefa de evitar isso?
+ Do cliente, que controla as permissões dos próprios buckets :: O acesso aos dados é configurado pelo cliente.
- Da AWS, que administra os servidores do Amazon S3 :: Administrar a infraestrutura não inclui decidir quem acessa os dados.
- Do AWS Support, que deveria aprovar cada alteração :: O suporte não aprova mudanças na conta.
- Da operadora de internet usada pelos visitantes :: A operadora não controla o bucket.
E: O recurso Block Public Access ajuda a impedir esse erro. Novos buckets já vêm com ele ativado.

@ 2.1 | medium | AmazonRDS/latest/UserGuide/UsingWithRDS.html
Q: Em qual destas opções o cliente tem a maior parte das tarefas de administração e segurança?
- Tabela no Amazon DynamoDB :: É serverless, e a AWS administra servidores e sistema.
- Banco de dados no Amazon RDS :: A AWS cuida do sistema operacional e de parte da manutenção.
+ Banco de dados instalado em uma instância Amazon EC2 :: O cliente cuida do sistema, do banco, das correções e dos backups.
- Função no AWS Lambda :: O cliente cuida principalmente do código e das permissões.
E: Quanto mais controle o cliente tem sobre a infraestrutura, mais tarefas ficam com ele.

@ 2.2 | medium | kms/latest/developerguide/overview.html
Q: Uma empresa quer criar e controlar as chaves usadas para criptografar dados em vários serviços da AWS, com registro de cada uso. Qual serviço deve usar?
- AWS Certificate Manager :: Cuida de certificados para conexões TLS.
+ AWS Key Management Service (AWS KMS) :: Cria e controla chaves e registra o uso no CloudTrail.
- AWS Secrets Manager :: Guarda e troca segredos, como senhas de banco.
- AWS IAM Access Analyzer :: Ajuda a encontrar acessos externos e permissões sem uso.
E: Se a exigência for um módulo de hardware dedicado, controlado só pela empresa, avalie o AWS CloudHSM.

@ 2.2 | medium | acm/latest/userguide/acm-overview.html
Q: Uma loja virtual quer proteger os dados dos clientes enquanto eles trafegam entre o navegador e o site. O que ela deve fazer?
- Ativar a criptografia dos volumes Amazon EBS dos servidores :: Protege dados em repouso, gravados no disco.
- Ativar o versionamento no bucket das imagens :: Guarda versões anteriores dos arquivos.
- Criar uma cópia dos dados em outra Região :: Aumenta a resiliência, sem proteger o tráfego.
+ Usar HTTPS com um certificado do AWS Certificate Manager :: O TLS criptografa os dados em trânsito.
E: Dados em trânsito estão se movendo pela rede. Dados em repouso estão armazenados. Os dois casos pedem criptografia.

@ 2.2 | medium | audit-manager/latest/userguide/what-is.html
Q: Uma empresa quer automatizar a coleta de evidências sobre o próprio uso da AWS para se preparar para auditorias. Qual serviço é o mais indicado?
- AWS Artifact :: Traz relatórios sobre os controles da AWS, não evidências do uso da empresa.
- Amazon Macie :: Localiza dados sensíveis no Amazon S3.
+ AWS Audit Manager :: Reúne evidências de forma contínua e as organiza por controles.
- AWS Trusted Advisor :: Recomenda melhorias gerais para a conta.
E: Artifact mostra o lado da AWS; Audit Manager ajuda com o lado do cliente. A conclusão da auditoria continua sendo do auditor.

@ 2.2 | medium | AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html
Q: Uma equipe quer receber um aviso quando o uso de CPU de uma instância passar de 80% por dez minutos. Qual serviço deve usar?
+ Amazon CloudWatch :: Coleta métricas e aciona alarmes quando um limite é ultrapassado.
- AWS CloudTrail :: Registra ações feitas na conta, não o uso de CPU.
- AWS Config :: Avalia a configuração dos recursos.
- AWS Artifact :: Fornece documentos de conformidade.
E: O alarme pode enviar o aviso por um tópico do Amazon SNS ou iniciar uma ação automática.

@ 2.2 | medium | securityhub/latest/userguide/what-is-securityhub.html
Q: Uma empresa usa Amazon GuardDuty, Amazon Inspector e Amazon Macie e quer ver os achados de todos em um único lugar, com prioridade. Qual serviço deve usar?
- Amazon Detective :: Aprofunda a investigação de um achado específico.
+ AWS Security Hub :: Reúne e prioriza os achados de vários serviços de segurança.
- AWS Shield Advanced :: Protege aplicações contra ataques DDoS.
- AWS Directory Service :: Oferece diretórios compatíveis com o Microsoft Active Directory.
E: Os serviços de origem continuam fazendo a detecção. O Security Hub dá a visão consolidada.

@ 2.3 | medium | IAM/latest/UserGuide/id_credentials_mfa.html
Q: A senha de um administrador vazou, mas o invasor não conseguiu entrar porque faltava um código gerado no celular do administrador. Qual recurso impediu o acesso?
- Política de tamanho mínimo de senha :: Dificulta adivinhar a senha, mas ela já havia vazado.
- Grupo de usuários do IAM :: Organiza permissões, sem acrescentar uma etapa de login.
- Security group da VPC :: Controla o tráfego de rede dos recursos.
+ Autenticação multifator (MFA) :: Exige um segundo fator além da senha.
E: A MFA combina algo que a pessoa sabe com algo que ela tem. É essencial no root e recomendada para todas as pessoas.

@ 2.3 | medium | IAM/latest/UserGuide/id_groups.html
Q: Uma empresa tem 40 desenvolvedores com usuários do IAM e as mesmas necessidades de acesso. Qual é a forma mais simples de administrar as permissões deles?
- Anexar a mesma policy a cada usuário, um por um :: Funciona, mas dá trabalho e facilita diferenças entre as pessoas.
+ Criar um grupo do IAM, anexar a policy e incluir os usuários :: Uma mudança no grupo vale para todos os membros.
- Compartilhar um único usuário entre todos os desenvolvedores :: Impede saber quem realizou cada ação.
- Entregar a todos as credenciais do usuário root :: Concede acesso total e contraria as boas práticas.
E: Ao mudar de função, a pessoa troca de grupo. Para acesso de pessoas, a AWS recomenda federação com credenciais temporárias.

@ 2.3 | medium | secretsmanager/latest/userguide/intro.html
Q: Uma aplicação guarda a senha do banco de dados no código-fonte. A empresa quer armazená-la com segurança e trocá-la automaticamente. Qual serviço atende?
- Amazon Cognito :: Autentica usuários de aplicativos.
- AWS Artifact :: Distribui documentos de conformidade.
+ AWS Secrets Manager :: Guarda segredos criptografados e faz a rotação automática.
- Amazon Inspector :: Procura vulnerabilidades em recursos.
E: O Parameter Store do Systems Manager também guarda valores criptografados, mas a rotação automática integrada é o diferencial do Secrets Manager.

@ 2.3 | medium | cognito/latest/developerguide/what-is-amazon-cognito.html
Q: Uma empresa vai lançar um aplicativo móvel e quer que os clientes criem conta e entrem com e-mail ou com uma rede social. Qual serviço deve usar?
+ Amazon Cognito :: Oferece cadastro e login para usuários de aplicativos web e móveis.
- AWS IAM Identity Center :: Atende o acesso de funcionários a contas e aplicações da empresa.
- AWS Organizations :: Administra várias contas AWS.
- AWS Resource Access Manager :: Compartilha recursos entre contas.
E: Separe os públicos: Cognito para clientes do aplicativo e Identity Center para funcionários.

@ 2.3 | medium | IAM/latest/UserGuide/id_roles.html
Q: Quais afirmações sobre roles do IAM estão corretas? Selecione DUAS respostas.
- Uma role tem senha própria para entrar no console. :: Roles não têm senha nem chaves permanentes.
+ Uma role fornece credenciais temporárias a quem a assume. :: As credenciais expiram após um período.
- Uma role só pode ser usada pelo usuário root. :: O root não é o público das roles.
- Uma role substitui a necessidade de definir permissões. :: As permissões são definidas em policies anexadas à role.
+ Uma role pode ser assumida por um serviço da AWS. :: É o caso de uma função Lambda ou de uma instância EC2.
E: Roles também permitem acesso entre contas e acesso de usuários federados, sem distribuir chaves permanentes.

@ 2.4 | medium | waf/latest/developerguide/ddos-overview.html
Q: Uma empresa quer proteção avançada contra ataques DDoS, com apoio de uma equipe especializada e proteção contra custos de escalonamento causados pelo ataque. O que deve contratar?
- AWS Shield Standard :: É gratuito e automático, mas não inclui esses benefícios.
- AWS WAF :: Filtra requisições web com regras, sem oferecer esse pacote.
- Amazon GuardDuty :: Detecta ameaças em registros da conta.
+ AWS Shield Advanced :: Acrescenta proteção ampliada, equipe de resposta e proteção de custos.
E: O Shield Standard já protege todos os clientes contra ataques comuns das camadas de rede e transporte.

@ 2.4 | medium | macie/latest/user/what-is-macie.html
Q: Uma empresa suspeita que há números de documentos de clientes em arquivos espalhados por vários buckets do Amazon S3. Qual serviço ajuda a localizá-los?
+ Amazon Macie :: Usa aprendizado de máquina e padrões para encontrar dados sensíveis no S3.
- Amazon Inspector :: Procura vulnerabilidades de software.
- AWS CloudTrail :: Registra quem realizou ações na conta.
- Amazon Textract :: Extrai texto de documentos digitalizados, sem avaliar os buckets.
E: Depois de localizar os dados, a empresa pode restringir o acesso, mover ou apagar os arquivos.

@ 2.4 | medium | vpc/latest/userguide/vpc-network-acls.html
Q: Uma empresa precisa bloquear um endereço IP específico para todos os recursos de uma subnet. Qual recurso permite criar uma regra de negação?
- Security group :: Aceita somente regras de permissão.
- Tabela de rotas :: Define o caminho do tráfego, sem ser um filtro de acesso.
+ Network ACL :: Atua na subnet e aceita regras de permissão e de negação.
- Policy do IAM :: Controla ações na AWS, não o tráfego de rede da subnet.
E: As regras da network ACL são avaliadas em ordem numérica. Ela é stateless, então a resposta também precisa ser permitida.

@ 2.4 | medium | awssupport/latest/user/security-checks.html
Q: Qual ferramenta pode apontar, sem instalação, que um security group permite acesso irrestrito a portas específicas da conta?
- AWS Pricing Calculator :: Estima custos.
+ AWS Trusted Advisor :: Inclui verificações de segurança sobre a configuração da conta.
- AWS Database Migration Service :: Migra bancos de dados.
- Amazon Polly :: Converte texto em fala.
E: O Trusted Advisor também verifica custos, performance, tolerância a falhas e cotas. A lista completa depende do plano de suporte.

@ 2.4 | easy | https://aws.amazon.com/security/security-bulletins/
Q: Onde a AWS publica avisos sobre vulnerabilidades e eventos de segurança que podem afetar seus serviços?
- No AWS Marketplace :: É o catálogo de softwares de terceiros.
- No AWS Cost Explorer :: Mostra custos e uso.
- No AWS Service Catalog :: Organiza produtos aprovados pela empresa.
+ Nos boletins de segurança da AWS :: Reúnem os comunicados oficiais e as orientações.
E: O AWS Security Blog, a documentação e o AWS Knowledge Center complementam as informações de segurança.

@ 3.1 | medium | elasticbeanstalk/latest/dg/Welcome.html
Q: Uma desenvolvedora quer enviar o código de um site e deixar que a AWS crie as instâncias, o balanceador e o ajuste automático, mantendo acesso a esses recursos. Qual serviço deve usar?
- Amazon Lightsail :: Oferece servidores com plano mensal simples, e não esse processo de implantação.
- AWS CloudFormation :: Criaria os recursos, mas ela teria de descrevê-los em um template.
+ AWS Elastic Beanstalk :: Recebe o código e cuida da criação do ambiente.
- AWS Artifact :: Fornece documentos de conformidade.
E: O Elastic Beanstalk não tem custo próprio. A cobrança é pelos recursos que ele cria.

@ 3.1 | medium | sdkref/latest/guide/overview.html
Q: Um programa em TypeScript precisa enviar arquivos ao Amazon S3 como parte de seu funcionamento. Qual forma de acesso à AWS é a mais adequada?
- AWS Management Console :: Exige que uma pessoa faça o envio.
+ AWS SDK :: Permite chamar os serviços de dentro do código, na linguagem do programa.
- AWS Health Dashboard :: Informa eventos dos serviços.
- AWS Marketplace :: É um catálogo de softwares.
E: Console, CLI e SDKs usam as mesmas APIs. O que muda é quem faz a chamada: uma pessoa, um script ou uma aplicação.

@ 3.1 | medium | vpn/latest/s2svpn/VPC_VPN.html
Q: Uma empresa quer ligar a rede do escritório à sua VPC ainda nesta semana, com tráfego criptografado e custo baixo. O desempenho pode variar. Qual opção atende?
- AWS Direct Connect :: Exige a contratação e a instalação de uma conexão dedicada.
- VPC peering :: Liga duas VPCs, não um escritório.
- Internet gateway :: Dá acesso à internet, sem criar um túnel privado.
+ AWS Site-to-Site VPN :: Cria túneis criptografados pela internet em pouco tempo.
E: Prazo curto e tolerância à variação indicam VPN. Desempenho constante e grande volume indicam Direct Connect.

@ 3.2 | medium | AmazonCloudFront/latest/DeveloperGuide/Introduction.html
Q: Qual parte da infraestrutura global da AWS o Amazon CloudFront usa para entregar conteúdo com baixa latência?
+ Pontos de presença (edge locations) :: Ficam próximos dos usuários e guardam cópias do conteúdo.
- Contas do AWS Organizations :: São agrupamentos administrativos.
- Subnets privadas da VPC :: São divisões da rede do cliente.
- Dedicated Hosts do Amazon EC2 :: São servidores físicos dedicados a um cliente.
E: Há muito mais pontos de presença do que Regiões. O Route 53 e o Global Accelerator também usam essa rede.

@ 3.2 | medium | whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html
Q: Quais são motivos válidos para usar mais de uma Região da AWS? Selecione DUAS respostas.
- Permitir a criação de mais de um usuário do IAM :: O IAM é global e não depende disso.
+ Manter o negócio funcionando se uma Região inteira ficar indisponível :: É uma estratégia de recuperação de desastres.
- Obter criptografia nos buckets do Amazon S3 :: A criptografia existe em uma única Região.
+ Atender usuários de continentes diferentes com menor latência :: Os recursos ficam mais perto de cada público.
- Conseguir usar mais de uma zona de disponibilidade :: Uma única Região já tem várias zonas.
E: Usar várias Regiões aumenta o custo e a complexidade. Para alta disponibilidade comum, várias zonas costumam bastar.

@ 3.2 | medium | AWSEC2/latest/UserGuide/using-regions-availability-zones.html
Q: Uma empresa executa um site em duas instâncias Amazon EC2, ambas na mesma zona de disponibilidade. Qual mudança simples aumenta a disponibilidade?
- Colocar as duas instâncias no mesmo servidor físico :: Concentraria ainda mais o risco.
- Trocar as duas instâncias por uma instância maior :: Criaria um único ponto de falha.
+ Colocar cada instância em uma zona de disponibilidade diferente :: A falha de uma zona não derruba as duas.
- Reduzir o tamanho das duas instâncias pela metade :: Diminui a capacidade, sem proteger contra a falha da zona.
E: Um load balancer envia o tráfego para as instâncias saudáveis nas zonas disponíveis.

@ 3.3 | medium | AWSEC2/latest/UserGuide/instance-types.html
Q: Um banco de dados em memória processa grandes conjuntos de dados e precisa de muita RAM. Qual família de instâncias Amazon EC2 é a mais indicada?
- Otimizada para computação :: Prioriza o processador.
- Otimizada para armazenamento :: Prioriza leitura e gravação em discos locais.
- Uso geral :: Equilibra os recursos, sem foco em memória.
+ Otimizada para memória :: Oferece mais RAM em relação ao processador.
E: Bancos em memória e análises em tempo real de grandes conjuntos são exemplos típicos dessa família.

@ 3.3 | medium | eks/latest/userguide/what-is-eks.html
Q: Uma empresa já usa Kubernetes no próprio data center e quer continuar com as mesmas ferramentas na AWS, sem administrar o plano de controle. Qual serviço deve usar?
- Amazon ECR :: Guarda imagens de contêiner.
+ Amazon EKS :: Oferece Kubernetes com plano de controle gerenciado.
- AWS Lambda :: Executa funções, sem oferecer Kubernetes.
- Amazon Lightsail :: Oferece servidores e recursos simples com preço previsível.
E: O Amazon ECS também orquestra contêineres, mas com ferramenta própria da AWS. A palavra Kubernetes indica o EKS.

@ 3.3 | medium | elasticloadbalancing/latest/userguide/what-is-load-balancing.html
Q: Um site em várias instâncias precisa que os visitantes não sejam enviados para uma instância com defeito. Qual recurso faz isso?
+ Elastic Load Balancing :: Verifica a saúde dos destinos e envia o tráfego só aos saudáveis.
- Amazon EBS :: Oferece discos para instâncias.
- AWS Budgets :: Alerta sobre gastos.
- Amazon Machine Image :: É um modelo para criar instâncias.
E: O balanceador desvia o tráfego. Para substituir a instância com defeito, combine-o com o Amazon EC2 Auto Scaling.

@ 3.3 | medium | batch/latest/userguide/what-is-batch.html
Q: Uma pesquisadora precisa executar milhares de trabalhos de simulação em lote, com a computação ajustada à fila de trabalhos. Qual serviço é o mais indicado?
- Amazon Connect :: Oferece uma central de atendimento.
- Amazon Route 53 :: Resolve nomes de domínio.
+ AWS Batch :: Planeja e executa trabalhos em lote e ajusta a computação necessária.
- AWS Amplify :: Ajuda a criar aplicativos web e móveis.
E: O AWS Batch não tem custo adicional. A cobrança é pelos recursos usados, que podem incluir instâncias spot.

@ 3.4 | medium | AmazonRDS/latest/AuroraUserGuide/CHAP_AuroraOverview.html
Q: Uma empresa quer um banco relacional gerenciado, compatível com MySQL e PostgreSQL, com alto desempenho e armazenamento que cresce sozinho. Qual serviço atende?
- Amazon DynamoDB :: É NoSQL, de chave e valor.
- Amazon ElastiCache :: É um cache em memória.
- Amazon Neptune :: É um banco de grafos.
+ Amazon Aurora :: É relacional, compatível com os dois e criado para a nuvem.
E: O Aurora mantém cópias dos dados em três zonas de disponibilidade. Há também a opção serverless.

@ 3.4 | medium | redshift/latest/mgmt/welcome.html
Q: Uma rede de lojas quer analisar anos de vendas, reunindo dados de várias fontes, com consultas SQL complexas e frequentes. Qual serviço é o mais indicado?
+ Amazon Redshift :: É um data warehouse para análises de grandes volumes.
- Amazon DynamoDB :: Atende leituras rápidas por chave, não consultas analíticas complexas.
- Amazon RDS for MySQL :: Atende melhor as transações do dia a dia.
- Amazon ElastiCache :: Acelera leituras repetidas com cache.
E: OLTP registra as transações; OLAP analisa o histórico. O Redshift atende o segundo caso.

@ 3.4 | medium | neptune/latest/userguide/intro.html
Q: Uma rede social quer guardar e percorrer as relações entre pessoas, grupos e interesses para sugerir amizades. Qual banco de dados é o mais indicado?
- Amazon DocumentDB :: Guarda documentos no formato JSON.
+ Amazon Neptune :: É um banco de grafos, próprio para dados muito conectados.
- Amazon Redshift :: É voltado a análises em data warehouse.
- Amazon Aurora :: É relacional, menos adequado para percorrer muitas relações em cadeia.
E: Redes sociais, detecção de fraude e recomendação são casos comuns para bancos de grafos.

@ 3.5 | medium | Route53/latest/DeveloperGuide/Welcome.html
Q: Uma empresa precisa registrar um domínio, traduzir o nome para o endereço do site e desviar usuários quando o destino estiver com defeito. Qual serviço oferece tudo isso?
- Amazon CloudFront :: Entrega conteúdo com cache.
- Elastic Load Balancing :: Divide o tráfego entre destinos, sem registrar domínios.
+ Amazon Route 53 :: Oferece registro de domínios, DNS e verificações de saúde.
- Amazon API Gateway :: Publica e administra APIs.
E: As políticas de roteamento do Route 53 incluem latência, peso, localização e failover.

@ 3.5 | medium | vpc/latest/userguide/VPC_Internet_Gateway.html
Q: O que torna pública uma subnet de uma Amazon VPC?
- Ter um nome que começa com a palavra "public" :: O nome não altera o tráfego.
- Conter pelo menos um banco de dados Amazon RDS :: O tipo de recurso não define a subnet.
- Ter um security group sem nenhuma regra de entrada :: O security group é associado a recursos e não define a rota.
+ Ter uma rota para um internet gateway :: Essa rota permite a comunicação direta com a internet.
E: A instância também precisa de um endereço público e de regras de segurança que permitam o tráfego.

@ 3.5 | medium | vpc/latest/tgw/what-is-transit-gateway.html
Q: Uma empresa tem dezenas de VPCs e vários escritórios. As conexões diretas entre cada par ficaram difíceis de administrar. Qual serviço simplifica essa rede?
+ AWS Transit Gateway :: Funciona como um ponto central para VPCs e redes locais.
- NAT gateway :: Dá saída para a internet a subnets privadas.
- AWS WAF :: Filtra requisições web.
- Amazon CloudFront :: Distribui conteúdo com cache.
E: O VPC peering não é transitivo e cresce em número de conexões. O Transit Gateway concentra todas em um só lugar.

@ 3.6 | medium | AmazonS3/latest/userguide/intelligent-tiering.html
Q: Uma empresa guarda arquivos no Amazon S3, mas não sabe com que frequência cada um será lido, e o padrão muda com o tempo. Qual classe reduz o custo automaticamente?
- S3 One Zone-IA :: Supõe acesso raro e guarda os dados em uma única zona.
+ S3 Intelligent-Tiering :: Move os objetos entre camadas conforme o acesso observado.
- S3 Glacier Deep Archive :: Atende arquivos quase nunca lidos, com espera de horas.
- S3 Standard :: Mantém o mesmo preço de armazenamento, mesmo sem acesso.
E: Padrão desconhecido ou variável indica Intelligent-Tiering. Quando o padrão é previsível, regras de Lifecycle podem atender.

@ 3.6 | medium | ebs/latest/userguide/what-is-ebs.html
Q: Uma instância Amazon EC2 precisa de um disco cujos dados continuem existindo depois que ela for parada. Qual armazenamento em blocos deve usar?
- Instance store :: É temporário, e os dados se perdem quando a instância é parada.
- Amazon S3 :: É armazenamento de objetos, não um disco em blocos.
+ Amazon EBS :: Oferece volumes persistentes, independentes do ciclo da instância.
- Amazon EFS :: É um sistema de arquivos compartilhado, não um volume em blocos.
E: Snapshots do EBS guardam cópias do volume e permitem restaurá-lo em outra zona.

@ 3.6 | medium | storagegateway/
Q: Uma empresa quer que seus sistemas locais continuem gravando arquivos como sempre, mas com os dados armazenados na AWS. Qual serviço faz essa ligação?
- AWS Backup :: Centraliza backups de serviços.
- Amazon Athena :: Consulta dados no S3 com SQL.
- AWS Snowball Edge :: É um dispositivo físico de transferência, não uma ligação contínua.
+ AWS Storage Gateway :: Conecta aplicações locais ao armazenamento da AWS por protocolos comuns.
E: É uma solução de armazenamento híbrido, com opções para arquivos, volumes e fitas virtuais.

@ 3.7 | medium | rekognition/latest/dg/what-is.html
Q: Uma empresa quer identificar automaticamente objetos e textos em milhares de fotos, sem treinar um modelo próprio. Qual serviço deve usar?
- Amazon Comprehend :: Analisa textos já digitados.
- Amazon Polly :: Transforma texto em fala.
+ Amazon Rekognition :: Analisa imagens e vídeos com modelos prontos.
- Amazon SageMaker AI :: Permite criar e treinar modelos, com mais trabalho.
E: Para extrair dados de formulários e tabelas, a opção mais adequada é o Amazon Textract.

@ 3.7 | medium | glue/latest/dg/what-is-glue.html
Q: Uma empresa precisa descobrir, limpar e combinar dados de várias fontes antes da análise, sem administrar servidores. Qual serviço faz esse trabalho de ETL?
- Amazon Quick Sight :: Cria painéis e gráficos.
+ AWS Glue :: Prepara e integra dados e mantém um catálogo deles.
- Amazon Lex :: Cria chatbots de voz e texto.
- Amazon Kinesis Data Streams :: Coleta fluxos em tempo real, sem ser a ferramenta de ETL.
E: ETL significa extrair, transformar e carregar. O catálogo do Glue também pode ser usado pelo Amazon Athena.

@ 3.8 | medium | sns/latest/dg/welcome.html
Q: Quando um pedido é confirmado, a mesma mensagem deve chegar ao sistema de entrega, ao de cobrança e ao celular do cliente. Qual serviço envia a mensagem a vários assinantes?
- Amazon SQS :: Guarda mensagens em uma fila para serem processadas por consumidores.
- AWS Step Functions :: Coordena as etapas de um fluxo de trabalho.
- Amazon WorkSpaces :: Oferece desktops virtuais.
+ Amazon SNS :: Publica a mensagem em um tópico e a entrega a todos os assinantes.
E: SNS é um para muitos, com envio imediato. SQS guarda a mensagem até que alguém a processe.

@ 4.1 | medium | AWSEC2/latest/UserGuide/dedicated-hosts-overview.html
Q: Uma empresa tem licenças de software cobradas por núcleo físico e precisa de visibilidade do servidor em que as instâncias executam. Qual opção de compra atende?
- Instâncias spot :: Oferecem desconto, sem controle do servidor físico.
+ Dedicated Hosts :: Reservam um servidor físico e mostram seus soquetes e núcleos.
- Instâncias sob demanda :: Executam em hardware compartilhado por padrão.
- Compute Savings Plans :: São um modelo de desconto, não um servidor dedicado.
E: Dedicated Instances também isolam o hardware, mas não dão a mesma visibilidade e controle do servidor.

@ 4.1 | medium | AWSEC2/latest/UserGuide/ec2-on-demand-instances.html
Q: Uma equipe vai testar uma aplicação nova por três semanas. A carga é imprevisível, e os testes não podem ser interrompidos. Qual opção de compra do Amazon EC2 é a mais adequada?
+ Instâncias sob demanda :: Não exigem compromisso nem sofrem interrupção por falta de capacidade ociosa.
- Instâncias spot :: Podem ser interrompidas pela AWS.
- Instâncias reservadas por um ano :: Criam um compromisso maior que o período do teste.
- EC2 Instance Savings Plans por três anos :: Exigem um compromisso muito maior que o necessário.
E: Curto prazo, uso imprevisível e nenhuma interrupção: essas três pistas juntas indicam sob demanda.

@ 4.1 | medium | AmazonS3/latest/userguide/BucketBilling.html
Q: Quais fatores influenciam o custo do Amazon S3? Selecione DUAS respostas.
- O número de usuários do IAM na conta :: O IAM não tem custo e não altera o preço do S3.
- O sistema operacional de quem acessa os arquivos :: Não é um fator de cobrança.
+ A classe de armazenamento escolhida :: Cada classe tem preços próprios de guarda e de acesso.
- A quantidade de policies anexadas ao bucket :: Policies não são cobradas.
+ A quantidade de dados armazenados :: A cobrança é feita por gigabyte ao mês.
E: Requisições, recuperação de dados e saída para a internet também entram no cálculo.

@ 4.2 | medium | pricing-calculator/latest/userguide/what-is-pricing-calculator.html
Q: Antes de migrar, uma empresa quer estimar o custo mensal de uma solução com instâncias, banco de dados e armazenamento. Qual ferramenta deve usar?
- AWS Cost Explorer :: Analisa gastos que já aconteceram e projeta o uso existente.
- AWS Budgets :: Acompanha limites de gasto e envia alertas.
+ AWS Pricing Calculator :: Estima custos de uma solução antes de ela ser criada.
- AWS Trusted Advisor :: Recomenda melhorias para uma conta em uso.
E: Pense no tempo: Calculator antes de criar, Cost Explorer para o que já foi usado e Budgets para o limite.

@ 4.2 | medium | awsaccountbilling/latest/aboutv2/cost-alloc-tags.html
Q: Uma empresa tem uma única conta AWS e quer saber quanto cada departamento gasta. O que deve fazer?
- Criar um security group para cada departamento :: Controla o tráfego de rede.
- Criar um alarme de CPU para cada departamento :: Acompanha o uso de processador.
- Assinar o plano Enterprise Support :: Oferece suporte, sem separar os custos.
+ Marcar os recursos com tags e ativá-las para alocação de custos :: Os relatórios passam a separar o gasto por tag.
E: As tags precisam ser ativadas no console de cobrança para aparecer nos relatórios e no Cost Explorer.

@ 4.2 | medium | cur/latest/userguide/what-is-cur.html
Q: Uma equipe financeira precisa dos dados de cobrança mais detalhados disponíveis, com itens por hora e por recurso, para analisá-los em suas próprias ferramentas. O que deve usar?
+ AWS Cost and Usage Report :: Entrega os dados detalhados de custo e uso em um bucket do S3.
- AWS Budgets :: Compara gastos com limites definidos.
- AWS Pricing Calculator :: Estima custos futuros.
- AWS Health Dashboard :: Mostra eventos que afetam os serviços.
E: O Cost Explorer atende bem a análise visual. O relatório detalhado serve para integração e análises próprias.

@ 4.3 | medium | health/latest/ug/what-is-aws-health.html
Q: Uma empresa quer saber se um evento da AWS ou uma manutenção programada afeta os recursos de sua conta. Onde deve consultar?
- AWS Artifact :: Contém documentos de conformidade.
- AWS re:Post :: É uma comunidade de perguntas e respostas.
+ AWS Health Dashboard :: Mostra eventos dos serviços e os que afetam a conta.
- AWS Service Catalog :: Lista produtos aprovados pela empresa.
E: O painel combina a situação geral dos serviços com avisos específicos da conta.

@ 4.3 | medium | https://aws.amazon.com/partners/
Q: Uma empresa sem equipe técnica quer contratar especialistas externos para planejar e executar sua migração para a AWS. Quais opções existem? Selecione DUAS respostas.
- AWS Trusted Advisor :: É uma ferramenta de recomendações automáticas.
+ Parceiros da AWS Partner Network :: São empresas que prestam consultoria e serviços em AWS.
- AWS Knowledge Center :: Reúne artigos com respostas a dúvidas frequentes.
+ AWS Professional Services :: É a equipe da própria AWS que apoia projetos.
- AWS Health API :: Fornece dados sobre eventos dos serviços.
E: Os planos do AWS Support orientam e resolvem problemas, mas não executam o projeto no lugar do cliente.
