# 03. Arquiteturas analíticas
@ 1 Data warehouse, data mart, data lake, lakehouse, data mesh; OLTP e OLAP; arquiteturas híbridas e em nuvem.

## OLTP e OLAP
• OLTP: operação do dia a dia. Muitas transações curtas, dado atual, normalizado.
• OLAP: análise. Poucas consultas pesadas, histórico, dimensional.

Operações OLAP: roll-up sobe o nível; drill-down desce; slice fixa um valor; dice filtra vários; pivot gira.

## Onde guardar
• Data warehouse: integrado, por assunto, histórico e não volátil. Esquema na escrita.
• Data mart: recorte por área. Dimensões conformadas permitem juntar data marts.
• Data lake: dado bruto em qualquer formato. Esquema na leitura. Sem governança, vira pântano.
• Lakehouse: arquivos do lake com transações ACID e esquema (Delta, Iceberg, Hudi).

Camadas comuns: bronze (bruto), prata (limpo) e ouro (pronto para o negócio).

## Data mesh
É organização, e não produto. Quatro princípios: domínio é dono, dado como produto, plataforma de autosserviço e governança federada.

Híbrida: parte local e parte na nuvem.

## Questões
Q: Cada departamento de um banco criou o seu data mart, com cadastros próprios de instituição e calendário. Agora, não é possível cruzar os resultados. A solução de modelagem é adotar
- dimensões degeneradas, guardadas nas tabelas fato. :: São números de documento sem dimensão própria.
- cópias diárias das dimensões de cada departamento. :: Mantêm as definições divergentes.
- tabelas fato sem fatos, uma para cada departamento. :: Registram eventos sem medida.
- índices compostos nas dimensões de cada departamento. :: Melhoram o acesso, mas não a integração.
+ dimensões conformadas, compartilhadas entre os data marts. :: As mesmas chaves e definições permitem juntar os fatos.
E: Mesma dimensão, mesma definição, resultados comparáveis.

Q: Um órgão quer guardar milhões de documentos, áudios e tabelas no formato original e decidir depois como usá-los. A escolha inicial e a sua principal cautela são, respectivamente,
- data lake e conversão prévia de tudo em tabelas. :: Contraria a guarda no formato original.
- data warehouse e definição do esquema na leitura. :: O warehouse define o esquema na escrita.
- data mart e integração de todas as áreas do órgão. :: Data mart é recorte de uma área.
+ data lake e governança com catálogo. :: O formato livre exige metadados, para não virar pântano.
- banco OLTP e carga de áudios em tabelas normalizadas. :: OLTP não se destina a esse uso.
E: Lake: guarda primeiro, estrutura depois.

Q: Uma equipe usa arquivos em um data lake e sofre com leituras durante gravações parciais e com falta de histórico de versões. Ela quer manter os arquivos abertos e ganhar transações ACID. A arquitetura indicada é
- o cubo OLAP, com os totais dos arquivos já calculados. :: Resolve desempenho de consulta, e não a gravação.
+ o lakehouse, com tabelas transacionais nos arquivos. :: Soma a flexibilidade do lake e as garantias do warehouse.
- o data mart, com um recorte dos arquivos para cada área. :: Não dá transação aos arquivos.
- o OLTP, com uma tabela normalizada para cada arquivo. :: Abandona os arquivos abertos.
- o data mesh, com um domínio responsável por cada arquivo. :: Trata da organização, e não das transações.
E: Delta Lake, Iceberg e Hudi são exemplos.

Q: Em relação ao data mesh, é correto afirmar que ele
+ torna cada domínio responsável por seus dados. :: É o princípio da propriedade por domínio.
- centraliza em uma única equipe a produção de todos os dados. :: É o modelo que o mesh procura superar.
- é um banco de dados distribuído vendido como serviço em nuvem. :: É abordagem de organização, e não produto.
- exige que todos os domínios usem o mesmo sistema de origem. :: Os domínios podem ter origens próprias.
- dispensa a governança, pois cada domínio define suas regras. :: Adota governança federada, com regras comuns.
E: Autonomia com regras comuns.

Q: Um analista vê o crédito por ano. Primeiro, desce para trimestre. Depois, fixa apenas o Nordeste. As operações OLAP são, respectivamente,
- drill-down e pivot. :: Pivot troca os eixos.
- roll-up e slice. :: Roll-up sobe para um nível mais resumido.
+ drill-down e slice. :: Aumentou o detalhe e fixou um valor de uma dimensão.
- pivot e roll-up. :: Não houve giro nem resumo.
- slice e dice. :: A primeira operação mudou o nível de detalhe.
E: Slice: um corte. Dice: um bloco com vários filtros.

Q: Uma consulta analítica pesada está deixando lento o sistema que registra pagamentos em tempo real. A medida arquitetural mais adequada é
- retirar as transações do sistema de pagamentos. :: Compromete a integridade da operação.
- executar a consulta mais vezes, com menos linhas. :: Mantém a disputa pelos mesmos recursos.
- registrar os pagamentos direto no cubo analítico. :: Cubos não se destinam à transação do dia a dia.
+ usar um ambiente analítico separado. :: Isola a carga OLAP da operação OLTP.
- normalizar mais as tabelas usadas pela consulta. :: Aumentaria as junções da análise.
E: Operar e analisar têm cargas opostas.

Q: O ambiente de um órgão mantém dados sigilosos em servidores próprios e usa a nuvem para processar dados já anonimizados. Essa arquitetura é
- pública, pois parte do processamento está na nuvem. :: Há também o ambiente próprio.
+ híbrida, pois integra ambiente local e nuvem. :: As duas partes trabalham de forma ligada.
- multinuvem, pois usa mais de um provedor público. :: Só um lado é nuvem.
- privada, pois os dados sigilosos não saem do órgão. :: Parte do trabalho ocorre em nuvem.
- comunitária, pois atende órgãos com fins comuns. :: O enunciado cita um único órgão.
E: Híbrida: local com nuvem. Multinuvem: várias nuvens.

Q: Sobre arquiteturas de dados, avalie as afirmativas a seguir.\nI. No data warehouse, os dados são integrados e mantidos com histórico.\nII. Sistemas OLTP costumam ser normalizados para reduzir anomalias.\nIII. O data lake exige que o esquema seja definido antes da gravação.\nEstá correto o que se afirma em
- I, apenas. :: A II também é verdadeira.
- III, apenas. :: No lake, o esquema é aplicado na leitura.
+ I e II, apenas. :: Características clássicas do warehouse e do OLTP.
- I e III, apenas. :: A III é falsa.
- II e III, apenas. :: A III é falsa.
E: Esquema na escrita: warehouse. Esquema na leitura: lake.

## Flashcards
F: OLTP ou OLAP?
V: OLTP: operação, transações curtas. OLAP: análise, histórico.
F: Esquema na escrita ou na leitura?
V: Warehouse: na escrita. Lake: na leitura.
F: O que o lakehouse soma?
V: Arquivos abertos do lake com transações ACID e esquema.
F: Quatro princípios do data mesh?
V: Propriedade por domínio, dado como produto, plataforma de autosserviço e governança federada.
