# 03. Formatos, APIs e orquestração
@ 3 Integração por arquivos, REST e eventos; CSV, JSON, XML e Parquet; orquestração, agendamento e Airflow.

## Formatos
• CSV: simples, sem tipos nem esquema. Cuidado com separador e codificação.
• JSON: hierárquico, com tipos básicos. JSON Lines: um objeto por linha.
• XML: marcas e validação por XSD. Mais pesado.
• Parquet: colunar, binário, comprimido, com esquema. Bom para análise.

## REST
GET lê, POST cria, PUT substitui, PATCH altera parte, DELETE remove. GET, PUT e DELETE são idempotentes. POST não é.

Códigos: 200 certo, 201 criado, 400 pedido inválido, 401 sem autenticação, 403 sem permissão, 404 não achado, 429 pedidos demais, 500 erro do servidor.

## Airflow
• DAG: tarefas ligadas sem ciclo. Operator: modelo de tarefa. Sensor: espera algo ocorrer. XCom: troca dados pequenos.
• Scheduler dispara. Executor define onde roda.
• Backfill: roda períodos passados. Retry: repete a tarefa que falhou.

O Airflow coordena. O trabalho pesado deve ficar no Spark ou no banco.

## Questões
Q: Uma tabela de 300 colunas é lida todos os dias por consultas que usam 5 delas. O formato que mais reduz a leitura é o
- TXT de largura fixa, que dispensa os separadores. :: Também exige a leitura das linhas.
+ Parquet, que permite ler só as colunas pedidas. :: É colunar e comprime bem.
- CSV, que guarda cada linha como texto simples. :: Exige ler a linha inteira.
- XML, que valida a estrutura com um esquema XSD. :: É pesado e orientado a registros.
- JSON, que repete o nome do campo em cada registro. :: Aumenta o volume e exige ler tudo.
E: Poucas colunas, muitas linhas: colunar.

Q: Um cliente envia o mesmo pedido duas vezes, por falha de rede. Para que a repetição não crie dois registros, o verbo HTTP mais adequado, com o identificador definido pelo cliente, é
+ PUT, que é idempotente. :: Repetir deixa o recurso no mesmo estado.
- POST, que é idempotente. :: POST pode criar um registro a cada envio.
- GET, que é idempotente. :: GET é de leitura e não cria.
- DELETE, que é idempotente. :: Remove, e não cria.
- PATCH, que sempre é idempotente. :: PATCH pode não ser, e serve a alteração parcial.
E: Idempotente: uma vez ou dez, o mesmo estado final.

Q: Uma rotina chama uma API com um token válido, mas o usuário não tem direito àquele recurso. O código de resposta esperado é
- 404, pois o endereço do recurso não existe no serviço. :: O recurso existe.
- 401, pois a identidade não foi informada ao serviço. :: O token é válido.
+ 403, pois a identidade é conhecida, mas falta permissão. :: Autenticado, mas não autorizado.
- 500, pois ocorreu uma falha interna no servidor. :: O servidor respondeu corretamente.
- 429, pois o limite de chamadas foi ultrapassado. :: Não há excesso de chamadas.
E: 401: quem é você? 403: sei quem é, mas não pode.

Q: Em um DAG do Airflow, a tarefa “relatório” só pode começar quando “carga” e “validação” terminarem. Se for criada também uma dependência de “relatório” para “carga”,
- “carga” e “relatório” passam a ser executadas ao mesmo tempo. :: Uma esperaria a outra.
- a tarefa “validação” deixa de ser necessária para “relatório”. :: Essa dependência continua.
+ o DAG se torna inválido, pois passa a ter um ciclo. :: Uma tarefa dependeria da outra nos dois sentidos.
- o agendador executa “carga” duas vezes, antes e depois. :: O DAG não é aceito.
- a tarefa “relatório” passa a ser um sensor da tarefa “carga”. :: Sensor é um tipo de operador, e não uma dependência.
E: DAG: grafo dirigido e sem ciclo.

Q: Um processo deve começar somente depois que um arquivo de um parceiro chegar, em horário variável. No Airflow, o recurso indicado é
- um executor, que define onde a tarefa é executada. :: Não espera arquivos.
+ um sensor, que aguarda a chegada do arquivo. :: Espera a condição e libera as tarefas seguintes.
- um XCom, que transporta o arquivo entre tarefas. :: Serve a valores pequenos entre tarefas.
- um pool, que limita as tarefas simultâneas. :: Controla o paralelismo.
- um backfill, que executa os períodos passados. :: Trata de datas anteriores.
E: Esperar uma condição externa: sensor.

Q: Uma tarefa do Airflow carrega 50 GB na memória do próprio servidor para transformar os dados, e as outras tarefas travam. A correção de desenho é
- aumentar o número de repetições da tarefa. :: Repetir não reduz o consumo.
- passar os 50 GB entre as tarefas por XCom. :: XCom não é feito para grandes volumes.
- criar uma cópia do DAG para cada tarefa. :: Mantém o peso no mesmo servidor.
- trocar o agendamento diário por um horário. :: Aumentaria a carga.
+ enviar a transformação ao Spark ou ao banco. :: O orquestrador coordena, e o motor processa.
E: Maestro não carrega o piano.

Q: Um arquivo CSV recebido mostra “São Paulo” como “SÃ£o Paulo” e desloca colunas quando há vírgula no nome. As causas são, respectivamente,
+ codificação lida de forma errada e falta de aspas no campo. :: UTF-8 lido como Latin-1 e separador dentro do texto.
- falta de aspas no campo e codificação lida de forma errada. :: As causas estão trocadas.
- falta de esquema XSD e excesso de linhas no arquivo. :: XSD é do XML, e o volume não causa o defeito.
- compressão colunar e ausência de tipos numéricos. :: CSV não tem compressão colunar.
- quebra de linha no fim e nome de coluna repetido. :: Não explicam os sintomas.
E: Combine codificação, separador e aspas com quem envia.

Q: Sobre formatos e integração, avalie as afirmativas a seguir.\nI. O CSV guarda, no próprio arquivo, o tipo de cada coluna.\nII. O Parquet armazena o esquema junto com os dados.\nIII. O backfill executa um fluxo para períodos já passados.\nEstá correto o que se afirma em
- I, apenas. :: CSV é texto sem tipos.
- II, apenas. :: A III também é verdadeira.
- I e II, apenas. :: A I é falsa.
- I e III, apenas. :: A I é falsa.
+ II e III, apenas. :: Características do Parquet e do backfill.
E: No CSV, quem lê precisa saber os tipos.

## Flashcards
F: 401 ou 403?
V: 401: sem autenticação. 403: sem permissão.
F: Por que Parquet é bom para análise?
V: É colunar, comprimido e tem esquema.
F: O que é um DAG?
V: Tarefas ligadas por dependências, sem ciclo.
F: Que verbos REST são idempotentes?
V: GET, PUT e DELETE. POST não é.
