# DVA-C03 — Simulado 1

@ 1.1.1 | medium | AWSSimpleQueueService/latest/SQSDeveloperGuide/welcome.html
Q: Uma loja virtual recebe pedidos em uma API que chama, de forma síncrona, um serviço de faturamento hospedado em instâncias EC2. Em promoções, o faturamento fica lento, a API devolve erros 5xx e pedidos são perdidos. O faturamento pode ser concluído alguns minutos depois da compra. Qual mudança resolve o problema com o MENOR esforço de alteração no serviço de faturamento?
- Colocar um Application Load Balancer entre a API e o faturamento e aumentar o timeout de inatividade do balanceador. :: O acoplamento continua síncrono; um timeout maior só faz o cliente esperar mais.
+ Publicar cada pedido em uma fila do Amazon SQS e fazer o faturamento consumir as mensagens no próprio ritmo. :: A fila guarda os pedidos durante o pico e separa a disponibilidade da API da velocidade do faturamento.
- Publicar cada pedido em um tópico do Amazon SNS com o endpoint HTTP do faturamento inscrito nele. :: O SNS empurra as mensagens na velocidade em que chegam, então o serviço lento continua sobrecarregado.
- Gravar cada pedido no Amazon ElastiCache e fazer o faturamento ler as chaves novas a cada minuto. :: Cache não é armazenamento durável de trabalho pendente e exige controlar manualmente o que já foi lido.
E: Quando o consumidor é mais lento que o produtor e o resultado pode esperar, uma fila absorve o pico. O consumidor busca mensagens quando tem capacidade (modelo pull), e a mensagem só sai da fila depois de processada e excluída.

@ 1.1.2 | hard | step-functions/latest/dg/connect-to-resource.html
Q: Um endpoint REST do Amazon API Gateway inicia a geração de um relatório que leva de 2 a 4 minutos e passa por três funções Lambda. Os clientes recebem erro 504. Eles aceitam consultar o resultado depois, por um identificador. Qual solução atende ao requisito com a MENOR sobrecarga operacional?
- Aumentar o timeout das três funções Lambda e o timeout da integração do API Gateway para 5 minutos. :: Manter a conexão aberta por minutos é frágil, e o cliente não precisa esperar: ele aceita consultar depois.
- Trocar a API REST por uma API HTTP, que não tem limite de tempo de integração. :: APIs HTTP também têm limite de integração, de no máximo 30 segundos.
+ Integrar o API Gateway diretamente ao StartExecution de um workflow Standard do Step Functions e devolver o ARN da execução. :: A chamada retorna na hora com um identificador, e o workflow coordena as três funções com estado durável.
- Fazer a primeira função invocar as outras duas de forma síncrona e gravar o relatório no Amazon S3, devolvendo a URL do objeto ao cliente no final. :: A primeira função continua bloqueada, paga pelo tempo de espera, e o cliente ainda recebe 504.
E: Trabalho longo atrás de uma API pede o padrão assíncrono: aceitar, devolver um identificador e deixar o cliente consultar. O API Gateway chama o Step Functions sem precisar de uma Lambda intermediária, e DescribeExecution fornece o status.

@ 1.1.3 | medium | sdkref/latest/guide/feature-retry-behavior.html
Q: Centenas de tarefas do Amazon ECS chamam uma API da AWS e, de tempos em tempos, recebem ThrottlingException. O código atual captura o erro e repete a chamada imediatamente, até cinco vezes, e os erros pioram. O que o desenvolvedor deve fazer?
- Aumentar o número de tentativas de cinco para vinte, mantendo a repetição imediata. :: Mais tentativas imediatas aumentam a carga justamente quando o serviço já está limitando.
- Repetir a chamada em um intervalo fixo de um segundo em todas as tarefas. :: As tarefas que falharam juntas voltam juntas, criando novos picos sincronizados.
- Abrir uma conexão nova para cada tentativa, para que a requisição seja atendida por outro servidor. :: O throttling é aplicado por conta e operação, não por conexão.
+ Usar repetição com backoff exponencial e jitter, como faz o modo de retry padrão do AWS SDK. :: O intervalo cresce a cada falha, e o componente aleatório espalha as tentativas no tempo.
E: Backoff exponencial reduz a pressão sobre o serviço, e o jitter evita que muitos clientes repitam ao mesmo tempo. Os SDKs da AWS já implementam os dois; o ajuste costuma ser só maxAttempts e retryMode.

@ 1.1.4 | medium | apigateway/latest/developerguide/api-gateway-method-request-validation.html
Q: Uma API REST do API Gateway encaminha requisições POST a uma função Lambda. Boa parte das invocações termina rapidamente porque o corpo JSON não tem campos obrigatórios. A equipe quer rejeitar essas requisições sem pagar pela invocação e sem escrever código. O que deve ser feito?
+ Criar um modelo em JSON Schema e habilitar no método a validação do corpo da requisição. :: O API Gateway confere o corpo contra o modelo e devolve 400 antes de chamar a integração.
- Criar um Lambda authorizer que confira os campos obrigatórios e negue a requisição com o código 400. :: Continua havendo uma invocação de Lambda, exige código, e authorizers não recebem o corpo da requisição.
- Criar um mapping template na resposta da integração que converta o erro em 400. :: A resposta da integração só existe depois que a função já foi invocada.
- Associar um plano de uso com chave de API ao método POST. :: Planos de uso controlam cota e taxa por cliente, não o conteúdo da requisição.
E: APIs REST validam corpo, cabeçalhos e query string com validadores nativos. O modelo descreve o formato esperado em JSON Schema, e requisições inválidas nem chegam ao backend.

@ 1.1.5 | medium | amazondynamodb/latest/developerguide/Query.Pagination.html
Q: Uma função usa QueryCommand do AWS SDK for JavaScript v3 para listar os pedidos de um cliente no DynamoDB. Para clientes com muitos pedidos, a lista volta incompleta e nenhum erro é registrado. Qual é a causa e a correção?
- A leitura é eventualmente consistente; definir ConsistentRead como true. :: Consistência afeta dados gravados há instantes, e não corta sistematicamente listas longas.
+ Cada resposta traz no máximo 1 MB; repetir a consulta com ExclusiveStartKey enquanto houver LastEvaluatedKey. :: LastEvaluatedKey indica que há mais páginas; o SDK também oferece paginateQuery para isso.
- A tabela está sofrendo throttling; trocar o modo de capacidade para sob demanda. :: Throttling gera exceção, e o enunciado diz que nenhum erro aparece.
- A consulta usa a chave de partição errada; trocar Query por Scan com FilterExpression e juntar os itens na aplicação. :: Scan tem o mesmo limite de 1 MB por página, custa mais, e a consulta já devolve pedidos do cliente certo.
E: Query e Scan devolvem até 1 MB por chamada. Se a resposta tiver LastEvaluatedKey, ainda há dados. Filtros são aplicados depois da leitura, então até uma página vazia pode ter continuação.

@ 1.1.6 | hard | streams/latest/dev/key-concepts.html
Q: Um stream do Amazon Kinesis Data Streams em modo provisionado, com 10 shards, recebe leituras de sensores. A chave de partição é o nome da fábrica, e há três fábricas. Os produtores recebem ProvisionedThroughputExceededException, embora o uso total esteja abaixo da capacidade do stream. A ordem importa apenas dentro de cada sensor. Qual é a melhor correção?
- Dobrar o número de shards, mantendo o nome da fábrica como chave de partição, para distribuir a carga. :: Três valores de chave continuam ocupando no máximo três shards, por mais que existam outros.
- Trocar o consumidor por enhanced fan-out para liberar capacidade de escrita. :: Enhanced fan-out aumenta a vazão de leitura; o erro acontece na escrita.
+ Usar o identificador do sensor como chave de partição, mantendo a quantidade atual de shards. :: A chave de alta cardinalidade distribui os registros e preserva a ordem por sensor.
- Usar um UUID novo como chave de partição em cada registro enviado. :: Distribui bem, mas os registros de um mesmo sensor vão para shards diferentes e perdem a ordem.
E: O hash da chave de partição define o shard, e cada shard aceita 1 MB/s ou 1.000 registros/s na escrita. Poucos valores de chave criam shards quentes. A chave ideal tem muitos valores e coincide com a unidade em que a ordem é necessária.

@ 1.1.7 | medium | apigateway/latest/developerguide/lambda-proxy-binary-media.html
Q: Uma função Lambda com integração proxy em uma API REST do API Gateway gera um PDF e o devolve no corpo da resposta. O cliente baixa um arquivo corrompido. A função monta o PDF corretamente. Quais ações corrigem o problema? Selecione DUAS respostas.
+ Devolver o corpo codificado em base64 com isBase64Encoded igual a true. :: A resposta da Lambda é JSON, então bytes precisam ser serializados como texto em base64.
- Aumentar a memória da função para que o PDF seja transmitido sem cortes. :: O arquivo é gerado corretamente; o problema está na serialização, não em falta de memória.
- Habilitar a compressão de payload da API com o valor mínimo de zero bytes. :: Compressão reduz o tamanho trafegado, mas não ensina a API a tratar binário.
+ Configurar o tipo application/pdf (ou */*) em binaryMediaTypes na API. :: Assim o API Gateway decodifica o base64 e entrega os bytes ao cliente.
- Trocar o cabeçalho Content-Type da resposta para application/json. :: O cliente passaria a receber texto rotulado como JSON, e não um PDF.
E: Payloads binários atravessam a integração proxy em base64. São necessárias as duas partes: a função marca isBase64Encoded, e a API declara quais tipos são binários para fazer a conversão.

@ 1.1.8 | hard | AmazonS3/latest/userguide/EventBridge.html
Q: Quando um arquivo chega a um bucket do Amazon S3, três equipes precisam reagir. Cada uma tem um filtro próprio, e uma delas filtra pelo tamanho do objeto. Uma quarta equipe entrará no próximo mês, em outra conta da AWS. Qual solução exige MENOS manutenção?
- Configurar notificações do S3 para três funções Lambda diferentes, com o mesmo prefixo e sufixo. :: O S3 rejeita notificações com filtros sobrepostos para o mesmo evento, e não filtra por tamanho.
- Enviar as notificações do S3 a uma única função Lambda que verifica as regras e chama cada equipe. :: Funciona, mas o roteamento vira código que precisa ser alterado a cada equipe nova.
- Enviar as notificações do S3 a uma fila SQS consumida pelas três equipes. :: Cada mensagem de uma fila é processada por um consumidor, então as equipes disputariam os eventos.
+ Habilitar o envio de eventos do bucket ao Amazon EventBridge e criar uma regra para cada equipe. :: Cada regra filtra pelo conteúdo do evento, inclusive o tamanho, e pode ter como destino outra conta.
E: Notificações diretas do S3 filtram apenas por prefixo e sufixo. O EventBridge permite padrões sobre qualquer campo do evento, vários destinos independentes, repetição de eventos arquivados e envio entre contas.

@ 1.1.9 | medium | https://kiro.dev/docs/steering/
Q: Uma equipe usa o Kiro para gerar código. O código sugerido funciona, mas ignora os padrões do projeto: AWS SDK v3, Powertools para logs e testes com Jest. Cada pessoa precisa repetir essas regras em todo pedido. Como fazer o Kiro seguir as regras para toda a equipe?
- Cada pessoa deve salvar as regras no arquivo global em ~/.kiro/steering/. :: Arquivos globais ficam na máquina de cada pessoa; não são compartilhados nem versionados com o projeto.
+ Criar arquivos de steering em .kiro/steering/ com os padrões e versioná-los no repositório. :: O steering do workspace é incluído como contexto permanente e acompanha o repositório.
- Criar um hook que rode depois de cada gravação de arquivo e apague o código fora do padrão. :: Hooks reagem a eventos; apagar código não ensina os padrões e atrapalha o trabalho.
- Escrever os padrões no tasks.md da primeira spec criada no projeto. :: O tasks.md lista as tarefas de uma funcionalidade e não vale para as próximas.
E: Steering dá ao assistente conhecimento persistente do projeto, como tecnologias, estrutura e convenções. Specs descrevem uma funcionalidade (requisitos, projeto e tarefas), e hooks automatizam ações disparadas por eventos.

@ 1.1.10 | medium | bedrock/latest/userguide/conversation-inference.html
Q: Um desenvolvedor vai adicionar um assistente a uma aplicação em Node.js com o Amazon Bedrock. A aplicação deve mostrar o texto enquanto ele é gerado, e a equipe quer poder trocar de modelo sem reescrever o formato das requisições. Qual operação deve ser usada?
- InvokeModel, com o corpo no formato nativo do modelo escolhido. :: O corpo muda de um fornecedor para outro, e a resposta só chega completa.
- InvokeModelWithResponseStream, com o corpo no formato nativo do modelo escolhido. :: Transmite aos poucos, mas o formato continua específico de cada modelo.
- CreateModelInvocationJob, com as mensagens em um arquivo no Amazon S3. :: É inferência em lote, assíncrona, inadequada para uma conversa interativa.
+ ConverseStream, com a lista de mensagens no formato comum da API. :: Usa a mesma estrutura de mensagens para os modelos compatíveis e entrega a resposta em partes.
E: Converse e ConverseStream oferecem uma interface única de conversa. Trocar de modelo normalmente é trocar o modelId. A versão Stream devolve eventos com os pedaços do texto.

@ 1.2.1 | hard | lambda/latest/dg/configuration-vpc-internet.html
Q: Uma função Lambda foi conectada às subnets públicas de uma VPC para acessar um banco Amazon RDS privado. O acesso ao banco funciona, mas as chamadas a uma API de pagamentos na internet passaram a dar timeout. Qual solução restabelece o acesso à internet?
- Habilitar a atribuição automática de IP público nas subnets usadas pela função e reiniciar as interfaces de rede dela. :: As interfaces de rede da Lambda não recebem IP público, mesmo em subnets com essa opção.
- Liberar todo o tráfego de entrada no security group da função. :: A função inicia a conexão, então o que importa é a saída; além disso, falta um caminho de rede.
+ Mover a função para subnets privadas cuja rota padrão aponte para um NAT gateway em uma subnet pública. :: O NAT gateway fornece o endereço público e o caminho de saída para a internet.
- Criar um interface VPC endpoint para a API de pagamentos. :: Endpoints alcançam serviços da AWS ou publicados via PrivateLink, não uma API qualquer da internet.
E: Dentro de uma VPC, a Lambda só tem IP privado. Um internet gateway sozinho não basta: em IPv4, a saída exige NAT gateway. Para serviços da AWS, VPC endpoints evitam o NAT.

@ 1.2.2 | medium | lambda/latest/dg/configuration-concurrency.html
Q: Uma função Lambda grava em um banco relacional que suporta no máximo 50 conexões. Em picos, a função chega a centenas de execuções simultâneas e o banco recusa conexões. Outras funções da conta não podem ser prejudicadas. Qual configuração limita o problema de forma direta?
+ Definir a reserved concurrency da função como 50. :: Ela garante e também limita a função a 50 execuções simultâneas.
- Definir a provisioned concurrency da função como 50. :: Mantém 50 ambientes aquecidos, mas não impede que a função passe desse número.
- Reduzir o timeout da função para liberar as conexões mais cedo. :: Encurta execuções lentas, porém não impõe um teto à quantidade simultânea.
- Pedir a redução da cota de concorrência da conta para 50. :: O limite passaria a valer para todas as funções da Região.
E: Reserved concurrency é teto e reserva ao mesmo tempo, sem custo adicional. Provisioned concurrency serve para reduzir cold start. Quando o objetivo é reaproveitar conexões, o RDS Proxy complementa a solução.

@ 1.2.3 | medium | lambda/latest/dg/invocation-async-retain-records.html
Q: O Amazon S3 invoca uma função Lambda a cada upload. Quando a função falha em todas as tentativas, a equipe precisa receber em uma fila SQS o evento original junto com o erro e a pilha de chamadas. Qual configuração atende ao requisito sem alterar o código?
- Configurar a fila SQS como dead-letter queue da função. :: A DLQ recebe o evento original, com poucos dados do erro nos atributos e sem a pilha de chamadas.
- Configurar a redrive policy do bucket do S3 apontando para a fila SQS. :: Redrive policy é um recurso de filas SQS; buckets não têm essa configuração.
+ Configurar a fila SQS como destino on-failure da função. :: O registro enviado ao destino inclui contexto da invocação, payload da requisição e resposta com o erro.
- Configurar um event source mapping entre o bucket e a função com a fila como destino de falha. :: O S3 invoca a Lambda de forma assíncrona e não usa event source mapping.
E: Em invocações assíncronas, a Lambda tenta mais duas vezes por padrão. Destinations são a opção mais completa que a DLQ: aceitam sucesso ou falha e enviam detalhes da execução para SQS, SNS, Lambda, EventBridge ou, em falhas, S3.

@ 1.2.4 | hard | lambda/latest/dg/services-sqs-errorhandling.html
Q: Uma função Lambda processa lotes de 10 mensagens de uma fila SQS padrão. Quando uma mensagem falha, a função lança uma exceção, e as nove que tinham dado certo são processadas de novo, gerando cobranças duplicadas. Qual solução reprocessa apenas as mensagens com falha, mantendo o tamanho do lote?
- Excluir as mensagens bem-sucedidas com DeleteMessage e continuar lançando a exceção ao final do lote quando houver falha. :: Pode funcionar, mas exige código e chamadas extras que o recurso nativo dispensa.
+ Habilitar ReportBatchItemFailures no event source mapping e devolver os messageId com falha em batchItemFailures. :: A Lambda exclui as mensagens que deram certo e só as informadas voltam a ficar visíveis.
- Habilitar BisectBatchOnFunctionError no event source mapping. :: Essa opção existe para streams do Kinesis e do DynamoDB, não para filas SQS.
- Aumentar o visibility timeout da fila para seis vezes o timeout da função. :: Evita reentrega durante o processamento, mas uma exceção continua devolvendo o lote inteiro.
E: Sem resposta parcial, qualquer exceção faz o lote inteiro voltar à fila. Com ReportBatchItemFailures, uma lista vazia significa sucesso total. Mesmo assim, o processamento precisa ser idempotente, porque filas padrão entregam ao menos uma vez.

@ 1.3.1 | medium | amazondynamodb/latest/developerguide/time-to-live-ttl-streams.html
Q: Uma tabela do DynamoDB guarda sessões que perdem a utilidade após 30 dias. A empresa quer remover os itens antigos sem consumir capacidade de escrita e guardar uma cópia de cada item removido no Amazon S3. Qual solução tem a MENOR sobrecarga operacional?
- Agendar uma função Lambda diária que faça Scan, copie os itens vencidos para o S3 e os exclua em lotes de 25 com BatchWriteItem. :: Consome capacidade de leitura e escrita e cria código para manter.
- Criar uma regra de S3 Lifecycle que expire os itens da tabela após 30 dias. :: S3 Lifecycle atua sobre objetos do S3, não sobre itens do DynamoDB.
- Ativar o point-in-time recovery da tabela e deixar os itens antigos onde estão. :: PITR serve para restaurar a tabela; não remove itens nem os arquiva.
+ Ativar o TTL da tabela e uma função Lambda que leia do DynamoDB Streams as remoções feitas pelo TTL e grave no S3. :: O TTL exclui sem consumir capacidade de escrita, e o stream entrega a imagem antiga do item.
E: O TTL usa um atributo numérico com horário em epoch, em segundos. A remoção normalmente ocorre em alguns dias após o vencimento, então consultas devem filtrar itens vencidos. No stream, a remoção pelo TTL é identificada pelo principal dynamodb.amazonaws.com.

@ 1.3.2 | medium | AmazonElastiCache/latest/dg/elasticache-use-cases.html
Q: Um jogo online precisa manter um ranking com milhões de jogadores, atualizado a cada partida, e mostrar as 100 primeiras posições em menos de um milissegundo. A fonte definitiva das pontuações já está em outro banco. Qual armazenamento é o mais adequado ao ranking?
- Amazon RDS com um índice na coluna de pontuação e réplicas de leitura. :: Entrega ordenação correta, mas a latência fica em milissegundos e as réplicas têm atraso.
- Amazon S3 com um objeto por jogador e consultas pelo Amazon Athena. :: Consultas do Athena levam segundos; o serviço é para análise.
+ Amazon ElastiCache (Valkey ou Redis OSS) usando um sorted set com a pontuação. :: O sorted set mantém a ordenação em memória e devolve faixas do ranking em submilissegundos.
- Amazon DynamoDB com o jogador como chave de partição e Scan ordenado pela pontuação. :: Scan não ordena resultados e leria a tabela inteira a cada consulta.
E: O padrão de acesso define o banco. Rankings, contadores e sessões de altíssima velocidade combinam com estruturas em memória; ZADD e ZRANGE com REV resolvem o caso com um comando cada.

@ 1.3.3 | hard | AmazonElastiCache/latest/dg/Strategies.html
Q: Uma aplicação usa lazy loading com ElastiCache na frente do Amazon RDS. Usuários reclamam de ver preços antigos logo depois de uma alteração. A leitura é muito mais frequente que a escrita, e nem todos os produtos são consultados. Qual combinação reduz dados desatualizados sem encher o cache com itens que ninguém lê?
- Remover o TTL das chaves para que os preços permaneçam mais tempo no cache. :: Sem expiração, os valores antigos ficariam por ainda mais tempo.
+ Atualizar o cache a cada gravação de preço (write-through) e definir TTL nas chaves. :: A gravação mantém o valor atual, e o TTL descarta o que não é lido.
- Carregar a tabela inteira de produtos no cache a cada hora por um job agendado. :: Ocupa memória com itens não consultados e mantém preços antigos por até uma hora.
- Trocar o lazy loading por leituras em uma réplica do RDS, mantendo o cache para escritas. :: Réplicas também têm atraso, e um cache usado só para escrita não acelera leituras.
E: Lazy loading guarda só o que foi pedido, mas pode servir dados antigos. Write-through mantém o cache atual, mas grava itens que talvez não sejam lidos. O TTL equilibra os dois.

@ 1.3.4 | medium | amazondynamodb/latest/developerguide/bp-partition-key-design.html
Q: Uma tabela do DynamoDB para uma votação ao vivo usa como chave de partição o candidato e, como chave de ordenação, o horário. São apenas cinco candidatos, e as gravações sofrem throttling mesmo em modo sob demanda. Qual alteração resolve o problema de escrita?
- Criar um índice secundário global com o horário como chave de partição. :: As gravações na tabela base continuam concentradas, e o índice acrescenta mais escrita.
- Ativar o DynamoDB Accelerator (DAX) para absorver as gravações. :: O DAX é um cache de leitura com write-through; toda escrita ainda chega à mesma partição.
- Trocar as gravações por leituras fortemente consistentes. :: Consistência é opção de leitura e não altera a distribuição das escritas.
+ Acrescentar um sufixo calculado à chave de partição, como candidato#1 a candidato#50, e somar os shards na leitura. :: O write sharding espalha as gravações de cada candidato por várias partições.
E: Cada partição suporta até 1.000 unidades de escrita por segundo. Uma chave com poucos valores concentra tudo. Com write sharding, a leitura precisa consultar os sufixos e agregar o resultado.

@ 1.3.4 | hard | amazondynamodb/latest/developerguide/GSI.html
Q: Uma tabela do DynamoDB tem userId como chave de partição e orderId como chave de ordenação. Uma tela nova precisa listar pedidos por status, em ordem de data, e tolera alguns segundos de atraso. A tabela já está em produção com muitos dados. Qual é a solução mais eficiente?
- Criar um índice secundário local com status como chave de ordenação. :: LSI só pode ser criado junto com a tabela e mantém userId como chave de partição.
- Fazer Scan com FilterExpression em status e ordenar o resultado na aplicação, guardando a lista pronta em cache. :: O Scan lê a tabela toda e cobra pelos itens descartados pelo filtro.
+ Criar um índice secundário global com status como chave de partição e a data como chave de ordenação. :: GSIs podem ser adicionados depois, aceitam outra chave de partição e permitem Query ordenada.
- Fazer Query com FilterExpression em status, sem informar userId. :: Query exige a igualdade na chave de partição.
E: GSI atende a um padrão de acesso com chave de partição diferente e tem consistência eventual, o que o enunciado aceita. Se um status concentrar muitas gravações, vale combinar com sharding da chave.

@ 1.3.4 | hard | amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html
Q: Duas execuções simultâneas de uma função leem o mesmo item de estoque do DynamoDB, com quantidade 1, e as duas gravam quantidade 0. O último produto foi vendido duas vezes. Qual mudança impede o problema com o MENOR custo de latência?
+ Usar UpdateItem com a expressão quantidade = quantidade - 1 e a condição quantidade > 0. :: A verificação e a gravação ocorrem de forma atômica; a segunda chamada falha na condição.
- Ler o item com ConsistentRead igual a true antes de gravar o novo valor. :: As duas execuções ainda podem ler 1 antes que qualquer uma grave.
- Gravar o item com BatchWriteItem para agrupar as duas alterações. :: BatchWriteItem não aceita condições nem isola uma leitura anterior.
- Aguardar um intervalo aleatório entre a leitura e a gravação. :: Diminui a chance de colisão, mas não elimina a condição de corrida.
E: Escritas condicionais resolvem corridas sem bloqueio. A segunda execução recebe ConditionalCheckFailedException e trata a venda como indisponível. Transações só seriam necessárias para alterar vários itens juntos.

@ 2.1.1 | medium | cognito/latest/developerguide/cognito-identity.html
Q: Um aplicativo móvel autentica usuários com um provedor SAML corporativo por meio de um user pool do Amazon Cognito. Depois do login, o aplicativo precisa enviar arquivos diretamente ao Amazon S3 com credenciais temporárias, cada usuário em sua própria pasta. O que falta configurar?
- Um segundo user pool dedicado ao S3, com grupos para cada usuário. :: User pools emitem tokens JWT; eles não fornecem credenciais da AWS.
- Uma chave de acesso do IAM por usuário, entregue em um atributo personalizado do token e limitada à pasta dele no bucket do S3. :: Chaves de longa duração em um aplicativo são inseguras e difíceis de rotacionar.
+ Um identity pool que troque o token do user pool por credenciais do AWS STS associadas a uma role do IAM. :: O identity pool entrega credenciais temporárias, e a policy da role pode usar a identidade do usuário no caminho.
- Um Lambda authorizer que devolva a policy de acesso ao S3 para o aplicativo. :: Authorizers controlam chamadas ao API Gateway, não requisições diretas ao S3.
E: User pool responde quem é o usuário; identity pool responde quais credenciais da AWS ele recebe. A variável cognito-identity.amazonaws.com:sub na policy limita cada pessoa à própria pasta.

@ 2.1.2 | hard | IAM/latest/UserGuide/reference_policies_evaluation-logic.html
Q: Uma role tem uma policy que permite s3:* em todos os recursos. A role também tem uma permissions boundary que permite apenas s3:GetObject e s3:ListBucket. O bucket, na mesma conta, não tem bucket policy. Uma aplicação com essa role tenta executar PutObject. O que acontece?
- A gravação é permitida, porque a policy de identidade concede s3:*. :: A policy concede, mas a boundary limita o máximo que a role pode exercer.
+ A gravação é negada, porque a boundary não inclui s3:PutObject. :: A permissão efetiva é a interseção entre a policy de identidade e a boundary.
- A gravação é permitida, porque boundaries só valem para usuários do IAM. :: Permissions boundaries se aplicam a usuários e a roles.
- A gravação é negada, porque o bucket precisa de uma bucket policy para roles. :: Na mesma conta, a permissão de identidade basta quando nada mais a limita.
E: Uma permissions boundary nunca concede acesso: ela define o teto. Para a ação funcionar, tanto a policy quanto a boundary precisam permiti-la, e nenhum Deny explícito pode existir.

@ 2.1.2 | medium | apigateway/latest/developerguide/apigateway-integrate-with-cognito.html
Q: Uma API REST do API Gateway deve aceitar apenas usuários autenticados em um user pool do Cognito, e uma rota administrativa só pode ser chamada com um escopo OAuth específico. A equipe não quer manter código de validação de tokens. Qual opção atende aos requisitos?
- Um Lambda authorizer do tipo TOKEN que valide a assinatura do JWT com as chaves públicas do user pool e confira o escopo exigido na rota. :: Funciona, mas exige escrever e manter o código que o enunciado quer evitar.
- Autorização IAM com assinatura Signature Version 4 nas chamadas. :: Exige credenciais da AWS no cliente e não avalia escopos OAuth.
- Chaves de API associadas a um plano de uso por usuário. :: Chaves de API identificam clientes para cotas e não são um mecanismo de autenticação.
+ Um authorizer do Cognito, com o escopo OAuth exigido no método administrativo e o access token enviado pelo cliente. :: A validação do token é nativa, e o escopo configurado no método é conferido no access token.
E: O authorizer do Cognito verifica assinatura, validade e emissor sem código. Quando o método define escopos OAuth, o cliente precisa enviar o access token; sem escopos, usa-se o ID token.

@ 2.1.3 | medium | sdk-for-javascript/v3/developer-guide/setting-credentials-node.html
Q: Uma aplicação em instâncias EC2 lê chaves de acesso de um usuário do IAM em um arquivo de configuração da imagem. Uma auditoria exigiu eliminar credenciais de longa duração. A aplicação usa o AWS SDK sem configuração especial. Qual é a correção com MENOS alterações?
+ Associar às instâncias um instance profile com a role adequada e remover as chaves do arquivo. :: O SDK busca as credenciais temporárias no serviço de metadados e as renova sozinho.
- Guardar as chaves de acesso no AWS Secrets Manager e buscá-las na inicialização da aplicação, com rotação a cada 30 dias. :: As chaves de longa duração continuam existindo, e buscar o segredo também exige credenciais.
- Passar as chaves de acesso por variáveis de ambiente definidas no user data. :: Muda o lugar das chaves, sem eliminá-las, e o user data pode ser lido na instância.
- Criptografar o arquivo de configuração com uma chave do AWS KMS. :: Protege o arquivo em repouso, mas as credenciais permanentes seguem em uso.
E: Em EC2, ECS e Lambda, o caminho recomendado é uma role. A cadeia padrão de credenciais do SDK encontra a role automaticamente, desde que não existam chaves em variáveis ou arquivos, que têm precedência.

@ 2.1.4 | hard | AmazonS3/latest/userguide/using-presigned-url.html
Q: Uma função Lambda gera URLs pré-assinadas do S3 com validade de 24 horas. Usuários relatam que alguns links param de funcionar muito antes desse prazo, com o erro ExpiredToken. O relógio e a permissão da role estão corretos. Qual é a causa?
- URLs pré-assinadas têm validade máxima de 12 horas em qualquer situação. :: Pela CLI e pelos SDKs, a validade pode chegar a sete dias.
- O bucket bloqueia acesso público, o que invalida URLs pré-assinadas. :: O Block Public Access não impede requisições assinadas por um principal autorizado.
+ A URL foi assinada com as credenciais temporárias da role e deixa de valer quando elas expiram. :: A URL dura o menor prazo entre a validade pedida e a das credenciais que a assinaram.
- O objeto foi criptografado com SSE-KMS, que não aceita URLs pré-assinadas com validade maior que a da data key. :: SSE-KMS funciona com URLs pré-assinadas por Signature Version 4, com permissão na chave.
E: Uma URL pré-assinada carrega a autoridade de quem a assinou. Com credenciais de role, ela morre junto com a sessão. Quando o prazo precisa ser longo, é melhor gerar a URL no momento do uso ou servir pelo CloudFront com URL assinada.

@ 2.1.6 | medium | lambda/latest/dg/access-control-resource-based.html
Q: Um bucket do Amazon S3 foi configurado para invocar uma função Lambda a cada upload, por meio de um template próprio. A role de execução da função permite ler o bucket, mas a função nunca é invocada. Qual permissão está faltando?
- Permissão lambda:InvokeFunction na role de execução da função, com o ARN do bucket na condição aws:SourceArn da policy. :: A role de execução define o que a função pode fazer, e não quem pode chamá-la.
- Permissão s3:PutBucketNotification na role de execução da função. :: Essa ação configura notificações e não autoriza a invocação.
- Uma bucket policy que permita à função executar s3:GetObject. :: A leitura já está permitida pela role, e o problema acontece antes dela.
+ Uma policy baseada em recurso na função que permita lambda:InvokeFunction ao principal s3.amazonaws.com. :: Serviços que invocam a Lambda precisam ser autorizados na policy da própria função.
E: São duas direções distintas. A role de execução cobre as chamadas que a função faz. A policy de recurso cobre quem a invoca; use aws:SourceArn e aws:SourceAccount para restringir ao bucket correto.

@ 2.1.7 | hard | IAM/latest/UserGuide/id_roles_common-scenarios_third-party.html
Q: Uma empresa de monitoramento acessa as contas da AWS dos clientes assumindo uma role em cada conta. Um cliente mal-intencionado poderia informar o ARN da role de outro cliente e obter os dados dele pela ferramenta. Qual mecanismo evita esse ataque?
- Exigir MFA na trust policy da role de cada cliente. :: O acesso é feito por um sistema, e o MFA não vincula a sessão a um cliente específico.
+ Gerar um external ID único por cliente e exigi-lo na condição sts:ExternalId da trust policy. :: A role só é assumida quando a ferramenta informa o identificador daquele cliente.
- Reduzir a duração máxima da sessão da role para 15 minutos e registrar todas as chamadas AssumeRole no CloudTrail. :: Encurta a janela de uso, mas não impede assumir a role errada.
- Renomear as roles dos clientes com um sufixo aleatório difícil de adivinhar. :: O ARN não é tratado como segredo, então ocultá-lo não é um controle confiável.
E: É o problema do confused deputy: um serviço confiável é induzido a agir em nome de outra pessoa. O external ID é definido pela empresa terceira, é único por cliente e aparece na trust policy.

@ 2.2.1 | medium | AmazonS3/latest/userguide/UsingKMSEncryption.html
Q: Uma empresa precisa que os objetos de um bucket do S3 sejam criptografados com uma chave que ela controle, com registro no AWS CloudTrail de cada uso da chave. O volume de requisições é muito alto, e o custo do AWS KMS preocupa. Qual configuração atende a tudo?
- SSE-S3 com bucket key habilitada. :: Com SSE-S3, a chave é gerenciada pelo S3, sem controle do cliente nem registro de uso no KMS.
- SSE-C com a chave enviada em cada requisição. :: O cliente gerencia a chave fora do KMS, então não há registro de uso da chave no CloudTrail.
+ SSE-KMS com uma chave gerenciada pelo cliente e S3 Bucket Keys habilitado. :: A empresa controla a chave, o CloudTrail registra o uso, e o Bucket Keys reduz as chamadas ao KMS.
- SSE-KMS com a chave aws/s3 e Block Public Access habilitado. :: A chave gerenciada pela AWS não permite alterar a policy, e o bloqueio público não trata custo.
E: O S3 Bucket Keys usa uma chave intermediária no nível do bucket e diminui bastante as requisições ao KMS. A chave gerenciada pelo cliente permite definir key policy, rotação e desativação.

@ 2.2.3 | hard | kms/latest/developerguide/concepts.html
Q: Uma aplicação precisa criptografar arquivos de 200 MB antes de enviá-los ao S3, para que o conteúdo já saia cifrado do servidor. A chave mestra deve permanecer no AWS KMS. Qual é a sequência correta?
- Chamar Encrypt no KMS enviando o arquivo inteiro e gravar o resultado no S3. :: Encrypt aceita no máximo 4 KB de dados com chave simétrica.
- Enviar o arquivo ao S3 com o cabeçalho de SSE-KMS e o ID da chave. :: É criptografia no lado do servidor: o conteúdo sai do servidor da aplicação sem cifra própria.
- Exportar a chave do KMS, criptografar o arquivo localmente e apagar a chave exportada do servidor depois de enviar o arquivo cifrado ao bucket. :: O material de chaves simétricas do KMS não pode ser exportado.
+ Chamar GenerateDataKey, cifrar o arquivo com a chave em texto claro, descartá-la e guardar a chave cifrada junto do arquivo. :: É a criptografia de envelope: o KMS só protege a data key, que é pequena.
E: Para ler o arquivo, a aplicação envia a data key cifrada ao Decrypt, recebe a versão em texto claro e decifra localmente. O AWS Encryption SDK implementa esse processo inteiro.

@ 2.2.4 | hard | kms/latest/developerguide/key-policy-modifying-external-accounts.html
Q: Uma função Lambda na conta A precisa ler objetos de um bucket da conta B criptografados com uma chave do KMS gerenciada pelo cliente, também da conta B. A bucket policy já permite s3:GetObject à role da função, e a policy da role permite a leitura do bucket. A chamada retorna AccessDenied. O que falta? Selecione DUAS respostas.
+ Permitir kms:Decrypt à role da função na key policy da conta B. :: O acesso entre contas depende de a key policy autorizar o principal externo.
- Habilitar a rotação automática da chave na conta B. :: Rotação troca o material da chave e não altera quem pode usá-la.
+ Permitir kms:Decrypt no ARN dessa chave na policy da role da conta A. :: Entre contas, a identidade também precisa da permissão na própria conta.
- Copiar o ID da chave para uma variável de ambiente da função. :: Em leituras, o S3 identifica sozinho a chave usada no objeto.
- Conceder kms:GenerateDataKey à role da função na conta A. :: Essa permissão é usada na gravação de objetos com SSE-KMS, não na leitura.
E: Acesso entre contas a uma chave do KMS exige autorização dos dois lados: a key policy na conta dona da chave e a policy do IAM na conta de quem usa. Chaves gerenciadas pela AWS não permitem uso entre contas.

@ 2.2.2 | medium | AmazonCloudFront/latest/DeveloperGuide/cnames-and-https-requirements.html
Q: Uma equipe criou um certificado público no AWS Certificate Manager em sa-east-1 para um domínio próprio. Ao configurar esse domínio em uma distribuição do Amazon CloudFront, o certificado não aparece na lista. O que deve ser feito?
+ Solicitar o certificado no ACM da Região us-east-1 e associá-lo à distribuição. :: O CloudFront só usa certificados do ACM emitidos ou importados em us-east-1.
- Exportar o certificado de sa-east-1 e importá-lo no IAM da mesma conta para uso global. :: É um caminho manual que perde a renovação automática e não é necessário.
- Alterar a classe de preço da distribuição para incluir a América do Sul. :: A classe de preço escolhe locais de borda e não afeta a origem do certificado.
- Trocar a validação do certificado de DNS para e-mail. :: O método de validação não muda a Região em que o certificado está disponível.
E: Certificados do ACM são regionais. Para um Application Load Balancer, o certificado fica na Região do balanceador; para o CloudFront, sempre em us-east-1. Com validação por DNS, a renovação é automática.

@ 2.2.6 | medium | AmazonCloudWatch/latest/logs/mask-sensitive-log-data.html
Q: Registros de uma aplicação no CloudWatch Logs podem conter números de documento e e-mails de clientes. A equipe de suporte precisa ler os logs sem ver esses dados, e um grupo pequeno de auditores deve poder vê-los. Qual solução exige MENOS desenvolvimento?
- Criptografar o log group com uma chave do KMS e dar kms:Decrypt só aos auditores da empresa. :: Sem acesso à chave, o suporte não conseguiria ler nenhum log.
- Exportar os logs para o S3 e executar o Amazon Macie todos os dias. :: O Macie localiza dados sensíveis no S3, mas não os mascara nos logs lidos pelo suporte.
+ Criar uma data protection policy no log group e conceder logs:Unmask apenas aos auditores. :: O CloudWatch Logs mascara os dados identificados, e só quem tem Unmask vê o valor original.
- Criar um metric filter que substitua os dados por asteriscos. :: Metric filters geram métricas a partir dos logs; não alteram o conteúdo.
E: A política usa identificadores de dados prontos ou personalizados e mascara a saída no console, no Logs Insights e em subscription filters. Ela vale para eventos recebidos após a criação, não para os antigos.

@ 2.2.7 | medium | secretsmanager/latest/userguide/rotating-secrets.html
Q: Uma função Lambda usa a senha de um banco Amazon RDS guardada em uma variável de ambiente. A política de segurança exige troca automática da senha a cada 30 dias, sem novo deploy. Qual solução tem a MENOR sobrecarga operacional?
- Guardar a senha como SecureString no Parameter Store e trocá-la com uma função própria agendada a cada 30 dias. :: Atende, mas a rotação precisa ser escrita e mantida pela equipe.
+ Guardar a senha no AWS Secrets Manager com rotação automática e buscá-la no código, com cache. :: O serviço tem rotação integrada ao RDS, e a função lê o valor atual sem novo deploy.
- Criptografar a variável de ambiente com uma chave do KMS com rotação automática. :: A rotação do KMS troca a chave de criptografia, e a senha do banco continua a mesma.
- Guardar a senha no AWS AppConfig e publicar uma nova versão a cada 30 dias. :: O AppConfig distribui configuração e não altera a senha no banco.
E: Secrets Manager e Parameter Store guardam segredos; a rotação integrada é o diferencial do Secrets Manager. O cache (biblioteca ou extensão da Lambda) reduz latência e custo de chamadas.

@ 2.3.2 | medium | bedrock/latest/userguide/vpc-interface-endpoints.html
Q: Uma aplicação em subnets privadas, sem acesso à internet, precisa chamar a operação Converse do Amazon Bedrock. A política da empresa exige que os prompts não passem pela internet pública. Qual configuração atende ao requisito?
- Um gateway VPC endpoint para o Amazon Bedrock na tabela de rotas das subnets. :: Gateway endpoints existem apenas para S3 e DynamoDB.
- Um NAT gateway com um security group que só libere os endereços do Bedrock na Região. :: O tráfego sairia para endpoints públicos, e NAT gateways não usam security group.
- Um interface VPC endpoint para o serviço bedrock (plano de controle). :: Esse endpoint atende operações de gerenciamento, não as de inferência.
+ Um interface VPC endpoint para o serviço bedrock-runtime, com DNS privado habilitado. :: A inferência usa o bedrock-runtime, e o DNS privado dispensa mudanças no código.
E: O Bedrock tem endpoints separados para gerenciamento (bedrock), inferência (bedrock-runtime) e agentes. Com PrivateLink, o tráfego permanece na rede da AWS, e a endpoint policy pode restringir modelos e principais.

@ 2.3.3 | hard | bedrock/latest/userguide/guardrails.html
Q: Um assistente com o Amazon Bedrock deve recusar perguntas sobre investimentos, esconder CPF e e-mail nas respostas e resistir a tentativas de fazer o modelo ignorar suas instruções. A equipe quer aplicar as mesmas regras a modelos diferentes. Qual solução atende aos requisitos?
- Escrever todas as regras no system prompt e repeti-las para cada modelo. :: Instruções podem ser contornadas por injeção de prompt e não garantem mascaramento.
+ Configurar um guardrail com denied topics, filtros de informação sensível e filtro de prompt attack. :: O guardrail é avaliado fora do modelo e pode ser usado com vários modelos.
- Filtrar as respostas com expressões regulares em uma função Lambda após cada chamada ao modelo escolhido. :: Ajuda com formatos fixos, mas não reconhece temas nem ataques ao prompt.
- Reduzir a temperatura do modelo a zero para impedir respostas indevidas. :: A temperatura controla a variação do texto e não é um controle de segurança.
E: O Amazon Bedrock Guardrails reúne filtros de conteúdo, tópicos negados, palavras, dados sensíveis (bloquear ou mascarar) e verificação de fundamentação. A operação ApplyGuardrail avalia textos mesmo sem chamar um modelo.

@ 2.3.4 | hard | bedrock-agentcore/latest/devguide/runtime-sessions.html
Q: Um agente de IA hospedado no Amazon Bedrock AgentCore Runtime atende vários clientes e pode solicitar reembolsos por uma ferramenta. A equipe precisa garantir que os dados de um cliente nunca apareçam para outro e que reembolsos altos só ocorram com aprovação de uma pessoa. Quais ações atendem aos requisitos? Selecione DUAS respostas.
+ Usar um runtimeSessionId diferente para cada conversa de cada cliente. :: Cada sessão do Runtime roda em um ambiente isolado, com memória e sistema de arquivos próprios.
- Incluir no prompt a instrução de nunca revelar dados de outros clientes. :: Uma instrução não isola memória nem arquivos e pode ser contornada.
- Conceder à role do agente permissão de administrador para evitar falhas nas ferramentas. :: Amplia o impacto de um erro e contraria o menor privilégio.
- Compartilhar uma sessão entre os clientes para aproveitar o contexto já carregado. :: Mistura os dados dos clientes, que é exatamente o risco descrito.
+ Exigir uma etapa de aprovação humana antes de a ferramenta executar reembolsos acima do limite. :: O controle é aplicado fora do modelo, antes da ação sensível.
E: Segurança de agentes combina isolamento de sessão, permissões mínimas por ferramenta e aprovação humana para ações sensíveis. O modelo apenas pede a ferramenta; quem decide se ela executa é o código ou a política em volta dele.

@ 2.3.5 | hard | bedrock/latest/userguide/model-invocation-logging.html
Q: Uma equipe habilitou o registro de invocações de modelo do Amazon Bedrock no CloudWatch Logs para depuração. Um guardrail já mascara dados pessoais nas respostas ao usuário, mas os dados aparecem em texto claro nos logs. Qual é a explicação e a correção adequada?
- O guardrail está em versão de rascunho; publicar uma versão faz os logs saírem mascarados. :: A versão publicada também não mascara o registro de invocações.
- Os logs só são mascarados quando o destino é o S3; trocar o destino resolve. :: O destino não altera o conteúdo, e o S3 guardaria os mesmos dados.
+ O guardrail não mascara o registro de invocações; aplicar uma data protection policy no log group e restringir o acesso. :: A proteção dos logs é uma camada separada, com mascaramento próprio no CloudWatch Logs.
- O registro de invocações ignora o KMS; criptografar o log group remove os dados pessoais. :: A criptografia protege em repouso, mas quem pode ler o log ainda vê os dados.
E: O registro de invocações fica desligado por padrão e, quando ativo, grava entrada e saída completas. Trate esse destino como dado sensível: mascaramento, acesso mínimo, retenção curta e criptografia.

@ 3.1.1 | medium | lambda/latest/dg/chapter-layers.html
Q: Doze funções Lambda em Node.js empacotam a mesma biblioteca interna de 30 MB. Cada correção na biblioteca exige gerar e publicar doze pacotes grandes. Como reduzir os pacotes e padronizar a versão da biblioteca?
- Gravar a biblioteca no Amazon EFS e montar o sistema de arquivos em todas as funções que a utilizam. :: Funciona, mas exige VPC e adiciona latência e infraestrutura.
- Baixar a biblioteca do Amazon S3 no início de cada invocação. :: Aumenta o tempo de execução e cria um ponto de falha a cada chamada.
- Colocar a biblioteca em uma variável de ambiente compartilhada. :: Variáveis de ambiente somam no máximo 4 KB por função.
+ Publicar a biblioteca como uma Lambda layer e referenciar a versão da layer nas funções. :: A layer é extraída em /opt e compartilhada, então cada função publica só o próprio código.
E: Layers têm versões imutáveis: publicar uma correção gera uma versão nova, que cada função passa a referenciar. O limite é de cinco layers por função e 250 MB descompactados no total.

@ 3.1.2 | medium | AmazonECR/latest/userguide/LifecyclePolicies.html
Q: Um repositório do Amazon ECR acumula centenas de imagens de builds, e o custo de armazenamento cresce. A equipe quer manter as 20 imagens mais recentes de release, excluir imagens sem tag após 7 dias e impedir que uma tag publicada seja sobrescrita. O que deve ser configurado?
- Uma regra do EventBridge que chame uma função para apagar imagens, com replicação entre Regiões. :: Cria código para algo nativo, e a replicação não impede sobrescrever tags.
+ Uma lifecycle policy no repositório e a imutabilidade de tags. :: A policy expira imagens por quantidade ou idade, e a imutabilidade impede reutilizar uma tag.
- Uma regra de S3 Lifecycle no bucket onde o ECR guarda as camadas. :: Esse bucket é gerenciado pelo ECR e não fica acessível para configuração.
- Varredura de imagens a cada push e uma repository policy restritiva. :: A varredura procura vulnerabilidades; nenhuma das duas controla retenção ou tags.
E: Lifecycle policies avaliam regras por prioridade, com seleção por status de tag, prefixo, contagem ou idade. Tags imutáveis dão rastreabilidade: a mesma tag sempre aponta para a mesma imagem.

@ 3.1.4 | medium | appconfig/latest/userguide/what-is-appconfig.html
Q: Uma equipe quer ativar uma funcionalidade para os usuários aos poucos, durante 30 minutos, sem novo deploy de código. Se um alarme do CloudWatch disparar, a configuração anterior deve voltar sozinha. Qual serviço atende diretamente a esses requisitos?
+ AWS AppConfig, com uma estratégia de implantação gradual e um monitor de alarme no ambiente. :: Distribui a configuração aos poucos e reverte automaticamente se o alarme disparar.
- AWS Systems Manager Parameter Store, com uma nova versão do parâmetro. :: O novo valor vale para todos de uma vez, e não há reversão ligada a alarmes.
- AWS Lambda, com uma variável de ambiente por funcionalidade e aliases para dividir o tráfego entre versões. :: Alterar a variável exige atualizar a função e publicar versão, com reversão manual.
- AWS Secrets Manager, com a rotação do valor a cada 30 minutos. :: Rotação troca segredos; não serve para liberar funcionalidades gradualmente.
E: O AppConfig trata configuração como implantação: valida o conteúdo, distribui em etapas e monitora alarmes. É o serviço indicado para feature flags e ajustes operacionais.

@ 3.1.5 | hard | apigateway/latest/developerguide/stage-variables.html
Q: Uma API REST do API Gateway tem os stages dev e prod. Cada stage deve invocar o alias correspondente da mesma função Lambda, sem duplicar a API. O desenvolvedor usou a variável de stage no ARN da integração, e o teste em prod retorna erro 500 por falta de permissão. O que falta?
- Criar um deployment separado da API para cada alias da função. :: Cada stage já aponta para um deployment; o erro é de permissão.
- Conceder à role de execução da função a permissão apigateway:Invoke nos dois stages da API. :: A role de execução não controla quem pode invocar a função.
+ Adicionar, na policy de recurso de cada alias, a permissão para o API Gateway invocá-lo. :: Com variável de stage, o console não cria a permissão automaticamente, e cada alias precisa da sua.
- Marcar a variável de stage como criptografada nas configurações do stage. :: Variáveis de stage não têm essa opção e não interferem na autorização.
E: A integração usa um ARN como arn:...:function:pedidos:${stageVariables.alias}. A permissão lambda:InvokeFunction precisa existir para cada qualificador, com add-permission e --qualifier.

@ 3.2.1 | medium | serverless-application-model/latest/developerguide/using-sam-cli-local-invoke.html
Q: Um desenvolvedor quer testar no próprio computador uma função Lambda definida em um template do AWS SAM, com um evento de teste igual ao que o Amazon S3 envia, antes de qualquer deploy. Quais comandos atendem ao objetivo?
- sam deploy --guided, seguido de sam logs --tail. :: Publica a função na conta, o que o enunciado quer evitar.
+ sam local generate-event s3 put, seguido de sam local invoke com o arquivo gerado. :: O primeiro cria o JSON do evento, e o segundo executa a função em um contêiner local.
- sam validate, seguido de sam package. :: Validam e empacotam o template, sem executar a função.
- sam local start-api, seguido de um PUT para o endereço local com o arquivo que seria enviado ao bucket. :: Simula o API Gateway, então o evento recebido teria outro formato.
E: O SAM CLI usa imagens que reproduzem o ambiente da Lambda. Chamadas a serviços da AWS feitas pela função durante o teste local usam as credenciais do desenvolvedor e atingem recursos reais.

@ 3.2.2 | medium | apigateway/latest/developerguide/how-to-mock-integration.html
Q: A equipe de frontend precisa começar a integrar com uma API REST cujo backend só ficará pronto em três semanas. As respostas devem ter o formato combinado, com alguns códigos de erro. Qual opção custa menos e fica pronta mais rápido?
- Criar funções Lambda provisórias que devolvam o JSON combinado para cada rota e cada código de erro. :: Funciona, mas exige código, deploy e pagamento por invocação.
- Subir um servidor de testes em uma instância EC2 pequena. :: Acrescenta infraestrutura para manter durante as três semanas.
- Habilitar o cache da API com as respostas esperadas. :: O cache guarda respostas do backend, que ainda não existe.
+ Configurar integrações do tipo MOCK no API Gateway, com mapping templates para cada resposta. :: A própria API devolve respostas definidas, sem backend.
E: A integração MOCK responde a partir do template, inclusive com status diferentes conforme a requisição. Quando o backend estiver pronto, troca-se apenas a integração, sem mudar a URL usada pelo frontend.

@ 3.2.4 | medium | lambda/latest/dg/configuration-aliases.html
Q: Uma equipe quer que os testes de integração usem sempre a última versão candidata de uma função Lambda e que a produção aponte para uma versão fixa, com um ARN que não mude quando a versão mudar. O que deve ser usado?
- A versão $LATEST para produção e uma cópia da função para os testes. :: $LATEST muda a cada atualização do código, então a produção não ficaria fixa.
- Uma variável de ambiente com o número da versão a executar. :: A versão executada é definida pelo ARN invocado, não por uma variável.
+ Versões publicadas e dois aliases, por exemplo homolog e prod, apontando para as versões desejadas. :: O alias tem ARN estável, e promover é apenas mudar a versão para a qual ele aponta.
- Tags com o nome do ambiente em cada versão publicada. :: Tags organizam recursos e não direcionam invocações.
E: Versões publicadas são imutáveis em código e configuração. Aliases são ponteiros com ARN próprio e ainda permitem dividir o tráfego entre duas versões.

@ 3.2.5 | medium | https://kiro.dev/docs/hooks/
Q: Uma equipe usa o Kiro e quer que, sempre que um arquivo de código for salvo, o assistente verifique se há testes unitários correspondentes e gere os que faltam, sem que a pessoa precise pedir. Qual recurso deve ser configurado?
- Uma spec com um requisito de cobertura de testes para o projeto. :: A spec orienta uma funcionalidade e depende de alguém executar as tarefas.
+ Um hook disparado ao salvar arquivos, com uma instrução para o agente criar ou atualizar os testes. :: Hooks executam uma ação automaticamente quando o evento ocorre.
- Um arquivo de steering que cite o framework de testes adotado. :: Informa o padrão, mas não dispara nenhuma ação.
- Um servidor MCP conectado ao repositório de código. :: O MCP dá acesso a ferramentas e dados; não reage sozinho à gravação de arquivos.
E: Hooks ligam um evento (salvar, criar, usar ferramenta) a uma ação do agente ou a um comando. Os testes gerados ainda precisam de revisão: eles podem apenas confirmar o comportamento atual, inclusive um erro.

@ 3.3.1 | medium | lambda/latest/dg/gettingstarted-limits.html
Q: Uma função Lambda precisa de um modelo e de bibliotecas nativas que somam 1,8 GB. O empacotamento em .zip falha. O tempo de execução é curto, e a equipe já usa Docker. Qual forma de implantação é a mais adequada?
- Dividir as bibliotecas em cinco layers de até 400 MB cada. :: O total descompactado de função e layers não pode passar de 250 MB.
- Enviar o .zip pelo Amazon S3 em vez do upload direto e aumentar a memória da função. :: O upload pelo S3 aceita pacotes maiores, mas o limite descompactado de 250 MB permanece.
- Aumentar o armazenamento efêmero em /tmp para 2 GB. :: Dá espaço em execução, porém não resolve o empacotamento e obrigaria a baixar os arquivos a cada cold start.
+ Empacotar a função como imagem de contêiner e publicá-la no Amazon ECR. :: Imagens de contêiner da Lambda podem ter até 10 GB.
E: O .zip serve para pacotes pequenos; a imagem de contêiner, para dependências grandes ou nativas. A imagem precisa implementar a Lambda Runtime API, o que as imagens base da AWS já fazem.

@ 3.3.2 | hard | AmazonECS/latest/developerguide/deployment-circuit-breaker.html
Q: Um serviço do Amazon ECS no Fargate usa rolling update. Uma versão com erro de inicialização foi publicada, e o serviço ficou horas tentando subir tarefas que falhavam. A equipe quer que a implantação seja interrompida e volte à versão anterior automaticamente. Qual é a solução mais simples?
+ Habilitar o deployment circuit breaker do serviço com a opção de rollback. :: O ECS detecta as falhas repetidas, para a implantação e volta à última concluída.
- Reduzir o minimumHealthyPercent do serviço para zero e aumentar o maximumPercent. :: Permite derrubar as tarefas antigas antes das novas, o que pioraria a indisponibilidade.
- Aumentar o health check grace period do serviço para uma hora. :: Atrasaria ainda mais a percepção de que as tarefas estão com problema.
- Criar uma regra do EventBridge que reinicie as tarefas que pararem. :: O ECS já substitui tarefas; repetir a inicialização de uma versão quebrada não ajuda.
E: O circuit breaker funciona no rolling update e conta tarefas que não chegam a um estado saudável. Também é possível reverter com base em alarmes do CloudWatch.

@ 3.3.3 | medium | AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-changesets.html
Q: Um desenvolvedor vai atualizar uma stack do CloudFormation que contém um banco de dados. Ele quer saber, antes de aplicar, se alguma alteração vai substituir o banco. O que deve usar?
- Drift detection na stack antes da atualização. :: Mostra diferenças entre o template e os recursos reais, e não o efeito da próxima atualização.
- O comando validate-template com o template novo. :: Confere a sintaxe do template, sem comparar com a stack existente.
+ Um change set criado com o template novo, revisando a coluna de substituição. :: O change set lista cada mudança e informa se o recurso será modificado ou substituído.
- Uma stack policy que permita atualizações em todos os recursos. :: Stack policy protege recursos durante a atualização; não prevê o resultado.
E: Change sets mostram o plano antes da execução. Para proteger o banco, combine com DeletionPolicy e UpdateReplacePolicy iguais a Snapshot ou Retain e com uma stack policy restritiva.

@ 3.3.4 | hard | codedeploy/latest/userguide/reference-appspec-file-structure-hooks.html
Q: Uma função Lambda é implantada pelo AWS CodeDeploy com deslocamento gradual de tráfego. Antes que qualquer usuário receba a versão nova, um teste automático deve validá-la e cancelar a implantação se falhar. Como configurar?
- Usar o hook ValidateService na seção files do appspec.yml. :: ValidateService é usado em implantações EC2/on-premises, e a seção files copia arquivos para servidores.
- Usar o hook AfterAllowTraffic com uma função que chame a versão nova e, se houver erro, informe a falha com PutLifecycleEventHookExecutionStatus. :: Roda depois do deslocamento do tráfego, quando os usuários já foram afetados.
- Criar um alarme do CloudWatch sobre os erros da versão nova. :: O alarme reage a erros que usuários já receberam; é um complemento, não o teste prévio.
+ Usar o hook BeforeAllowTraffic com uma função que teste a versão e informe o resultado com PutLifecycleEventHookExecutionStatus. :: O hook roda antes do primeiro deslocamento, e o status Failed interrompe a implantação.
E: Para Lambda, os hooks são BeforeAllowTraffic e AfterAllowTraffic, implementados como funções. Se a função de validação não informar o resultado, o CodeDeploy considera a implantação com falha após o tempo limite.

@ 3.3.6 | medium | serverless-application-model/latest/developerguide/automating-updates-to-serverless-apps.html
Q: Uma aplicação serverless definida com AWS SAM deve enviar 10% do tráfego à versão nova por 5 minutos e, se nenhum alarme disparar, enviar o restante. Qual configuração do template realiza isso?
- AutoPublishAlias com DeploymentPreference do tipo Linear10PercentEvery1Minute e uma lista de Alarms. :: O tipo linear aumenta 10% por minuto, em vez de liberar tudo após 5 minutos.
+ AutoPublishAlias com DeploymentPreference do tipo Canary10Percent5Minutes e uma lista de Alarms. :: Canary libera 10%, espera 5 minutos e envia os 90% restantes se tudo estiver bem.
- ProvisionedConcurrencyConfig com 10% da concorrência prevista para a versão nova. :: Provisioned concurrency prepara ambientes e não distribui tráfego.
- AutoPublishAlias com DeploymentPreference do tipo AllAtOnce e uma lista de Alarms. :: Envia todo o tráfego de uma vez, sem etapa de observação.
E: Com AutoPublishAlias, o SAM publica uma versão e atualiza o alias; DeploymentPreference cria os recursos do CodeDeploy. Canary faz dois saltos, e Linear usa incrementos iguais.

@ 4.1.1 | hard | apigateway/latest/developerguide/handle-errors-in-lambda-integration.html
Q: Uma API REST com integração Lambda proxy devolve 502 Bad Gateway em algumas requisições. Os logs da função mostram que ela termina sem exceção nesses casos e que o último valor retornado é um objeto com o pedido. Qual é a causa?
+ A função devolve um objeto fora do formato esperado pela integração proxy, sem statusCode e com o corpo não convertido em texto. :: O API Gateway não consegue interpretar a resposta e registra Malformed Lambda proxy response.
- A função ultrapassa o tempo máximo de integração da API quando o pedido tem muitos itens, e a API encerra a conexão antes de ler o objeto. :: Nesse caso, o cliente receberia 504, e não 502.
- A função está sofrendo throttling por falta de concorrência. :: O throttling impediria a execução, e os logs mostram que ela terminou.
- A API não tem permissão para invocar a função. :: Sem permissão, a função nunca seria executada.
E: Na integração proxy, a função deve devolver statusCode, headers (opcional) e body como string, geralmente com JSON.stringify. 502 aponta para resposta inválida ou erro da função; 504, para tempo esgotado; 429, para limitação.

@ 4.1.2 | medium | lambda/latest/dg/monitoring-metrics-types.html
Q: Uma função Lambda consome um stream do Kinesis. O painel mostra zero erros, mas os dados chegam ao destino com atraso cada vez maior. Qual métrica confirma que a função não acompanha o ritmo do stream?
- Throttles, que conta as invocações recusadas por limite de concorrência. :: Pode ser uma das causas, mas não mede o atraso no processamento.
- ConcurrentExecutions, que mostra quantos ambientes estão ativos. :: Mostra paralelismo, sem indicar o quanto a leitura está atrasada.
+ IteratorAge, que mostra a idade do último registro lido em cada lote. :: Uma idade crescente significa que a função lê registros cada vez mais antigos.
- Duration, que mostra o tempo de execução de cada invocação. :: Ajuda a investigar a lentidão, mas não prova que há registros acumulados.
E: IteratorAge crescente é o sinal clássico de consumidor lento em streams. As correções comuns são aumentar ParallelizationFactor, shards, memória ou tamanho do lote.

@ 4.1.3 | medium | AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html
Q: Uma aplicação grava logs em JSON com os campos rota e duracaoMs. Durante um incidente, a equipe precisa descobrir em poucos minutos as 10 rotas com maior latência p95 na última hora. Qual é a forma mais direta?
- Exportar o log group para o S3 e consultá-lo com o Amazon Athena. :: A exportação pode demorar e adiciona passos no meio do incidente.
- Criar metric filters para cada rota e esperar os dados aparecerem no painel. :: Metric filters só contam eventos posteriores à criação.
- Baixar os logs com filter-log-events e calcular o percentil em um script que agrupe as linhas por rota e ordene o resultado. :: Demora mais e exige código para algo que o serviço faz.
+ Executar no CloudWatch Logs Insights uma consulta com stats pct(duracaoMs, 95) by rota, ordenada e limitada a 10. :: O Logs Insights reconhece campos JSON e calcula percentis sobre logs já gravados.
E: A consulta completa seria: stats pct(duracaoMs, 95) as p95 by rota | sort p95 desc | limit 10. Logs estruturados em JSON são o que torna essa análise imediata.

@ 4.1.4 | medium | AWSCloudFormation/latest/UserGuide/troubleshooting.html
Q: A criação de uma stack do CloudFormation falhou, e tudo foi revertido. A stack mostra ROLLBACK_COMPLETE. O desenvolvedor precisa achar a causa e tentar de novo com o mesmo nome de stack. O que deve fazer?
- Executar update-stack com o template corrigido na stack existente. :: Uma stack em ROLLBACK_COMPLETE, vinda de uma criação que falhou, não pode ser atualizada.
+ Ler nos eventos da stack o primeiro CREATE_FAILED, corrigir, excluir a stack e criá-la novamente. :: O primeiro erro mostra a causa, e a stack nesse estado só pode ser excluída.
- Executar continue-update-rollback e reenviar o template corrigido com o mesmo nome de stack e os mesmos parâmetros. :: Esse comando vale para stacks em UPDATE_ROLLBACK_FAILED.
- Executar drift detection para localizar o recurso que falhou. :: Drift compara configuração de recursos existentes e não explica a falha de criação.
E: Os eventos posteriores costumam ser apenas "resource creation cancelled", consequência do primeiro erro. Para investigar com os recursos ainda no ar, crie a stack com a opção de preservar os recursos provisionados com sucesso.

@ 4.1.5 | medium | AmazonCloudWatch/latest/logs/CloudWatchLogs-Insights-Query-Assist.html
Q: Uma pessoa recém-chegada à equipe de plantão não conhece a sintaxe do CloudWatch Logs Insights e precisa contar erros por função em intervalos de 5 minutos. Qual recurso nativo ajuda a obter a consulta mais depressa?
- O CloudWatch Synthetics, criando um canary que percorra os logs. :: Canaries testam endpoints simulando usuários e não consultam logs.
- O AWS CloudTrail Lake, consultando os eventos de invocação das funções em intervalos de cinco minutos com SQL. :: Trata de chamadas de API da conta, e não dos logs da aplicação.
+ A geração de consultas em linguagem natural do Logs Insights, revisando a consulta antes de executar. :: O recurso transforma a descrição em uma consulta, que pode ser conferida e ajustada.
- O Amazon Bedrock Guardrails, avaliando as mensagens de erro. :: Guardrails filtram conteúdo de aplicações de IA, sem relação com consultas.
E: A assistência de consulta gera a sintaxe a partir de uma frase e também pode refinar uma consulta existente. A saída de uma ferramenta de IA é um ponto de partida: confira campos, filtros e intervalo.

@ 4.2.1 | medium | lambda/latest/dg/monitoring-cloudwatchlogs-logformat.html
Q: Uma equipe quer correlacionar os logs de um pedido que passa por API Gateway, três funções Lambda e uma fila SQS. Hoje, cada função escreve frases livres com console.log. Quais práticas permitem seguir um pedido de ponta a ponta? Selecione DUAS respostas.
+ Gravar logs estruturados em JSON, com campos fixos em todas as funções. :: Campos padronizados podem ser filtrados e agrupados em consultas.
- Aumentar a retenção dos log groups para 10 anos. :: Guarda os dados por mais tempo, mas não ajuda a relacioná-los.
- Registrar o evento completo recebido, inclusive cabeçalhos de autenticação. :: Expõe tokens e dados pessoais nos logs.
+ Gerar um identificador de correlação na entrada e propagá-lo nas chamadas e nos atributos das mensagens. :: O mesmo ID em todos os registros permite reunir o caminho do pedido.
- Mudar o nível de log de todas as funções para DEBUG em produção. :: Aumenta volume e custo sem criar ligação entre os registros.
E: Logs estruturados e ID de correlação transformam registros soltos em uma linha do tempo. O Logger do Powertools for AWS Lambda faz as duas coisas com pouca configuração.

@ 4.2.2 | hard | AmazonCloudWatch/latest/monitoring/CloudWatch_Embedded_Metric_Format.html
Q: Uma função Lambda com muitas invocações por segundo chama PutMetricData a cada execução para registrar o valor da venda. A chamada aumenta a latência e, às vezes, sofre throttling. Como manter a métrica com o MENOR impacto na função?
- Chamar PutMetricData com alta resolução de um segundo. :: Mantém a chamada síncrona e aumenta o custo da métrica.
+ Escrever o valor no log no CloudWatch embedded metric format (EMF). :: O CloudWatch extrai a métrica do log de forma assíncrona, sem chamada de API na função.
- Gravar o valor no DynamoDB e publicar a soma uma vez por dia. :: Troca uma chamada por outra e perde o acompanhamento em tempo quase real.
- Executar PutMetricData sem await para não esperar a resposta. :: O ambiente pode ser congelado ao fim da invocação, e métricas seriam perdidas.
E: Com EMF, a função só imprime um JSON com metadados. O CloudWatch cria a métrica e conserva os detalhes no log, permitindo investigar valores de alta cardinalidade sem transformá-los em dimensões.

@ 4.2.4 | medium | xray/latest/devguide/xray-concepts.html
Q: Uma aplicação instrumentada para o AWS X-Ray precisa permitir a busca de traces por identificador do cliente no console e também guardar o conteúdo do pedido para consulta, sem pesquisar por ele. Como registrar esses dados?
- O identificador e o pedido como metadata do segmento. :: Metadata não é indexada, então a busca pelo cliente não funcionaria.
- O identificador como metadata e o pedido como annotation. :: Inverte os papéis: o dado pesquisável ficaria sem índice.
- O identificador no nome do segmento e o pedido na regra de amostragem. :: O nome identifica o serviço, e a regra de amostragem define quais requisições são registradas.
+ O identificador como annotation e o pedido como metadata. :: Annotations são indexadas para filtros, e metadata guarda dados sem indexação.
E: Regra para lembrar: precisa filtrar, annotation; só precisa ver, metadata. Evite dados sensíveis nos dois. Para código novo, a AWS recomenda instrumentar com OpenTelemetry, já que o SDK do X-Ray está em manutenção.

@ 4.3.1 | hard | lambda/latest/dg/provisioned-concurrency.html
Q: Uma API de cotações usa uma função Lambda que carrega dependências pesadas. Às 9h, quando o mercado abre, os primeiros usuários enfrentam vários segundos de espera. Fora desse horário, o tráfego é baixo. Qual solução reduz a latência com MENOR custo?
- Definir provisioned concurrency fixa o dia inteiro, no valor do pico medido às 9h, para que nenhum usuário encontre um cold start. :: Elimina o cold start, mas paga pela capacidade ociosa nas outras horas.
- Definir reserved concurrency no valor do pico para garantir capacidade. :: Reserva o limite, sem preparar ambientes, então o cold start continua.
+ Usar o Application Auto Scaling com ação agendada para subir a provisioned concurrency antes das 9h e reduzi-la depois. :: Os ambientes já estarão prontos na abertura, e o custo cai fora do pico.
- Agendar uma regra que invoque a função uma vez por minuto. :: Mantém aquecido um único ambiente, insuficiente para muitas requisições simultâneas.
E: Provisioned concurrency é configurada em uma versão ou alias, nunca em $LATEST. Para picos previsíveis, use ação agendada; para variação contínua, target tracking pela utilização.

@ 4.3.2 | medium | lambda/latest/dg/configuration-memory.html
Q: Uma função Lambda que redimensiona imagens tem 512 MB de memória, usa no máximo 200 MB e leva 8 segundos. Os logs mostram que quase todo o tempo é processamento de CPU. Qual ação tende a reduzir a duração sem aumentar muito o custo?
+ Aumentar a memória e medir o resultado, por exemplo com o AWS Lambda Power Tuning. :: A CPU cresce junto com a memória, e a execução mais curta pode compensar o preço maior por segundo.
- Reduzir a memória para 256 MB, já que a função usa apenas 200 MB no pior caso medido. :: Reduziria também a CPU, deixando a função ainda mais lenta.
- Aumentar o armazenamento efêmero para 10 GB. :: O gargalo é CPU, não espaço em disco.
- Aumentar o timeout para 60 segundos. :: Evita interrupções, mas não acelera o processamento.
E: Na Lambda, a memória é o controle de CPU: 1.769 MB equivalem a uma vCPU. Em funções limitadas por processamento, dobrar a memória pode cortar o tempo pela metade e manter o custo próximo.

@ 4.3.3 | medium | AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-short-and-long-polling.html
Q: Um serviço em contêineres consulta uma fila SQS em ciclo contínuo. A fila passa a maior parte do dia vazia, e a fatura mostra milhões de requisições ReceiveMessage sem resultado. Qual mudança reduz o custo e entrega as mensagens rapidamente?
- Aguardar cinco minutos entre uma consulta e outra. :: Reduz requisições, mas atrasa as mensagens em até cinco minutos.
- Trocar a fila padrão por uma fila FIFO. :: O tipo da fila não diminui consultas vazias, e o preço por requisição é maior.
- Aumentar o visibility timeout da fila para 12 horas. :: Controla a reentrega de mensagens recebidas, não a frequência das consultas.
+ Definir ReceiveMessageWaitTimeSeconds como 20 segundos. :: Com long polling, a chamada espera até chegar mensagem, e as respostas vazias caem.
E: Long polling mantém a conexão aberta por até 20 segundos e consulta todos os servidores da fila. É quase sempre melhor que short polling, em custo e em latência.

@ 4.3.4 | hard | amazondynamodb/latest/developerguide/DAX.concepts.html
Q: Uma aplicação lê repetidamente os mesmos itens de uma tabela do DynamoDB, com GetItem e Query, e precisa reduzir a latência de milissegundos para microssegundos com poucas mudanças no código. As leituras toleram consistência eventual. Qual solução é a mais indicada?
- Amazon ElastiCache, com a lógica de cache escrita na aplicação. :: Atinge latência baixa, mas exige código para ler, gravar e invalidar o cache.
+ DynamoDB Accelerator (DAX), trocando o client do DynamoDB pelo client do DAX. :: O DAX é compatível com a API do DynamoDB e guarda itens e consultas em memória.
- Leituras fortemente consistentes na tabela, com capacidade sob demanda. :: Leituras fortes não reduzem latência e consomem o dobro de capacidade.
- Um índice secundário global com todos os atributos projetados. :: Atende outros padrões de consulta, com latência semelhante à da tabela.
E: O DAX tem cache de itens e de consultas, com TTL padrão de cinco minutos, e roda dentro da VPC. Leituras fortemente consistentes passam direto ao DynamoDB, sem aproveitar o cache.

@ 4.3.4 | hard | AmazonCloudFront/latest/DeveloperGuide/understanding-the-cache-key.html
Q: Uma distribuição do CloudFront na frente de uma API de catálogo tem taxa de acerto de cache de 4%. A cache policy inclui todos os cabeçalhos, cookies e query strings. A resposta depende apenas do parâmetro idioma, e a origem precisa receber o cabeçalho User-Agent para estatísticas. Qual mudança melhora o cache e preserva as estatísticas?
- Aumentar o TTL máximo da cache policy para um ano. :: A chave continua diferente para quase toda requisição, então o acerto não melhora.
- Desabilitar o cache e habilitar a compressão automática. :: Reduz bytes trafegados, mas leva todas as requisições à origem.
+ Incluir apenas o parâmetro idioma na cache policy e enviar o User-Agent por uma origin request policy. :: A chave de cache fica pequena, e o cabeçalho chega à origem sem fazer parte dela.
- Incluir User-Agent e idioma na cache policy e remover os cookies e os demais cabeçalhos da chave de cache. :: O User-Agent tem milhares de valores e continuaria fragmentando o cache.
E: Tudo o que entra na chave de cache multiplica as cópias do mesmo conteúdo. A cache policy define a chave; a origin request policy define o que vai à origem sem afetar a chave.

@ 3.3.5 | medium | codepipeline/latest/userguide/approvals.html
Q: Um pipeline do AWS CodePipeline publica em homologação e, em seguida, em produção. A partir de agora, uma pessoa precisa autorizar a ida para produção depois de conferir a homologação, e o responsável deve ser avisado por e-mail. Quais ações atendem aos requisitos com o MENOR esforço? Selecione DUAS respostas.
- Dividir o pipeline em dois e iniciar o segundo manualmente pelo console. :: Funciona, mas perde a rastreabilidade de uma revisão única e cria mais um pipeline para manter.
+ Adicionar uma ação de aprovação manual entre a homologação e a produção. :: O pipeline fica parado até alguém autorizado aprovar ou rejeitar.
- Adicionar uma ação do CodeBuild que aguarde um arquivo de liberação no S3. :: Mantém uma build paga em execução só para esperar.
+ Associar à ação um tópico do Amazon SNS com o e-mail do responsável inscrito. :: A ação publica no tópico quando a aprovação é solicitada.
- Desabilitar a transição para produção e reabilitá-la a cada release. :: Bloqueia a etapa, mas não registra aprovação nem avisa ninguém.
E: Aprovação manual é um tipo de ação nativo do CodePipeline. Ela expira após sete dias por padrão, e a permissão codepipeline:PutApprovalResult controla quem pode aprovar.

@ 4.2.5 | hard | AmazonECS/latest/developerguide/healthcheck.html
Q: Um serviço no Amazon ECS fica atrás de um Application Load Balancer. O health check consulta a rota raiz, que responde 200 mesmo quando a aplicação perde a conexão com o banco, e os usuários recebem erros. Além disso, tarefas novas são encerradas antes de terminar a inicialização, que leva 90 segundos. Quais mudanças corrigem os dois problemas? Selecione DUAS respostas.
- Aumentar o desired count do serviço para compensar as tarefas com erro. :: Mais tarefas com a mesma falha não melhoram a detecção.
+ Criar uma rota de saúde que verifique as dependências essenciais e usá-la no target group. :: O balanceador deixa de enviar tráfego a tarefas que não conseguem atender.
- Trocar o Application Load Balancer por um Network Load Balancer com verificação TCP. :: Uma porta aberta diz ainda menos sobre a saúde da aplicação.
- Reduzir o intervalo do health check para 5 segundos. :: Faria as tarefas em inicialização serem encerradas ainda mais cedo.
+ Definir no serviço um health check grace period maior que o tempo de inicialização. :: O ECS ignora as falhas do balanceador durante esse período inicial.
E: Uma verificação de prontidão responde se a instância pode receber tráfego; a de vida, se o processo deve ser reiniciado. Verifique apenas dependências essenciais, para que uma falha compartilhada não derrube todas as tarefas de uma vez.
