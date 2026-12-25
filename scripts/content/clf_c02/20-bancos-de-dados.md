# 20. Bancos de dados

## Mapa da aula
A AWS oferece bancos para usos diferentes. A prova descreve os dados e pede o serviço.

Você verá:
• bancos relacionais: Amazon RDS e Amazon Aurora;
• chave e valor: Amazon DynamoDB;
• memória: Amazon ElastiCache;
• documentos e grafos: Amazon DocumentDB e Amazon Neptune;
• data warehouse: Amazon Redshift;
• migração.

## Relacional e NoSQL
Relacional: dados em tabelas com colunas definidas e relações entre elas. Usa SQL. Bom para vendas, estoque e finanças.

NoSQL: formatos mais flexíveis, como chave e valor, documentos ou grafos. Bom para grande escala e acesso simples.

Palavras-chave de relacional: "SQL", "junções", "transações entre tabelas". De NoSQL: "chave e valor", "esquema flexível", "milhões de requisições".

## Banco em EC2 ou banco gerenciado
Você pode instalar um banco em uma instância EC2. Terá controle total, mas cuidará de atualização, backup e réplica.

Em um banco gerenciado, a AWS cuida dessas tarefas.

Escolha o EC2 quando precisar de acesso ao sistema operacional ou de um banco que os serviços gerenciados não oferecem.

## Amazon RDS
O Amazon RDS é o serviço de bancos relacionais gerenciados. Motores: MySQL, PostgreSQL, MariaDB, Oracle, SQL Server e Db2.

Dois recursos para diferenciar:
• Multi-AZ: mantém uma cópia em outra zona e troca automaticamente em caso de falha. Objetivo: alta disponibilidade.
• Réplica de leitura: cópia para atender consultas. Objetivo: desempenho de leitura.

## Amazon Aurora
O Amazon Aurora é um banco relacional criado pela AWS, compatível com MySQL e PostgreSQL. Tem desempenho maior que as versões comuns e guarda seis cópias dos dados em três zonas.

O Aurora Serverless ajusta a capacidade conforme o uso, bom para demanda variável.

Palavras-chave: "compatível com MySQL e PostgreSQL", "alto desempenho", "criado para a nuvem".

## Amazon DynamoDB
O Amazon DynamoDB é um banco NoSQL de chave e valor, serverless. Responde em milissegundos de um dígito em qualquer escala.

Não há servidores nem versões para administrar. Os dados são copiados em várias zonas.

As tabelas globais mantêm cópias em várias Regiões.

Usos: carrinhos de compra, placares de jogos, sessões e catálogos.

## Amazon ElastiCache
O Amazon ElastiCache guarda dados na memória, com Valkey, Redis OSS ou Memcached. Responde em menos de um milissegundo.

Uso principal: cache na frente de um banco. Consultas repetidas saem da memória, e o banco trabalha menos.

Palavras-chave: "em memória", "cache", "reduzir a carga do banco".

## Bancos para usos específicos
• Amazon DocumentDB: documentos, compatível com MongoDB.
• Amazon Neptune: grafos. Redes sociais, recomendações e detecção de fraude, em que as relações importam.
• Amazon Redshift: data warehouse, para análise de grandes volumes com SQL.

Compare RDS e Redshift: o RDS atende às operações do dia a dia, como registrar uma venda; o Redshift responde a análises, como as vendas de cinco anos por região.

## Migração e resumo
O AWS DMS copia dados entre bancos, e o AWS SCT converte o esquema quando os motores são diferentes.

Resumo por palavra:
• SQL e transações: RDS ou Aurora;
• chave e valor: DynamoDB;
• cache em memória: ElastiCache;
• MongoDB: DocumentDB;
• relações e grafos: Neptune;
• data warehouse: Redshift.

## Questões
Q: Uma aplicação precisa de um banco relacional PostgreSQL gerenciado. Qual serviço atende?
- Amazon DynamoDB
+ Amazon RDS
- Amazon Neptune
- Amazon ElastiCache
E: O RDS oferece PostgreSQL e outros motores relacionais gerenciados.
Q: Um jogo precisa de um banco de chave e valor com resposta em milissegundos e sem servidores para administrar. Qual serviço usar?
- Amazon Redshift
- Amazon RDS for Oracle
- Amazon DocumentDB
+ Amazon DynamoDB
E: O DynamoDB é NoSQL, serverless e mantém baixa latência em grande escala.
Q: Qual recurso do Amazon RDS mantém uma cópia em outra zona para trocar automaticamente em caso de falha?
+ Multi-AZ
- Réplica de leitura
- Snapshot manual
- Security group
E: Multi-AZ trata de disponibilidade. A réplica de leitura melhora o desempenho das consultas.
Q: Uma empresa quer analisar anos de vendas com SQL em um data warehouse. Qual serviço é o indicado?
- Amazon ElastiCache
- Amazon Neptune
+ Amazon Redshift
- Amazon DynamoDB
E: O Redshift foi feito para análise de grandes volumes.
Q: Um banco recebe a mesma consulta milhares de vezes por minuto. Qual serviço reduz essa carga com dados em memória?
- AWS DMS
+ Amazon ElastiCache
- Amazon S3 Glacier
- AWS Backup
E: O cache responde às consultas repetidas sem ir ao banco.
Q: Uma rede social precisa consultar relações entre pessoas, como amigos de amigos. Qual banco é o mais adequado?
- Amazon Aurora
- Amazon RDS for MySQL
- Amazon Redshift
+ Amazon Neptune
E: O Neptune é um banco de grafos, feito para consultar relações.
Q: Qual banco relacional foi criado pela AWS e é compatível com MySQL e PostgreSQL?
+ Amazon Aurora
- Amazon DocumentDB
- Amazon DynamoDB
- Amazon Neptune
E: O Aurora une compatibilidade com esses motores e maior desempenho.
Q: Uma aplicação usa MongoDB, e a equipe quer um serviço gerenciado compatível. Qual escolher?
- Amazon Redshift
- Amazon RDS for MariaDB
+ Amazon DocumentDB
- Amazon ElastiCache
E: O DocumentDB guarda documentos e é compatível com MongoDB.
Q: Muitos relatórios de leitura deixam lento o banco RDS principal. Qual recurso ajuda a distribuir essas consultas?
- Multi-AZ com uma instância reserva
+ Réplica de leitura
- AWS Shield
- Ciclo de vida do S3
E: As réplicas de leitura recebem consultas e aliviam o banco principal.
Q: Quando faz sentido instalar um banco em uma instância EC2 em vez de usar o RDS?
- Quando a equipe quer menos trabalho
- Quando é preciso backup automático pronto
- Quando o banco é MySQL comum
+ Quando é necessário acesso ao sistema operacional
E: O EC2 dá controle total, com mais tarefas. O RDS reduz a administração.

## Flashcards
F: Para que serve o Amazon RDS?
V: Bancos relacionais gerenciados, como MySQL, PostgreSQL, Oracle e SQL Server.
F: Para que serve o Multi-AZ?
V: Alta disponibilidade, com troca automática para outra zona.
F: Para que serve a réplica de leitura?
V: Melhorar o desempenho das consultas de leitura.
F: O que é o Amazon Aurora?
V: Banco relacional da AWS compatível com MySQL e PostgreSQL.
F: O que é o Amazon DynamoDB?
V: Banco NoSQL de chave e valor, serverless e de baixa latência.
F: Para que serve o Amazon ElastiCache?
V: Cache em memória com Valkey, Redis OSS ou Memcached.
F: Para que serve o Amazon DocumentDB?
V: Banco de documentos compatível com MongoDB.
F: Para que serve o Amazon Neptune?
V: Banco de grafos, para dados com muitas relações.
F: Para que serve o Amazon Redshift?
V: Data warehouse para análise de grandes volumes.
F: DMS e SCT: qual converte o esquema?
V: O AWS SCT. O DMS copia os dados.
