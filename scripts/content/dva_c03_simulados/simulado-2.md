# DVA-C03 — Simulado 2

@ 1.1.1 | medium | sns/latest/dg/sns-sqs-as-subscriber.html
Q: Quando um pedido é confirmado, os serviços de estoque, fidelidade e e-mail precisam receber a mesma mensagem. Cada um processa em uma velocidade diferente, e a indisponibilidade de um não pode afetar os demais nem causar perda de mensagens. Qual arquitetura atende aos requisitos?
- Uma fila SQS padrão lida pelos três serviços ao mesmo tempo, com visibility timeout longo. :: Os serviços disputariam as mensagens, e cada mensagem seria tratada por apenas um deles.
+ Um tópico do SNS com uma fila SQS inscrita para cada serviço. :: O tópico entrega uma cópia a cada fila, e cada serviço consome no próprio ritmo.
- Um tópico do SNS com os três serviços inscritos por HTTP. :: Se um serviço ficar fora por muito tempo, as tentativas se esgotam e a mensagem se perde.
- Um stream do Kinesis com um shard dedicado a cada serviço. :: O shard é escolhido pela chave de partição; não é uma cópia por consumidor.
E: O padrão fan-out com SNS e SQS une distribuição e durabilidade. A policy de cada fila precisa permitir sqs:SendMessage ao tópico, e filtros de assinatura podem limitar o que cada serviço recebe.

@ 1.1.2 | hard | eventbridge/latest/userguide/eb-what-is.html
Q: Uma empresa tem dez microsserviços que hoje se chamam por HTTP. A cada integração nova, o serviço de origem precisa ser alterado para conhecer o destino. A equipe quer que as origens apenas anunciem o que aconteceu, com roteamento por conteúdo e possibilidade de reprocessar eventos passados. Qual serviço deve ser o centro da integração?
- Amazon SQS, com uma fila por par de serviços. :: A origem continuaria precisando saber em qual fila escrever para cada destino.
- AWS Step Functions, com um workflow que chama os dez serviços na ordem definida pela equipe. :: A orquestração centraliza a sequência, e cada integração nova altera o workflow.
- Application Load Balancer, com regras por caminho para cada serviço. :: Mantém chamadas síncronas e acopladas à disponibilidade do destino.
+ Amazon EventBridge, com um barramento de eventos, regras por padrão e um archive. :: Origens publicam eventos sem conhecer destinos, e o archive permite reenviá-los.
E: Coreografia com eventos inverte a dependência: quem consome cria a regra. O archive e o replay do EventBridge reenviam eventos de um período, útil depois de corrigir um consumidor.

@ 1.1.3 | hard | powertools/typescript/latest/features/idempotency/
Q: Uma função Lambda cobra o cartão do cliente ao receber uma mensagem de uma fila SQS padrão. Alguns clientes foram cobrados duas vezes, embora a mensagem tenha sido enviada uma única vez. A equipe precisa evitar cobranças repetidas mesmo com reentregas. Qual é a solução mais robusta?
- Aumentar o período de retenção das mensagens da fila. :: A retenção define por quanto tempo a mensagem fica guardada, não quantas vezes é entregue.
- Reduzir o tamanho do lote do event source mapping para uma mensagem. :: Diminui o efeito de falhas no lote, mas uma mensagem ainda pode ser entregue mais de uma vez.
+ Registrar uma chave de idempotência no DynamoDB com escrita condicional antes de cobrar e devolver o resultado salvo nas repetições. :: A segunda entrega encontra o registro e não repete a cobrança.
- Guardar os identificadores já processados em uma variável global da função e ignorar as mensagens cujo identificador já esteja na lista. :: Cada ambiente de execução tem a própria memória, que ainda é descartada sem aviso.
E: Filas padrão entregam ao menos uma vez. O consumidor precisa ser idempotente: a chave deve vir do negócio, como o ID do pedido. O Powertools for AWS Lambda traz esse mecanismo pronto, com expiração por TTL.

@ 1.1.4 | medium | apigateway/latest/developerguide/api-gateway-request-throttling.html
Q: Uma empresa vende o acesso a uma API REST em dois níveis. O plano básico permite 1.000 requisições por dia, e o plano pro, 50.000, com taxas por segundo diferentes. Como aplicar esses limites no API Gateway com o MENOR esforço?
+ Criar dois usage plans com cota e throttling próprios e associar a chave de API de cada cliente ao plano contratado. :: O usage plan aplica cota e taxa por chave de API de forma nativa.
- Criar dois stages com limites diferentes e entregar a cada cliente a URL do seu plano. :: O limite do stage é somado entre todos os clientes, e não vale por cliente nem por dia.
- Contar as requisições em uma tabela do DynamoDB por meio de um Lambda authorizer que negue o acesso ao passar da cota diária. :: Funciona, mas exige código, custo por chamada e controle de concorrência na contagem.
- Criar uma regra baseada em taxa no AWS WAF para cada endereço IP. :: Limita por IP em janelas curtas, sem relação com o plano nem com a cota diária.
E: Usage plans juntam throttling (taxa e burst) e cota (dia, semana ou mês). A chave de API identifica o cliente para esse controle, mas não substitui a autenticação.

@ 1.1.5 | medium | AmazonS3/latest/userguide/mpuoverview.html
Q: Uma aplicação em Node.js envia vídeos de até 20 GB ao Amazon S3. Conexões instáveis interrompem os envios, que recomeçam do zero. Qual abordagem torna o envio confiável com pouco código?
- Usar PutObject com o timeout do client aumentado para uma hora. :: Um único PUT aceita no máximo 5 GB e recomeça por inteiro em caso de falha.
- Comprimir os vídeos e enviá-los com PutObject em paralelo pelo mesmo client. :: Vídeos quase não comprimem, e o limite de 5 GB por PUT continua valendo.
+ Usar a classe Upload de @aws-sdk/lib-storage, que faz multipart upload. :: O arquivo é enviado em partes, em paralelo, e só a parte que falhou é repetida.
- Gravar os vídeos no Amazon EBS e copiar o volume para o S3. :: Volumes do EBS não são copiados para um bucket como objetos comuns.
E: Multipart upload é recomendado a partir de 100 MB e obrigatório acima de 5 GB. Uma regra de lifecycle que aborte uploads incompletos evita pagar por partes esquecidas.

@ 1.1.6 | medium | firehose/latest/dev/what-is-this-service.html
Q: Uma aplicação gera eventos de navegação continuamente. A equipe quer gravá-los no Amazon S3 em formato Parquet, com alguns minutos de atraso aceitável, sem administrar servidores nem escrever consumidores. Qual serviço atende diretamente?
- Amazon Kinesis Data Streams, com retenção de 365 dias. :: Armazena o stream, mas exige um consumidor para converter e gravar no S3.
- Amazon SQS, com uma função Lambda que grave um arquivo por mensagem no bucket de destino. :: Exige código e geraria milhões de arquivos pequenos.
- AWS Step Functions, com um workflow Express por evento. :: Orquestra etapas; não agrupa nem converte grandes volumes de eventos.
+ Amazon Data Firehose, com conversão de formato habilitada e destino no S3. :: O serviço agrupa por tamanho ou tempo, converte para Parquet e entrega no destino.
E: Data Streams serve a consumidores próprios, com baixa latência e releitura. O Data Firehose é entrega gerenciada para S3, Redshift, OpenSearch e outros, com buffer, transformação opcional por Lambda e conversão com o AWS Glue Data Catalog.

@ 1.1.7 | medium | amazondynamodb/latest/developerguide/Programming.LowLevelAPI.html
Q: Uma função Lambda em TypeScript recebe eventos do DynamoDB Streams. O desenvolvedor lê record.dynamodb.NewImage.total e obtém um objeto com a propriedade N em vez de um número. Qual é a maneira mais adequada de obter o item como objeto JavaScript comum?
- Aplicar JSON.parse em NewImage antes de ler os atributos. :: NewImage já é um objeto; a diferença está na representação dos tipos do DynamoDB.
+ Aplicar a função unmarshall de @aws-sdk/util-dynamodb em NewImage. :: Ela converte os descritores de tipo, como N e S, em valores nativos.
- Ler o item outra vez na tabela com o DynamoDBDocumentClient. :: Gasta uma leitura e pode trazer uma versão mais nova que a do evento.
- Mudar o StreamViewType da tabela para KEYS_ONLY. :: O evento traria apenas as chaves, sem o atributo desejado.
E: O DynamoDB representa valores com descritores de tipo. O DocumentClient converte sozinho nas chamadas à tabela, mas os eventos do stream chegam no formato bruto e precisam de unmarshall.

@ 1.1.8 | hard | AWSSimpleQueueService/latest/SQSDeveloperGuide/FIFO-queues-understanding-logic.html
Q: Um banco processa movimentações por uma fila SQS FIFO consumida por uma função Lambda. As movimentações de uma mesma conta devem seguir a ordem, mas contas diferentes podem ser processadas ao mesmo tempo. Hoje, tudo é processado em sequência e a fila atrasa. Qual é a causa mais provável?
- A fila não está com a deduplicação por conteúdo habilitada. :: A deduplicação evita repetidas e não define o paralelismo.
- O event source mapping está com tamanho de lote maior que 1. :: Lotes maiores aumentam a vazão; não obrigam o processamento em sequência.
- A função não tem provisioned concurrency suficiente. :: Isso afetaria o tempo de início, e não a quantidade de grupos processados em paralelo.
+ Todas as mensagens usam o mesmo MessageGroupId. :: A ordem vale dentro do grupo, então um único grupo impede o paralelismo.
E: Em filas FIFO, o paralelismo é igual ao número de grupos ativos. Usar o número da conta como MessageGroupId mantém a ordem por conta e permite que contas diferentes avancem ao mesmo tempo.

@ 1.1.9 | medium | https://kiro.dev/docs/specs/
Q: Uma desenvolvedora vai construir com o Kiro uma funcionalidade grande, com várias regras de negócio. Em tentativas anteriores, um pedido único em linguagem livre gerou código que não cobria todos os casos. Qual abordagem melhora o resultado e deixa a decisão registrada?
+ Criar uma spec e revisar os requisitos e o design antes de executar as tarefas geradas. :: O fluxo separa o que construir, como construir e a lista de tarefas, com revisão em cada etapa.
- Repetir o mesmo pedido até que o código gerado cubra todos os casos. :: Cada tentativa pode variar, e nenhuma decisão fica documentada.
- Colocar todas as regras de negócio da funcionalidade em um hook. :: Hooks reagem a eventos e não organizam requisitos.
- Aceitar o código gerado e pedir ao assistente que confirme se está correto. :: O assistente pode repetir a própria suposição errada; a verificação precisa ser independente.
E: Desenvolvimento orientado por especificação produz requirements.md, design.md e tasks.md, que podem ser versionados e revisados pela equipe. O código continua passando por revisão e testes.

@ 1.1.10 | hard | bedrock/latest/userguide/tool-use.html
Q: Um assistente com a operação Converse do Amazon Bedrock deve consultar o saldo de férias em um sistema interno. O desenvolvedor declarou a ferramenta em toolConfig, e a resposta do modelo veio com stopReason igual a tool_use, sem o saldo. O que o código deve fazer em seguida?
- Chamar Converse de novo com a mesma mensagem até o saldo aparecer. :: O modelo voltaria a pedir a ferramenta, pois ainda não tem o dado.
+ Executar a consulta, acrescentar à conversa um toolResult com o mesmo toolUseId e chamar Converse novamente. :: O modelo pede a ferramenta, a aplicação executa, e o resultado volta em nova mensagem.
- Aumentar maxTokens, porque a resposta foi interrompida pelo limite. :: O limite de tokens seria indicado por outro stopReason, max_tokens.
- Conceder ao modelo uma role do IAM com acesso ao sistema interno e repetir a chamada, para que ele execute a ferramenta sozinho. :: Nesse fluxo, o modelo não executa chamadas; quem precisa de acesso é a aplicação.
E: No uso de ferramentas do lado do cliente, o modelo só devolve o nome e os argumentos. A aplicação deve validar esses argumentos e as permissões do usuário antes de executar, como faria com qualquer entrada externa.

@ 1.2.1 | hard | AmazonRDS/latest/UserGuide/rds-proxy.html
Q: Uma função Lambda acessa um banco Amazon RDS for PostgreSQL. Em picos, centenas de execuções abrem conexões e o banco chega ao limite. A equipe também quer deixar de guardar a senha na função. Qual solução resolve os dois pontos?
- Aumentar a classe da instância do RDS e guardar a senha em uma variável de ambiente criptografada com uma chave própria do KMS. :: Eleva o limite por algum tempo e mantém a senha na configuração da função.
- Criar réplicas de leitura e distribuir as conexões entre elas. :: Não atende escritas, e cada execução continua abrindo uma conexão nova.
+ Colocar o Amazon RDS Proxy entre a função e o banco, com autenticação IAM na conexão com o proxy. :: O proxy reutiliza conexões e busca a credencial do banco no Secrets Manager.
- Abrir e fechar a conexão dentro do handler em toda invocação. :: Aumenta a latência e a quantidade de conexões abertas por segundo.
E: O RDS Proxy mantém um pool compartilhado e melhora a recuperação em failovers. A função precisa estar em uma VPC com acesso ao proxy e ter a permissão rds-db:connect.

@ 1.2.2 | medium | lambda/latest/dg/best-practices.html
Q: Uma função Lambda cria os clients do AWS SDK e lê um arquivo grande de configuração dentro do handler, em toda invocação. A duração média é de 900 ms, sendo 700 ms nessa preparação. Qual mudança reduz a duração das invocações seguintes sem custo adicional?
- Mover a preparação para uma segunda função, invocada de forma síncrona por ela no começo. :: Acrescenta outra invocação e mantém a espera em toda chamada.
- Aumentar o timeout da função para acomodar a preparação. :: O timeout só define o máximo permitido.
- Configurar provisioned concurrency mantendo o código como está. :: O trabalho dentro do handler se repete mesmo em ambientes aquecidos, e há custo.
+ Mover a criação dos clients e a leitura do arquivo para fora do handler. :: O código de inicialização roda uma vez por ambiente e é reaproveitado nas invocações seguintes.
E: Objetos criados no escopo do módulo permanecem enquanto o ambiente existir. Não guarde ali dados de um usuário específico, que poderiam vazar para a próxima invocação.

@ 1.2.3 | hard | lambda/latest/dg/kinesis-on-failure-destination.html
Q: Uma função Lambda processa registros do Kinesis Data Streams. Um registro malformado faz a função falhar, e o processamento daquele shard fica parado, repetindo o mesmo lote até os dados expirarem. A equipe quer isolar o registro ruim e continuar. Quais configurações do event source mapping ajudam? Selecione DUAS respostas.
+ Habilitar BisectBatchOnFunctionError. :: Divide o lote ao meio a cada falha até isolar o registro problemático.
- Aumentar o número de shards do stream. :: O shard com o registro ruim continuaria parado.
- Definir uma dead-letter queue na configuração da função. :: A DLQ da função vale para invocações assíncronas, não para event source mappings.
+ Definir MaximumRetryAttempts e um destino on-failure. :: Limita as repetições e envia os metadados do lote descartado para análise.
- Mudar a StartingPosition para LATEST. :: Só define onde a leitura começa na criação, e pularia registros válidos.
E: Em streams, a ordem é preservada, então uma falha bloqueia o shard. Limitar tentativas ou idade do registro, dividir o lote e usar ReportBatchItemFailures evitam que um registro pare tudo.

@ 1.2.4 | medium | lambda/latest/dg/invocation-eventfiltering.html
Q: Uma função Lambda é acionada por um DynamoDB Stream com milhões de alterações por dia, mas só precisa agir quando o status de um pedido muda para ENVIADO. Ela descarta os outros eventos no início do código. Como reduzir o custo sem mudar a arquitetura?
- Reduzir a memória da função para baratear os eventos descartados. :: Continua pagando milhões de invocações desnecessárias e deixa as úteis mais lentas.
- Adicionar um índice secundário global por status à tabela. :: Índices não mudam os eventos publicados no stream.
+ Definir filter criteria no event source mapping para o valor de status em NewImage. :: A Lambda descarta os registros que não combinam antes de invocar a função.
- Trocar o tipo de visualização do stream para KEYS_ONLY. :: Tiraria o status do evento e obrigaria a ler a tabela.
E: Filtros funcionam para SQS, Kinesis, DynamoDB Streams, Amazon MQ e Kafka. No DynamoDB, o padrão usa o formato com descritores, como dynamodb.NewImage.status.S.

@ 1.3.1 | medium | AmazonS3/latest/userguide/lifecycle-transition-general-considerations.html
Q: Notas fiscais em PDF são consultadas com frequência nos primeiros 30 dias, raramente até completar um ano, e precisam ser guardadas por cinco anos por exigência legal. Nas consultas raras, o arquivo deve abrir na hora. Qual configuração de S3 Lifecycle atende com o menor custo?
- Expirar os objetos após 30 dias e restaurá-los de versões anteriores quando necessário. :: Descumpre a guarda de cinco anos e depende de versionamento.
+ Mudar para S3 Standard-IA após 30 dias, para S3 Glacier Deep Archive após um ano e expirar após cinco anos. :: Mantém acesso imediato no primeiro ano e usa a classe mais barata no restante.
- Mudar para S3 Glacier Flexible Retrieval após 30 dias e expirar após cinco anos, com restauração expressa para as consultas do primeiro ano. :: As consultas raras do primeiro ano levariam de minutos a horas para abrir.
- Manter em S3 Standard por cinco anos e expirar depois. :: Atende ao acesso, mas é a opção de armazenamento mais cara.
E: Standard-IA entrega em milissegundos com armazenamento mais barato e cobrança por recuperação. Deep Archive exige restauração em horas, aceitável para a guarda legal depois do primeiro ano.

@ 1.3.2 | medium | amazondynamodb/latest/developerguide/SQLtoNoSQL.WhyDynamoDB.html
Q: Uma startup vai guardar carrinhos de compra. O acesso é sempre pelo ID do usuário, o volume pode crescer de centenas para milhões de requisições por minuto em promoções, e a equipe não quer administrar servidores nem conexões. Qual armazenamento é o mais adequado?
- Amazon RDS for MySQL em Multi-AZ, com uma tabela de carrinhos e réplicas de leitura para os picos. :: Exige dimensionar a instância e controlar conexões nos picos.
- Amazon S3, com um objeto JSON por carrinho. :: Funciona como armazenamento, mas a latência e a falta de atualização parcial atrapalham.
- Amazon OpenSearch Service, com um documento por carrinho. :: É voltado a busca e análise, com cluster para dimensionar.
+ Amazon DynamoDB em modo sob demanda, com o ID do usuário como chave de partição. :: Acesso por chave, latência de milissegundos e escala automática, sem conexões persistentes.
E: Acesso por chave conhecida e tráfego imprevisível são o caso ideal do DynamoDB sob demanda. Bancos relacionais fazem mais sentido quando há junções e consultas variadas.

@ 1.3.3 | medium | apigateway/latest/developerguide/api-gateway-caching.html
Q: Um método GET de uma API REST devolve a cotação do dólar, atualizada pelo backend a cada 5 minutos. A função Lambda por trás recebe milhares de chamadas idênticas por segundo. O parâmetro moeda muda a resposta. Como reduzir a carga no backend sem alterar o código?
+ Habilitar o cache do stage com TTL de 300 segundos e incluir o parâmetro moeda na chave de cache. :: As respostas repetidas saem do API Gateway, separadas por moeda.
- Habilitar o cache do stage com TTL de 300 segundos, sem configurar a chave de cache por parâmetro da requisição. :: Sem o parâmetro na chave, todas as moedas receberiam a mesma resposta.
- Aumentar a concorrência reservada da função para atender ao volume. :: Permite mais execuções, mas não reduz a carga nem o custo.
- Habilitar a compressão de resposta no stage. :: Reduz o tamanho das respostas; o backend continua sendo chamado.
E: O cache do API Gateway existe em APIs REST, com TTL padrão de 300 segundos e máximo de 3.600. Parâmetros que mudam a resposta precisam ser marcados como chave de cache no método.

@ 1.3.4 | hard | amazondynamodb/latest/developerguide/read-write-operations.html
Q: Uma tabela do DynamoDB em modo provisionado recebe 80 leituras fortemente consistentes por segundo. Cada item tem 6 KB. Quantas unidades de capacidade de leitura (RCU) são necessárias?
- 80 :: Considera uma unidade por leitura, mas um item de 6 KB ocupa duas unidades de 4 KB.
- 120 :: Multiplica por 1,5; o tamanho é arredondado para cima em blocos de 4 KB.
+ 160 :: 6 KB arredondam para 8 KB, ou 2 RCU por leitura forte, vezes 80 leituras.
- 320 :: Seria o valor para leituras transacionais, que custam o dobro da leitura forte.
E: Uma RCU equivale a uma leitura fortemente consistente por segundo de até 4 KB, ou a duas eventualmente consistentes. Aqui, com leitura eventual, bastariam 80 RCU.

@ 1.3.4 | hard | amazondynamodb/latest/developerguide/transaction-apis.html
Q: Uma transferência entre contas precisa debitar um item, creditar outro e gravar um registro de auditoria em uma terceira tabela do DynamoDB. As três gravações devem ocorrer juntas ou nenhuma deve valer, e repetir a chamada por falha de rede não pode duplicar a transferência. Qual solução atende aos requisitos?
- BatchWriteItem com os três itens e nova tentativa para UnprocessedItems. :: O lote não é atômico: parte dos itens pode ser gravada e parte não.
+ TransactWriteItems com as três operações e um ClientRequestToken. :: A transação é atômica entre tabelas, e o token torna a repetição idempotente por 10 minutos.
- Três chamadas UpdateItem, com uma função que desfaça as anteriores em caso de erro. :: Durante a compensação, outros leitores veem um estado parcial, e a compensação pode falhar.
- PutItem com ReturnConsumedCapacity em cada tabela. :: Informa o consumo da operação e não oferece atomicidade.
E: TransactWriteItems aceita até 100 ações em uma ou mais tabelas da mesma conta e Região e consome o dobro de capacidade. Condições podem ser incluídas, por exemplo saldo maior ou igual ao valor.

@ 1.3.4 | medium | amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html
Q: Logo após atualizar o próprio endereço, o usuário é levado a uma página que lê o item do DynamoDB com GetItem e, às vezes, vê o endereço antigo. As demais leituras do sistema toleram pequeno atraso. Qual é a correção mais econômica?
- Usar leitura fortemente consistente em todas as consultas do sistema. :: Resolve, mas dobra o custo de leituras que não precisam disso.
- Aguardar dois segundos antes de abrir a página. :: Não garante o resultado e piora a experiência.
- Ler o item por um índice secundário global com o endereço projetado. :: GSIs só oferecem consistência eventual.
+ Definir ConsistentRead como true apenas no GetItem dessa página. :: Garante o valor mais recente só onde é necessário.
E: A leitura eventual é o padrão e custa metade. A leitura forte está disponível em tabelas e em índices locais, nunca em índices globais.

@ 2.1.1 | hard | IAM/latest/UserGuide/id_roles_providers_oidc.html
Q: Um fluxo de CI no GitHub Actions publica uma aplicação na AWS usando uma chave de acesso de longa duração guardada nos segredos do repositório. A segurança pediu para eliminar essa chave. Qual solução usa credenciais temporárias e limita o acesso a esse repositório?
- Criar um usuário do IAM para cada pessoa que dispara o fluxo. :: Aumenta a quantidade de credenciais de longa duração.
- Guardar a chave no Secrets Manager e buscá-la no início do fluxo. :: Buscar o segredo também exigiria credenciais da AWS no fluxo.
+ Criar no IAM um provedor OIDC do GitHub e uma role cuja trust policy exija o repositório na condição sub. :: O fluxo troca o token OIDC por credenciais do STS, só quando vem daquele repositório.
- Criar uma role e publicar no repositório as credenciais geradas por AssumeRole, renovando-as por um fluxo agendado a cada hora. :: As credenciais expiram e ficariam expostas no repositório.
E: AssumeRoleWithWebIdentity troca um token OIDC por credenciais temporárias. Sem a condição sobre sub, qualquer repositório do GitHub poderia assumir a role.

@ 2.1.2 | hard | IAM/latest/UserGuide/reference_policies_variables.html
Q: Usuários autenticados por um identity pool do Amazon Cognito acessam diretamente uma tabela do DynamoDB cuja chave de partição é o identificador da identidade. Cada pessoa deve ler e gravar somente os próprios itens. Como aplicar essa regra com UMA policy na role autenticada?
- Criar uma role por usuário, com o ARN de cada item no campo Resource. :: Itens do DynamoDB não têm ARN, e uma role por pessoa não escala.
- Filtrar os itens na aplicação com uma FilterExpression pelo identificador. :: O cliente poderia alterar a consulta e ler dados de outras pessoas.
- Permitir dynamodb:* e confiar no ID token enviado pelo aplicativo. :: O DynamoDB não avalia esse token, e a permissão ficaria ampla demais.
+ Usar a condição dynamodb:LeadingKeys com a variável cognito-identity.amazonaws.com:sub. :: A policy só autoriza chaves de partição iguais à identidade de quem chama.
E: LeadingKeys oferece controle no nível do item. Uma única policy atende a todos, porque a variável é substituída a cada requisição. Operações de Scan não devem ser permitidas nessa role.

@ 2.1.4 | medium | AmazonCloudFront/latest/DeveloperGuide/private-content-choosing-signed-urls-cookies.html
Q: Uma plataforma de cursos entrega vídeos em centenas de pequenos arquivos pelo CloudFront. Só assinantes logados podem assistir, e as URLs dos arquivos não podem mudar. Qual mecanismo é o mais adequado?
+ Signed cookies do CloudFront, com origin access control no bucket do S3. :: O cookie libera vários arquivos sem alterar as URLs, e o OAC impede o acesso direto ao bucket.
- Uma URL assinada do CloudFront para cada arquivo do vídeo. :: Exigiria mudar todas as URLs da lista de reprodução.
- Uma URL pré-assinada do S3 para cada arquivo do vídeo, gerada no login do assinante e válida por uma hora. :: Muda as URLs e contorna o CloudFront, perdendo o cache de borda.
- Uma restrição geográfica na distribuição do CloudFront. :: Filtra por país e não verifica quem é assinante.
E: URL assinada serve para um arquivo ou para clientes sem suporte a cookies. Cookies assinados servem para muitos arquivos com URLs fixas. Nos dois casos, a assinatura usa um key group confiável.

@ 2.1.5 | medium | apigateway/latest/developerguide/permissions.html
Q: Um microsserviço no Amazon ECS precisa chamar uma API REST do API Gateway que pertence à mesma empresa e deve aceitar apenas serviços autorizados. Não há usuários envolvidos, e a equipe não quer gerenciar senhas nem tokens. Qual opção é a mais adequada?
- Uma chave de API enviada no cabeçalho x-api-key. :: É um segredo estático para controle de uso, não um mecanismo de autorização.
+ Autorização AWS_IAM no método e requisições assinadas com Signature Version 4 pela task role. :: As credenciais temporárias da role assinam a chamada, e o IAM decide se ela é permitida.
- Um user pool do Cognito com um usuário criado para o microsserviço e a senha guardada no Secrets Manager. :: Obriga a guardar a senha de um usuário fictício.
- Liberar no security group da API o endereço IP das tarefas. :: APIs do API Gateway não usam security groups próprios, e IP de tarefa muda.
E: Para chamadas entre serviços na AWS, a assinatura SigV4 com roles evita segredos. A task role precisa de execute-api:Invoke no ARN do método; entre contas, a API também precisa de uma resource policy.

@ 2.1.6 | hard | IAM/latest/UserGuide/id_roles_use_passrole.html
Q: Um pipeline tenta criar uma função Lambda com uma role de execução já existente e recebe AccessDenied, embora tenha lambda:CreateFunction em todos os recursos. A role de execução confia no serviço Lambda. Qual permissão mínima resolve o erro?
- sts:AssumeRole no ARN da role de execução. :: O pipeline não vai usar a role; ele só a associa à função.
- iam:CreateRole e iam:AttachRolePolicy em todos os recursos, para que o pipeline recrie a role de execução a cada publicação. :: A role já existe, e essas permissões seriam amplas demais.
+ iam:PassRole no ARN da role de execução, com a condição iam:PassedToService igual a lambda.amazonaws.com. :: Associar uma role a um serviço exige PassRole de quem faz a associação.
- lambda:AddPermission no ARN da função criada. :: Essa ação altera a policy de recurso da função e não trata a role.
E: PassRole evita que alguém ganhe privilégios associando uma role poderosa a um recurso que controla. Restrinja sempre o ARN e o serviço de destino.

@ 2.1.7 | medium | STS/latest/APIReference/API_AssumeRole.html
Q: Uma aplicação na conta A assume uma role na conta B para ler relatórios. A chamada AssumeRole retorna AccessDenied. A policy da role da conta B permite ler os relatórios. O que deve ser verificado? Selecione DUAS respostas.
+ Se a trust policy da role da conta B permite o principal da conta A. :: A trust policy define quem pode assumir a role.
- Se o bucket de relatórios tem versionamento habilitado. :: O versionamento não interfere em AssumeRole.
- Se as duas contas usam a mesma Região como padrão. :: O IAM é global, e a Região padrão não impede assumir a role.
- Se a role da conta B tem uma chave de acesso ativa. :: Roles não têm chaves de acesso; a sessão recebe credenciais temporárias.
+ Se a identidade da conta A tem permissão sts:AssumeRole no ARN da role da conta B. :: Entre contas, a identidade de origem também precisa ser autorizada.
E: Assumir uma role entre contas exige as duas pontas. As permissões da role só entram em jogo depois, quando as credenciais temporárias são usadas.

@ 2.2.1 | hard | AmazonS3/latest/userguide/example-bucket-policies.html
Q: Uma empresa precisa garantir que nenhum acesso a um bucket do S3 ocorra sem criptografia em trânsito, inclusive por usuários administradores. O que deve ser configurado?
- Criptografia padrão do bucket com SSE-KMS. :: Protege os dados em repouso, não o transporte.
- Uma policy do IAM que permita s3:* somente via HTTPS para os desenvolvedores e para os administradores da conta. :: Não alcança outras identidades, que poderiam ter permissões por outras policies.
- S3 Transfer Acceleration com o endpoint acelerado. :: Melhora a velocidade de envio e não obriga o uso de TLS no bucket.
+ Uma bucket policy com Deny para todos os principais quando aws:SecureTransport for false. :: O Deny explícito vence qualquer Allow, inclusive o de administradores.
E: Para impor uma regra a todos, use Deny com condição na policy do recurso. A mesma técnica exige versão mínima de TLS, com s3:TlsVersion.

@ 2.2.3 | medium | kms/latest/developerguide/symmetric-asymmetric.html
Q: Parceiros externos, sem conta na AWS, precisam criptografar arquivos antes de enviá-los a uma empresa, e só a empresa deve conseguir abri-los. A chave que abre os arquivos deve ficar no AWS KMS. Qual chave deve ser criada?
+ Uma chave assimétrica do KMS para criptografia, com a chave pública entregue aos parceiros. :: Eles cifram fora da AWS com a chave pública, e só o KMS decifra com a privada.
- Uma chave simétrica do KMS, com o material exportado para os parceiros por um canal seguro. :: O material gerado no KMS não pode ser exportado, e a mesma chave abriria os arquivos.
- Uma chave HMAC do KMS, com o código compartilhado entre as partes. :: HMAC comprova integridade e autenticidade, sem cifrar o conteúdo.
- Uma chave gerenciada pela AWS para o S3, liberada aos parceiros por IP. :: Exige requisições autenticadas na AWS, e sua policy não pode ser alterada.
E: Chaves simétricas são o padrão para dados na AWS. As assimétricas atendem a quem precisa cifrar ou verificar assinaturas fora da AWS, sem credenciais. Elas não têm rotação automática.

@ 2.2.4 | medium | kms/latest/developerguide/rotate-keys.html
Q: Uma chave simétrica do KMS gerenciada pelo cliente protege dados no S3 e no DynamoDB. A política interna exige renovar o material da chave todo ano, sem recriptografar os dados nem alterar aplicações. O que deve ser feito?
- Criar uma chave nova por ano e atualizar o alias, apagando a antiga. :: Sem a chave antiga, os dados já cifrados não poderiam mais ser lidos.
+ Habilitar a rotação automática da chave no KMS. :: O KMS troca o material, mantém o mesmo ID e ARN e guarda os materiais antigos para decifrar.
- Importar um material novo na mesma chave com ImportKeyMaterial. :: A chave descrita foi gerada pelo KMS, que não aceita importação nela.
- Agendar uma função que chame ReEncrypt em todos os objetos. :: Reprocessa todos os dados, o que o enunciado quer evitar.
E: A rotação automática é anual por padrão e aceita períodos de 90 a 2.560 dias. O KMS identifica qual material usar em cada decifragem, então nada muda para as aplicações.

@ 2.2.5 | medium | AWSEC2/latest/UserGuide/ec2-key-pairs.html
Q: Uma equipe precisa de um certificado TLS para um serviço interno, acessado apenas por outros serviços da empresa em um domínio privado que não existe na internet. O certificado deve ser emitido e renovado de forma gerenciada. O que usar?
- Um certificado público do ACM validado por DNS para o domínio privado na zona interna do Route 53. :: A emissão pública exige comprovar controle de um domínio público.
- Um par de chaves do Amazon EC2 associado às instâncias do serviço. :: Pares de chaves servem para acesso SSH, não para TLS.
+ Um certificado privado emitido pelo AWS Private CA e gerenciado no ACM. :: A autoridade privada emite para nomes internos, e o ACM cuida da renovação nos serviços integrados.
- Um certificado autoassinado copiado para todos os servidores. :: Exige distribuir confiança e renovar manualmente.
E: Certificados públicos valem para domínios públicos e são confiáveis em navegadores. Os privados dependem de instalar a CA raiz da empresa nos clientes internos.

@ 2.2.6 | medium | macie/latest/user/what-is-macie.html
Q: Uma empresa recebe planilhas de clientes em dezenas de buckets do S3 e suspeita que algumas contenham dados pessoais sem proteção. Ela precisa descobrir quais arquivos têm esses dados e ser avisada quando novos casos aparecerem. Qual combinação exige MENOS desenvolvimento?
- Amazon Inspector com notificações do Amazon SNS. :: O Inspector procura vulnerabilidades em instâncias, imagens e funções.
- Amazon GuardDuty com uma função que leia cada objeto. :: O GuardDuty detecta ameaças, sem classificar o conteúdo dos arquivos.
- AWS Config com uma regra para cada bucket. :: Avalia a configuração dos recursos, não os dados armazenados.
+ Amazon Macie com regras do EventBridge para os achados. :: O Macie localiza dados sensíveis no S3 e publica os achados no EventBridge.
E: O Macie usa identificadores gerenciados e personalizados, úteis para formatos locais como o CPF. Para detectar dados pessoais em texto dentro da aplicação, há opções como o Amazon Comprehend e os guardrails do Bedrock.

@ 2.2.7 | hard | systems-manager/latest/userguide/parameter-store-advanced-parameters.html
Q: Uma aplicação tem 40 valores de configuração por ambiente, alguns secretos, sem necessidade de rotação automática. A equipe quer organizá-los por ambiente, buscá-los em poucas chamadas, criptografar os secretos e gastar o mínimo. Qual solução é a mais adequada?
- AWS Secrets Manager, com um segredo para cada valor. :: Cobra por segredo ao mês, e a rotação, seu diferencial, não é necessária.
+ Parameter Store, com nomes hierárquicos, SecureString para os secretos e GetParametersByPath. :: Parâmetros padrão não têm custo de armazenamento e são lidos por caminho.
- Um arquivo JSON no S3 com criptografia SSE-S3. :: Não oferece controle por valor nem histórico de versões por parâmetro.
- Variáveis de ambiente da Lambda com criptografia padrão. :: Espalha os valores por função, exige novo deploy e fica visível para quem lê a configuração.
E: Use caminhos como /loja/prod/banco/url. GetParametersByPath traz a hierarquia em páginas, e WithDecryption decifra os SecureString, desde que exista kms:Decrypt.

@ 2.3.1 | medium | bedrock/latest/userguide/model-access.html
Q: Uma função Lambda recebe AccessDeniedException ao chamar a operação Converse para um modelo do Amazon Bedrock já em uso por outra equipe na mesma conta e Região. O código está correto. Qual é a primeira causa a verificar?
- Se a função está em uma VPC, requisito para usar o Bedrock. :: O Bedrock pode ser chamado sem VPC, pelos endpoints públicos com TLS.
- Se a role da função tem uma permissão chamada bedrock:Converse no ARN do modelo e do guardrail usado. :: A operação Converse é autorizada por outra ação.
+ Se a role da função permite bedrock:InvokeModel no ARN do modelo ou do perfil de inferência. :: É a ação que autoriza InvokeModel e também Converse.
- Se a função tem uma chave de acesso do fornecedor do modelo. :: O acesso é feito com credenciais da AWS, sem conta no fornecedor.
E: ConverseStream exige bedrock:InvokeModelWithResponseStream. Com perfil de inferência entre Regiões, a policy precisa cobrir o perfil e o modelo nas Regiões de destino. Restrinja a role aos modelos necessários.

@ 2.3.3 | hard | bedrock/latest/userguide/guardrails-permissions-id.html
Q: Várias equipes chamam modelos do Amazon Bedrock na mesma conta. A segurança quer garantir que nenhuma invocação ocorra sem o guardrail corporativo, mesmo que alguém esqueça de informá-lo no código. Qual controle impõe a regra?
- Documentar o identificador do guardrail nos padrões de código da empresa. :: É uma orientação, e o esquecimento continuaria possível.
- Habilitar o registro de invocações e revisar os logs toda semana. :: Detecta depois do fato, sem impedir a chamada.
- Definir o guardrail como padrão na VPC em que as aplicações rodam, por meio da policy do interface endpoint do bedrock-runtime. :: Guardrails não são configurados na VPC.
+ Negar as ações de invocação quando a chave de condição bedrock:GuardrailIdentifier for diferente do guardrail exigido. :: O IAM recusa chamadas sem o guardrail correto.
E: A chave de condição bedrock:GuardrailIdentifier transforma a recomendação em controle. A identidade também precisa de bedrock:ApplyGuardrail no guardrail usado.

@ 2.3.3 | hard | bedrock/latest/userguide/guardrails-prompt-attack.html
Q: Uma aplicação usa o InvokeModel com um guardrail que inclui o filtro de prompt attack. Mesmo assim, usuários conseguem fazer o modelo ignorar as instruções do sistema, e nada é bloqueado. O guardrail aparece aplicado na resposta. O que provavelmente falta?
+ Marcar com input tags a parte do prompt que veio do usuário. :: No InvokeModel, o filtro precisa das tags para diferenciar a entrada do usuário das instruções.
- Mover as instruções do sistema para o fim do prompt. :: Muda a posição do texto, sem ajudar o filtro a identificar a entrada.
- Trocar o filtro de prompt attack por um filtro de palavras. :: Listas de palavras não reconhecem as muitas formas de injeção de prompt.
- Habilitar o mascaramento de dados pessoais na entrada. :: Trata dados sensíveis, um risco diferente da manipulação do prompt.
E: Instruções do desenvolvedor também parecem ordens ao modelo, então o filtro precisa saber o que é entrada não confiável. Aplique a mesma cautela a textos vindos de documentos e páginas externas.

@ 3.1.1 | medium | codeartifact/latest/ug/welcome.html
Q: Várias equipes usam pacotes npm públicos e bibliotecas internas. A empresa quer um repositório privado único, que guarde cópias dos pacotes públicos usados e controle o acesso com o IAM. Qual serviço atende ao requisito?
- Amazon ECR, com um repositório por biblioteca. :: O ECR armazena imagens de contêiner e artefatos OCI, não um registro npm com cópia do público.
- Amazon S3, com um bucket versionado de arquivos .tgz e uma policy por equipe. :: Guarda arquivos, mas o cliente npm não o usa como registro com dependências.
+ AWS CodeArtifact, com uma conexão externa ao registro público do npm. :: Funciona como registro privado, guarda os pacotes baixados e usa autenticação do IAM.
- AWS CodeBuild, com cache local de node_modules. :: Acelera builds isoladas, sem publicar bibliotecas internas.
E: O CodeArtifact suporta npm, Maven, PyPI, NuGet e outros formatos. O token de login dura até 12 horas, então o pipeline o renova com aws codeartifact login no início da build.

@ 3.1.2 | hard | AmazonECR/latest/userguide/image-scanning.html
Q: O Dockerfile de um serviço em TypeScript gera uma imagem de 1,4 GB que inclui compilador, código-fonte e dependências de desenvolvimento. O deploy é lento, e a varredura aponta muitas vulnerabilidades em pacotes que não são usados em produção. Qual mudança ataca as duas causas?
- Aumentar a CPU e a memória da task definition. :: Dá mais recursos à tarefa, sem diminuir a imagem nem a exposição.
- Comprimir a imagem com gzip antes do push para o ECR. :: As camadas já são comprimidas, e os pacotes vulneráveis continuariam lá.
- Criar uma lifecycle policy que remova as imagens com vulnerabilidades e manter no repositório apenas as três versões mais recentes de cada serviço. :: Apaga imagens por idade ou quantidade e não corrige a origem do problema.
+ Usar um build em múltiplos estágios e copiar para uma imagem base mínima só o código compilado e as dependências de produção. :: A imagem final fica menor e deixa de ter ferramentas e pacotes desnecessários.
E: Em um multi-stage build, o primeiro estágio compila e o segundo recebe apenas o resultado. Coloque a instalação das dependências antes da cópia do código para aproveitar o cache de camadas.

@ 3.1.4 | medium | AWSCloudFormation/latest/UserGuide/dynamic-references.html
Q: Um template do CloudFormation cria um banco Amazon RDS. A senha está no Secrets Manager e não pode aparecer no template, nos parâmetros nem no histórico da stack. Como referenciá-la?
- Com um parâmetro do tipo String e a senha como valor padrão do template, marcado com NoEcho. :: O valor ficaria visível no template.
+ Com uma dynamic reference no formato resolve:secretsmanager na propriedade da senha. :: O CloudFormation busca o valor durante a operação e guarda apenas a referência.
- Com um output exportado por outra stack que contenha a senha. :: Outputs são visíveis para quem consegue descrever a stack.
- Com um mapping que relacione cada ambiente à sua senha. :: Mappings ficam escritos em texto claro no template.
E: Dynamic references existem para ssm, ssm-secure e secretsmanager. O NoEcho em parâmetros apenas oculta o valor em consultas, e a senha ainda precisaria ser informada por alguém.

@ 3.1.5 | medium | apigateway/latest/developerguide/how-to-deploy-api.html
Q: Um desenvolvedor adicionou um método a uma API REST do API Gateway pelo console. O teste no console funciona, mas a URL do stage prod responde como se o método não existisse. O que falta?
- Habilitar CORS no recurso do novo método. :: CORS afeta navegadores em outra origem; a rota existiria mesmo assim.
- Criar uma chave de API e associá-la ao stage. :: Só é necessária quando o método exige chave.
+ Criar um deployment da API para o stage prod. :: Mudanças em APIs REST só valem no stage depois de um novo deployment.
- Invalidar o cache da distribuição do CloudFront. :: O enunciado não cita CloudFront, e o cache não criaria a rota.
E: O deployment é uma foto da configuração da API, e o stage aponta para uma delas. Isso permite voltar a uma versão anterior. APIs HTTP oferecem auto-deploy, ligado por padrão no stage $default.

@ 3.2.1 | hard | prescriptive-guidance/latest/best-practices-cdk-typescript-iac/development-best-practices.html
Q: Uma equipe define a infraestrutura com o AWS CDK em TypeScript. Ela quer que o pipeline falhe se alguém remover a criptografia da tabela do DynamoDB, sem precisar publicar nada na AWS. Qual tipo de teste atende ao requisito?
- Um teste de carga contra a tabela no ambiente de homologação. :: Precisa da tabela publicada e mede desempenho.
- A execução de cdk diff com revisão manual do resultado pela equipe antes de cada merge na branch principal. :: Mostra a diferença, mas depende de uma pessoa e da stack existente.
- A execução de drift detection após cada deploy. :: Só atua sobre recursos já criados.
+ Um teste com o módulo aws-cdk-lib/assertions que verifique as propriedades no template sintetizado. :: Roda localmente com Jest e falha se a propriedade sumir.
E: Template.fromStack(stack).hasResourceProperties confere o CloudFormation gerado. Testes de asserção são rápidos e protegem regras importantes; testes de snapshot indicam qualquer mudança.

@ 3.2.3 | medium | lambda/latest/dg/testing-functions.html
Q: Uma função Lambda é chamada pelo API Gateway com integração proxy. Ao testá-la no console da Lambda com o evento {"pedidoId": 10}, ela falha com erro de leitura do corpo, mas funciona quando chamada pela API. Como corrigir o teste?
+ Usar um evento de teste no formato do API Gateway proxy, com o JSON em forma de texto no campo body. :: O teste passa a reproduzir a estrutura que a função recebe em produção.
- Alterar a função para aceitar os dois formatos de entrada, verificando se o campo body existe antes de ler o pedido. :: Mudaria o código de produção para acomodar um teste mal montado.
- Aumentar o timeout da função durante os testes. :: A falha é na leitura do evento, e não de tempo.
- Invocar a função com o tipo Event para ignorar o erro. :: A invocação assíncrona só esconderia o erro de quem chama.
E: Cada serviço envia um formato próprio. O console tem modelos prontos, e o comando sam local generate-event cria os mesmos eventos. Eventos podem ser salvos e compartilhados com a equipe.

@ 3.2.4 | medium | amplify/latest/userguide/multi-environments.html
Q: Uma equipe hospeda um frontend no AWS Amplify, ligado a um repositório Git. Ela quer que cada branch de funcionalidade tenha um endereço próprio para revisão, criado e removido automaticamente. O que deve ser configurado?
- Um aplicativo separado do Amplify para cada branch, criado à mão e excluído ao fim da revisão pela equipe. :: Funciona, mas o trabalho manual contraria o requisito.
- Um ambiente do Elastic Beanstalk por branch, com troca de URL. :: Adiciona servidores e trabalho para algo que o Amplify já faz.
+ A detecção automática de branches, com padrões de nome para criar e excluir os ambientes. :: O Amplify publica cada branch que combina com o padrão e pode removê-la quando for excluída.
- Uma distribuição do CloudFront por branch, com origem no mesmo bucket. :: Exige criar e apagar distribuições fora do fluxo do Git.
E: O Amplify Hosting associa branches a ambientes e oferece prévias para pull requests. Variáveis de ambiente podem ter valores próprios por branch.

@ 3.2.5 | medium | https://kiro.dev/docs/cli/headless/
Q: Uma equipe gerou com um assistente de IA 60 testes unitários para um módulo. Todos passaram na primeira execução, e a cobertura chegou a 95%. Dias depois, um erro no cálculo de desconto foi encontrado em produção nesse módulo. Qual prática teria reduzido esse risco?
- Exigir cobertura de 100% antes de aceitar os testes gerados e recusar no pipeline qualquer queda desse percentual. :: Cobertura mostra linhas executadas, não se o resultado esperado está certo.
- Gerar os testes com um modelo maior e aceitar o resultado. :: Trocar de modelo não elimina a necessidade de verificar as expectativas.
- Executar os mesmos testes três vezes no pipeline. :: Repetir testes com a expectativa errada confirma o mesmo erro.
+ Revisar as asserções contra os requisitos e incluir casos de borda derivados da regra de negócio. :: Testes gerados a partir do código tendem a confirmar o comportamento existente, inclusive o erro.
E: Ferramentas de IA aceleram a escrita de testes, mas o critério do que é correto vem do requisito. Informar as regras de negócio na geração e revisar as asserções são passos da pessoa.

@ 3.3.1 | medium | lambda/latest/dg/configuration-versions.html
Q: Uma função Lambda tem provisioned concurrency configurada no alias prod, que aponta para a versão 7. O desenvolvedor atualizou o código da função pela CLI com update-function-code, mas os usuários continuam vendo o comportamento antigo. Por quê?
- A provisioned concurrency impede atualizações de código por 24 horas depois de configurada no alias. :: Não existe esse bloqueio.
+ A atualização mudou $LATEST; é preciso publicar uma versão e apontar o alias prod para ela. :: O alias continua na versão 7, que é imutável.
- O pacote enviado ultrapassou o limite e foi ignorado sem aviso. :: Um pacote acima do limite gera erro na chamada.
- O cache do API Gateway guarda o código da versão anterior. :: O API Gateway não armazena código de funções.
E: O fluxo é atualizar $LATEST, publicar a versão e mover o alias. O CodeDeploy e o SAM automatizam esse fluxo e ainda deslocam o tráfego aos poucos.

@ 3.3.2 | hard | AmazonECS/latest/developerguide/task-iam-roles.html
Q: Uma tarefa do Amazon ECS no Fargate inicia, baixa a imagem do Amazon ECR e envia logs normalmente. Quando o código tenta ler uma tabela do DynamoDB, recebe AccessDeniedException. O desenvolvedor adicionou a permissão do DynamoDB à task execution role, e o erro continua. Qual é a correção?
+ Conceder a permissão do DynamoDB à task role definida em taskRoleArn. :: É a role que o código da aplicação usa dentro do contêiner.
- Conceder a permissão do DynamoDB à service-linked role do ECS usada pelo cluster. :: Essa role é usada pelo próprio serviço para gerenciar recursos.
- Reiniciar o serviço para que a task execution role seja recarregada. :: A role alterada não é a usada pela aplicação, então reiniciar não resolve.
- Informar chaves de acesso em variáveis de ambiente da task definition. :: Expõe credenciais de longa duração sem necessidade.
E: A execution role é usada pelo agente do ECS para baixar imagens, buscar segredos e enviar logs. A task role é a identidade da aplicação. Confundir as duas é um erro clássico.

@ 3.3.3 | hard | serverless-application-model/latest/developerguide/sam-specification-template-anatomy.html
Q: Um template do AWS SAM tem oito funções Lambda com o mesmo runtime, timeout e variáveis de ambiente, repetidos em cada recurso. A equipe quer reduzir a repetição e permitir exceções por função. O que deve usar?
- A seção Mappings, com um conjunto de valores para cada função. :: Mappings são tabelas de consulta e não aplicam propriedades sozinhos.
- A seção Outputs, exportando o runtime e o timeout. :: Outputs expõem valores para fora da stack.
+ A seção Globals, com Function, sobrescrevendo as propriedades nas funções que diferem. :: As propriedades comuns são herdadas, e cada recurso pode redefinir as suas.
- Uma nested stack para cada função Lambda, com os valores comuns passados por parâmetros da stack principal. :: Multiplica templates e mantém a repetição dos valores.
E: Globals reúne configurações comuns de funções, APIs e tabelas do SAM. Valores simples são substituídos pelo recurso; mapas, como variáveis de ambiente, são mesclados.

@ 3.3.4 | medium | codedeploy/latest/userguide/reference-appspec-file-structure-hooks.html
Q: Uma aplicação em instâncias EC2 é implantada in-place com o AWS CodeDeploy. O servidor precisa ser parado antes da troca dos arquivos e iniciado depois, e a implantação deve falhar se a página inicial não responder. Quais hooks do appspec.yml atendem, na ordem correta?
- BeforeInstall, Install e AllowTraffic. :: Install e AllowTraffic são executados pelo CodeDeploy e não aceitam scripts próprios.
+ ApplicationStop, ApplicationStart e ValidateService. :: Param a versão atual, iniciam a nova e verificam a resposta no fim.
- AfterInstall, ApplicationStop e BeforeInstall. :: A ordem não corresponde ao ciclo de vida, e falta validar o serviço.
- BeforeAllowTraffic, ApplicationStart e AfterAllowTraffic, nessa ordem. :: Os hooks de tráfego se aplicam a implantações com balanceador e não substituem a validação pedida.
E: A ordem in-place é ApplicationStop, DownloadBundle, BeforeInstall, Install, AfterInstall, ApplicationStart e ValidateService. O ApplicationStop executado é o da revisão anterior, então não roda na primeira implantação.

@ 3.3.6 | hard | elasticbeanstalk/latest/dg/using-features.rolling-version-deploy.html
Q: Um ambiente do Elastic Beanstalk em produção tem quatro instâncias. A equipe precisa publicar mantendo sempre a capacidade total, sem misturar versões em instâncias existentes, e quer que uma falha seja resolvida rapidamente apenas descartando as instâncias novas. O ambiente e a URL devem ser mantidos. Qual política deve ser usada?
- Rolling, com lotes de uma instância. :: A capacidade cai durante cada lote, e as instâncias existentes são alteradas.
- Rolling with additional batch, com lote de uma instância e health check reforçado. :: Mantém a capacidade, mas atualiza as instâncias existentes, e voltar exige novo deploy.
- All at once, com verificação de saúde reforçada. :: Todas as instâncias ficam fora ao mesmo tempo durante a troca.
+ Immutable, com um grupo temporário de instâncias novas. :: As novas instâncias entram ao lado das antigas e, em caso de falha, são apenas encerradas.
E: Immutable cria um Auto Scaling group temporário no mesmo ambiente. Blue/green usa outro ambiente e troca de URL. Traffic splitting envia uma porcentagem do tráfego às instâncias novas.

@ 4.1.1 | hard | lambda/latest/dg/troubleshooting-invocation.html
Q: Uma função Lambda usa uma variável global para guardar os dados do usuário da requisição atual. Em produção, alguns usuários veem dados de outros, mas o problema não aparece nos testes. Qual é a explicação?
- A Lambda executa várias requisições em paralelo no mesmo ambiente, e elas compartilham a memória global da função. :: No modelo padrão, cada ambiente processa uma invocação por vez.
+ O ambiente de execução é reaproveitado, e a variável global mantém o valor da invocação anterior. :: Quando o código não a redefine em algum caminho, o dado antigo é exibido.
- A função está sem criptografia nas variáveis de ambiente. :: Variáveis de ambiente não mudam entre usuários.
- O API Gateway mistura as respostas quando o cache está desligado. :: Sem cache, cada resposta corresponde à própria requisição.
E: Guarde fora do handler apenas o que é comum a todos, como clients e configurações. Dados da requisição devem ficar em variáveis locais do handler.

@ 4.1.2 | medium | xray/latest/devguide/aws-xray.html
Q: Clientes relatam lentidão em uma API que passa por API Gateway, Lambda, DynamoDB e um serviço externo de frete. As métricas mostram apenas que a latência total aumentou. Qual abordagem identifica com mais precisão a etapa responsável?
- Aumentar o período das métricas do API Gateway para uma hora. :: Reduz o detalhe e continua mostrando só o total.
- Consultar no CloudTrail os horários das chamadas de API da conta e comparar com as reclamações. :: O CloudTrail audita ações e não mede a latência de cada etapa.
+ Habilitar o tracing e analisar o mapa de serviços e os segmentos dos traces lentos. :: O trace mostra o tempo gasto em cada chamada, inclusive na externa.
- Contar os registros de log de cada função por minuto. :: O volume de logs indica atividade, não o tempo por dependência.
E: Métricas dizem que há um problema, traces dizem onde, e logs explicam por quê. Para chamadas externas aparecerem, os clients HTTP e do SDK precisam estar instrumentados.

@ 4.1.3 | medium | awscloudtrail/latest/userguide/view-cloudtrail-events.html
Q: Na manhã de hoje, a configuração de uma função Lambda em produção apareceu alterada. A equipe precisa saber quem fez a mudança, quando e de qual endereço. A conta não tem configuração especial de auditoria. Onde procurar primeiro?
+ No Event history do AWS CloudTrail, filtrando pelo nome da função ou do evento. :: Eventos de gerenciamento dos últimos 90 dias ficam disponíveis por padrão.
- No log group da função no CloudWatch Logs. :: Contém a saída do código, não as alterações de configuração.
- Nos VPC Flow Logs da subnet da função. :: Registram tráfego de rede, sem a identidade de quem chamou a API.
- No mapa de serviços do AWS X-Ray. :: Mostra requisições da aplicação e suas dependências.
E: O CloudTrail registra UpdateFunctionConfiguration com identidade, horário e IP de origem. Para guardar além de 90 dias ou registrar eventos de dados, como leituras de objetos, crie uma trail.

@ 4.1.4 | hard | codebuild/latest/userguide/troubleshooting.html
Q: Uma build do AWS CodeBuild falha na fase pre_build com a mensagem no basic auth credentials ao tentar baixar uma imagem privada do Amazon ECR. A mesma imagem é baixada normalmente pelo computador do desenvolvedor. Quais ações corrigem o problema? Selecione DUAS respostas.
- Aumentar o tipo de computação da build. :: A falha é de autenticação, não de recursos.
+ Executar no buildspec o login no ECR com get-login-password antes do docker pull. :: O Docker precisa de um token temporário do registro.
- Tornar o repositório do ECR público durante a build. :: Exporia a imagem para resolver uma falta de login.
+ Conceder à service role do projeto as permissões de leitura do ECR. :: Sem ecr:GetAuthorizationToken e as ações de leitura, o login ou o download falham.
- Habilitar o cache local de camadas do Docker no projeto. :: Acelera builds, mas não fornece credenciais.
E: O computador do desenvolvedor já estava autenticado. O CodeBuild usa a própria service role, e o modo privilegiado também é necessário quando a build cria imagens Docker.

@ 4.1.5 | medium | AmazonCloudWatch/latest/monitoring/Investigations.html
Q: De madrugada, um alarme de erros 5xx dispara em uma aplicação com dezenas de recursos. A pessoa de plantão quer apoio para reunir rapidamente métricas, logs, implantações recentes e alterações relacionadas e receber hipóteses de causa. Qual recurso foi criado para isso?
- AWS Trusted Advisor, com as verificações de tolerância a falhas. :: Recomenda boas práticas e não conduz a análise de um incidente.
- Amazon CloudWatch Synthetics, com um canary na página inicial e alarmes para cada recurso usado pela aplicação da equipe. :: Detecta indisponibilidade, mas não correlaciona causas.
- AWS Config, com o histórico de conformidade dos recursos. :: Mostra a configuração ao longo do tempo, sem analisar métricas e logs.
+ Investigações do CloudWatch, que usam IA generativa para correlacionar sinais e sugerir hipóteses. :: O recurso examina telemetria e mudanças e propõe possíveis causas.
E: As sugestões precisam ser confirmadas com evidências antes de qualquer ação. O recurso acelera a triagem, mas a decisão de reverter ou alterar continua com a equipe.

@ 4.2.2 | medium | AmazonCloudWatch/latest/logs/MonitoringLogData.html
Q: Uma aplicação antiga grava a palavra PAGAMENTO_RECUSADO nos logs do CloudWatch. A equipe quer um alarme quando houver mais de 20 ocorrências em 5 minutos, mas não pode alterar o código. Qual solução atende ao requisito?
- Uma consulta salva no Logs Insights, executada pela equipe a cada 5 minutos com o total de ocorrências. :: Depende de execução manual e não gera alarme.
+ Um metric filter no log group e um alarme do CloudWatch sobre a métrica criada. :: O filtro conta as ocorrências, e o alarme avalia a soma no período.
- Uma trail do CloudTrail com notificação no Amazon SNS. :: Registra chamadas de API, não mensagens da aplicação.
- Uma regra do EventBridge com o texto no padrão do evento. :: O EventBridge não recebe automaticamente as linhas do log group.
E: Metric filters transformam padrões de texto ou campos JSON em métricas, a partir do momento em que são criados. O alarme pode avisar por SNS ou iniciar uma ação automática.

@ 4.2.3 | medium | servicequotas/latest/userguide/configure-cloudwatch.html
Q: Uma aplicação crescente já ficou fora do ar por atingir a cota de execuções simultâneas da Lambda. A equipe quer ser avisada quando o uso passar de 80% da cota. Qual é a solução mais simples?
- Uma função agendada que conte execuções nos logs e envie e-mail quando o total passar de 800 por minuto. :: Recria com código algo que os serviços já oferecem.
- Uma regra do AWS Config para o limite de concorrência. :: O Config avalia a configuração dos recursos, não o consumo.
+ Um alarme do CloudWatch sobre a utilização da cota, com notificação pelo Amazon SNS. :: As métricas de uso e a função SERVICE_QUOTA permitem alarmar pelo percentual.
- Um orçamento do AWS Budgets para o serviço Lambda. :: Acompanha custo ou uso para faturamento, sem relação com a cota de concorrência.
E: O Service Quotas mostra o uso de várias cotas, cria alarmes no CloudWatch e recebe pedidos de aumento. Peça o aumento antes de precisar, já que a aprovação pode levar tempo.

@ 4.2.4 | hard | xray/latest/devguide/xray-console-sampling.html
Q: Uma API com 5.000 requisições por segundo usa o AWS X-Ray com amostragem padrão. A equipe quer registrar todos os traces da rota de pagamento e reduzir os da rota de verificação de saúde, sem novo deploy. Como fazer?
- Definir no código a taxa de 100% para todas as rotas e descartar depois, por uma função agendada, os traces de verificação de saúde. :: Aumenta muito o custo e exige novo deploy.
- Filtrar os traces de verificação de saúde ao consultar o console. :: Os traces já teriam sido coletados e cobrados.
- Aumentar a retenção dos traces de 30 para 90 dias. :: Não muda quais requisições são registradas.
+ Criar regras de amostragem no X-Ray por caminho de URL, com prioridade e taxas diferentes. :: As regras ficam no serviço e são aplicadas pelos clientes sem mudança de código.
E: A regra padrão registra a primeira requisição por segundo e 5% das demais. Cada regra tem prioridade, reservatório fixo por segundo e taxa percentual para o excedente.

@ 4.3.1 | medium | sdk-for-javascript/v3/developer-guide/node-reusing-connections.html
Q: Uma função Lambda em Node.js faz 200 chamadas PutObject ao S3 em um laço, uma de cada vez, e leva 40 segundos. A memória está folgada, e o S3 não apresenta throttling. Qual mudança reduz mais a duração?
+ Executar as chamadas em paralelo com um limite de simultaneidade, reutilizando um único client. :: O tempo é dominado por espera de rede, que pode ser sobreposta.
- Criar um client novo do S3 para cada chamada. :: Abre conexões novas a cada vez e aumenta a latência.
- Trocar as chamadas por uma invocação da mesma função para cada arquivo, de forma assíncrona. :: Gera 200 invocações e risco de recursão sem necessidade.
- Aumentar o número de tentativas do SDK para dez. :: As chamadas não estão falhando, então novas tentativas não ajudam.
E: Tarefas limitadas por I/O ganham com concorrência dentro da função. O limite evita esgotar sockets: o client do SDK v3 mantém 50 conexões por padrão, valor que pode ser ajustado.

@ 4.3.3 | hard | sns/latest/dg/sns-message-filtering.html
Q: Um tópico do SNS envia todas as mensagens de pedidos a seis filas SQS. O consumidor de cada fila descarta cerca de 90% das mensagens, porque só trata um tipo de pedido. Como reduzir custo e processamento mantendo um único tópico?
- Criar um tópico por tipo de pedido e alterar os publicadores. :: Reduz o descarte, mas o enunciado pede manter um único tópico.
- Aumentar o tamanho do lote de cada consumidor para descartar mais rápido. :: Continua recebendo e pagando por mensagens inúteis.
+ Definir uma filter policy em cada assinatura com o tipo de pedido. :: O SNS entrega a cada fila só as mensagens que combinam com o filtro.
- Converter as filas para FIFO com deduplicação por conteúdo. :: A deduplicação elimina repetidas, e não tipos indesejados.
E: Filter policies avaliam atributos da mensagem ou, com FilterPolicyScope igual a MessageBody, o próprio corpo. O filtro acontece antes da entrega, então a fila não recebe o que seria descartado.

@ 4.3.4 | medium | AmazonCloudFront/latest/DeveloperGuide/UpdatingExistingObjects.html
Q: Depois de cada deploy, usuários de um site servido pelo CloudFront continuam recebendo os arquivos JavaScript antigos por horas. A equipe quer que a versão nova apareça logo e que os arquivos fiquem em cache pelo maior tempo possível. Qual é a prática recomendada?
- Definir TTL zero para todos os arquivos do site. :: Atualiza logo, mas perde quase todo o benefício do cache.
+ Incluir um hash do conteúdo no nome dos arquivos e usar TTL curto apenas no HTML. :: Um arquivo alterado ganha nome novo, e os antigos podem ficar em cache por muito tempo.
- Criar uma distribuição nova a cada deploy e mudar o DNS. :: É lento, trabalhoso e depende da propagação do DNS.
- Invalidar o caminho /* e manter o TTL longo no HTML e nos demais arquivos do site publicado. :: Limpa a borda, mas o navegador do usuário continua com o HTML guardado.
E: Nomes versionados evitam invalidações e também resolvem o cache do navegador. A invalidação fica para casos excepcionais, como remover um arquivo publicado por engano.

@ 4.3.5 | hard | lambda/latest/dg/monitoring-insights.html
Q: Uma função Lambda passou a levar 12 segundos em vez de 3 após um aumento de dados. A equipe não sabe se o limite é memória, CPU ou rede. Qual recurso mostra o uso desses recursos por invocação com o MENOR esforço?
- O AWS Compute Optimizer, consultando a recomendação de memória da função. :: Sugere configurações a partir do histórico, sem detalhar rede e CPU por invocação.
- O campo Duration do relatório REPORT, no fim de cada invocação. :: Mostra tempo e memória máxima, mas não CPU nem rede.
- A métrica ConcurrentExecutions, comparada antes e depois do aumento. :: Indica paralelismo, e não o gargalo de cada execução.
+ O CloudWatch Lambda Insights, habilitado na função por meio da extensão. :: Coleta CPU, memória, disco e rede por invocação.
E: O Lambda Insights é entregue como layer e grava métricas pelo formato EMF. Com o gargalo identificado, decide-se entre mais memória, paralelismo ou lotes menores.

@ 4.3.6 | medium | compute-optimizer/latest/ug/view-lambda-recommendations.html
Q: Uma conta tem 300 funções Lambda, e a equipe quer descobrir quais estão com memória acima ou abaixo do ideal, sem executar testes em cada uma. Qual serviço fornece essas recomendações a partir do uso real?
- AWS Cost Explorer, agrupando o custo por função. :: Mostra quanto cada uma custa, sem indicar a memória adequada.
- AWS X-Ray, com amostragem de 100% em todas as funções. :: Mostra tempos por segmento e não recomenda configuração.
+ AWS Compute Optimizer, consultando as recomendações para funções Lambda. :: Analisa métricas históricas com aprendizado de máquina e sugere o tamanho de memória.
- Amazon Inspector, com a varredura de funções habilitada. :: Procura vulnerabilidades no código e nas dependências.
E: O Compute Optimizer precisa de uma quantidade mínima de invocações recentes para recomendar. Para ajuste fino de uma função crítica, o Lambda Power Tuning testa várias configurações.

@ 2.1.3 | medium | cli/latest/userguide/cli-configure-sso.html
Q: Trinta desenvolvedores usam a AWS CLI com chaves de acesso de usuários do IAM em quatro contas da mesma organização. A segurança quer credenciais temporárias, login com o diretório da empresa e desligamento centralizado de quem sai. Qual solução atende com a MENOR sobrecarga operacional?
- Criar um script que troque as chaves de acesso de todos a cada 90 dias. :: Reduz o tempo de exposição, mas mantém chaves permanentes entre as trocas.
- Criar em cada conta uma role e distribuir o ARN por e-mail aos desenvolvedores. :: Assumir a role ainda exigiria uma credencial de origem de longa duração.
- Compartilhar um único usuário do IAM com MFA por equipe. :: Impede saber quem fez cada ação e dificulta remover uma pessoa.
+ Habilitar o AWS IAM Identity Center com o diretório da empresa e usar aws sso login na CLI. :: Entrega credenciais temporárias por conta e perfil de permissão, com gestão central.
E: O Identity Center associa grupos do diretório a permission sets nas contas. Ao desativar a pessoa no diretório, o acesso a todas as contas termina.

@ 2.3.2 | medium | bedrock/latest/userguide/data-protection.html
Q: O jurídico de uma empresa quer garantias sobre um recurso que envia contratos a um modelo de terceiros pelo Amazon Bedrock. Quais afirmações o desenvolvedor pode fazer com base na documentação da AWS? Selecione DUAS respostas.
+ O conteúdo enviado não é usado para melhorar os modelos base. :: É um compromisso do serviço para entradas e saídas.
- O conteúdo enviado nunca aparece em logs da conta, mesmo com o registro de invocações ativo. :: Se o registro for habilitado, prompts e respostas são gravados no destino escolhido.
- O Bedrock remove automaticamente dados pessoais dos prompts. :: Isso exige configurar um guardrail ou tratar os dados antes do envio.
+ O conteúdo enviado não é compartilhado com o fornecedor do modelo. :: Os fornecedores não têm acesso aos prompts nem às respostas.
- O conteúdo só pode ser processado se a aplicação estiver em uma VPC. :: O endpoint privado é opcional e trata do caminho da rede.
E: Privacidade com IA combina os compromissos do serviço e as escolhas da aplicação: minimizar os dados enviados, restringir a rede, controlar o registro e definir a retenção.

@ 3.3.7 | hard | codedeploy/latest/userguide/deployments-rollback-and-redeploy.html
Q: Uma aplicação Lambda usa o AWS CodeDeploy com deslocamento canary. A equipe quer que a implantação volte sozinha quando a taxa de erros subir durante o deslocamento ou quando um hook de validação falhar. Quais configurações são necessárias? Selecione DUAS respostas.
+ Associar ao deployment group um alarme do CloudWatch sobre os erros da função. :: O CodeDeploy acompanha o alarme e interrompe a implantação quando ele dispara.
- Habilitar o versionamento no bucket que guarda o pacote da função. :: Preserva pacotes antigos, mas não aciona a reversão.
- Configurar a função com reserved concurrency igual a zero em caso de erro. :: Isso bloquearia a função inteira em vez de voltar à versão anterior.
- Aumentar o intervalo do canary para que a equipe acompanhe os painéis. :: Depende de uma pessoa e não reverte automaticamente.
+ Habilitar a reversão automática para falha de implantação e para limite de alarme atingido. :: São os eventos que acionam o rollback no deployment group.
E: Para Lambda, reverter significa devolver o tráfego do alias à versão anterior, o que é imediato. O alarme deve observar a versão nova, para que o erro não seja diluído no tráfego da versão antiga.

@ 4.2.1 | medium | AmazonCloudWatch/latest/logs/Working-with-log-groups-and-streams.html
Q: O custo do CloudWatch Logs de uma aplicação serverless triplicou. As funções gravam o evento completo em nível DEBUG em produção, e os log groups nunca expiram. A equipe precisa manter os erros pesquisáveis por 30 dias e poder ativar o detalhe quando necessário. O que deve fazer?
- Desativar os logs das funções que raramente falham. :: Deixaria a equipe sem informação justamente quando a falha ocorrer.
- Reduzir a memória das funções para diminuir o volume registrado. :: A memória não altera a quantidade de logs.
+ Definir a retenção em 30 dias e controlar o nível de log por configuração, com INFO ou superior em produção. :: Reduz ingestão e armazenamento e permite ligar DEBUG sem mudar o código.
- Mover os log groups para outra Região com preço menor. :: A Lambda grava na própria Região, e a causa do volume continuaria.
E: Log groups criados pela Lambda não expiram por padrão. Boa parte do custo vem da ingestão, por isso o nível de log importa tanto quanto a retenção.
