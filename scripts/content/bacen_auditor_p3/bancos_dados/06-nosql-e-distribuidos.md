# 06. NoSQL e bancos distribuídos
@ 1 Bancos relacionais e NoSQL: documentos, chave-valor, colunar, grafos, séries temporais, distribuídos e em memória.

## Qual usar
• Documentos (MongoDB): JSON com campos variados e aninhados.
• Chave-valor (Redis, DynamoDB): busca direta pela chave. Sessão, cache.
• Família de colunas (Cassandra, HBase): muita escrita, distribuído, consulta conhecida.
• Grafos (Neo4j): relações e caminhos. Fraude, vínculos.
• Séries temporais (InfluxDB, TimescaleDB): medições no tempo.
• Em memória (Redis): baixa latência. O dado pode se perder, se não houver persistência.

Colunar analítico (Redshift, ClickHouse) guarda por coluna: comprime bem e lê só o necessário. Não confunda com família de colunas.

## CAP e BASE
Se a rede se divide (P), o sistema escolhe:
• consistência: recusa resposta que possa estar errada;
• disponibilidade: responde, talvez com dado antigo.

BASE: basicamente disponível, estado flexível, consistência eventual.

## Espalhar dados
• Replicação: cópias. Melhora leitura e disponibilidade.
• Sharding: divisão. Melhora a escala de escrita.

Chave de partição ruim concentra o acesso em um nó.

## Questões
Q: Para investigar fraudes, uma equipe precisa achar caminhos entre pessoas, contas e empresas, com número variável de intermediários. O banco mais adequado é o
- colunar analítico, eficiente em somar poucas colunas. :: Agregação não resolve a busca de caminhos.
+ de grafos, eficiente em percorrer relações profundas. :: Nós e arestas representam vínculos de forma direta.
- de séries temporais, eficiente em medições por instante. :: O foco aqui não é o tempo.
- de chave-valor, eficiente em buscar um item pela chave. :: Não percorre relações entre itens.
- de documentos, eficiente em guardar campos aninhados. :: Vínculos profundos entre documentos são custosos.
E: A pergunta fala de caminho ou vínculo? Pense em grafo.

Q: Durante uma falha de rede entre dois centros de dados, um sistema de consulta de tarifas continuou respondendo nos dois lados, com valores que podiam estar desatualizados. Pelo teorema CAP, ele priorizou a
- consistência em relação à tolerância à partição. :: O sistema continuou funcionando com a rede dividida.
- disponibilidade em relação à durabilidade. :: Durabilidade não faz parte do CAP.
- consistência em relação à disponibilidade. :: Nesse caso, um dos lados deixaria de responder.
- durabilidade em relação ao isolamento. :: São propriedades ACID, e não do CAP.
+ disponibilidade em relação à consistência. :: Respondeu, mesmo sem garantir o dado mais recente.
E: Rede dividida: ou recusa, ou responde com risco.

Q: Uma tabela distribuída usa a data do dia como chave de partição. Todas as gravações do dia vão para um único nó, que fica sobrecarregado. A correção é
- desligar os demais nós, para concentrar os recursos. :: Elimina a distribuição.
- trocar a data pelo ano, para reduzir o número de partições. :: Concentraria ainda mais as gravações.
- criar uma visão sobre a tabela, para simplificar o acesso. :: A visão não muda a distribuição física.
- aumentar o número de réplicas do nó sobrecarregado. :: Réplica ajuda a leitura, e o gargalo é a escrita.
+ escolher uma chave com muitos valores e acesso equilibrado. :: Distribui as gravações entre os nós.
E: Chave de partição boa espalha o trabalho.

Q: Uma consulta soma uma coluna entre as 200 de uma tabela com bilhões de linhas. O armazenamento colunar é mais rápido que o orientado a linhas, nesse caso, porque
- grava cada linha inteira em um único bloco do disco. :: Descreve o armazenamento por linhas.
+ lê só a coluna necessária e a comprime melhor. :: Valores parecidos ficam juntos no disco.
- mantém todas as colunas na memória do servidor. :: Não é requisito do formato.
- atualiza linhas individuais com menor custo. :: Atualização de linha é ponto fraco do colunar.
- dispensa a leitura do disco, pois usa apenas índices. :: A coluna precisa ser lida.
E: Analítico lê poucas colunas e muitas linhas.

Q: Um cadastro de produtos financeiros tem atributos muito diferentes por tipo, com listas aninhadas, e é consultado por esses atributos. O modelo NoSQL mais adequado é o
- em memória, com perda dos dados ao desligar o servidor. :: Cadastro precisa ser durável.
- de chave-valor, com busca por qualquer campo do conteúdo. :: Em regra, a busca é só pela chave.
- de séries temporais, com um instante para cada produto. :: Não há medições no tempo.
+ de documentos, com campos flexíveis e consulta aos aninhados. :: Cada documento pode ter a sua estrutura.
- de grafos, com um nó para cada atributo do produto. :: O problema não é de vínculos.
E: Estrutura varia e a busca é por atributo: documentos.

Q: Um sistema precisa guardar sessões de usuário por 20 minutos, com leitura em menos de um milissegundo pela identificação da sessão. A opção mais indicada é um banco
- relacional normalizado, com junções entre as sessões. :: Acrescenta custo sem necessidade.
- de grafos, com arestas entre as sessões dos usuários. :: Não há relações a percorrer.
+ de chave-valor em memória, com expiração automática. :: Acesso direto pela chave e descarte no prazo.
- colunar analítico, com compressão das sessões. :: É lento para buscar uma linha.
- de documentos, com índice em todos os campos. :: Índices demais aumentam o custo.
E: Chave conhecida, vida curta, latência mínima.

Q: Uma base com replicação assíncrona tem o nó principal e uma réplica. O principal falha logo depois de confirmar uma gravação. O risco é
+ perder a gravação que ainda não tinha chegado à réplica. :: A confirmação não esperou a cópia.
- perder todas as gravações feitas no mês corrente. :: Só as mais recentes podem faltar.
- gravar duas vezes os registros já replicados. :: Não decorre do atraso da cópia.
- impedir a leitura da réplica até o fim do dia. :: A réplica pode assumir.
- aumentar a latência de todas as gravações futuras. :: Essa é característica da replicação síncrona.
E: Síncrona: mais segura e lenta. Assíncrona: mais rápida e com risco.

Q: Sobre bancos NoSQL e distribuídos, avalie as afirmativas a seguir.\nI. Consistência eventual significa que as réplicas nunca ficarão iguais.\nII. Sharding divide os dados entre nós, e replicação cria cópias.\nIII. Alguns bancos NoSQL oferecem transações ACID.\nEstá correto o que se afirma em
- I, apenas. :: Sem novas escritas, as réplicas convergem.
- II, apenas. :: A III também é verdadeira.
- I e II, apenas. :: A I é falsa.
- I e III, apenas. :: A I é falsa.
+ II e III, apenas. :: Dividir é diferente de copiar, e há NoSQL com ACID.
E: NoSQL não quer dizer “sem transação”.

## Flashcards
F: Quando usar banco de grafos?
V: Quando a pergunta é sobre vínculos e caminhos.
F: Sharding ou replicação?
V: Sharding divide. Replicação copia.
F: O que é consistência eventual?
V: As réplicas convergem com o tempo, se não houver novas escritas.
F: CAP: o que se escolhe na partição de rede?
V: Consistência ou disponibilidade.
