# 04. Migração para a nuvem e AWS CAF

## Mapa da aula
Migrar é levar sistemas do data center para a nuvem. A prova cobra:
• as perspectivas do AWS Cloud Adoption Framework (AWS CAF);
• os benefícios de adotar a nuvem com esse método;
• as sete estratégias de migração, os "7 Rs";
• os serviços que ajudam na mudança.

## O que é o AWS CAF
O AWS Cloud Adoption Framework é um guia para a empresa se preparar para a nuvem. Ele mostra que migrar envolve pessoas e processos, além da tecnologia.

O CAF aponta lacunas e ajuda a montar um plano de ação. Os resultados de negócio esperados são:
• reduzir o risco do negócio;
• melhorar o desempenho ambiental, social e de governança (ESG);
• aumentar a receita;
• aumentar a eficiência operacional.

## As seis perspectivas do CAF
Três são voltadas ao negócio:
• Negócios: garante que o investimento em nuvem gere resultado. Público: diretoria, finanças.
• Pessoas: cuida de cultura, treinamento e mudança organizacional. Público: RH e lideranças.
• Governança: organiza projetos, riscos e custos. Público: gestão de projetos e de riscos.

Três são técnicas:
• Plataforma: constrói a base de nuvem e moderniza sistemas. Público: arquitetos e engenheiros.
• Segurança: protege dados e sistemas. Público: equipe de segurança.
• Operações: mantém os serviços funcionando no nível combinado. Público: infraestrutura e suporte.

Dica: se a questão fala em treinar a equipe, é Pessoas. Se fala em controlar riscos e orçamento de projetos, é Governança.

## As fases da transformação
O CAF propõe quatro fases, que se repetem:
1. Visualizar (Envision): mostrar como a nuvem ajuda o negócio.
2. Alinhar (Align): encontrar lacunas entre as seis perspectivas e criar um plano.
3. Lançar (Launch): colocar pilotos em produção e medir o valor.
4. Escalar (Scale): expandir o que deu certo.

## Os 7 Rs da migração
• Retirar (retire): desligar o que ninguém usa.
• Reter (retain): manter onde está, por enquanto.
• Realocar (relocate): mover a infraestrutura virtualizada para a nuvem sem mudar a operação nem comprar hardware.
• Re-hospedar (rehost): mover sem alterações, o "lift and shift".
• Replataformar (replatform): mover com pequenos ajustes, como trocar um banco próprio pelo Amazon RDS.
• Recomprar (repurchase): trocar por outro produto, em geral um SaaS.
• Refatorar (refactor): redesenhar o sistema para aproveitar a nuvem, por exemplo com microsserviços.

Em geral, re-hospedar é o caminho mais rápido, e refatorar exige mais esforço e pode trazer mais ganho.

## Serviços para migrar servidores
• Migration Evaluator: analisa o ambiente atual e estima o custo na AWS. Ajuda a montar o caso de negócio.
• AWS Application Discovery Service: coleta dados dos servidores locais e suas dependências.
• AWS Application Migration Service (MGN): copia servidores para a AWS e faz a virada com pouca parada. É o serviço do rehost.
• AWS Migration Hub: mostra em um só lugar o andamento das migrações.

A AWS anunciou o encerramento do Migration Hub e do Application Discovery Service em 2027, com o AWS Transform como caminho. Enquanto constarem no guia da CLF-C02, eles podem aparecer na prova.

## Serviços para migrar bancos de dados
• AWS Database Migration Service (AWS DMS): copia os dados para a AWS com o banco de origem em funcionamento.
• AWS Schema Conversion Tool (AWS SCT): converte o esquema quando os bancos são de tipos diferentes, como de Oracle para Aurora PostgreSQL.

Migração homogênea: mesmo tipo de banco, como MySQL para MySQL. O DMS basta.
Migração heterogênea: tipos diferentes. Converta o esquema e use o DMS para os dados.

## Transferir muitos dados
Pela internet, enviar centenas de terabytes pode levar semanas. As opções são:
• usar uma conexão dedicada, o AWS Direct Connect;
• usar dispositivos físicos da família AWS Snow, em que os dados viajam em um equipamento.

A disponibilidade dos dispositivos Snow para novos clientes foi reduzida. Para a prova, guarde a ideia: grande volume com rede lenta combina com transferência física.

## Questões
Q: Uma empresa quer mover seus servidores para a AWS rapidamente, sem alterar as aplicações. Qual estratégia de migração ela deve usar?
- Refatorar
+ Re-hospedar
- Recomprar
- Retirar
E: Re-hospedar, ou lift and shift, move o sistema como está. Refatorar exige redesenho.
Q: Uma empresa troca seu sistema de RH instalado localmente por um produto SaaS. Qual estratégia é essa?
- Reter
- Replataformar
- Realocar
+ Recomprar
E: Recomprar é substituir o sistema por outro produto, em geral por assinatura.
Q: Qual perspectiva do AWS CAF trata de treinamento, cultura e mudança organizacional?
+ Pessoas
- Plataforma
- Governança
- Operações
E: A perspectiva Pessoas prepara a equipe para trabalhar com a nuvem. Governança trata de projetos, riscos e custos.
Q: Uma equipe move um banco MySQL de um servidor próprio para o Amazon RDS, sem redesenhar a aplicação. Qual estratégia descreve essa mudança?
- Refatorar
- Retirar
+ Replataformar
- Reter
E: Há um pequeno ajuste para usar um serviço gerenciado, sem mudar a arquitetura central.
Q: Qual serviço copia dados de um banco para a AWS enquanto o banco de origem continua em uso?
- AWS Snowball Edge
+ AWS Database Migration Service
- AWS Backup
- Amazon Athena
E: O AWS DMS replica os dados e reduz a parada. Para converter o esquema entre bancos diferentes, use também o AWS SCT.
Q: Uma empresa vai migrar de Oracle para Aurora PostgreSQL e precisa converter o esquema do banco. Qual ferramenta ajuda nessa conversão?
- AWS Migration Hub
- AWS Application Migration Service
- Migration Evaluator
+ AWS Schema Conversion Tool
E: O AWS SCT converte esquemas e código de banco em migrações entre tipos diferentes.
Q: Ao planejar a migração, uma empresa descobre 40 sistemas que ninguém mais usa. Qual estratégia é a mais adequada para eles?
+ Retirar
- Reter
- Re-hospedar
- Refatorar
E: Retirar é desligar o que não tem uso, reduzindo custo e trabalho. Reter serve para o que ainda é necessário no local.
Q: Qual serviço é indicado para re-hospedar servidores na AWS com pouca interrupção?
- AWS CodePipeline
- AWS Artifact
+ AWS Application Migration Service
- Amazon AppStream 2.0
E: O Application Migration Service replica os servidores e faz a virada quando a empresa decide.
Q: Qual resultado de negócio o AWS CAF ajuda a alcançar?
- Garantia de 100% de disponibilidade
+ Redução do risco do negócio
- Eliminação da equipe de TI
- Isenção de auditorias
E: O CAF cita redução de risco, melhor desempenho ESG, aumento de receita e maior eficiência operacional.
Q: Uma diretora quer estimar quanto custaria executar na AWS os servidores atuais para montar o caso de negócio. Qual recurso ajuda?
- AWS Config
- Amazon Inspector
- AWS Schema Conversion Tool
+ Migration Evaluator
E: O Migration Evaluator analisa o ambiente atual e projeta custos na AWS.

## Flashcards
F: O que é o AWS CAF?
V: Um guia para preparar a empresa para a nuvem, com seis perspectivas de negócio e técnicas.
F: Quais são as seis perspectivas do CAF?
V: Negócios, Pessoas, Governança, Plataforma, Segurança e Operações.
F: Quais resultados de negócio o CAF busca?
V: Menos risco, melhor desempenho ESG, mais receita e mais eficiência operacional.
F: O que é re-hospedar (rehost)?
V: Mover o sistema sem alterações. Também chamado de lift and shift.
F: O que é replataformar (replatform)?
V: Mover com pequenos ajustes, como passar o banco para o Amazon RDS.
F: O que é refatorar (refactor)?
V: Redesenhar o sistema para aproveitar recursos da nuvem.
F: Qual é a diferença entre retirar e reter?
V: Retirar é desligar o que não é usado. Reter é manter onde está por enquanto.
F: O que faz o AWS DMS?
V: Migra dados de bancos com a origem em funcionamento.
F: O que faz o AWS SCT?
V: Converte o esquema entre bancos de tipos diferentes.
F: Qual serviço faz o rehost de servidores?
V: AWS Application Migration Service (MGN).
