# 21. Inteligência artificial e análise de dados

## Mapa da aula
A prova cobra reconhecer o serviço pela tarefa. Você verá:
• serviços de IA prontos;
• Amazon SageMaker AI;
• IA generativa com Amazon Q e Amazon Bedrock;
• serviços de análise: Athena, Glue, Redshift, Kinesis, EMR, OpenSearch e Amazon Quick.

## IA, aprendizado de máquina e IA generativa
Inteligência artificial é fazer computadores executarem tarefas que lembram a inteligência humana.

Aprendizado de máquina é uma parte da IA: o sistema aprende padrões a partir de dados.

IA generativa cria conteúdo novo, como texto, imagem e código, a partir de um pedido.

Na AWS, há três caminhos: usar um serviço pronto, usar um modelo já treinado ou treinar o seu.

## Serviços de IA prontos
Não exigem conhecimento de aprendizado de máquina:
• Amazon Rekognition: analisa imagens e vídeos;
• Amazon Transcribe: converte fala em texto;
• Amazon Polly: converte texto em fala;
• Amazon Translate: traduz textos;
• Amazon Comprehend: entende textos, como sentimento e assuntos;
• Amazon Lex: cria chatbots de voz e texto;
• Amazon Textract: extrai texto e dados de documentos.

Pares que confundem: Transcribe ouve e escreve; Polly lê e fala. Textract lê documentos; Rekognition vê imagens.

## Amazon SageMaker AI
O Amazon SageMaker AI é a plataforma para criar, treinar e publicar modelos próprios. É usada por cientistas de dados.

Escolha o SageMaker AI quando a questão falar em construir ou treinar um modelo. Se a tarefa já existir em um serviço pronto, prefira o serviço pronto.

## IA generativa: Amazon Q e Amazon Bedrock
Amazon Q é um assistente de IA para o trabalho. Responde perguntas com base nos dados da empresa e ajuda desenvolvedores, conforme a versão.

Amazon Bedrock dá acesso, por uma API, a modelos de várias empresas para criar aplicações de IA generativa, sem administrar servidores.

Resumo: assistente pronto, Amazon Q; criar sua própria aplicação com modelos prontos, Bedrock; treinar modelo próprio, SageMaker AI.

## Consultar e preparar dados
• Amazon Athena: consulta dados no S3 com SQL, sem servidores. Você paga pelos dados lidos.
• AWS Glue: prepara e integra dados (ETL) e mantém um catálogo deles.
• Amazon Redshift: data warehouse para análises complexas e frequentes.

ETL significa extrair, transformar e carregar.

Dica: "SQL direto no S3" indica Athena. "Preparar dados" ou "catálogo" indica Glue.

## Dados em tempo real e grandes volumes
• Amazon Kinesis: coleta e processa dados em tempo real, como cliques e sensores.
• Amazon EMR: processa grandes volumes com ferramentas de código aberto, como Apache Spark e Hadoop.
• Amazon OpenSearch Service: busca em textos e análise de logs.

## Visualizar dados
O serviço de painéis e gráficos da AWS é o Amazon QuickSight, hoje parte do Amazon Quick. Com ele, pessoas de negócio criam painéis e compartilham resultados.

Palavras-chave: "painéis", "gráficos", "business intelligence (BI)".

A prova pode usar o nome antigo ou o novo.

## Juntando em um exemplo
Uma loja quer entender seus clientes:
1. O Kinesis recebe os cliques do site.
2. Os dados ficam no S3.
3. O Glue organiza e cataloga.
4. O Athena responde consultas em SQL.
5. O Amazon Quick mostra os painéis.
6. O Comprehend identifica o sentimento dos comentários.

## Questões
Q: Uma empresa quer transformar gravações de atendimento em texto. Qual serviço usar?
- Amazon Polly
+ Amazon Transcribe
- Amazon Rekognition
- Amazon Translate
E: O Transcribe converte fala em texto. O Polly faz o caminho contrário.
Q: Uma equipe quer consultar com SQL arquivos que estão no S3, sem criar servidores. Qual serviço atende?
+ Amazon Athena
- Amazon RDS
- Amazon EMR
- AWS Backup
E: O Athena consulta dados diretamente no S3 e cobra pelos dados lidos.
Q: Uma loja quer saber se os comentários dos clientes são positivos ou negativos. Qual serviço identifica o sentimento do texto?
- Amazon Textract
- Amazon Lex
- Amazon Kinesis
+ Amazon Comprehend
E: O Comprehend analisa textos e reconhece sentimento, assuntos e entidades.
Q: Cientistas de dados precisam criar, treinar e publicar um modelo próprio. Qual serviço é o indicado?
- Amazon Polly
- Amazon Q
+ Amazon SageMaker AI
- Amazon Athena
E: O SageMaker AI cobre o ciclo completo de modelos próprios.
Q: Um aplicativo precisa ler formulários digitalizados e extrair os campos. Qual serviço usar?
- Amazon Comprehend
+ Amazon Textract
- Amazon Transcribe
- AWS Glue
E: O Textract extrai texto, tabelas e campos de documentos.
Q: Uma empresa quer criar um chatbot de voz e texto. Qual serviço atende?
- Amazon Redshift
- Amazon Rekognition
- Amazon OpenSearch Service
+ Amazon Lex
E: O Lex cria interfaces de conversa.
Q: Sensores enviam milhares de leituras por segundo, que precisam ser processadas em tempo real. Qual serviço é o mais adequado?
+ Amazon Kinesis
- Amazon Quick
- AWS Artifact
- S3 Glacier Deep Archive
E: O Kinesis coleta e processa fluxos de dados em tempo real.
Q: A diretoria quer painéis interativos com gráficos de vendas. Qual serviço de BI usar?
- Amazon Translate
- AWS Glue
+ Amazon QuickSight (Amazon Quick)
- Amazon EMR
E: É o serviço de painéis e visualização. O Glue prepara os dados.
Q: Qual serviço prepara e integra dados (ETL) e mantém um catálogo deles?
- Amazon Polly
+ AWS Glue
- Amazon Connect
- Amazon Lex
E: O Glue é o serviço gerenciado de ETL, com catálogo de dados.
Q: Uma equipe já usa Apache Spark e Hadoop e quer executá-los de forma gerenciada. Qual serviço escolher?
- Amazon Athena
- Amazon Kinesis
- Amazon Comprehend
+ Amazon EMR
E: O EMR executa ferramentas de big data de código aberto.

## Flashcards
F: Para que serve o Amazon Rekognition?
V: Analisar imagens e vídeos.
F: Transcribe ou Polly: qual converte fala em texto?
V: Transcribe. O Polly converte texto em fala.
F: Para que serve o Amazon Comprehend?
V: Entender textos: sentimento, assuntos e entidades.
F: Para que serve o Amazon Textract?
V: Extrair texto e dados de documentos.
F: Para que serve o Amazon Lex?
V: Criar chatbots de voz e texto.
F: Para que serve o Amazon SageMaker AI?
V: Criar, treinar e publicar modelos próprios.
F: Para que serve o Amazon Q?
V: Assistente de IA generativa para o trabalho.
F: Para que serve o Amazon Athena?
V: Consultar dados no S3 com SQL, sem servidores.
F: Para que serve o AWS Glue?
V: Preparar, integrar e catalogar dados.
F: Para que serve o Amazon Kinesis?
V: Coletar e processar dados em tempo real.
