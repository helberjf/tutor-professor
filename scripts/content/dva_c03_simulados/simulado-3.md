# DVA-C03 — Simulado 3

@ 1.1.1 | hard | step-functions/latest/dg/concepts-error-handling.html
Q: Uma reserva de viagem chama três serviços em sequência: voo, hotel e carro. Se o carro falhar, o hotel e o voo já reservados precisam ser cancelados. Hoje, essa lógica está espalhada em funções Lambda que chamam umas às outras e é difícil de manter. Qual solução organiza melhor o processo?
- Uma transação do DynamoDB que envolva os três serviços externos. :: Transações do DynamoDB só abrangem itens do próprio DynamoDB.
- Uma fila SQS FIFO com as três reservas no mesmo grupo de mensagens. :: Mantém a ordem, mas não executa compensações.
+ Um workflow do Step Functions com Catch em cada etapa, levando aos estados de compensação. :: O padrão saga fica explícito, com repetição e desfazimento declarados no workflow.
- Uma única função Lambda com as três chamadas em Promise.all e um bloco catch que registre o erro no log da reserva. :: Perde a sequência, e uma falha no meio deixa reservas sem cancelamento.
E: Em sistemas distribuídos, a saga troca a transação única por passos com compensação. Retry e Catch do Step Functions tiram essa lógica do código das funções e mostram o caminho percorrido.

@ 1.1.2 | medium | lambda/latest/dg/invocation-async.html
Q: Uma função Lambda A precisa iniciar uma função B que gera miniaturas. A não usa o resultado de B e deve responder ao usuário o mais rápido possível. O evento tem 40 KB. Qual opção tem a MENOR alteração de código?
+ Invocar B com InvocationType igual a Event. :: A Lambda coloca o evento em uma fila interna e devolve 202 sem esperar a execução.
- Invocar B com InvocationType igual a RequestResponse e ignorar o retorno. :: A chamada síncrona mantém A esperando até B terminar.
- Invocar B com InvocationType igual a DryRun. :: Só verifica parâmetros e permissões, sem executar a função.
- Mover o código de B para dentro de A, depois do envio da resposta. :: Com o handler encerrado, o ambiente pode ser congelado antes do fim do trabalho.
E: Invocações assíncronas têm até duas novas tentativas por padrão e aceitam destinos de sucesso e falha. Se for preciso controlar vazão ou inspecionar pendências, use uma fila SQS no meio.

@ 1.1.3 | hard | prescriptive-guidance/latest/cloud-design-patterns/circuit-breaker.html
Q: Uma página de produto chama um serviço de recomendações. Quando ele fica lento, todas as páginas demoram, e as conexões se acumulam até derrubar o site. As recomendações não são essenciais. Quais mudanças tornam a página resiliente? Selecione DUAS respostas.
- Aumentar para 60 segundos o timeout da chamada ao serviço. :: As conexões ficariam presas por mais tempo, agravando o acúmulo.
+ Definir timeout curto e abrir um circuit breaker após falhas seguidas. :: Para de insistir em um serviço com problema e libera recursos rapidamente.
- Repetir a chamada imediatamente até obter resposta. :: Multiplica a carga sobre um serviço já lento.
+ Mostrar uma lista padrão ou em cache quando as recomendações não responderem. :: É a degradação controlada: a página funciona sem a parte opcional.
- Tornar a chamada parte da mesma transação que grava o pedido. :: Acopla ainda mais a página a um serviço não essencial.
E: Degradação controlada mantém a função principal quando uma dependência falha. O circuit breaker testa de tempos em tempos se o serviço voltou, antes de retomar as chamadas normais.

@ 1.1.4 | hard | apigateway/latest/developerguide/how-to-cors.html
Q: Um frontend em https://loja.exemplo.com chama uma API REST com integração Lambda proxy. No navegador, o GET falha com erro de CORS, mas funciona no terminal com curl. O método OPTIONS já foi configurado. O que ainda precisa ser feito?
- Adicionar Access-Control-Allow-Origin às requisições enviadas pelo frontend. :: É um cabeçalho de resposta; enviado pelo cliente, não tem efeito.
- Liberar o domínio do frontend na resource policy da API e publicar um novo deployment no stage. :: A resource policy autoriza chamadas, mas não gera cabeçalhos CORS.
- Mover a API para a mesma Região do bucket do frontend. :: CORS depende da origem (protocolo, domínio e porta), não da Região.
+ Fazer a função devolver Access-Control-Allow-Origin nos cabeçalhos da resposta. :: Na integração proxy, os cabeçalhos do GET vêm da função, e não da API.
E: O curl não aplica CORS, que é uma proteção do navegador. Inclua o cabeçalho também nas respostas de erro, inclusive nas gateway responses, ou o navegador vai esconder a causa real.

@ 1.1.5 | medium | sdkref/latest/guide/standardized-credentials.html
Q: Um script em TypeScript com o AWS SDK v3 funciona na conta de desenvolvimento quando executado localmente. O desenvolvedor define AWS_PROFILE=homolog, mas o script continua atuando na conta de desenvolvimento. Qual é a causa mais provável?
+ As variáveis AWS_ACCESS_KEY_ID e AWS_SECRET_ACCESS_KEY estão definidas no terminal e têm precedência. :: O SDK usa a primeira credencial encontrada na cadeia padrão.
- O AWS SDK v3 não oferece suporte a perfis nomeados. :: Perfis dos arquivos de configuração são suportados.
- O perfil homolog está em uma Região diferente da conta de desenvolvimento, e o SDK volta ao perfil padrão. :: A Região não muda a conta a que as credenciais pertencem.
- O script precisa ser recompilado após a troca de perfil. :: As credenciais são resolvidas em tempo de execução.
E: aws sts get-caller-identity mostra a identidade em uso e deve ser o primeiro teste. A ordem da cadeia varia pouco entre SDKs, mas variáveis de ambiente com chaves costumam vir antes dos perfis.

@ 1.1.6 | hard | streams/latest/dev/enhanced-consumers.html
Q: Cinco aplicações leem o mesmo stream do Kinesis Data Streams, com 4 shards. Com a entrada da quinta, todas passaram a receber ReadProvisionedThroughputExceeded e a atrasar. A gravação está normal. Qual solução dá a cada aplicação a própria vazão de leitura?
- Trocar a chave de partição por um valor aleatório. :: Altera a distribuição das gravações, e o limite compartilhado de leitura permanece.
- Aumentar a retenção do stream para sete dias. :: Permite reler dados antigos, sem mudar a vazão.
+ Registrar cada aplicação como consumidor com enhanced fan-out. :: Cada consumidor recebe 2 MB/s por shard, sem dividir com os demais.
- Reduzir o tamanho dos lotes lidos por GetRecords. :: Aumentaria a quantidade de chamadas, que também é limitada por shard.
E: No modo compartilhado, todos os consumidores dividem 2 MB/s e cinco chamadas GetRecords por segundo em cada shard. O enhanced fan-out entrega os dados por push, com latência menor e custo adicional.

@ 1.1.8 | medium | eventbridge/latest/userguide/eb-event-patterns.html
Q: Um serviço publica eventos de pedido em um barramento do EventBridge. Uma função deve ser acionada somente quando detail.valor for maior que 1000 e detail.pais for BR. Hoje, a função recebe tudo e filtra no código. Qual é a melhor mudança?
- Criar um barramento por país e por faixa de valor. :: Transfere o filtro para o publicador e multiplica os barramentos.
+ Definir um event pattern com correspondência numérica em valor e exata em pais. :: A regra só aciona o destino quando todas as condições são atendidas.
- Usar um input transformer para remover os eventos indesejados. :: O transformer altera o conteúdo enviado e não descarta eventos.
- Reduzir a concorrência reservada da função para um e descartar no código os eventos de outros países. :: Limita o processamento, e os eventos indesejados continuam chegando.
E: Event patterns aceitam prefixo, sufixo, faixa numérica, existência e negação. Filtrar na regra evita invocações e deixa a intenção visível na infraestrutura.

@ 1.1.8 | hard | AmazonS3/latest/userguide/grant-destinations-permissions-to-s3.html
Q: Uma função Lambda é acionada por uploads em um bucket, reduz a imagem e grava o resultado no mesmo bucket. Minutos após o deploy, o número de invocações dispara e o custo sobe sem que haja novos uploads de usuários. Qual correção é a mais segura?
- Reduzir o timeout da função para interromper o processo. :: As gravações já feitas continuariam gerando novos eventos.
- Adicionar uma fila SQS entre o bucket e a função. :: Desacelera o ciclo, mas ele continua existindo.
- Habilitar o versionamento do bucket para ignorar arquivos repetidos. :: Cada versão gravada também gera um evento.
+ Gravar o resultado em outro bucket. :: A saída deixa de gerar eventos para a própria função, eliminando o ciclo.
E: É uma invocação recursiva. Prefixos diferentes também evitam o ciclo, mas dependem de o filtro estar sempre certo. Em emergência, definir a reserved concurrency como zero interrompe a função.

@ 1.1.9 | medium | https://kiro.dev/docs/mcp/
Q: Um desenvolvedor usa um assistente de código que sugere chamadas a uma API interna com parâmetros que não existem. A documentação atualizada dessa API está em um portal da empresa, acessível por um servidor MCP. O que tende a melhorar a precisão das sugestões?
- Pedir ao assistente que tenha mais cuidado ao citar parâmetros. :: Sem a informação correta, ele continuará supondo.
- Remover os testes automatizados para que o código gerado compile. :: Elimina a barreira que detecta os erros.
+ Conectar o servidor MCP ao assistente para que ele consulte a documentação ao gerar o código. :: O assistente passa a trabalhar com a fonte atual, em vez de supor.
- Colar o código-fonte inteiro da empresa em cada conversa para que o assistente encontre sozinho os parâmetros corretos. :: Excede o contexto útil e pode expor informação desnecessária.
E: O Model Context Protocol padroniza o acesso de assistentes a ferramentas e dados. Conecte apenas servidores confiáveis e com permissões mínimas, pois o conteúdo que eles devolvem influencia o assistente.

@ 1.1.10 | hard | bedrock/latest/userguide/batch-inference.html
Q: Uma empresa quer classificar com o Amazon Bedrock 500 mil comentários já armazenados no S3. O resultado pode ficar pronto no dia seguinte, e o custo por token é a principal preocupação. Hoje, uma função chama Converse para cada comentário e sofre throttling. Qual abordagem é a mais adequada?
+ Criar um job de batch inference com os registros em JSONL no S3. :: Processa grandes volumes de forma assíncrona, com preço menor que o sob demanda em modelos compatíveis.
- Aumentar o número de funções simultâneas chamando Converse. :: Aumenta o throttling e mantém o preço sob demanda.
- Usar ConverseStream para receber as respostas em partes. :: Melhora a percepção de velocidade em conversas, sem reduzir custo nem limite.
- Contratar provisioned throughput por seis meses. :: Compromete um valor alto para um trabalho pontual.
E: CreateModelInvocationJob lê a entrada no S3 e grava a saída no S3. Para tráfego interativo com limitação, use repetição com backoff e perfis de inferência entre Regiões.

@ 1.2.1 | medium | vpc/latest/privatelink/vpc-endpoints-ddb.html
Q: Uma função Lambda em subnets privadas precisa acessar uma tabela do DynamoDB. As subnets não têm NAT gateway, e as chamadas dão timeout. Qual é a solução de menor custo?
- Criar um NAT gateway em cada zona de disponibilidade. :: Funciona, mas cobra por hora e por GB processado.
- Associar um internet gateway às subnets privadas. :: As interfaces da Lambda não têm IP público, então a rota não funcionaria.
- Adicionar a permissão dynamodb:* à role de execução. :: O sintoma é timeout de rede, e não AccessDenied.
+ Criar um gateway VPC endpoint para o DynamoDB e associá-lo às tabelas de rotas. :: Oferece um caminho privado ao serviço, sem cobrança por hora nem por dados.
E: Timeout sugere rede; AccessDenied sugere permissão. Gateway endpoints existem para S3 e DynamoDB. O security group da função ainda precisa liberar a saída para a prefix list do serviço.

@ 1.2.2 | hard | lambda/latest/dg/lambda-concurrency.html
Q: Uma função Lambda recebe, em média, 200 requisições por segundo, e cada execução dura 500 ms. A conta tem a cota padrão de 1.000 execuções simultâneas, e outra função da mesma Região usa reserved concurrency de 850. O que provavelmente acontece com a primeira função?
- Funciona sem limitação, pois precisa de 200 execuções simultâneas e tem 1.000 disponíveis na conta. :: A parte reservada para a outra função não está disponível.
+ Funciona no limite, pois precisa de cerca de 100 execuções simultâneas e há 150 não reservadas. :: Concorrência é taxa vezes duração: 200 × 0,5 = 100.
- É limitada, pois precisa de 400 execuções simultâneas e há 150 não reservadas. :: O cálculo dividiu pela duração em vez de multiplicar.
- É limitada, pois a reserva da outra função zera a cota compartilhada. :: Restam 150 unidades para as funções sem reserva.
E: Concorrência é igual a requisições por segundo vezes duração média em segundos. A Lambda exige manter ao menos 100 unidades sem reserva na conta. Um pico de 50% já esgotaria a folga deste caso.

@ 1.2.3 | medium | lambda/latest/dg/invocation-async-configuring.html
Q: Uma função Lambda acionada pelo EventBridge envia uma oferta que só faz sentido nos cinco minutos seguintes ao evento. Durante uma indisponibilidade, ofertas foram enviadas com horas de atraso. Qual configuração evita isso?
- Reduzir o timeout da função para cinco minutos. :: Limita a duração de uma execução, não a idade do evento.
+ Definir a idade máxima do evento como 300 segundos na invocação assíncrona. :: Eventos mais antigos são descartados ou enviados ao destino de falha.
- Definir zero tentativas para a invocação assíncrona. :: Evita repetição após erro da função, mas o evento ainda pode esperar na fila por limitação.
- Mudar a regra para agendamento a cada cinco minutos. :: Deixaria de reagir aos eventos.
E: MaximumEventAgeInSeconds vai de 60 segundos a 6 horas, e MaximumRetryAttempts, de 0 a 2. Com um destino on-failure, é possível saber quais eventos foram descartados.

@ 1.2.4 | medium | lambda/latest/dg/with-sqs.html
Q: Uma fila SQS aciona uma função Lambda com timeout de 60 segundos. O visibility timeout da fila é de 30 segundos. Mensagens que demoram são processadas mais de uma vez, mesmo sem erro. Qual é a correção recomendada?
- Reduzir o período de retenção da fila para 60 segundos. :: Mensagens válidas poderiam ser descartadas antes do processamento.
- Configurar uma dead-letter queue com maxReceiveCount igual a 1. :: Mensagens lentas iriam para a DLQ, sem corrigir a reentrega precoce.
+ Aumentar o visibility timeout para pelo menos seis vezes o timeout da função. :: A mensagem permanece invisível enquanto é processada e em eventuais novas tentativas.
- Aumentar o delay da fila para 30 segundos. :: Atrasa a primeira entrega e não altera o tempo de invisibilidade.
E: Se a mensagem reaparece antes do fim do processamento, outro ambiente a recebe. A recomendação para Lambda é de seis vezes o timeout da função, somado à janela de lote.

@ 1.3.1 | medium | AmazonS3/latest/userguide/lifecycle-configuration-examples.html
Q: Um bucket com versionamento habilitado cresce sem parar, embora a aplicação exclua os arquivos antigos. A equipe quer manter versões anteriores por 30 dias para recuperação e parar de pagar pelo que passar disso. O que deve configurar?
- Uma regra de lifecycle com Expiration de 30 dias para os objetos atuais e outra para abortar uploads multipart incompletos. :: Expiraria os arquivos em uso e ainda manteria as versões anteriores.
- A suspensão do versionamento do bucket. :: As versões já existentes continuam armazenadas e cobradas.
- O MFA Delete para as versões anteriores. :: Dificulta a exclusão, o oposto do necessário.
+ Uma regra de lifecycle com NoncurrentVersionExpiration de 30 dias, removendo também delete markers sem versões. :: Remove as versões antigas no prazo e limpa os marcadores que sobram.
E: Em bucket versionado, excluir um objeto apenas cria um delete marker, e os dados continuam ocupando espaço. A regra também pode abortar uploads multipart incompletos.

@ 1.3.2 | hard | amazondynamodb/latest/developerguide/bp-use-s3-too.html
Q: Uma aplicação precisa guardar documentos de 5 MB e consultar rapidamente seus metadados por cliente e por data. O desenvolvedor tentou gravar o documento inteiro em um item do DynamoDB e recebeu erro. Qual desenho resolve o problema?
- Comprimir o documento e gravá-lo no DynamoDB como binário. :: Mesmo comprimido, dificilmente caberia de forma confiável em 400 KB.
+ Guardar o documento no S3 e os metadados no DynamoDB, com a chave do objeto como atributo. :: Cada serviço faz o que faz melhor, e a consulta usa as chaves da tabela.
- Guardar tudo no S3 e listar o bucket para localizar por data. :: ListObjectsV2 só filtra por prefixo e fica lento com muitos objetos.
- Dividir o documento em vários itens e juntá-los com TransactGetItems sempre que o usuário abrir o arquivo. :: Encarece as leituras e adiciona complexidade para um arquivo simples.
E: Um item do DynamoDB tem no máximo 400 KB, incluindo os nomes dos atributos. O padrão ponteiro para o S3 é a saída para conteúdo grande.

@ 1.3.3 | hard | AmazonElastiCache/latest/dg/BestPractices.html
Q: Uma chave muito acessada expira no ElastiCache, e milhares de requisições consultam o banco ao mesmo tempo para recriá-la, causando picos de CPU a cada hora cheia. Todas as chaves são gravadas com TTL de 3.600 segundos. Quais ações reduzem o problema? Selecione DUAS respostas.
+ Somar um valor aleatório ao TTL de cada chave. :: Espalha os vencimentos no tempo, em vez de concentrá-los.
- Reduzir o TTL de todas as chaves para 60 segundos. :: Os picos passariam a acontecer a cada minuto.
- Desativar o cache durante os horários de pico. :: Levaria todas as leituras ao banco.
+ Usar uma trava para que só uma requisição recrie a chave enquanto as outras aguardam ou usam o valor anterior. :: Limita a consulta ao banco a uma por chave.
- Aumentar o número de conexões permitidas no banco. :: Aceita mais consultas simultâneas e pode agravar a CPU.
E: O fenômeno é conhecido como cache stampede ou thundering herd. Outra opção é renovar em segundo plano as chaves mais acessadas, antes de vencerem.

@ 1.3.4 | medium | amazondynamodb/latest/developerguide/bp-query-scan.html
Q: Uma tela mostra os 20 últimos eventos de um dispositivo. A tabela do DynamoDB tem deviceId como chave de partição e timestamp como chave de ordenação. O código faz Scan, filtra pelo dispositivo e ordena na aplicação. Qual chamada é a mais eficiente?
- Scan paralelo com quatro segmentos e filtro por deviceId. :: Termina antes, mas continua lendo e cobrando a tabela inteira.
- BatchGetItem com os últimos 20 horários possíveis. :: Exige conhecer as chaves exatas, o que não acontece aqui.
- Query por deviceId, com FilterExpression no horário das últimas 24 horas e ordenação. :: O filtro ocorre após a leitura, e um dispositivo pode ter menos ou mais de 20 eventos no período.
+ Query por deviceId, com ScanIndexForward igual a false e Limit igual a 20. :: Lê em ordem decrescente e para nos 20 itens desejados.
E: Query lê apenas a partição e aproveita a ordenação da chave. ScanIndexForward false inverte a ordem, e Limit interrompe a leitura cedo.

@ 1.3.4 | hard | amazondynamodb/latest/developerguide/GSI.html
Q: Depois da criação de um índice secundário global em modo provisionado, as gravações na tabela base do DynamoDB passaram a sofrer throttling, embora a tabela tenha capacidade de escrita sobrando. Qual é a causa?
- O índice está com leituras fortemente consistentes habilitadas. :: GSIs não oferecem esse tipo de leitura.
+ O índice tem capacidade de escrita insuficiente e segura as gravações da tabela. :: Cada gravação que afeta o índice também consome a capacidade dele.
- A tabela base e o índice usam chaves de partição diferentes. :: É a característica normal de um GSI, sem causar limitação por si só.
- O índice projeta apenas as chaves, o que exige leituras na tabela a cada gravação. :: Projeção menor reduz a escrita no índice.
E: O GSI tem capacidade própria. Quando ela falta, o DynamoDB limita a tabela para que o índice não fique para trás. Ajuste o provisionamento, use auto scaling ou modo sob demanda, e projete só o necessário.

@ 1.3.4 | medium | amazondynamodb/latest/developerguide/Expressions.UpdateExpressions.html
Q: Uma página precisa contar visualizações de artigos. Milhares de usuários acessam ao mesmo tempo, e uma pequena imprecisão em caso de falha é aceitável. O código lê o contador, soma um e grava com PutItem, perdendo contagens. Qual é a forma mais simples de corrigir?
- Usar uma transação com leitura e gravação do contador. :: Funciona, mas gera conflitos e custa o dobro para algo simples.
- Ler o contador com consistência forte antes de gravar. :: Duas execuções ainda podem ler o mesmo valor.
+ Usar UpdateItem com a ação ADD para incrementar o atributo. :: O incremento é atômico e não exige leitura prévia.
- Gravar com PutItem e uma condição attribute_not_exists. :: Só permitiria a primeira gravação do artigo.
E: Contadores atômicos somam no servidor. Eles não são idempotentes: repetir após uma falha de rede pode contar duas vezes, o que o enunciado aceita. Para valores exatos, use escrita condicional.

@ 2.1.1 | hard | cognito/latest/developerguide/amazon-cognito-user-pools-using-tokens-with-identity-providers.html
Q: Um frontend usa um user pool do Amazon Cognito. A API precisa saber quais grupos o usuário tem e quais escopos foram concedidos, e o frontend mostra o nome e o e-mail. Como usar os tokens corretamente?
- Enviar o refresh token à API e o ID token ao provedor de identidade. :: O refresh token só serve para obter novos tokens e não deve ir à API.
- Enviar o ID token à API para autorizar e o access token para exibir o e-mail e o nome da pessoa no cabeçalho do frontend. :: O e-mail está no ID token, e os escopos, no access token.
- Enviar os três tokens à API para que ela escolha o adequado. :: Expõe o refresh token sem necessidade.
+ Enviar o access token à API para autorizar e usar o ID token no frontend para os dados de perfil. :: O access token traz escopos e grupos; o ID token traz os atributos do usuário.
E: ID token descreve quem é a pessoa, access token diz o que ela pode acessar, e refresh token renova os outros dois. A API deve validar assinatura, emissor, validade e o tipo do token.

@ 2.1.2 | hard | IAM/latest/UserGuide/id_credentials_mfa_configure-api-require.html
Q: Desenvolvedores podem consultar recursos normalmente, mas só devem encerrar instâncias EC2 se a sessão tiver sido autenticada com MFA. Uma policy com Deny usa a condição Bool em aws:MultiFactorAuthPresent igual a false, mas chamadas pela CLI com chaves de longa duração passam sem MFA. Qual ajuste fecha a brecha?
+ Trocar o operador da condição por BoolIfExists. :: Com chaves de longa duração, a chave de condição não existe na requisição, e o IfExists aplica o Deny também nesse caso.
- Trocar o Deny por um Allow com a mesma condição igual a false. :: Autorizaria exatamente as chamadas sem MFA.
- Acrescentar a ação sts:GetSessionToken ao Deny. :: Bloquearia o meio de obter uma sessão com MFA.
- Reduzir a duração das sessões do console para uma hora. :: Não afeta chamadas feitas com chaves de longa duração.
E: Bool só avalia chaves presentes na requisição. Sessões temporárias trazem a chave com true ou false; chaves permanentes não a trazem. BoolIfExists no Deny cobre as duas situações.

@ 2.1.2 | medium | apigateway/latest/developerguide/apigateway-use-lambda-authorizer.html
Q: Uma API REST precisa aceitar tokens de um sistema legado, validados por uma consulta a um serviço interno. A validação leva 300 ms e se repete a cada chamada do mesmo cliente. Qual solução valida os tokens e reduz a latência das chamadas seguintes?
- Um authorizer do Cognito com o endereço do serviço interno. :: Esse authorizer só valida tokens de user pools do Cognito.
- Uma validação dentro de cada função Lambda da API, com o código em uma layer compartilhada. :: Repete o código e a consulta em toda requisição.
+ Um Lambda authorizer com o cache de resultados habilitado. :: A policy gerada é reaproveitada para o mesmo token durante o TTL.
- Uma chave de API por cliente com um usage plan. :: Controla uso e não valida o token legado.
E: O Lambda authorizer devolve uma policy, guardada por até uma hora (300 segundos por padrão). Com cache, a policy precisa cobrir os recursos que o mesmo token pode chamar, ou haverá negações inesperadas.

@ 2.1.4 | hard | AmazonS3/latest/userguide/PresignedUrlUploadObject.html
Q: Uma aplicação web permite que usuários enviem fotos de até 10 MB. Hoje, o arquivo passa pelo API Gateway e pela Lambda até o S3, e envios grandes falham. O bucket deve continuar privado. Qual é a melhor solução?
- Aumentar a memória da Lambda para aceitar arquivos maiores. :: O limite está no tamanho do payload, não na memória.
+ Gerar no backend uma URL pré-assinada de PUT e enviar o arquivo do navegador direto ao S3. :: O arquivo não passa pela Lambda, e a permissão vale só para aquela chave e prazo.
- Liberar gravação pública no bucket apenas para a pasta de fotos. :: Qualquer pessoa poderia gravar no bucket.
- Entregar ao navegador uma chave de acesso com permissão de gravação apenas na pasta do usuário conectado. :: Expõe credenciais permanentes no cliente.
E: Payloads síncronos da Lambda vão até 6 MB, e os do API Gateway, até 10 MB. A URL pré-assinada exige CORS no bucket; quando for preciso impor tamanho máximo, use presigned POST com content-length-range.

@ 2.1.6 | hard | IAM/latest/UserGuide/access-analyzer-policy-generation.html
Q: Uma função Lambda em produção usa uma role com AdministratorAccess. A equipe quer trocar por uma policy de menor privilégio baseada no que a função realmente usou nos últimos 90 dias, sem levantar tudo à mão. O que deve usar?
- O IAM policy simulator, testando cada ação possível da role com os recursos da conta. :: Avalia permissões que já se conhecem, sem descobrir quais foram usadas.
- O AWS Trusted Advisor, com as verificações de segurança. :: Aponta riscos gerais e não gera policies por role.
- O Amazon Inspector, com a varredura de código da função. :: Procura vulnerabilidades, não permissões excessivas.
+ A geração de policy do IAM Access Analyzer a partir da atividade no CloudTrail. :: Cria um modelo de policy com as ações observadas no período.
E: A policy gerada é um rascunho: complete os ARNs e considere operações raras, como rotinas anuais, que não apareceram no período. O Access Analyzer também aponta recursos expostos a outras contas.

@ 2.1.7 | medium | IAM/latest/UserGuide/id_roles_use_revoke-sessions.html
Q: As credenciais temporárias de uma role usada por uma aplicação foram publicadas por engano em um repositório. A sessão ainda vale por algumas horas. O que o desenvolvedor deve fazer para interromper o uso indevido o quanto antes, mantendo a role?
+ Revogar as sessões ativas da role, negando as credenciais emitidas antes daquele momento. :: A policy com aws:TokenIssueTime bloqueia as sessões antigas, e a aplicação obtém novas.
- Excluir o arquivo do repositório e reescrever o histórico do Git em todas as cópias da equipe. :: As credenciais já podem ter sido copiadas e continuam válidas.
- Reduzir a duração máxima da sessão da role para uma hora. :: Vale para sessões novas, sem afetar as já emitidas.
- Desativar a chave de acesso da role no console do IAM. :: Roles não têm chaves de acesso permanentes para desativar.
E: Credenciais do STS não podem ser canceladas uma a uma, mas a role pode negar sessões anteriores a um horário. Depois, investigue no CloudTrail o que foi feito com elas.

@ 2.2.1 | medium | AmazonRDS/latest/UserGuide/Overview.Encryption.html
Q: Uma auditoria descobriu que um banco Amazon RDS for MySQL em produção não tem criptografia em repouso. Como criptografá-lo com o mínimo de passos?
- Habilitar a criptografia na instância atual pelo comando modify-db-instance. :: A criptografia só pode ser definida na criação da instância.
- Habilitar o TLS nas conexões com o banco. :: Protege o tráfego, e não os dados armazenados.
+ Copiar um snapshot com criptografia habilitada e restaurar uma nova instância a partir dele. :: A cópia recebe a chave do KMS, e a instância restaurada nasce criptografada.
- Criar uma réplica de leitura criptografada a partir da instância e promovê-la a principal. :: Não é possível criar uma réplica criptografada de uma instância sem criptografia na mesma Região.
E: O processo exige apontar a aplicação para o novo endpoint. Para reduzir a parada, pode-se usar o AWS DMS para sincronizar as mudanças até a virada.

@ 2.2.3 | hard | AmazonS3/latest/userguide/ServerSideEncryptionCustomerKeys.html
Q: Uma empresa precisa gerar e guardar as chaves de criptografia fora da AWS, mas quer que o próprio Amazon S3 cifre e decifre os objetos. A AWS não pode armazenar as chaves. Qual opção atende ao requisito e o que ela exige do código?
- SSE-KMS com material importado, sem mudanças no código além do identificador da chave. :: O material importado fica guardado no KMS.
- SSE-S3, enviando a chave uma vez na criação do bucket. :: As chaves de SSE-S3 são geradas e gerenciadas pelo S3.
- Criptografia no cliente, enviando a chave cifrada nos metadados. :: Quem cifra é a aplicação, e não o S3.
+ SSE-C, enviando a chave em cada requisição de gravação e leitura por HTTPS. :: O S3 usa a chave na memória e a descarta depois da operação.
E: No SSE-C, perder a chave significa perder o objeto. Verifique antes se o bucket aceita SSE-C, porque a AWS passou a permitir bloqueá-lo na configuração de criptografia.

@ 2.2.4 | hard | encryption-sdk/latest/developer-guide/data-key-caching.html
Q: Um serviço cifra milhares de registros pequenos por segundo e chama GenerateDataKey para cada um. As chamadas ao AWS KMS passaram a sofrer ThrottlingException. A política de segurança permite reutilizar uma data key por poucos minutos. Qual mudança reduz as chamadas com MENOS impacto?
- Trocar a chave simétrica do KMS por uma assimétrica. :: Tem cotas menores e não reduz a quantidade de chamadas.
+ Usar o cache de data keys do AWS Encryption SDK, com limites de tempo e de uso. :: Reaproveita a mesma data key dentro dos limites definidos.
- Gravar a data key em texto claro no banco para reaproveitá-la. :: Expõe a chave que protege todos os registros.
- Remover a criptografia dos registros com menos de 1 KB. :: Descumpre a proteção exigida para os dados.
E: O cache troca parte do isolamento por desempenho: quanto mais uma data key é reutilizada, mais dados dependem dela. Também é possível pedir aumento de cota no KMS.

@ 2.2.2 | medium | acm/latest/userguide/dns-validation.html
Q: Um certificado público do ACM usado em um Application Load Balancer foi validado por e-mail e expirou, porque ninguém respondeu à mensagem de renovação. Como evitar que isso se repita com o mínimo de trabalho?
- Importar no ACM um certificado comprado de outra autoridade, com validade maior que a dos emitidos pela AWS. :: Certificados importados não são renovados automaticamente.
- Criar um lembrete anual para responder ao e-mail. :: Mantém a dependência de uma pessoa.
+ Emitir um certificado com validação por DNS e manter o registro CNAME no domínio. :: O ACM renova sozinho enquanto o registro existir e o certificado estiver em uso.
- Mover o certificado para o AWS Secrets Manager com rotação. :: O Secrets Manager não renova certificados públicos do ACM.
E: Com o Route 53, o console do ACM cria o CNAME em um clique. O EventBridge também recebe avisos quando um certificado se aproxima do vencimento.

@ 2.2.6 | hard | comprehend/latest/dg/how-pii.html
Q: Um chat de atendimento grava as conversas em texto no DynamoDB. A empresa quer remover nomes, telefones e números de cartão do texto antes da gravação, em português e outros idiomas compatíveis, sem treinar modelos. Qual abordagem é a mais adequada?
- Amazon Macie, analisando a tabela do DynamoDB em tempo real. :: O Macie analisa objetos do S3, e não itens do DynamoDB.
- Criptografia do lado do cliente nos textos antes de gravar, com uma chave do KMS exclusiva para o chat de atendimento. :: Protege o conteúdo, mas quem lê a conversa ainda vê os dados.
- Uma TTL curta para que as conversas sejam apagadas logo. :: Os dados seriam gravados e ficariam expostos até a exclusão.
+ A operação ApplyGuardrail do Bedrock, com filtro de informação sensível em modo de mascaramento. :: Avalia e mascara o texto na aplicação, sem precisar chamar um modelo.
E: Mascarar antes de gravar reduz o risco em todos os sistemas seguintes. A detecção é probabilística: combine com expressões regulares para formatos fixos e verifique o suporte ao idioma antes de adotar.

@ 2.2.7 | medium | lambda/latest/dg/configuration-envvars-encryption.html
Q: Uma função Lambda lê um segredo do Secrets Manager em toda invocação. São 3 milhões de invocações por dia, e o custo e a latência dessas chamadas preocupam. O segredo muda uma vez por mês. Qual solução reduz as chamadas com pouco código?
+ Usar a extensão AWS Parameters and Secrets da Lambda, que mantém o valor em cache local. :: A função lê por HTTP em localhost, e a extensão renova o valor após o TTL.
- Copiar o segredo para uma variável de ambiente no deploy e publicar a função de novo a cada mês. :: Fica desatualizado após a rotação e visível na configuração.
- Gravar o segredo no /tmp e nunca renová-lo. :: Falharia depois da rotação nos ambientes ainda ativos.
- Aumentar a memória da função para acelerar as chamadas. :: Reduz pouco a latência e mantém o número de chamadas.
E: O cache por ambiente reduz drasticamente as chamadas. O Powertools oferece o mesmo com getSecret e maxAge. Se o segredo girar antes do TTL, trate a falha de autenticação buscando o valor de novo.

@ 2.3.1 | medium | bedrock/latest/userguide/security_iam_id-based-policy-examples.html
Q: Uma organização quer que as aplicações usem apenas dois modelos aprovados do Amazon Bedrock. Qualquer outro modelo deve ser recusado em todas as contas, mesmo para administradores locais. Qual controle é o mais adequado?
- Uma lista de modelos aprovados no arquivo de configuração das aplicações. :: Pode ser alterada por qualquer desenvolvedor.
- Uma policy do IAM anexada aos desenvolvedores de cada conta com a lista dos modelos aprovados. :: Administradores locais poderiam alterá-la.
+ Uma SCP que negue a invocação de modelos com ARN diferente dos aprovados. :: Vale para todas as identidades das contas-membro, inclusive administradores.
- Um alarme do CloudWatch para o uso de modelos não aprovados. :: Avisa depois do uso, sem impedir.
E: Os modelos têm ARN, então podem ser controlados como outros recursos. SCPs definem o limite nas contas da organização e não concedem permissão: cada role ainda precisa do Allow.

@ 2.3.3 | medium | bedrock/latest/userguide/guardrails-sensitive-filters.html
Q: Um assistente de suporte com guardrail do Amazon Bedrock deve recusar mensagens de clientes que contenham número de cartão, mas, nas respostas, deve apenas ocultar e-mails e continuar a conversa. Como configurar o filtro de informação sensível?
- Bloquear cartão e e-mail, tanto na entrada quanto na saída. :: Uma resposta com e-mail seria recusada por inteiro.
+ Bloquear cartão na entrada e mascarar e-mail na saída. :: O bloqueio rejeita a mensagem, e o mascaramento troca o valor por um marcador.
- Mascarar cartão na entrada e bloquear e-mail na saída. :: Inverte os dois comportamentos pedidos.
- Criar tópicos negados chamados cartão e e-mail. :: Tópicos negados tratam de assuntos, não de formatos de dados.
E: Cada tipo de dado pode ter ação própria para entrada e saída. Mascarar substitui por marcadores como {EMAIL}; bloquear devolve a mensagem configurada. Expressões regulares cobrem formatos próprios.

@ 2.3.4 | hard | bedrock-agentcore/latest/devguide/policy.html
Q: Um agente de IA acessa ferramentas por meio do Amazon Bedrock AgentCore Gateway. A ferramenta de reembolso só pode ser usada para valores de até R$ 500, e a regra deve valer mesmo que o modelo seja convencido a ignorá-la. Onde aplicar o limite?
- No system prompt, com a regra escrita em destaque. :: Uma injeção de prompt pode levar o modelo a ignorar o texto.
- Na descrição da ferramenta, informando o valor máximo aceito e o motivo da recusa em caso de excesso. :: A descrição orienta o modelo e não impede a chamada.
- Na temperatura do modelo, reduzida para zero. :: Muda a variação das respostas, sem impor regras.
+ Em uma policy avaliada no gateway a cada chamada de ferramenta, antes da execução. :: O controle fica fora do modelo e examina os parâmetros da chamada.
E: Trate o agente como um cliente não confiável: autorize cada ação de forma determinística. A própria ferramenta também deve validar o limite, como segunda barreira.

@ 3.1.1 | hard | lambda/latest/dg/lambda-typescript.html
Q: Uma função Lambda em TypeScript é empacotada em .zip com toda a pasta node_modules, somando 90 MB, e tem cold start alto. Ela usa duas operações do AWS SDK v3 e uma biblioteca pequena. Qual mudança reduz o pacote e o tempo de inicialização?
- Mover a pasta node_modules inteira para uma layer. :: O código continua sendo carregado, então a inicialização muda pouco.
+ Gerar um único arquivo com o esbuild, com minificação e tree shaking, importando só os clients usados. :: O pacote leva apenas o código alcançado pela função.
- Aumentar o armazenamento efêmero para 5 GB. :: O /tmp não interfere no tamanho do pacote nem na inicialização.
- Trocar o runtime por uma imagem de contêiner com a mesma pasta de dependências e mais memória para a função. :: Muda o formato, mantendo as mesmas dependências.
E: No AWS SAM, Metadata com BuildMethod esbuild faz esse empacotamento; no CDK, a construct NodejsFunction. Incluir o próprio SDK no pacote também fixa a versão testada.

@ 3.1.3 | medium | codepipeline/latest/userguide/connections-github.html
Q: Uma empresa mantém o código no GitHub e quer que cada push na branch main inicie um pipeline do AWS CodePipeline, sem guardar tokens pessoais. Como integrar?
- Copiar o repositório para o S3 por um script agendado a cada hora e usar o bucket como origem. :: Atrasa o início e perde a relação com o commit.
- Salvar um token pessoal de uma pessoa da equipe no buildspec. :: Expõe a credencial e quebra quando a pessoa sai.
+ Criar uma conexão com o GitHub no AWS CodeConnections e usá-la na etapa de origem. :: A autorização é feita por um aplicativo do GitHub, sem token pessoal.
- Criar um usuário do IAM para o GitHub com permissão de administrador. :: Concede acesso amplo e uma chave permanente a um terceiro.
E: O CodeConnections também atende GitLab e Bitbucket. Os gatilhos podem filtrar por branch, tag, caminho de arquivo ou pull request.

@ 3.1.4 | medium | lambda/latest/dg/configuration-envvars.html
Q: O mesmo pacote de uma função Lambda deve ser usado em homologação e em produção, em contas diferentes. O nome da tabela e o nível de log mudam entre os ambientes. Qual é a prática recomendada?
- Gerar um pacote por ambiente com os valores fixos no código. :: O que foi testado em homologação não seria o mesmo que vai para produção.
- Escolher os valores no código a partir do número da conta. :: Mistura configuração com lógica e exige novo deploy a cada mudança.
- Criar uma branch do repositório para cada ambiente. :: As branches tendem a divergir, e o pacote deixa de ser único.
+ Passar os valores por variáveis de ambiente, definidas por parâmetros do template. :: O artefato é único, e só a configuração varia.
E: Construir uma vez e promover o mesmo artefato reduz surpresas. Para valores sensíveis ou alterados com frequência, use Secrets Manager, Parameter Store ou AppConfig.

@ 3.1.5 | hard | apigateway/latest/developerguide/how-to-custom-domains.html
Q: Uma empresa quer expor várias APIs REST em um único endereço, api.exemplo.com, com /pedidos indo para uma API e /clientes para outra. Os clientes ficam todos na mesma Região das APIs. O que deve ser configurado?
- Um registro CNAME no Route 53 para a URL padrão de cada API. :: Um CNAME não separa por caminho, e o certificado padrão não cobre o domínio próprio.
+ Um custom domain name regional, com certificado do ACM na mesma Região e um base path mapping por API. :: O mapeamento leva cada caminho à API e ao stage corretos.
- Uma única API com stages chamados pedidos e clientes. :: Stages representam versões da mesma API, não APIs diferentes.
- Um certificado do ACM em us-east-1 associado a cada stage das APIs, com um registro alias por caminho no Route 53. :: Stages não recebem certificados, e us-east-1 é exigida em domínios edge-optimized.
E: Domínio regional usa certificado da própria Região; domínio edge-optimized usa certificado de us-east-1. Depois, crie um registro alias no Route 53 para o domínio de destino informado pela API.

@ 3.2.1 | medium | serverless-application-model/latest/developerguide/using-sam-cli-sync.html
Q: Durante o desenvolvimento, uma equipe altera o código de funções Lambda várias vezes por hora e espera minutos por um sam deploy completo a cada mudança para testar com serviços reais. Qual comando acelera o ciclo em um ambiente de desenvolvimento?
- sam build --use-container em cada alteração. :: Reconstrói em contêiner e não atualiza a nuvem.
- sam deploy --no-execute-changeset em cada alteração. :: Cria o change set sem aplicar a mudança.
+ sam sync --watch no ambiente de desenvolvimento. :: Detecta mudanças e atualiza direto o código das funções, sem um deploy completo.
- sam local invoke em cada alteração. :: Executa localmente, sem testar a função publicada com as permissões reais.
E: Para mudanças só de código, o sam sync chama as APIs dos serviços e termina em segundos. Ele pode gerar drift em relação ao template, por isso não é indicado para produção.

@ 3.2.2 | medium | https://github.com/m-radzikowski/aws-sdk-client-mock
Q: Um teste unitário em Jest de uma função Lambda chama o DynamoDB real, falha sem internet e grava dados em uma tabela compartilhada. A equipe quer testes rápidos e isolados que confirmem se a função envia os parâmetros corretos. O que deve usar?
- Uma tabela separada do DynamoDB para cada desenvolvedor, criada antes dos testes e excluída ao final da execução. :: Isola os dados, mas os testes continuam lentos e dependentes da rede.
- Um tempo limite maior para cada teste. :: Tolera lentidão, sem remover a dependência.
- A execução dos testes somente no pipeline. :: Atrasa o retorno e mantém o acesso ao serviço real.
+ Um mock do client do SDK, como o aws-sdk-client-mock, com asserções sobre o comando enviado. :: Substitui a chamada e permite verificar os parâmetros e simular erros.
E: Testes unitários simulam os serviços e testam a lógica. Permissões, formatos reais e configuração são cobertos por poucos testes de integração em um ambiente da AWS.

@ 3.2.3 | hard | lambda/latest/dg/testing-guide.html
Q: Uma função Lambda passa em todos os testes unitários com mocks, mas falha em homologação com AccessDeniedException ao gravar em uma tabela. Que tipo de teste teria encontrado o problema antes da produção, e onde deve rodar?
+ Um teste de integração contra recursos reais, em um ambiente efêmero criado pelo pipeline. :: Exercita a role, a configuração e o serviço de verdade.
- Um teste unitário com mock que devolva AccessDeniedException, executado a cada commit no pipeline. :: Mostra como o código reage ao erro, sem verificar a permissão real.
- Um teste de snapshot do template gerado pelo CDK. :: Detecta mudanças no template, mas não se as permissões bastam para o código.
- Um teste de carga em produção logo após o deploy. :: Encontra tarde demais, com usuários afetados.
E: Mocks não conhecem IAM, cotas nem formatos reais. Uma stack temporária por branch ou pull request permite testar na nuvem e excluir tudo ao final.

@ 3.2.4 | hard | lambda/latest/dg/configuring-alias-routing.html
Q: Uma equipe quer comparar em produção a versão 12 com a versão 11 de uma função Lambda, enviando 5% das chamadas à nova por alguns dias, sem usar o CodeDeploy. Como fazer isso com o MENOR esforço?
- Publicar duas funções e escolher uma delas ao acaso no frontend. :: Leva a decisão ao cliente e duplica a infraestrutura.
- Definir reserved concurrency de 5% para a versão 12. :: Reserved concurrency vale para a função inteira e não divide tráfego.
+ Configurar no alias de produção um peso de 5% para a versão 12. :: O alias divide as invocações entre duas versões publicadas.
- Criar uma regra ponderada no Route 53 para o ARN de cada versão. :: O Route 53 direciona nomes DNS, não ARNs de funções.
E: O weighted alias aceita duas versões com a mesma role e a mesma configuração de DLQ, e nenhuma pode ser $LATEST. As métricas por versão executada mostram a diferença de erros e de latência.

@ 3.3.2 | hard | eks/latest/userguide/pod-identities.html
Q: Um Deployment no Amazon EKS precisa ler mensagens de uma fila SQS. Os nós hospedam pods de várias equipes, e só esse serviço deve ter acesso à fila. Como conceder a permissão?
- Adicionar a permissão à role das instâncias dos nós e restringir o uso com labels do Kubernetes. :: Todos os pods daqueles nós herdariam o acesso.
+ Associar uma role do IAM à service account do pod, com EKS Pod Identity ou IRSA. :: Cada service account recebe credenciais próprias e temporárias.
- Guardar uma chave de acesso em um Secret do Kubernetes. :: Usa credencial permanente, que precisaria ser rotacionada.
- Criar uma NetworkPolicy que libere o endereço da fila. :: Controla tráfego entre pods, sem conceder permissão no IAM.
E: É o equivalente no EKS à task role do ECS. O SDK encontra as credenciais do pod pela cadeia padrão, sem mudança no código.

@ 3.3.3 | hard | AWSCloudFormation/latest/TemplateReference/aws-attribute-updatereplacepolicy.html
Q: Um desenvolvedor renomeou a propriedade TableName de uma tabela do DynamoDB em um template do CloudFormation. Após a atualização da stack, a tabela antiga e seus dados sumiram. Quais medidas evitariam a perda? Selecione DUAS respostas.
- Habilitar a proteção contra exclusão da stack. :: Impede apagar a stack inteira, mas não a substituição de um recurso.
+ Definir UpdateReplacePolicy como Retain na tabela. :: Mantém o recurso antigo quando a atualização exige substituição.
- Definir um timeout maior para a operação da stack. :: Não interfere na decisão de substituir o recurso.
+ Criar um change set e verificar a indicação de substituição antes de executar. :: O change set mostraria que a mudança recria a tabela.
- Executar drift detection depois da atualização. :: Só compararia o estado final, com os dados já perdidos.
E: Mudar o nome de um recurso costuma exigir substituição. DeletionPolicy trata a remoção do recurso ou da stack; UpdateReplacePolicy trata a substituição. Convém definir as duas em recursos com dados.

@ 3.3.5 | medium | codebuild/latest/userguide/build-spec-ref.html
Q: Um projeto do CodeBuild executa testes e gera um pacote. O pipeline precisa falhar quando um teste falhar, exibir o resultado de cada teste no console e passar o pacote à etapa de deploy. Quais seções do buildspec atendem aos dois últimos pontos?
- cache e env, com os caminhos do pacote e dos resultados. :: O cache acelera builds, e env define variáveis.
- phases e version, com comandos echo para cada resultado e o caminho do pacote na última fase. :: Só escreveria texto no log da build.
- proxy e batch, com um item para cada etapa seguinte. :: Tratam de proxy de rede e de builds em lote.
+ reports, para os resultados dos testes, e artifacts, para o pacote. :: O primeiro publica relatórios, e o segundo entrega arquivos à etapa seguinte.
E: Um comando com código de saída diferente de zero já faz a fase falhar. Os relatórios aceitam formatos como JUnit XML e de cobertura, e mostram a evolução entre builds.

@ 3.3.8 | medium | codepipeline/latest/userguide/pipelines-filter.html
Q: Uma equipe usa uma única branch principal e quer que todo merge vá para homologação e que somente versões marcadas, como v2.3.0, sejam publicadas em produção. Qual configuração atende com o fluxo do Git que já existe?
+ Um pipeline iniciado por push na branch principal e outro iniciado por tags no padrão v*. :: Tags marcam um commit exato e servem como gatilho de release.
- Uma branch permanente por versão publicada em produção. :: Cria divergência entre branches e contraria o fluxo atual.
- Um único pipeline com a etapa de produção executada em todo merge na branch principal. :: Publicaria em produção commits que não foram marcados.
- Um arquivo no S3 com o número da versão, conferido a cada hora. :: Cria um controle paralelo ao Git e atrasa a publicação.
E: Tags identificam o ponto do histórico que foi publicado, o que facilita reproduzir ou voltar a uma versão. Pipelines do tipo V2 filtram gatilhos por tags, branches e caminhos.

@ 3.3.9 | medium | https://kiro.dev/docs/cli/headless/
Q: Uma equipe quer usar um agente de IA no pipeline para resumir os riscos de cada mudança antes da produção. O pipeline publica sistemas críticos. Qual forma de uso é a mais adequada?
- Dar ao agente uma role de administrador e deixá-lo aprovar as implantações sozinho quando o risco for baixo. :: Uma resposta errada ou manipulada chegaria direto à produção.
- Substituir os testes automatizados pela análise do agente. :: A análise varia entre execuções e não comprova o comportamento.
+ Executar o agente em modo não interativo, com permissões de leitura, e anexar o resumo a uma aprovação humana. :: O agente apoia a decisão, e o controle permanece com testes e pessoas.
- Executar o agente depois do deploy, sem registrar o resultado. :: Perde a chance de evitar o problema e não deixa histórico.
E: Agentes em CI/CD devem ter permissões mínimas, saída registrada e verificações determinísticas ao redor. Conteúdo do repositório também pode conter instruções maliciosas dirigidas ao agente.

@ 4.1.1 | hard | AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html
Q: Mensagens de uma fila SQS estão indo para a dead-letter queue, embora os logs da função Lambda consumidora mostrem processamento com sucesso em algumas delas. O maxReceiveCount é 1, e a função às vezes sofre throttling. Qual é a explicação mais provável?
- A função exclui as mensagens antes de processá-las, e o SQS envia para a DLQ as cópias que não foram confirmadas. :: Mensagens excluídas não iriam para a DLQ.
+ Recebimentos que não viram processamento, como no throttling, contam para o limite, que está baixo demais. :: Com valor 1, uma única falha já manda a mensagem para a DLQ.
- A DLQ tem período de retenção menor que o da fila de origem. :: Isso afeta o descarte na DLQ, e não a chegada de mensagens.
- A fila de origem e a DLQ estão na mesma conta. :: É o arranjo exigido, e não um problema.
E: Para filas que acionam a Lambda, a recomendação é um maxReceiveCount de pelo menos 5. Corrigida a causa, o redrive da DLQ devolve as mensagens à fila de origem.

@ 4.1.2 | hard | apigateway/latest/developerguide/api-gateway-metrics-and-dimensions.html
Q: Em uma API REST do API Gateway, a métrica Latency está em 1.200 ms, e a IntegrationLatency, em 150 ms. O backend é uma função Lambda, e a API usa um Lambda authorizer. Onde investigar primeiro?
- No código da função de backend, que consome a maior parte do tempo. :: A IntegrationLatency mostra que o backend responde em 150 ms.
- Na rede do cliente, que está lenta. :: A Latency mede do recebimento da requisição ao envio da resposta pela API, sem a rede do cliente.
- Na tabela do DynamoDB usada pelo backend. :: O tempo da tabela já estaria dentro da IntegrationLatency.
+ No Lambda authorizer, já que o tempo extra está no próprio API Gateway. :: A diferença entre as métricas cobre autorização, validação e transformações.
E: Latency menos IntegrationLatency é o tempo gasto pela API fora do backend. Habilitar o cache do authorizer ou otimizar seu cold start reduz essa parte. Os access logs podem registrar a latência do authorizer.

@ 4.1.3 | hard | AmazonCloudWatch/latest/logs/AnalyzingLogData.html
Q: Uma função Lambda apresenta timeouts esporádicos. A equipe quer descobrir, nas últimas 24 horas, se esses casos coincidem com cold starts, usando somente os logs padrão da função. O que deve procurar no CloudWatch Logs Insights?
+ O campo @initDuration nos registros do tipo REPORT, comparado com as requisições que tiveram timeout. :: Init Duration só aparece quando houve inicialização do ambiente.
- O campo @billedDuration nos registros do tipo START, comparado com o timeout configurado. :: O registro START não traz duração, e a duração cobrada não indica cold start.
- O campo @maxMemoryUsed em todos os registros. :: Mostra memória, útil para falta de memória, não para cold start.
- O campo @logStream, contando as linhas de cada stream. :: Indica quantos ambientes houve, sem ligar o timeout à inicialização.
E: O relatório da Lambda traz duração, duração cobrada, memória e, em cold starts, a inicialização. Uma consulta simples é: filter @type = "REPORT" | stats count(@initDuration), avg(@initDuration) by bin(1h).

@ 4.1.4 | hard | AWSCloudFormation/latest/UserGuide/troubleshooting.html
Q: A atualização de uma stack do CloudFormation falhou e o rollback também, deixando a stack em UPDATE_ROLLBACK_FAILED. Os eventos mostram que um security group criado pela stack foi apagado manualmente. Como devolver a stack a um estado em que possa ser atualizada?
- Excluir a stack e recriá-la do zero. :: Resolve ao custo de remover recursos que estão funcionando.
+ Corrigir a causa ou pular o recurso problemático e executar continue-update-rollback. :: O rollback é concluído, e a stack volta a UPDATE_ROLLBACK_COMPLETE.
- Executar update-stack com o template corrigido, recriando o security group com o mesmo nome lógico. :: Atualizações não são aceitas nesse estado.
- Executar create-change-set com o tipo CREATE. :: Esse tipo serve para stacks novas.
E: Alterações manuais em recursos da stack causam drift e falhas como esta. A opção resources-to-skip ignora recursos no rollback, mas depois é preciso alinhar o template com a realidade.

@ 4.1.5 | hard | AmazonCloudWatch/latest/monitoring/Investigations.html
Q: Um assistente de IA para operações sugere que a causa de um incidente é falta de memória e recomenda dobrar a memória de uma função Lambda. Os gráficos mostram uso máximo de 40% da memória e aumento do tempo de resposta de uma API externa. O que o desenvolvedor deve fazer?
- Aplicar a recomendação, já que o assistente analisou mais dados. :: A evidência disponível contradiz a hipótese.
- Desativar o assistente e ignorar as sugestões futuras. :: Uma hipótese errada não elimina a utilidade da ferramenta.
+ Confrontar a sugestão com as métricas e os traces e investigar primeiro a API externa. :: Os dados apontam para a dependência, e a hipótese precisa ser validada antes de agir.
- Dobrar a memória e o timeout ao mesmo tempo para garantir que o incidente não volte. :: Altera duas variáveis sem evidência e pode mascarar a causa.
E: Sugestões de IA são hipóteses. Uma mudança por vez, apoiada em métrica, trace ou log, permite confirmar a causa e saber o que de fato corrigiu o problema.

@ 4.2.2 | medium | AmazonCloudWatch/latest/monitoring/cloudwatch_concepts.html
Q: Uma equipe publica uma métrica personalizada de tempo de checkout com o ID do cliente como dimensão. A fatura do CloudWatch disparou, e os gráficos ficaram difíceis de ler. Qual é a correção adequada?
- Publicar a métrica com resolução de um segundo. :: Aumenta a granularidade e o custo, sem reduzir as séries.
- Reduzir a retenção da métrica para sete dias. :: A retenção de métricas não é configurável, e a cobrança é por métrica.
- Publicar uma métrica com nome diferente para cada cliente e agrupar todas em um único painel. :: Continua criando uma série por cliente.
+ Usar dimensões de baixa cardinalidade, como plano e Região, e registrar o ID do cliente no log. :: Cada combinação de dimensões é uma métrica cobrada, e o detalhe fica pesquisável no log.
E: Métrica responde quanto; log responde quem. O formato EMF permite colocar o ID do cliente como propriedade do log, sem transformá-lo em dimensão.

@ 4.2.4 | medium | xray/latest/devguide/xray-sdk-migration.html
Q: Uma equipe vai iniciar um serviço novo em Node.js e quer tracing distribuído com possibilidade de enviar dados ao AWS X-Ray e a outra ferramenta no futuro. Qual instrumentação é a recomendada hoje?
+ OpenTelemetry, por meio da AWS Distro for OpenTelemetry (ADOT). :: É um padrão aberto, exporta para vários destinos e é a recomendação da AWS para código novo.
- O AWS X-Ray SDK, com o daemon em cada servidor. :: Está em modo de manutenção, recebendo apenas correções de segurança.
- Logs com horários de início e fim em cada serviço. :: Exige montar os traces manualmente.
- Métricas personalizadas do CloudWatch para cada chamada. :: Mostram agregados, sem o caminho de cada requisição.
E: O serviço X-Ray continua recebendo e mostrando traces; o que mudou foi a recomendação do SDK. O OpenTelemetry separa a instrumentação do destino dos dados.

@ 4.2.5 | hard | eks/latest/best-practices/application.html
Q: Um pod no Amazon EKS às vezes entra em deadlock e para de responder sem encerrar o processo. Além disso, ele leva 40 segundos para carregar dados antes de poder atender. Como configurar as verificações?
- Uma readiness probe para o deadlock e uma liveness probe para a carga inicial. :: Inverte os papéis: a readiness não reinicia o contêiner.
+ Uma liveness probe para o deadlock e uma readiness probe para a carga inicial. :: A liveness reinicia o contêiner travado, e a readiness só libera tráfego quando ele está pronto.
- Apenas uma liveness probe com intervalo de um segundo. :: Poderia reiniciar o contêiner repetidamente durante a carga.
- Apenas uma readiness probe que consulte todas as dependências externas antes de liberar o pod. :: Tiraria o pod do tráfego, mas não resolveria o deadlock.
E: Liveness responde se é preciso reiniciar; readiness, se pode receber tráfego. Para inicializações longas, uma startup probe adia as outras duas até a aplicação subir.

@ 4.3.1 | hard | autoscaling/ec2/userguide/as-using-sqs-queue.html
Q: Tarefas em instâncias EC2 processam mensagens de uma fila SQS. O Auto Scaling group escala pela CPU, que permanece baixa porque o trabalho espera respostas externas, e a fila cresce por horas. Qual política de escala é a mais adequada?
- Escala pela CPU com um limite menor, de 10%. :: A CPU continua sem relação com o volume pendente.
- Escala agendada em horários fixos do dia. :: Só ajuda se os picos forem previsíveis, o que não foi dito.
+ Target tracking com a métrica de mensagens pendentes por instância. :: Relaciona a capacidade ao trabalho acumulado e ao tempo de processamento aceitável.
- Escala pela quantidade de mensagens excluídas da fila nos últimos cinco minutos. :: Mede o trabalho concluído, e não o que falta.
E: A métrica backlog por instância é ApproximateNumberOfMessages dividido pelas instâncias em serviço. O alvo vem da latência aceitável dividida pelo tempo médio de cada mensagem.

@ 4.3.3 | medium | AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-batch-api-actions.html
Q: Um produtor envia 2.000 mensagens pequenas por segundo ao SQS, uma por chamada, e o custo das requisições é alto. O que reduz o custo e aumenta a vazão com pouca mudança?
- Aumentar o período de retenção da fila. :: Afeta por quanto tempo as mensagens ficam guardadas.
- Trocar SendMessage por chamadas feitas em paralelo. :: Aumenta a vazão, mas o número de requisições continua igual.
- Comprimir cada mensagem antes do envio. :: Mensagens pequenas já cabem em uma unidade de cobrança.
+ Usar SendMessageBatch com até 10 mensagens por chamada. :: Uma requisição leva até 10 mensagens, reduzindo as chamadas em até 90%.
E: O SQS cobra por requisição em blocos de 64 KB. Trate a lista Failed da resposta, porque um lote pode ter sucesso parcial. DeleteMessageBatch traz o mesmo ganho no consumo.

@ 4.3.4 | hard | AmazonCloudFront/latest/DeveloperGuide/using-managed-cache-policies.html
Q: Uma API REST regional atende usuários em vários países. As respostas mudam por usuário e não podem ficar em cache, e os usuários distantes têm latência alta. Qual solução reduz a latência sem alterar o código da API?
- Habilitar o cache do stage no API Gateway. :: As respostas são diferentes por usuário e não podem ser guardadas.
+ Colocar o CloudFront na frente da API com o cache desabilitado para essas rotas. :: A conexão termina na borda e segue pela rede da AWS, com conexões reaproveitadas.
- Aumentar a memória das funções do backend. :: Reduz o processamento, mas não a distância de rede.
- Definir provisioned concurrency para as funções em todas as Regiões com usuários. :: Remove cold start, e o problema é a distância.
E: Mesmo sem cache, o CloudFront reduz o tempo de handshake TLS e usa rotas melhores até a origem. Se a latência ainda for alta, a alternativa é publicar a API em mais de uma Região.

@ 4.3.6 | medium | amazondynamodb/latest/APIReference/API_BatchGetItem.html
Q: Um desenvolvedor pede a um assistente de IA que otimize uma função lenta. O assistente propõe reescrever o algoritmo de ordenação. O trace mostra que 92% do tempo é gasto em chamadas sequenciais ao DynamoDB. Qual é a melhor próxima ação?
+ Informar ao assistente os dados do trace e pedir uma alternativa para as chamadas, como BatchGetItem. :: Com a evidência, a sugestão ataca a parte que realmente consome o tempo.
- Aplicar a mudança na ordenação e medir na próxima versão com o mesmo volume de dados. :: Atua sobre, no máximo, 8% do tempo.
- Aumentar o timeout da função até a otimização ficar pronta. :: Evita erros, sem melhorar o desempenho.
- Pedir várias sugestões e aplicar todas de uma vez. :: Dificulta saber o que ajudou e aumenta o risco de erro.
E: Otimize o que a medição aponta. BatchGetItem busca até 100 itens por chamada, e é preciso repetir as UnprocessedKeys. Ferramentas de IA rendem mais quando recebem métricas, traces e o trecho de código relevante.

@ 2.1.5 | medium | AmazonRDS/latest/UserGuide/UsingWithRDS.IAMDBAuth.html
Q: Uma aplicação em instâncias EC2 se conecta a um banco Amazon RDS for PostgreSQL com usuário e senha. A equipe quer eliminar a senha e controlar o acesso ao banco com a role das instâncias. O número de conexões novas por segundo é baixo. Qual solução atende ao requisito?
- Guardar a senha no Parameter Store como SecureString. :: Protege a senha, mas ela continua existindo.
- Permitir no security group do banco apenas o security group das instâncias. :: Controla a rede; o banco ainda exige autenticação.
+ Habilitar a autenticação IAM no banco e gerar um token de conexão com a role das instâncias. :: O token assinado substitui a senha e vale por 15 minutos.
- Publicar o banco com acesso público e exigir TLS nas conexões. :: Aumenta a exposição e não elimina a senha.
E: A role precisa de rds-db:connect para o usuário do banco. O token só é verificado na abertura da conexão, que pode durar mais que ele. Para muitas conexões curtas, combine com o RDS Proxy.

@ 2.3.5 | medium | bedrock/latest/userguide/model-invocation-logging.html
Q: Uma empresa de saúde usa o Amazon Bedrock e precisa manter um registro auditável de prompts e respostas por um ano, com acesso apenas da equipe de conformidade. Os desenvolvedores devem ver somente métricas de uso. Qual configuração atende ao requisito?
- Gravar prompts e respostas com console.log na função que chama o modelo. :: Espalha dados de saúde em logs que os desenvolvedores costumam ler.
+ Enviar o registro de invocações a um bucket do S3 com chave própria do KMS, acesso só da equipe de conformidade e lifecycle de um ano. :: Separa os dados sensíveis dos logs de operação e define o prazo de guarda.
- Usar o CloudTrail, que registra o texto completo de cada prompt por padrão. :: O CloudTrail registra a chamada de API, sem o conteúdo da conversa.
- Desligar todos os registros para não guardar dados sensíveis. :: Descumpre a exigência de auditoria.
E: As métricas do Bedrock no CloudWatch, como contagem de tokens e latência, não trazem conteúdo e podem ser abertas aos desenvolvedores. O conteúdo fica em um destino restrito.

@ 3.3.4 | hard | codedeploy/latest/userguide/deployment-steps-ecs.html
Q: Um serviço do Amazon ECS atrás de um Application Load Balancer usa implantação blue/green pelo AWS CodeDeploy. A equipe quer testar a versão nova com tráfego interno antes de expô-la aos clientes e poder voltar rapidamente por uma hora após a troca. O que deve configurar? Selecione DUAS respostas.
+ Um test listener em outra porta, associado ao target group da versão nova. :: Permite acessar a versão nova antes de mudar o listener de produção.
- Um health check mais curto no target group da versão antiga. :: Não cria um caminho de teste nem afeta a volta.
+ Um tempo de espera de uma hora antes de encerrar as tarefas originais. :: Com as tarefas antigas ativas, voltar é apenas redirecionar o tráfego.
- Um segundo cluster do ECS com o mesmo nome de serviço. :: O blue/green do CodeDeploy usa dois target groups no mesmo serviço.
- Um minimumHealthyPercent de 0% durante a implantação. :: É um parâmetro do rolling update e reduziria a disponibilidade.
E: O hook AfterAllowTestTraffic pode executar testes automáticos pelo test listener. O próprio ECS também passou a oferecer implantação blue/green nativa, com os mesmos conceitos.

@ 4.2.3 | medium | codepipeline/latest/userguide/detect-state-changes-cloudwatch-events.html
Q: Uma equipe quer receber uma mensagem no canal de operações sempre que uma execução do AWS CodePipeline falhar, com o nome do pipeline e da etapa. Não quer escrever um processo que consulte o estado do pipeline. Qual solução atende ao requisito?
- Uma função agendada que chame ListPipelineExecutions a cada minuto. :: É justamente a consulta periódica que o enunciado quer evitar.
- Um metric filter nos logs do CodeBuild com a palavra FAILED. :: Só cobre etapas de build e depende do texto do log.
- Uma ação de aprovação manual no fim do pipeline. :: Pararia as execuções com sucesso, sem avisar as que falham.
+ Uma regra do EventBridge para mudanças de estado com FAILED, enviando a um tópico do SNS. :: O CodePipeline publica eventos de estado, e a regra filtra e notifica.
E: Um input transformer deixa a mensagem legível. Os eventos existem no nível de pipeline, etapa e ação; escolher a etapa ou a ação ajuda a localizar a falha.

@ 4.3.2 | hard | lambda/latest/dg/foundation-arch.html
Q: Uma função Lambda de cálculo, limitada por CPU, custa caro. A equipe quer reduzir o custo mantendo a duração ou melhorando-a. O código é TypeScript puro, sem dependências nativas. Qual mudança oferece o melhor retorno com MENOS esforço?
- Reescrever a função em uma linguagem compilada. :: Pode reduzir a duração, mas exige muito trabalho.
- Dividir o cálculo em dez funções encadeadas de forma síncrona. :: Paga pela espera de cada função e aumenta a latência.
+ Mudar a arquitetura para arm64 e comparar as medidas antes de promover a versão. :: O preço por GB-segundo é menor, e código sem binários nativos roda sem alteração.
- Reduzir a memória ao mínimo para diminuir o preço por segundo. :: Diminui a CPU e prolonga a execução de uma função limitada por CPU.
E: Funções em arm64 usam processadores AWS Graviton. Dependências com binários precisam de versões compatíveis. O teste com alias ponderado ou com o Lambda Power Tuning confirma o ganho.
