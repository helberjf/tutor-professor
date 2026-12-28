# 04. Big Data, Hadoop e Spark
@ 3 Big Data: volume, velocidade e variedade; Hadoop, HDFS, MapReduce, YARN e Hive; Spark: RDD, DataFrame, Spark SQL, particionamento, shuffle e avaliação preguiçosa.

## Hadoop
• HDFS: blocos grandes (128 MB por padrão), três cópias. NameNode guarda os metadados. DataNode guarda os blocos.
• MapReduce: map gera pares chave-valor, shuffle e sort junta por chave, reduce agrega.
• YARN: distribui CPU e memória. Hive: SQL sobre os arquivos.

Muitos arquivos pequenos pesam na memória do NameNode.

## Spark
• Usa memória entre etapas. Por isso, é bem mais rápido em algoritmos com repetição.
• RDD: base, sem esquema. DataFrame: com esquema e otimizador Catalyst.
• Transformação (filter, select, join) só monta o plano. Ação (count, collect, write) executa: avaliação preguiçosa.
• Estreita: não troca dados entre partições (filter, map). Larga: exige shuffle (groupBy, join).

## Desempenho
• Shuffle é caro: rede, disco e ordenação.
• Tabela pequena com grande: broadcast join evita o shuffle.
• Skew: uma chave concentra os dados, e uma tarefa atrasa tudo.
• cache guarda o que será reutilizado.
• collect traz tudo ao driver: risco de estourar a memória.

## Questões
Q: Um código Spark tem um filter, um select e um groupBy, e termina em segundos. Ao chamar count, leva 20 minutos. A explicação é que
- o groupBy é uma ação, e o count, uma transformação. :: Os papéis estão trocados.
- as transformações foram executadas em segundo plano. :: Nada foi executado antes da ação.
+ as transformações só montam o plano, e a ação o executa. :: É a avaliação preguiçosa.
- o Spark repete cada operação três vezes no count. :: Não há essa regra.
- o count é mais lento que as demais operações juntas. :: O tempo é o de todas elas.
E: Sem ação, nada acontece.

Q: Uma junção entre uma tabela de 2 TB e uma de 20 MB está lenta por causa do shuffle. A melhor otimização é
- trazer as duas tabelas para o driver com collect. :: O driver ficaria sem memória.
+ enviar a tabela pequena a todos os executores. :: O broadcast join evita mover a tabela grande.
- enviar a tabela grande a todos os executores. :: Multiplicaria 2 TB na rede.
- trocar a junção por duas leituras sem filtro. :: Não produz o resultado da junção.
- aumentar a replicação da tabela pequena no HDFS. :: Não muda o plano da junção.
E: Pequena com grande: broadcast.

Q: No modelo MapReduce, a etapa que reúne em um mesmo redutor todos os pares de mesma chave é
- combiner, no servidor de metadados. :: O combiner agrega localmente, na saída do map.
- reduce, depois da gravação do resultado. :: O reduce agrega o que já foi reunido.
- split, na divisão do arquivo de entrada. :: Divide a entrada em partes.
+ shuffle e sort, entre o map e o reduce. :: Transfere e ordena os pares intermediários.
- map, antes da geração dos pares. :: O map gera os pares, sem reuni-los.
E: Map gera, shuffle junta, reduce resume.

Q: Em um job Spark, 199 de 200 tarefas terminam em 1 minuto, e uma leva 40. O agrupamento é por município, e um deles tem 60% dos registros. O problema é
- a falta de réplicas dos blocos no HDFS. :: As demais tarefas leem normalmente.
- a avaliação preguiçosa das transformações. :: Ela não causa concentração.
- o excesso de memória no driver do programa. :: O atraso está em uma tarefa dos executores.
- o uso de DataFrame no lugar de RDD. :: O DataFrame não gera esse efeito.
+ o desbalanceamento dos dados entre as partições. :: É o skew: uma chave concentra o trabalho.
E: Uma tarefa muito mais lenta que as outras: suspeite de skew.

Q: Um arquivo de 1 GB é gravado no HDFS com blocos de 128 MB e fator de replicação 3. O número de blocos lógicos e o espaço físico total são
- 128 blocos e 3 GB. :: 128 é o tamanho do bloco em MB.
- 24 blocos e 1 GB. :: 24 são as cópias, que ocupam 3 GB.
+ 8 blocos e 3 GB. :: 1.024 / 128 = 8, e cada bloco tem três cópias.
- 3 blocos e 3 GB. :: O fator 3 é de cópias, e não de blocos.
- 8 blocos e 1 GB. :: Faltou contar as réplicas.
E: Blocos = tamanho / 128. Espaço = tamanho x réplicas.

Q: Um algoritmo de aprendizado percorre os mesmos dados 50 vezes. O Spark é bem mais rápido que o MapReduce, nesse caso, porque
+ mantém os dados em memória entre as repetições. :: O MapReduce lê e grava em disco a cada passo.
- processa tudo em um único servidor central. :: O processamento é distribuído.
- elimina a necessidade de qualquer shuffle. :: Operações largas ainda exigem shuffle.
- dispensa a divisão dos dados em partições. :: O Spark também usa partições.
- grava cada resultado três vezes no disco. :: Gravar mais tornaria o processo mais lento.
E: Vai reutilizar? Use cache.

Q: Um cluster HDFS recebe milhões de arquivos de 10 KB por dia e começa a falhar, embora haja espaço em disco. O componente sobrecarregado é
- o Hive, que converte em SQL cada arquivo recebido. :: O Hive não participa da gravação.
+ o NameNode, que guarda em memória os metadados dos arquivos. :: Cada arquivo e bloco ocupa memória, por menor que seja.
- o reducer, que ordena os arquivos por tamanho. :: Não há processamento em curso.
- o DataNode, que guarda em memória o conteúdo dos arquivos. :: O conteúdo fica em disco, e há espaço.
- o YARN, que replica cada arquivo em três servidores. :: Quem replica é o HDFS.
E: Junte os pequenos em arquivos maiores.

Q: Sobre Hadoop e Spark, avalie as afirmativas a seguir.\nI. O filter do Spark é uma transformação estreita, sem shuffle.\nII. O YARN é o sistema de arquivos distribuído do Hadoop.\nIII. O Hive permite consultar dados do HDFS com linguagem parecida com SQL.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: O sistema de arquivos é o HDFS.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Filtro não troca dados, e o Hive usa HiveQL.
- II e III, apenas. :: A II é falsa.
E: HDFS guarda, YARN distribui recursos, MapReduce processa.

## Flashcards
F: Transformação ou ação?
V: Transformação monta o plano. Ação executa.
F: O que causa shuffle?
V: Operações largas: groupBy, join, distinct.
F: Quando usar broadcast join?
V: Quando uma das tabelas é pequena.
F: NameNode ou DataNode?
V: NameNode: metadados. DataNode: blocos.
