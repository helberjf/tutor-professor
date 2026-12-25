# CLF-C02 — Simulado 1

@ 1.1 | easy | whitepapers/latest/aws-overview/six-advantages-of-cloud-computing.html
Q: Uma empresa quer deixar de investir em equipamentos antes de saber quanto vai usar e passar a pagar conforme o consumo. Qual vantagem da nuvem atende a esse objetivo?
- Ficar global em minutos, com o uso de várias Regiões :: Trata de alcance geográfico, e não da forma de pagar.
+ Trocar despesa fixa por despesa variável :: O gasto passa a acompanhar o uso, sem compra antecipada.
- Aumentar a velocidade e a agilidade das equipes :: Trata do tempo para obter recursos, não do modelo de gasto.
- Aproveitar a economia de escala da AWS :: Explica por que o preço por unidade é menor, não a troca de investimento por consumo.
E: Comprar servidores é despesa de capital, feita antes do uso. Na nuvem, a maior parte do gasto é variável e acompanha a demanda.

@ 1.1 | medium | whitepapers/latest/aws-overview/six-advantages-of-cloud-computing.html
Q: Uma emissora transmite eventos esportivos. A audiência multiplica por 20 durante os jogos e cai logo depois. A empresa quer atender os picos sem manter servidores ociosos. Qual característica da nuvem é a mais importante nesse caso?
- Durabilidade :: Indica que os dados guardados não se perdem, sem relação com picos de acesso.
- Alta disponibilidade :: Mantém o sistema acessível em falhas, mas não reduz a capacidade ociosa.
+ Elasticidade :: Os recursos aumentam no pico e diminuem depois dele.
- Conformidade :: Trata de atender a leis e normas.
E: Elasticidade é ajustar nos dois sentidos. Se o sistema apenas crescesse, a empresa continuaria pagando por servidores parados após o jogo.

@ 1.1 | medium | wellarchitected/latest/reliability-pillar/availability.html
Q: Uma empresa executa um sistema de reservas em um único data center próprio, que já ficou fora do ar por falta de energia. Como a AWS ajuda a melhorar a disponibilidade desse sistema dentro de uma Região?
- Com o uso de instâncias maiores na mesma zona de disponibilidade :: Aumenta a capacidade, mas mantém um único ponto de falha.
- Com a assinatura de um plano de suporte mais alto para o sistema :: Acelera o atendimento, sem criar redundância.
- Com a cópia semanal dos dados para um disco no escritório :: Ajuda a recuperar dados, mas o sistema continuaria parado na falha.
+ Com a distribuição do sistema em várias zonas de disponibilidade :: As zonas têm energia e rede próprias, e uma continua atendendo se outra falhar.
E: Várias zonas são o caminho padrão para alta disponibilidade em uma Região. Várias Regiões protegem contra eventos ainda maiores.

@ 1.1 | medium | whitepapers/latest/aws-overview/six-advantages-of-cloud-computing.html
Q: Quais são benefícios de usar a nuvem AWS em vez de manter um data center próprio? Selecione DUAS respostas.
+ A equipe deixa de cuidar de energia, refrigeração e troca de hardware. :: A AWS assume a operação da infraestrutura física.
- A empresa deixa de ser responsável por quem acessa seus dados. :: O controle de acesso continua sendo do cliente.
+ Novos ambientes de teste podem ser criados em minutos. :: Recursos sob demanda aumentam a agilidade.
- Os sistemas ficam em conformidade com todas as leis automaticamente. :: O cliente ainda precisa configurar e comprovar a sua parte.
- O custo mensal passa a ser sempre o mesmo, independentemente do uso. :: O custo varia com o consumo.
E: A nuvem transfere para a AWS o trabalho com a infraestrutura. Dados, acessos e configurações permanecem com o cliente.

@ 1.2 | easy | wellarchitected/latest/framework/reliability.html
Q: Uma equipe revisa sua arquitetura para garantir que o sistema se recupere sozinho de falhas e que os backups sejam testados. Em qual pilar do AWS Well-Architected Framework essa revisão se concentra?
- Eficiência de performance :: Trata de usar os recursos adequados para o desempenho.
+ Confiabilidade :: Trata de funcionar corretamente e se recuperar de falhas.
- Excelência operacional :: Trata de operar e melhorar processos, embora também envolva aprender com falhas.
- Segurança :: Trata de proteger dados, sistemas e identidades.
E: Recuperação automática, várias zonas e testes de restauração são práticas do pilar de confiabilidade.

@ 1.2 | medium | wellarchitected/latest/performance-efficiency-pillar/design-principles.html
Q: Uma empresa troca servidores próprios por serviços serverless para que a equipe teste novas tecnologias com facilidade e escolha o recurso mais adequado a cada tarefa. A qual pilar do AWS Well-Architected Framework esses princípios pertencem?
- Segurança :: Seus princípios incluem menor privilégio, rastreabilidade e proteção em camadas.
- Confiabilidade :: Seus princípios incluem recuperação automática e testes de recuperação.
- Sustentabilidade :: Seus princípios tratam de reduzir o impacto ambiental.
+ Eficiência de performance :: Usar serverless, experimentar mais e adotar tecnologias adequadas são princípios desse pilar.
E: O pilar também inclui democratizar tecnologias avançadas, ficar global em minutos e entender como os serviços funcionam.

@ 1.2 | medium | wellarchitected/latest/operational-excellence-pillar/
Q: Qual prática está de acordo com o pilar de excelência operacional?
- Publicar todas as mudanças do ano em uma única grande atualização :: Mudanças grandes são difíceis de testar e de reverter.
- Conceder acesso de administrador a toda a equipe para ganhar tempo :: Contraria o menor privilégio, do pilar de segurança.
+ Fazer mudanças pequenas, frequentes e fáceis de reverter :: Reduz o impacto de erros e facilita a correção.
- Contratar capacidade para o maior pico possível o ano inteiro :: Gera ociosidade e contraria a otimização de custos.
E: Excelência operacional também recomenda tratar operações como código, prever falhas e aprender com incidentes.

@ 1.2 | medium | wellarchitected/latest/framework/sustainability.html
Q: Uma empresa quer reduzir o impacto ambiental de seus sistemas na AWS. Quais ações ajudam? Selecione DUAS respostas.
- Manter servidores de reserva ligados para eventuais testes :: Consome energia sem produzir trabalho útil.
+ Aumentar a utilização dos recursos que ficam ligados :: Menos servidores fazem o mesmo trabalho.
- Guardar para sempre todas as cópias de arquivos temporários :: Aumenta o armazenamento sem necessidade.
- Criar uma conta AWS para cada funcionário da empresa :: Organiza acessos, sem efeito ambiental direto.
+ Usar serviços gerenciados, que compartilham infraestrutura entre clientes :: O compartilhamento melhora o uso do hardware.
E: O pilar de sustentabilidade busca menos recursos para o mesmo resultado. Muitas dessas ações também reduzem custos, mas o objetivo citado aqui é ambiental.

@ 1.3 | medium | whitepapers/latest/overview-aws-cloud-adoption-framework/foundational-capabilities.html
Q: Durante a adoção da nuvem, uma empresa percebe que as equipes não têm as habilidades necessárias e resistem à mudança. Qual perspectiva do AWS Cloud Adoption Framework trata desse problema?
+ Pessoas :: Cobre cultura, liderança, treinamento e mudança organizacional.
- Plataforma :: Cobre a construção do ambiente técnico de nuvem.
- Governança :: Cobre projetos, riscos, orçamento e benefícios.
- Operações :: Cobre a entrega dos serviços no nível combinado.
E: Negócios, Pessoas e Governança são perspectivas de negócio. Plataforma, Segurança e Operações são técnicas.

@ 1.3 | medium | prescriptive-guidance/latest/large-migration-guide/migration-strategies.html
Q: Uma empresa precisa sair do data center em três meses, porque o contrato vai terminar. Ela quer mover os servidores para a AWS com o mínimo de mudanças e modernizar depois. Qual estratégia de migração é a mais adequada?
- Refatorar as aplicações em microsserviços :: Exige redesenho e dificilmente caberia no prazo.
- Recomprar todos os sistemas como SaaS :: Exige trocar produtos, migrar dados e treinar usuários.
+ Re-hospedar os servidores (lift and shift) :: Move os sistemas como estão, com menos esforço inicial.
- Reter os sistemas no local atual :: Não atende à saída do data center.
E: O AWS Application Migration Service apoia essa estratégia. A modernização pode ser feita depois, já na nuvem.

@ 1.3 | medium | dms/latest/userguide/Welcome.html
Q: Uma loja quer migrar o banco de dados para a AWS mantendo o banco atual em funcionamento até o momento da virada. Qual serviço foi feito para isso?
- AWS DataSync :: Transfere arquivos e objetos entre armazenamentos.
+ AWS Database Migration Service (AWS DMS) :: Copia os dados e replica as mudanças enquanto a origem continua ativa.
- AWS Schema Conversion Tool (AWS SCT) :: Converte o esquema entre bancos de tipos diferentes, sem replicar os dados continuamente.
- AWS Application Migration Service :: Replica servidores inteiros para re-hospedá-los.
E: Se os bancos forem de tipos diferentes, use a conversão de esquema antes e o DMS para os dados.

@ 1.3 | medium | whitepapers/latest/overview-aws-cloud-adoption-framework/your-cloud-transformation-journey.html
Q: Qual é um resultado de negócio esperado com o uso do AWS Cloud Adoption Framework?
- Transferência de toda a responsabilidade de segurança para a AWS :: A responsabilidade continua compartilhada.
- Garantia contratual de que nenhuma aplicação ficará fora do ar :: O framework é um guia e não oferece garantia de disponibilidade.
- Eliminação da necessidade de treinar as equipes :: O framework recomenda justamente preparar as pessoas.
+ Aumento da eficiência operacional :: É um dos resultados citados, ao lado de redução de risco, receita e desempenho ESG.
E: O AWS CAF organiza a transformação para reduzir riscos do negócio, melhorar o desempenho ambiental, social e de governança, aumentar a receita e a eficiência.

@ 1.4 | medium | whitepapers/latest/how-aws-pricing-works/key-principles.html
Q: Ao comparar o custo do data center com o da nuvem, uma empresa considerou apenas o preço dos servidores. Quais custos do ambiente próprio ela deixou de fora? Selecione DUAS respostas.
+ Energia e refrigeração das salas de equipamentos :: São custos do local que não aparecem no preço do servidor.
- Taxa mensal de uso do AWS IAM :: O IAM não tem custo adicional e não faz parte do data center.
+ Horas da equipe para instalar e manter o hardware :: O trabalho de operação faz parte do custo total.
- Transferência de dados do Amazon S3 para a internet :: É custo da nuvem, não do ambiente próprio.
- Assinatura de um plano do AWS Support :: É custo do uso da AWS, e não do data center.
E: O custo total de propriedade inclui prédio, energia, rede, licenças, renovação e pessoas. Comparar só o servidor distorce a decisão.

@ 1.4 | medium | compute-optimizer/latest/ug/what-is-compute-optimizer.html
Q: Depois de migrar, uma empresa nota que várias instâncias EC2 usam menos de 10% da capacidade. Qual ação reduz o custo e mantém os sistemas funcionando?
- Mover as instâncias para uma Região com mais zonas de disponibilidade :: O número de zonas não altera o tamanho das instâncias.
- Contratar Dedicated Hosts para todas as instâncias da empresa :: Aumentaria o custo e a capacidade ociosa.
+ Ajustar o tamanho das instâncias ao uso real :: O dimensionamento correto elimina a capacidade que sobra.
- Criar cópias adicionais das instâncias em um Auto Scaling group :: Aumentaria a quantidade de recursos pouco usados.
E: Essa prática se chama rightsizing. O AWS Compute Optimizer recomenda tamanhos com base nas métricas de uso.

@ 1.4 | medium | license-manager/latest/userguide/license-manager.html
Q: Uma empresa já possui licenças de um software comercial e quer usá-las em instâncias na AWS, sem pagar por elas outra vez. Como se chama esse modelo?
- Licença incluída :: O preço do serviço já traz a licença, e a empresa pagaria de novo.
+ Traga sua própria licença (BYOL) :: A empresa aproveita as licenças que já comprou, conforme as regras do fornecedor.
- Software como serviço (SaaS) :: O fornecedor entrega o software pronto por assinatura.
- Pagamento sob demanda :: É um modelo de preço de recursos, não de uso de licenças próprias.
E: O AWS License Manager ajuda a controlar a quantidade usada. Licenças por soquete ou núcleo podem exigir Dedicated Hosts.

@ 1.4 | easy | whitepapers/latest/aws-overview/six-advantages-of-cloud-computing.html
Q: O que permite à AWS oferecer preços por uso menores do que uma empresa conseguiria ao comprar a própria infraestrutura?
- A cobrança de uma taxa fixa de entrada para cada cliente :: Não há taxa de entrada para usar a AWS.
- O uso de uma única Região para todos os clientes do mundo :: A AWS opera muitas Regiões.
- A exigência de contratos mínimos de três anos :: O uso sob demanda dispensa contrato longo.
+ O volume somado de uso de muitos clientes :: É a economia de escala, que reduz o custo por unidade.
E: Economia de escala é uma das seis vantagens da nuvem. Compromissos de 1 ou 3 anos são opcionais e geram descontos adicionais.

@ 2.1 | medium | https://aws.amazon.com/compliance/shared-responsibility-model/
Q: Uma empresa move um banco de dados de uma instância Amazon EC2 para o Amazon RDS. Qual tarefa deixa de ser responsabilidade dela?
- Definir quem pode se conectar ao banco de dados :: O controle de acesso continua com o cliente.
- Classificar os dados guardados nas tabelas :: Os dados são sempre responsabilidade do cliente.
+ Aplicar correções no sistema operacional do servidor :: No RDS, a AWS administra o sistema operacional.
- Escolher se o banco terá criptografia em repouso :: A decisão de criptografar é do cliente.
E: Quanto mais gerenciado o serviço, menos tarefas ficam com o cliente. Dados, acessos e configurações nunca saem da parte dele.

@ 2.1 | easy | https://aws.amazon.com/compliance/shared-responsibility-model/
Q: No modelo de responsabilidade compartilhada, qual item é responsabilidade do cliente?
- Descarte seguro dos discos físicos usados nos data centers :: A AWS cuida do hardware até o descarte.
- Manutenção da rede que liga as zonas de disponibilidade :: Faz parte da infraestrutura global da AWS.
- Controle da entrada de pessoas nos data centers da AWS :: A segurança física é da AWS.
+ Configuração dos security groups das instâncias :: As regras de rede dos próprios recursos são do cliente.
E: A AWS cuida da segurança da nuvem. O cliente cuida da segurança na nuvem, o que inclui configuração, acessos e dados.

@ 2.1 | medium | lambda/latest/dg/lambda-security.html
Q: Uma empresa usa apenas AWS Lambda em uma aplicação. Quais itens continuam sendo responsabilidade dela? Selecione DUAS respostas.
- Atualização do sistema operacional do ambiente de execução :: A AWS mantém o ambiente gerenciado.
+ Permissões da role usada pela função :: O cliente define o que a função pode acessar.
- Substituição de servidores com defeito :: O hardware é da AWS.
+ Segurança do código da função e de suas bibliotecas :: O código é do cliente, inclusive as dependências que ele inclui.
- Isolamento físico entre os data centers :: Faz parte da infraestrutura da AWS.
E: Serverless reduz o trabalho do cliente, mas não elimina sua parte: código, dados e acessos.

@ 2.1 | medium | https://aws.amazon.com/compliance/shared-responsibility-model/
Q: Qual é um exemplo de controle compartilhado entre a AWS e o cliente?
+ Gestão de configuração :: A AWS configura a infraestrutura, e o cliente configura seus sistemas e aplicações.
- Proteção contra incêndio no data center :: É um controle físico, herdado da AWS pelo cliente.
- Classificação dos dados da empresa :: É uma tarefa apenas do cliente.
- Manutenção dos geradores de energia :: É uma tarefa apenas da AWS.
E: Controles compartilhados se aplicam aos dois lados em camadas diferentes. Correções e treinamento das equipes também entram nessa categoria.

@ 2.2 | medium | artifact/latest/ug/what-is-aws-artifact.html
Q: O auditor de uma empresa pede relatórios independentes que comprovem os controles de segurança dos data centers da AWS. Onde a empresa obtém esses documentos?
- AWS Audit Manager :: Reúne evidências sobre o uso da AWS pela própria empresa.
- AWS Config :: Registra e avalia a configuração dos recursos do cliente.
+ AWS Artifact :: Oferece relatórios de auditoria da AWS, como SOC e ISO, sob demanda.
- AWS Security Hub :: Centraliza achados de segurança da conta.
E: O AWS Artifact também permite consultar e aceitar acordos com a AWS.

@ 2.2 | medium | awscloudtrail/latest/userguide/cloudtrail-user-guide.html
Q: Uma regra de acesso foi alterada, e a empresa precisa descobrir qual usuário fez a mudança e em que horário. Qual serviço traz essa informação?
- Amazon CloudWatch :: Mostra métricas, logs e alarmes de desempenho.
+ AWS CloudTrail :: Registra as ações feitas na conta, com identidade, horário e origem.
- AWS Trusted Advisor :: Recomenda melhorias, sem registrar quem fez cada ação.
- Amazon Inspector :: Procura vulnerabilidades em recursos de computação.
E: CloudTrail responde quem fez o quê. O AWS Config complementa ao mostrar como era a configuração antes e depois.

@ 2.2 | medium | config/latest/developerguide/WhatIsConfig.html
Q: Uma política interna exige que todos os volumes de disco sejam criptografados. A empresa quer verificar isso de forma contínua e ver o histórico de configuração. Qual serviço usar?
- AWS CloudTrail :: Registra ações na conta e não avalia regras de configuração.
- Amazon GuardDuty :: Detecta atividade maliciosa.
- AWS Artifact :: Fornece relatórios de conformidade da AWS.
+ AWS Config :: Avalia os recursos com base em regras e guarda o histórico de configuração.
E: O AWS Config identifica recursos fora da regra e pode iniciar correções automáticas, quando configurado.

@ 2.2 | medium | organizations/latest/userguide/orgs_manage_policies_scps.html
Q: Uma organização tem 20 contas AWS e quer impedir que qualquer uma das contas-membro use serviços não aprovados, mesmo que um administrador local tente. O que deve usar?
+ Políticas de controle de serviço (SCPs) do AWS Organizations :: Definem o limite máximo de permissões das contas-membro.
- Um grupo de administradores do IAM criado em cada conta :: Um administrador local poderia alterar as permissões.
- Um alarme do Amazon CloudWatch para cada serviço :: Avisaria depois do uso, sem impedir.
- Uma tag de alocação de custos para os serviços aprovados :: Ajuda a analisar gastos e não controla acesso.
E: SCPs não concedem permissões; apenas limitam o que pode ser permitido. Elas não afetam a conta de gerenciamento.

@ 2.2 | medium | controltower/latest/userguide/what-is-control-tower.html
Q: Uma empresa vai começar a usar a AWS com várias contas e quer um ambiente pronto, com boas práticas e controles de governança aplicados desde o início. Qual serviço atende com o menor esforço?
- AWS Resource Access Manager :: Compartilha recursos entre contas, sem montar o ambiente.
- AWS Service Catalog :: Oferece produtos de TI aprovados para as equipes criarem.
+ AWS Control Tower :: Configura e governa um ambiente de várias contas, chamado landing zone.
- AWS Systems Manager :: Administra servidores e operações em escala.
E: O Control Tower usa o AWS Organizations e outros serviços e já traz um conjunto de controles.

@ 2.2 | medium | https://aws.amazon.com/compliance/data-privacy-faq/
Q: Uma empresa de saúde precisa atender a uma lei que exige que os dados permaneçam em determinado país. O que é verdade sobre os dados guardados na AWS?
- A AWS escolhe a Região com menor uso no momento da gravação :: Quem escolhe a Região é o cliente.
+ O cliente escolhe a Região em que os dados ficam :: Os dados permanecem nela, a menos que o cliente configure ou solicite outra coisa.
- Os dados são copiados para todas as Regiões por segurança :: Cópias entre Regiões dependem de configuração do cliente.
- A lei deixa de se aplicar quando os dados vão para a nuvem :: As obrigações legais continuam valendo.
E: As exigências variam por país e setor. O cliente deve escolher a Região e verificar se os serviços usados estão no escopo do programa de conformidade.

@ 2.3 | medium | IAM/latest/UserGuide/id_roles_use_switch-role-ec2.html
Q: Uma aplicação em instâncias Amazon EC2 precisa gravar arquivos em um bucket do Amazon S3. Qual é a forma recomendada de conceder o acesso?
- Gravar a chave de acesso de um usuário no código da aplicação :: A chave poderia vazar e não expira sozinha.
- Tornar o bucket público durante o horário de gravação :: Qualquer pessoa poderia acessar os arquivos.
- Informar a senha do usuário root na configuração da instância :: Expõe o acesso total à conta.
+ Associar às instâncias uma role do IAM com a permissão necessária :: A role fornece credenciais temporárias, sem segredo guardado.
E: Roles são indicadas para serviços da AWS e acessos temporários. A policy deve permitir somente o necessário.

@ 2.3 | easy | IAM/latest/UserGuide/root-user-best-practices.html
Q: Quais são boas práticas para o usuário root de uma conta AWS? Selecione DUAS respostas.
- Usar o root para as tarefas administrativas do dia a dia :: O uso deve ser raro, só quando a tarefa exigir.
+ Ativar a autenticação multifator (MFA) :: O segundo fator protege a conta se a senha vazar.
- Compartilhar a senha com os administradores da empresa :: Impede saber quem fez cada ação e aumenta o risco.
- Criar chaves de acesso do root para os scripts :: Uma chave do root daria acesso total a quem a obtivesse.
+ Usar outra identidade, com permissões adequadas, para o trabalho diário :: Reduz a exposição do acesso total.
E: O root deve ter senha forte, MFA e nenhuma chave de acesso. Os contatos da conta também precisam estar atualizados.

@ 2.3 | medium | singlesignon/latest/userguide/what-is.html
Q: Uma empresa quer que os funcionários usem o login corporativo para acessar várias contas AWS a partir de um único portal. Qual serviço é o recomendado?
- Amazon Cognito :: Cuida do login de clientes em aplicativos web e móveis.
- AWS Secrets Manager :: Guarda e troca senhas e chaves usadas por aplicações.
+ AWS IAM Identity Center :: Oferece acesso único a várias contas e se integra ao diretório da empresa.
- AWS Certificate Manager :: Emite e renova certificados TLS.
E: Com o Identity Center, desativar a pessoa no diretório corporativo encerra o acesso às contas.

@ 2.3 | medium | IAM/latest/UserGuide/best-practices.html
Q: Uma analista precisa apenas consultar relatórios em um bucket. O administrador pensa em dar acesso total ao Amazon S3 para evitar novos pedidos. Qual princípio essa decisão contraria?
+ Menor privilégio :: A pessoa deve receber somente as permissões de que precisa.
- Alta disponibilidade :: Trata de manter o sistema acessível em falhas.
- Baixo acoplamento :: Trata da independência entre componentes.
- Economia de escala :: Trata do custo por unidade em grande volume.
E: O acesso total permitiria apagar dados por engano ou ampliaria o dano de uma credencial roubada.

@ 2.3 | medium | IAM/latest/UserGuide/id_root-user.html
Q: Qual destas tarefas só pode ser feita com o usuário root da conta?
- Criar uma policy do IAM para um grupo :: Um administrador do IAM pode fazer.
+ Alterar o endereço de e-mail do usuário root :: É uma configuração da própria conta, reservada ao root.
- Encerrar uma instância Amazon EC2 em produção :: Qualquer identidade com a permissão pode fazer.
- Criar um bucket com versionamento no Amazon S3 :: Qualquer identidade com a permissão pode fazer.
E: Encerrar a conta e restaurar permissões do único administrador bloqueado são outros exemplos de tarefas do root.

@ 2.4 | medium | waf/latest/developerguide/what-is-aws-waf.html
Q: O site de uma empresa recebe requisições com tentativas de injeção de SQL e cross-site scripting. Qual serviço permite criar regras para bloqueá-las?
- AWS Shield Standard :: Protege contra ataques DDoS comuns, sem analisar o conteúdo com regras da empresa.
- Amazon GuardDuty :: Detecta atividade suspeita, sem filtrar requisições do site.
- Network ACL :: Filtra por IP, porta e protocolo, sem entender o conteúdo HTTP.
+ AWS WAF :: Inspeciona requisições web e bloqueia padrões de ataque.
E: O AWS WAF pode ser usado com CloudFront, Application Load Balancer e API Gateway.

@ 2.4 | medium | guardduty/latest/ug/what-is-guardduty.html
Q: Uma empresa quer ser alertada quando uma instância começar a se comunicar com endereços maliciosos conhecidos, sem instalar programas para analisar os registros. Qual serviço atende?
- Amazon Inspector :: Encontra vulnerabilidades, e não o comportamento malicioso em andamento.
- Amazon Macie :: Encontra dados sensíveis no Amazon S3.
+ Amazon GuardDuty :: Analisa continuamente registros da conta, da rede e de DNS para detectar ameaças.
- AWS Artifact :: Fornece documentos de conformidade.
E: O GuardDuty aponta o achado. A resposta pode ser manual ou automatizada, e o Amazon Detective ajuda na investigação.

@ 2.4 | medium | inspector/latest/user/what-is-inspector.html
Q: Uma equipe precisa identificar pacotes com vulnerabilidades conhecidas em instâncias EC2, funções Lambda e imagens de contêiner. Qual serviço faz essa verificação de forma automatizada?
+ Amazon Inspector :: Verifica esses recursos continuamente e prioriza os achados.
- Amazon Detective :: Ajuda a investigar a causa de um incidente.
- AWS Firewall Manager :: Administra regras de firewall em várias contas.
- AWS Shield Advanced :: Amplia a proteção contra ataques DDoS.
E: O Inspector encontra a fraqueza antes do ataque. Corrigir o pacote na instância continua sendo tarefa do cliente.

@ 2.4 | medium | whitepapers/latest/aws-overview/security-services.html
Q: Onde uma empresa pode encontrar e contratar softwares de segurança de outros fornecedores, com cobrança na fatura da AWS?
- AWS re:Post :: É a comunidade de perguntas e respostas.
+ AWS Marketplace :: É o catálogo de software de terceiros para uso na AWS.
- AWS Trusted Advisor :: Recomenda melhorias na conta do cliente.
- AWS Knowledge Center :: Reúne respostas a dúvidas frequentes.
E: O Marketplace inclui firewalls, antivírus e ferramentas de monitoramento, com modelos de preço variados.

@ 3.1 | medium | AWSCloudFormation/latest/UserGuide/Welcome.html
Q: Uma empresa precisa criar o mesmo conjunto de recursos em homologação, em produção e em outra Região, sem diferenças entre os ambientes. Qual abordagem é a mais eficiente?
- Criar os recursos pelo console com base em um manual :: É lento e sujeito a diferenças a cada repetição.
- Pedir a criação dos recursos por um caso no AWS Support :: O suporte orienta, mas não cria ambientes para o cliente.
+ Descrever os recursos em um template do AWS CloudFormation :: O mesmo modelo cria ambientes iguais quantas vezes for preciso.
- Registrar a configuração atual dos recursos com o AWS Config :: Registra e avalia configurações, sem criar ambientes.
E: É infraestrutura como código. O modelo pode ser versionado e revisado como qualquer arquivo de código.

@ 3.1 | easy | cli/latest/userguide/cli-chap-welcome.html
Q: Uma administradora quer automatizar tarefas repetitivas da AWS com scripts executados no terminal. Qual ferramenta ela deve usar?
- AWS Management Console :: É a interface web, voltada a ações manuais.
- AWS Health Dashboard :: Informa eventos dos serviços da AWS.
- AWS Pricing Calculator :: Estima custos de uma solução.
+ AWS Command Line Interface (AWS CLI) :: Executa ações da AWS por comandos que podem ser usados em scripts.
E: Quando a própria aplicação precisa chamar a AWS, a opção indicada é um SDK.

@ 3.1 | medium | directconnect/latest/UserGuide/Welcome.html
Q: Uma empresa transfere grandes volumes de dados entre o escritório e a AWS todos os dias. Ela precisa de desempenho constante e não quer usar a internet pública. Qual opção atende?
+ AWS Direct Connect :: É uma conexão dedicada entre a rede da empresa e a AWS.
- AWS Site-to-Site VPN :: É criptografada, mas passa pela internet, com desempenho variável.
- AWS Client VPN :: Liga computadores individuais à rede, também pela internet.
- Amazon CloudFront :: Entrega conteúdo a usuários com cache em pontos de presença.
E: O Direct Connect leva mais tempo para ser instalado. Uma VPN pode servir de reserva ou de solução rápida.

@ 3.2 | easy | AWSEC2/latest/UserGuide/using-regions-availability-zones.html
Q: Qual afirmação descreve corretamente a relação entre Regiões e zonas de disponibilidade?
- Cada zona de disponibilidade contém várias Regiões :: A relação é inversa.
- Regiões e zonas são dois nomes para o mesmo data center :: São conceitos diferentes, e uma zona pode ter mais de um data center.
+ Cada Região contém várias zonas de disponibilidade isoladas entre si :: As zonas têm energia e rede próprias, com ligação rápida entre elas.
- Cada zona de disponibilidade fica em um continente diferente :: As zonas de uma Região ficam na mesma área geográfica.
E: Zonas diferentes não compartilham pontos únicos de falha, o que permite criar sistemas altamente disponíveis.

@ 3.2 | medium | whitepapers/latest/aws-overview/global-infrastructure.html
Q: Uma empresa vai escolher uma Região para um novo sistema. Quais fatores deve considerar? Selecione DUAS respostas.
- O idioma em que o console será usado pela equipe :: O idioma do console não depende da Região.
+ A distância até os usuários do sistema :: Quanto mais perto, menor tende a ser a latência.
- A quantidade de usuários do IAM existentes na conta :: O IAM é global.
- A senha definida para o usuário root da conta :: Não tem relação com a Região.
+ As leis sobre o local em que os dados podem ficar :: Exigências legais podem limitar as Regiões possíveis.
E: Também contam os serviços disponíveis e o preço, que variam entre Regiões. Exigência legal deve ser avaliada primeiro.

@ 3.2 | medium | outposts/latest/userguide/what-is-outposts.html
Q: Um hospital precisa processar dados dentro do próprio prédio por causa da latência, mas quer usar os mesmos serviços, APIs e ferramentas da AWS. Qual opção atende?
- AWS Wavelength :: Leva recursos para dentro de redes 5G de operadoras.
- Amazon Lightsail :: Oferece servidores simples nas Regiões da AWS.
- AWS Local Zones :: Aproximam recursos de grandes cidades, em instalações da AWS.
+ AWS Outposts :: Instala infraestrutura da AWS no local do cliente.
E: O Outposts é uma solução híbrida: o equipamento fica com o cliente, e a AWS cuida da manutenção dele.

@ 3.3 | medium | AWSEC2/latest/UserGuide/instance-types.html
Q: Uma aplicação faz modelagem científica e depende muito do processador, com pouco uso de memória e disco. Qual família de instâncias Amazon EC2 é a mais adequada?
- Otimizada para memória :: Atende grandes conjuntos de dados na memória.
+ Otimizada para computação :: Oferece mais desempenho de processador.
- Otimizada para armazenamento :: Atende muita leitura e gravação em discos locais.
- Uso geral :: Equilibra recursos, sem foco no processador.
E: Procure no enunciado o recurso que limita o trabalho: CPU, memória, disco ou GPU.

@ 3.3 | medium | lambda/latest/dg/welcome.html
Q: Uma empresa quer redimensionar imagens sempre que um arquivo for enviado ao Amazon S3. O processamento leva segundos, e a equipe não quer administrar servidores. Qual serviço é o mais adequado?
- Amazon EC2 com uma instância sempre ligada :: Exige administrar o servidor e cobra enquanto ele estiver ligado.
- Amazon Lightsail com um plano mensal :: Também é um servidor, com preço fixo mesmo sem uso.
+ AWS Lambda acionado pelo evento do bucket :: Executa o código sob demanda e cobra por requisição e duração.
- AWS Outposts com instâncias locais :: Leva hardware ao data center do cliente.
E: Tarefas curtas iniciadas por eventos são o uso típico do AWS Lambda.

@ 3.3 | medium | AmazonECS/latest/developerguide/AWS_Fargate.html
Q: Uma equipe quer executar contêineres com o Amazon ECS sem escolher, corrigir ou dimensionar servidores. Qual opção deve usar?
+ AWS Fargate :: Fornece a computação para os contêineres sem expor servidores.
- Instâncias Amazon EC2 :: A equipe teria de administrar as instâncias.
- Amazon ECR :: Guarda imagens de contêiner, sem executá-las.
- AWS Batch :: Organiza trabalhos em lote e não substitui o modo de execução do serviço.
E: O ECS orquestra os contêineres, e o Fargate é onde eles executam. O Fargate também funciona com o Amazon EKS.

@ 3.3 | medium | autoscaling/ec2/userguide/what-is-amazon-ec2-auto-scaling.html
Q: Um site em instâncias Amazon EC2 fica lento nos horários de pico. A empresa quer acrescentar instâncias automaticamente e dividir o tráfego entre elas. Quais recursos deve combinar? Selecione DUAS respostas.
- Amazon Machine Image (AMI) :: É o modelo para criar instâncias; sozinho, não ajusta a quantidade nem divide o tráfego.
+ Elastic Load Balancing :: Distribui as requisições entre as instâncias saudáveis.
- AWS CloudTrail :: Registra ações feitas na conta.
- AWS Direct Connect :: Liga a rede da empresa à AWS.
+ Amazon EC2 Auto Scaling :: Ajusta a quantidade de instâncias conforme a demanda.
E: Os dois recursos se completam: um muda a quantidade, e o outro espalha o tráfego. Em várias zonas, também aumentam a disponibilidade.

@ 3.4 | medium | amazondynamodb/latest/developerguide/Introduction.html
Q: Um aplicativo de jogos precisa guardar perfis acessados por ID, com resposta em milissegundos para milhões de usuários e sem administrar servidores. Qual banco de dados é o mais adequado?
- Amazon Redshift :: É um data warehouse para análises, não para acesso rápido por ID.
- Amazon RDS for PostgreSQL :: É relacional e exige escolher e dimensionar instâncias.
- Amazon Neptune :: É um banco de grafos, voltado a relações.
+ Amazon DynamoDB :: É NoSQL de chave e valor, serverless e de baixa latência.
E: Acesso por chave, grande escala e ausência de servidores apontam para o DynamoDB.

@ 3.4 | medium | AmazonRDS/latest/UserGuide/Concepts.MultiAZ.html
Q: Uma empresa usa Amazon RDS e quer que o banco continue disponível, com troca automática, se a zona de disponibilidade principal falhar. O que deve configurar?
- Uma réplica de leitura para os relatórios :: Seu foco é o desempenho das consultas, não a troca automática por falha.
+ Uma implantação Multi-AZ :: Mantém uma cópia em outra zona e faz a troca automática.
- Um snapshot manual por semana :: Permite restaurar dados, mas exige ação e tempo.
- Um cache com Amazon ElastiCache :: Reduz a carga de leitura, sem manter o banco no ar.
E: Multi-AZ é para disponibilidade, e réplica de leitura é para desempenho. As duas podem ser usadas juntas.

@ 3.4 | medium | AmazonElastiCache/latest/dg/WhatIs.html
Q: As mesmas consultas são feitas ao banco milhares de vezes por minuto, e a resposta está lenta. A empresa quer guardar os resultados em memória. Qual serviço deve usar?
- Amazon Athena :: Consulta arquivos no Amazon S3 com SQL.
- AWS Database Migration Service :: Migra dados entre bancos.
+ Amazon ElastiCache :: Oferece cache em memória e alivia o banco.
- Amazon DocumentDB :: É um banco de documentos compatível com MongoDB.
E: O cache responde às leituras repetidas em menos de um milissegundo e reduz o trabalho do banco principal.

@ 3.5 | medium | vpc/latest/userguide/vpc-nat-gateway.html
Q: Servidores em uma subnet privada precisam baixar atualizações da internet, mas não podem receber conexões iniciadas de fora. Qual recurso atende?
+ NAT gateway :: Permite a saída para a internet e impede conexões iniciadas de fora.
- Internet gateway :: Permite tráfego nos dois sentidos para recursos com IP público.
- VPC peering :: Liga duas VPCs, sem oferecer acesso à internet.
- Amazon Route 53 :: Resolve nomes de domínio.
E: O NAT gateway público fica em uma subnet pública, e a tabela de rotas da subnet privada aponta para ele.

@ 3.5 | medium | vpc/latest/userguide/infrastructure-security.html
Q: Qual é a diferença entre um security group e uma network ACL?
- O security group protege a conta toda, e a network ACL protege um usuário :: Os dois atuam na rede da VPC.
- O security group aceita regras de negação, e a network ACL só aceita permissão :: É o contrário.
- O security group é cobrado por hora, e a network ACL é cobrada por regra :: Nenhum dos dois tem custo próprio.
+ O security group atua no recurso e é stateful; a network ACL atua na subnet e é stateless :: Na network ACL, entrada e saída precisam de regras próprias.
E: Stateful significa que a resposta a um tráfego permitido é liberada automaticamente.

@ 3.5 | medium | AmazonCloudFront/latest/DeveloperGuide/Introduction.html
Q: Usuários de vários continentes reclamam da demora ao carregar vídeos e imagens de um site hospedado em uma única Região. Qual serviço melhora a experiência guardando cópias perto deles?
- AWS Transit Gateway :: Liga VPCs e redes locais em um ponto central.
+ Amazon CloudFront :: É a CDN da AWS, com cache em pontos de presença.
- AWS Direct Connect :: Liga a rede de uma empresa à AWS.
- AWS Global Accelerator :: Melhora o caminho da rede, mas não guarda conteúdo em cache.
E: A palavra que decide é cache. O Global Accelerator seria indicado para tráfego TCP ou UDP com IPs fixos.

@ 3.6 | medium | AmazonS3/latest/userguide/storage-class-intro.html
Q: Uma empresa precisa guardar registros por sete anos. Eles quase nunca serão lidos, e uma espera de horas é aceitável. Qual classe do Amazon S3 tem o menor custo de armazenamento?
- S3 Standard :: Atende acesso frequente, com preço de armazenamento maior.
- S3 Standard-IA :: Atende acesso raro com leitura imediata, a um preço maior que o de arquivo.
+ S3 Glacier Deep Archive :: É a classe mais barata para guarda longa, com recuperação em horas.
- S3 Glacier Instant Retrieval :: Permite leitura em milissegundos, por um preço de armazenamento maior.
E: Quanto mais espera a empresa aceita na recuperação, menor tende a ser o custo de armazenamento.

@ 3.6 | medium | efs/latest/ug/whatisefs.html
Q: Várias instâncias Linux em zonas de disponibilidade diferentes precisam ler e gravar os mesmos arquivos ao mesmo tempo. Qual serviço de armazenamento é o mais adequado?
- Amazon EBS :: O volume fica em uma única zona e funciona como disco de instância.
- Instance store :: É um disco temporário de uma única instância.
- Amazon S3 Glacier Flexible Retrieval :: É arquivo de longo prazo, com espera na recuperação.
+ Amazon EFS :: É um sistema de arquivos compartilhado que atende várias instâncias e zonas.
E: O Amazon EFS cresce e diminui conforme os arquivos. Para compartilhamentos do Windows, a opção é o Amazon FSx for Windows File Server.

@ 3.6 | medium | aws-backup/latest/devguide/whatisbackup.html
Q: Uma empresa usa Amazon EBS, Amazon RDS e Amazon EFS e quer definir a frequência e a retenção dos backups em um único lugar. Qual serviço deve usar?
+ AWS Backup :: Centraliza e automatiza backups de vários serviços.
- AWS Storage Gateway :: Liga sistemas locais ao armazenamento da AWS.
- Amazon S3 Lifecycle :: Move ou apaga objetos do S3, sem tratar dos outros serviços.
- AWS Elastic Disaster Recovery :: Replica servidores para recuperação rápida, sem ser uma central de backups.
E: Os planos do AWS Backup definem agenda e retenção. Testar a restauração faz parte de uma boa estratégia.

@ 3.7 | medium | transcribe/latest/dg/what-is.html
Q: Uma central de atendimento quer converter as gravações das chamadas em texto e depois descobrir se o sentimento dos clientes é positivo ou negativo. Quais serviços deve usar? Selecione DUAS respostas.
- Amazon Polly :: Faz o contrário: converte texto em fala.
+ Amazon Transcribe :: Converte fala em texto.
- Amazon Rekognition :: Analisa imagens e vídeos.
+ Amazon Comprehend :: Analisa textos e identifica o sentimento.
- Amazon Translate :: Traduz textos entre idiomas.
E: Os serviços de IA prontos podem ser combinados, sem que a empresa treine modelos próprios.

@ 3.7 | medium | athena/latest/ug/what-is.html
Q: Uma analista quer executar consultas SQL ocasionais em arquivos guardados no Amazon S3, sem carregar os dados em um banco nem criar servidores. Qual serviço deve usar?
- Amazon Redshift :: É um data warehouse, indicado para análises frequentes e complexas.
- Amazon EMR :: Processa grandes volumes com ferramentas como Apache Spark.
+ Amazon Athena :: Consulta os arquivos diretamente no S3 e cobra pelos dados lidos.
- Amazon Kinesis Data Streams :: Coleta fluxos de dados em tempo real.
E: O Athena costuma ser usado com o AWS Glue, que mantém o catálogo dos dados.

@ 3.8 | medium | AWSSimpleQueueService/latest/SQSDeveloperGuide/welcome.html
Q: Um sistema de pedidos perde vendas quando o módulo de estoque fica fora do ar. A empresa quer que os pedidos aguardem até o estoque voltar. Qual serviço ajuda a desacoplar os dois módulos?
- Amazon SES :: Envia e-mails a clientes.
+ Amazon SQS :: Guarda as mensagens em uma fila até que sejam processadas.
- AWS X-Ray :: Acompanha requisições para encontrar lentidão e erros.
- Amazon Connect :: Oferece uma central de atendimento na nuvem.
E: Filas permitem que cada parte trabalhe no próprio ritmo. Para enviar a mesma mensagem a vários destinos, use o Amazon SNS.

@ 4.1 | medium | AWSEC2/latest/UserGuide/using-spot-instances.html
Q: Uma empresa processa dados à noite em tarefas que podem ser interrompidas e retomadas. Ela quer o menor preço possível de computação. Qual opção deve escolher?
- Instâncias sob demanda :: São flexíveis, mas têm preço maior.
- Dedicated Hosts :: Oferecem um servidor físico dedicado, com custo maior.
- Instâncias reservadas por três anos :: Dão desconto para uso constante, com compromisso longo.
+ Instâncias spot :: Usam capacidade ociosa com até 90% de desconto e podem ser interrompidas.
E: A tolerância à interrupção é o que define a escolha. A AWS avisa dois minutos antes de retomar a instância.

@ 4.1 | medium | savingsplans/latest/userguide/what-is-savings-plans.html
Q: Uma empresa tem uso constante de Amazon EC2, AWS Fargate e AWS Lambda e quer um desconto que continue valendo se mudar de Região ou de tipo de instância. O que deve contratar?
+ Compute Savings Plans :: Aplica desconto aos três serviços em troca de um gasto por hora por 1 ou 3 anos.
- EC2 Instance Savings Plans :: Vale para uma família de instâncias em uma Região.
- Instâncias reservadas Standard :: Valem para instâncias EC2 e não cobrem Fargate nem Lambda.
- On-Demand Capacity Reservations :: Garantem capacidade em uma zona, sem desconto próprio.
E: O desconto do EC2 Instance Savings Plans pode ser maior, mas com menos flexibilidade.

@ 4.1 | medium | cur/latest/userguide/cur-data-transfers-charges.html
Q: Em geral, qual transferência de dados NÃO gera cobrança de transferência na AWS?
- Dados enviados do Amazon EC2 para outra Região :: A transferência entre Regiões é cobrada.
- Dados enviados da AWS para usuários na internet, em qualquer volume :: A saída é cobrada após a faixa gratuita mensal.
+ Dados enviados da internet para o Amazon S3 :: A entrada de dados da internet costuma ser gratuita.
- Dados copiados entre buckets de Regiões diferentes :: É uma transferência entre Regiões.
E: Regra prática: entrar costuma ser gratuito, e sair custa. Requisições e armazenamento têm preços próprios.

@ 4.2 | easy | cost-management/latest/userguide/budgets-managing-costs.html
Q: Um gestor quer receber um e-mail quando o gasto previsto para o mês ultrapassar um valor definido. Qual ferramenta deve usar?
- AWS Pricing Calculator :: Estima o custo de uma solução antes de criá-la.
+ AWS Budgets :: Compara o gasto real ou previsto com o limite e envia alertas.
- AWS Cost and Usage Report :: Entrega dados detalhados de cobrança, sem ser uma ferramenta de alerta.
- AWS Compute Optimizer :: Recomenda tamanhos de recursos.
E: O orçamento avisa. Para reagir automaticamente, é preciso configurar uma ação do AWS Budgets.

@ 4.2 | medium | cost-management/latest/userguide/ce-what-is.html
Q: Uma empresa quer ver em gráficos como os custos evoluíram nos últimos meses, separados por serviço, e obter uma previsão. Qual ferramenta atende?
- AWS Artifact :: Fornece documentos de conformidade.
- AWS Pricing Calculator :: Estima custos de recursos ainda não criados.
- AWS Health Dashboard :: Mostra eventos que afetam os serviços da AWS.
+ AWS Cost Explorer :: Analisa custos e uso passados e faz previsões.
E: Para separar os custos por projeto ou equipe, ative também as tags de alocação de custos.

@ 4.2 | medium | awsaccountbilling/latest/aboutv2/consolidated-billing.html
Q: Uma empresa tem dez contas AWS no AWS Organizations. Quais são benefícios da fatura consolidada? Selecione DUAS respostas.
+ O uso das contas é somado e pode alcançar descontos por volume. :: As contas são tratadas em conjunto nas faixas de preço.
- Os recursos de uma conta ficam acessíveis para todas as outras. :: O acesso continua dependendo de permissões.
- O plano Enterprise Support passa a ser gratuito para todas as contas. :: Planos de suporte pagos continuam sendo cobrados.
+ A empresa recebe uma única fatura para todas as contas. :: O pagamento é centralizado, com os custos de cada conta visíveis.
- Os gastos acima do orçamento são bloqueados automaticamente. :: A fatura consolidada não limita gastos.
E: O recurso não tem custo adicional. Descontos de Savings Plans e reservas também podem ser compartilhados entre as contas.

@ 4.3 | medium | awssupport/latest/user/aws-support-plans.html
Q: Uma empresa com sistemas críticos quer um gerente técnico de contas (TAM) designado para orientá-la de forma proativa. Qual plano do AWS Support inclui esse benefício?
- Basic :: Cobre dúvidas de conta e cobrança e recursos gratuitos.
- Developer :: Era voltado a testes e desenvolvimento, sem TAM.
+ Enterprise :: Inclui um TAM designado.
- Business Support+ :: Oferece atendimento técnico 24 horas, sem TAM.
E: O plano acima dele, Unified Operations, também inclui TAM. Quanto mais crítico o sistema, menor o tempo de resposta necessário.

@ 4.3 | easy | awssupport/latest/user/trusted-advisor.html
Q: Qual ferramenta analisa a conta e recomenda melhorias em custos, segurança, tolerância a falhas e limites de serviço?
+ AWS Trusted Advisor :: Compara a conta com boas práticas em várias categorias.
- AWS CloudTrail :: Registra as ações feitas na conta.
- AWS re:Post :: É a comunidade de perguntas e respostas.
- AWS Professional Services :: É a equipe da AWS que apoia projetos.
E: O suporte Basic traz um conjunto reduzido de verificações. A lista completa depende de um plano pago que a inclua.
