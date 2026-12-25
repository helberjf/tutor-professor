# 18. Amazon S3: armazenamento de objetos

## Mapa da aula
O Amazon S3 é um dos serviços mais cobrados. Você verá:
• o que é armazenamento de objetos;
• buckets, objetos e durabilidade;
• classes de armazenamento;
• ciclo de vida e versionamento;
• segurança e usos comuns.

## O que é armazenamento de objetos
Um objeto é um arquivo com seus metadados e uma chave, que é o nome dele. Exemplos: fotos, vídeos, backups, PDFs.

Os objetos ficam em buckets. O espaço total é praticamente ilimitado, e você paga pelo que guarda e usa.

O S3 não é um disco para instalar sistema operacional nem um banco de dados. É acessado por APIs, pela internet ou por rede privada.

## Buckets
• O bucket é criado em uma Região.
• O nome do bucket de uso geral costuma ser único entre todas as contas.
• Um bucket pode guardar qualquer quantidade de objetos.

As pastas que aparecem no console são apenas parte do nome do objeto.

## Durabilidade e disponibilidade
O S3 foi projetado para 99,999999999% de durabilidade (onze noves). A maioria das classes guarda cópias em pelo menos três zonas de disponibilidade.

A disponibilidade varia conforme a classe. As classes One Zone usam uma única zona: custam menos, mas os dados podem ser perdidos se essa zona for destruída.

## Classes para acesso frequente ou variável
• S3 Standard: acesso frequente. É a classe padrão.
• S3 Intelligent-Tiering: move os objetos entre níveis conforme o uso. Ideal quando o padrão de acesso é desconhecido ou muda.
• S3 Express One Zone: latência de milissegundos de um dígito, em uma zona. Para dados acessados com altíssima frequência.

## Classes para acesso raro e arquivamento
• S3 Standard-IA: acesso raro, mas rápido quando necessário. Cobra pela recuperação.
• S3 One Zone-IA: igual, em uma zona. Para dados que podem ser recriados.
• S3 Glacier Instant Retrieval: arquivo com acesso em milissegundos.
• S3 Glacier Flexible Retrieval: recuperação de minutos a horas.
• S3 Glacier Deep Archive: a mais barata, com recuperação em horas. Para guarda de muitos anos.

Regra: quanto mais raro o acesso e maior a espera aceita, menor o preço de armazenamento.

## Ciclo de vida
Uma regra de ciclo de vida automatiza a economia. Ela pode:
• mudar objetos para uma classe mais barata depois de certo tempo;
• apagar objetos antigos.

Exemplo: relatórios ficam 30 dias em Standard, passam para Standard-IA, vão para o Glacier Deep Archive após um ano e são apagados após sete anos.

## Versionamento e replicação
O versionamento guarda versões anteriores. Se alguém apagar ou substituir um arquivo por engano, é possível recuperar.

A replicação copia objetos para outro bucket, na mesma Região ou em outra. Ajuda em conformidade, recuperação de desastres e latência.

O S3 Object Lock impede apagar ou alterar um objeto durante um prazo, útil para exigências legais.

## Segurança e usos comuns
Segurança:
• buckets novos são privados, com o Block Public Access ativo;
• o acesso é controlado por policies do IAM e do bucket;
• objetos novos são criptografados por padrão.

Usos comuns: backup, site estático, distribuição de mídia com o CloudFront, data lake para análise e arquivo de longo prazo.

O S3 Transfer Acceleration acelera envios de lugares distantes usando os pontos de presença.

## Questões
Q: Uma empresa precisa guardar milhões de fotos com alta durabilidade e acesso pela internet. Qual serviço usar?
- Amazon EBS
+ Amazon S3
- Amazon ElastiCache
- Instance store
E: O S3 guarda objetos em escala praticamente ilimitada, com onze noves de durabilidade.
Q: Documentos serão guardados por dez anos e quase nunca consultados. Uma espera de horas é aceitável. Qual classe tem o menor custo?
- S3 Standard
- S3 Standard-IA
- S3 Glacier Instant Retrieval
+ S3 Glacier Deep Archive
E: O Deep Archive é a classe mais barata para arquivo de longo prazo, com recuperação em horas.
Q: O padrão de acesso aos arquivos muda e ninguém consegue prevê-lo. Qual classe é a mais indicada?
+ S3 Intelligent-Tiering
- S3 One Zone-IA
- S3 Glacier Flexible Retrieval
- S3 Glacier Deep Archive
E: O Intelligent-Tiering ajusta o nível de cada objeto conforme o uso.
Q: Um arquivo importante foi substituído por engano. Qual recurso, já ativo no bucket, permite recuperar a cópia anterior?
- Transfer Acceleration
- Site estático
+ Versionamento
- Block Public Access
E: O versionamento mantém as versões anteriores dos objetos.
Q: Como mover automaticamente objetos antigos para uma classe mais barata?
- Com um security group
+ Com uma regra de ciclo de vida
- Com um certificado do ACM
- Com o AWS Shield
E: Regras de ciclo de vida mudam a classe ou apagam objetos após o prazo definido.
Q: Qual classe guarda dados em uma única zona e serve para dados raros que podem ser recriados?
- S3 Standard
- S3 Intelligent-Tiering
- S3 Standard-IA
+ S3 One Zone-IA
E: O One Zone-IA custa menos, mas não resiste à perda da zona.
Q: Por padrão, quem pode acessar um bucket recém-criado?
+ Apenas quem tem permissão na conta
- Qualquer pessoa na internet
- Todos os clientes da AWS
- Todos na mesma Região
E: Buckets novos são privados e bloqueiam o acesso público.
Q: Uma norma exige que registros não possam ser apagados nem alterados por cinco anos. Qual recurso do S3 ajuda?
- S3 Transfer Acceleration
- Replicação entre Regiões
+ S3 Object Lock
- S3 Express One Zone
E: O Object Lock aplica retenção e impede exclusão ou alteração no prazo.
Q: Qual uso NÃO combina com o Amazon S3?
- Guardar backups
+ Servir de disco de inicialização de uma instância
- Hospedar um site estático
- Formar um data lake
E: O disco de inicialização usa armazenamento em bloco, como o Amazon EBS.
Q: Arquivos são consultados uma vez por trimestre, mas precisam abrir em milissegundos. Qual classe de arquivamento atende?
- S3 Glacier Deep Archive
- S3 Glacier Flexible Retrieval
- S3 Express One Zone
+ S3 Glacier Instant Retrieval
E: O Instant Retrieval une preço de arquivo a acesso imediato. As outras classes Glacier exigem espera.

## Flashcards
F: O que é um objeto no S3?
V: Um arquivo com metadados e uma chave que o identifica.
F: Qual é a durabilidade projetada do S3?
V: 99,999999999%, os onze noves.
F: Quando usar o S3 Standard?
V: Para acesso frequente.
F: Quando usar o S3 Intelligent-Tiering?
V: Quando o padrão de acesso é desconhecido ou muda.
F: Quando usar o S3 Standard-IA?
V: Para acesso raro que precisa ser rápido.
F: Qual é a classe mais barata para guardar por anos?
V: S3 Glacier Deep Archive.
F: O que faz uma regra de ciclo de vida?
V: Muda a classe ou apaga objetos automaticamente após um prazo.
F: Para que serve o versionamento?
V: Recuperar versões anteriores de objetos.
F: Para que serve o S3 Object Lock?
V: Impedir exclusão ou alteração durante um prazo.
F: Um bucket novo é público ou privado?
V: Privado.
