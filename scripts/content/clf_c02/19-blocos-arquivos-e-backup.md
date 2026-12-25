# 19. Armazenamento em bloco, em arquivo e backup

## Mapa da aula
Nem todo dado é um objeto. Nesta aula:
• Amazon EBS e instance store;
• Amazon EFS e Amazon FSx;
• AWS Storage Gateway;
• AWS Backup e AWS Elastic Disaster Recovery;
• como escolher.

## Bloco, arquivo e objeto
• Bloco: funciona como um disco ligado a um servidor. Exemplo: Amazon EBS.
• Arquivo: pasta compartilhada por vários servidores. Exemplos: Amazon EFS e Amazon FSx.
• Objeto: arquivos acessados por API, em grande escala. Exemplo: Amazon S3.

Pergunta-chave: quem vai usar? Um servidor como disco, bloco. Vários servidores na mesma pasta, arquivo. Aplicações e usuários pela rede, objeto.

## Amazon EBS
O Amazon Elastic Block Store oferece volumes para instâncias EC2.

• Fica em uma única zona de disponibilidade.
• O dado permanece quando a instância é parada.
• Em geral, é ligado a uma instância por vez.
• Pode ser criptografado.

Tipos: SSD para uso geral e bancos; HDD para grandes volumes lidos em sequência, com custo menor.

Você paga pelo espaço reservado, mesmo que não o use por completo.

## Snapshots do EBS
Um snapshot é uma cópia do volume em um momento. É incremental: depois do primeiro, guarda só o que mudou.

Com um snapshot, você pode:
• recuperar dados;
• criar um volume em outra zona;
• copiar para outra Região.

## Instance store
É o disco físico do servidor onde a instância roda. É muito rápido, mas temporário: o conteúdo se perde quando a instância é parada, hibernada ou encerrada, ou quando o disco falha.

Use para cache e arquivos temporários. Nunca para a única cópia de um dado.

## Amazon EFS
O Amazon Elastic File System é uma pasta compartilhada para Linux. Várias instâncias, em zonas diferentes, acessam os mesmos arquivos ao mesmo tempo.

O espaço cresce e diminui sozinho, e a cobrança segue o uso.

Palavras-chave: "Linux", "compartilhado", "NFS", "cresce automaticamente".

## Amazon FSx
O Amazon FSx oferece sistemas de arquivos conhecidos, gerenciados pela AWS:
• FSx for Windows File Server: pastas do Windows, com SMB e Active Directory;
• FSx for Lustre: altíssimo desempenho, para aprendizado de máquina e computação científica;
• também há versões para NetApp ONTAP e OpenZFS.

Dica: "servidor de arquivos Windows" indica FSx, e não EFS.

## AWS Storage Gateway
O AWS Storage Gateway liga o data center ao armazenamento da AWS. É um serviço híbrido.

Tipos:
• File Gateway: arquivos locais guardados no S3;
• Volume Gateway: discos com cópia na nuvem;
• Tape Gateway: substitui fitas de backup.

Os sistemas locais continuam usando os protocolos conhecidos, com cache no local.

## AWS Backup e Elastic Disaster Recovery
AWS Backup: central de backups de vários serviços, como EBS, RDS, DynamoDB e EFS. Você define a frequência e o tempo de guarda em um só lugar.

AWS Elastic Disaster Recovery: copia servidores de forma contínua para a AWS e permite iniciá-los rapidamente após um desastre.

Compare:
• voltar a um dado de ontem: AWS Backup;
• colocar servidores inteiros para funcionar em minutos: Elastic Disaster Recovery.

## Questões
Q: Uma instância EC2 precisa de um disco que mantenha os dados quando for parada. Qual opção usar?
- Instance store
- Amazon SQS
+ Amazon EBS
- Amazon CloudFront
E: Volumes do EBS permanecem após a parada. O instance store é temporário.
Q: Vinte servidores Linux em zonas diferentes precisam acessar os mesmos arquivos. Qual serviço atende?
+ Amazon EFS
- Amazon EBS
- Instance store
- AWS Snowball Edge
E: O EFS é um sistema de arquivos compartilhado que atende várias instâncias e zonas.
Q: Uma empresa quer mover para a AWS um servidor de arquivos Windows integrado ao Active Directory. Qual serviço é o mais indicado?
- Amazon EFS
- Amazon S3 Glacier
- AWS Backup
+ Amazon FSx for Windows File Server
E: O FSx for Windows oferece SMB e integração com o Active Directory. O EFS é voltado a Linux.
Q: Qual serviço permite que sistemas locais usem o armazenamento da AWS com cache no próprio data center?
- Amazon Aurora
+ AWS Storage Gateway
- AWS Artifact
- Amazon Route 53
E: O Storage Gateway é a ponte híbrida entre o local e a nuvem.
Q: Uma empresa quer definir em um só lugar os backups de EBS, RDS e EFS. Qual serviço usar?
- AWS Config
- AWS Direct Connect
+ AWS Backup
- Amazon Inspector
E: O AWS Backup centraliza políticas de cópia e retenção.
Q: Onde fica um volume do Amazon EBS?
- Em todas as Regiões
+ Em uma zona de disponibilidade
- Em um ponto de presença
- No computador do usuário
E: O volume é zonal. Para levá-lo a outra zona, crie um snapshot e um volume novo.
Q: O que é um snapshot do EBS?
- Um relatório de custos
- Um tipo de instância
- Um firewall de rede
+ Uma cópia do volume em um momento
E: Snapshots são incrementais e servem para backup e para criar volumes.
Q: Uma empresa quer replicar servidores continuamente para iniciá-los na AWS após um desastre. Qual serviço atende?
+ AWS Elastic Disaster Recovery
- Amazon EFS
- AWS Budgets
- Amazon Athena
E: O serviço replica servidores inteiros e reduz o tempo de recuperação.
Q: Qual armazenamento é adequado para arquivos temporários que exigem velocidade máxima e podem ser perdidos?
- S3 Glacier Deep Archive
- AWS Storage Gateway
+ Instance store
- Tape Gateway
E: O instance store é rápido e temporário.
Q: Um laboratório precisa de um sistema de arquivos de altíssimo desempenho para computação científica. Qual opção é a mais indicada?
- Amazon S3 Standard-IA
+ Amazon FSx for Lustre
- Volume Gateway
- AWS Backup
E: O Lustre foi feito para cargas que leem e gravam muito em paralelo.

## Flashcards
F: O que é armazenamento em bloco?
V: Disco ligado a um servidor. Exemplo: Amazon EBS.
F: O que é armazenamento em arquivo?
V: Pasta compartilhada por vários servidores. Exemplos: EFS e FSx.
F: O volume EBS é zonal ou regional?
V: Zonal.
F: O que é um snapshot?
V: Cópia incremental de um volume EBS em um momento.
F: Quando usar instance store?
V: Para dados temporários que precisam de muita velocidade.
F: Para que serve o Amazon EFS?
V: Arquivos compartilhados entre servidores Linux, em várias zonas.
F: Para que serve o FSx for Windows File Server?
V: Pastas do Windows gerenciadas, com SMB e Active Directory.
F: Para que serve o AWS Storage Gateway?
V: Ligar sistemas locais ao armazenamento da AWS.
F: Para que serve o AWS Backup?
V: Centralizar backups de vários serviços.
F: Para que serve o Elastic Disaster Recovery?
V: Replicar servidores e recuperá-los rapidamente na AWS.
