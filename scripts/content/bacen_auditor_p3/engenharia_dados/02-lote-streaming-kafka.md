# 02. Lote, streaming e mensageria
@ 3 Lote, tempo real e streaming; mensageria e eventos; filas, tópicos, publicação e assinatura; Kafka.

## Lote ou fluxo
• Lote: junta e processa de tempos em tempos. Simples e barato.
• Streaming: processa o evento ao chegar. Baixa latência.

Janelas: fixa (sem sobreposição), deslizante (com sobreposição) e de sessão (fecha após inatividade).

Hora do evento é quando ocorreu. Hora do processamento é quando chegou. A marca d'água diz até quando esperar atrasados.

## Fila e tópico
• Fila: cada mensagem vai para um consumidor.
• Publicação e assinatura: cada assinante recebe uma cópia.

## Kafka
• Tópico dividido em partições. A ordem só é garantida dentro da partição.
• Mesma chave, mesma partição.
• Grupo de consumidores: cada partição é lida por um membro do grupo. Consumidor além do número de partições fica parado.
• Offset: posição de leitura. A mensagem fica guardada pelo prazo de retenção, mesmo depois de lida.
• Entrega: no máximo uma vez (pode perder), pelo menos uma vez (pode repetir), exatamente uma vez.

## Questões
Q: Um tópico Kafka tem 4 partições. Um grupo tem 6 consumidores. É correto afirmar que
- 4 consumidores ficarão sem partição. :: Quatro ficam ativos, e dois, parados.
- cada partição será lida por mais de um membro. :: Isso não ocorre dentro do mesmo grupo.
- o tópico passará a ter 6 partições. :: O número não muda sozinho.
+ 2 consumidores ficarão sem partição. :: Cada partição é lida por um só membro do grupo.
- cada consumidor receberá todas as mensagens. :: Isso ocorre entre grupos diferentes.
E: O limite de paralelismo do grupo é o número de partições.

Q: Os eventos de cada conta precisam ser processados na ordem em que ocorreram. Em um tópico Kafka com várias partições, deve-se
- aumentar a retenção das mensagens do tópico. :: Retenção não trata da ordem.
- criar um grupo de consumidores para cada evento. :: Não garante a ordem.
+ usar o número da conta como chave da mensagem. :: A mesma chave vai para a mesma partição, que mantém a ordem.
- usar a hora do envio como chave da mensagem. :: Espalha os eventos da conta.
- enviar as mensagens sem chave, em rodízio. :: Eventos da mesma conta iriam para partições diferentes.
E: Ordem só dentro da partição. Escolha a chave pelo que precisa de ordem.

Q: Três sistemas, de fraude, contabilidade e aviso ao cliente, precisam receber, cada um, todos os eventos de pagamento. O modelo adequado é
- fila única, com prioridade para o sistema de fraude. :: Os demais ficariam sem parte das mensagens.
+ publicação e assinatura, com um grupo para cada sistema. :: Cada assinante recebe a sua cópia.
- lote noturno, com um arquivo para o sistema mais rápido. :: Os outros não receberiam.
- fila única, com os três sistemas como consumidores. :: Cada mensagem iria para só um deles.
- publicação e assinatura, com os três no mesmo grupo. :: O grupo dividiria as mensagens.
E: Dividir trabalho: fila. Avisar todos: tópico.

Q: Um consumidor processa a mensagem e só depois grava o offset. Se ele falhar entre as duas ações, a mensagem será lida de novo. A garantia e o cuidado correspondentes são
- exatamente uma vez, sem cuidado adicional. :: Há risco de repetição.
- pelo menos uma vez, com exclusão manual da mensagem. :: O Kafka não apaga por leitura.
+ pelo menos uma vez, com processamento idempotente. :: Pode repetir, e a repetição não deve causar dano.
- no máximo uma vez, com aumento do número de partições. :: Gravar o offset depois não gera perda.
- no máximo uma vez, com processamento idempotente. :: Nesse caso, a mensagem poderia se perder.
E: Grava antes: pode perder. Grava depois: pode repetir.

Q: Um painel calcula, a cada minuto, o total dos últimos 5 minutos. O tipo de janela é
+ deslizante, pois há sobreposição entre janelas seguidas. :: Cada evento entra em mais de uma janela.
- fixa, pois todas as janelas têm 5 minutos. :: Janelas fixas não se sobrepõem.
- de sessão, pois a janela fecha por inatividade. :: O fechamento é por tempo definido.
- global, pois reúne todos os eventos recebidos. :: Só entram os últimos 5 minutos.
- fixa, pois o cálculo ocorre a cada minuto. :: O intervalo de cálculo menor que a janela gera sobreposição.
E: Tamanho 5, passo 1: desliza.

Q: Eventos de celulares sem sinal chegam até 10 minutos atrasados, e o total por hora fica errado, pois eles entram na hora da chegada. A solução é
- usar a hora do processamento, com janela menor. :: Mantém o erro.
- somar os atrasados ao total da hora seguinte. :: Mantém o erro nas duas horas.
- descartar os eventos que não chegarem na hora. :: Perde dados válidos.
- usar a hora do servidor, com mais consumidores. :: A hora do servidor é a da chegada.
+ usar a hora do evento, com marca d'água de tolerância. :: Coloca o evento na janela certa e espera os atrasados.
E: Quando ocorreu, e não quando chegou.

Q: Um relatório regulatório mensal usa todos os registros do mês e tem prazo de cinco dias. A escolha mais adequada é o processamento
- em memória, pois relatórios mensais exigem baixa latência. :: O prazo é de dias.
- em streaming, pois todo dado deve ser tratado na hora. :: Aumenta custo e complexidade sem ganho.
- em streaming, pois lotes não aceitam grandes volumes. :: Lotes tratam volumes grandes.
+ em lote, pois o prazo permite e o custo é menor. :: Não há necessidade de resposta imediata.
- em lote, pois streaming não permite somar valores. :: Streaming permite agregações.
E: Escolha pela latência de que a decisão precisa.

Q: Sobre mensageria e Kafka, avalie as afirmativas a seguir.\nI. No Kafka, a mensagem é apagada assim que o primeiro consumidor a lê.\nII. A mensageria reduz o acoplamento entre quem envia e quem recebe.\nIII. A ordem é garantida dentro de cada partição, e não em todo o tópico.\nEstá correto o que se afirma em
- I, apenas. :: Ela fica até o fim do prazo de retenção.
- II, apenas. :: A III também é verdadeira.
- I e III, apenas. :: A I é falsa.
+ II e III, apenas. :: Um não precisa esperar o outro, e a ordem é por partição.
- I, II e III. :: A I é falsa.
E: Ler no Kafka é avançar o offset, e não consumir a mensagem.

## Flashcards
F: Onde o Kafka garante ordem?
V: Dentro de cada partição.
F: Consumidores a mais que partições fazem o quê?
V: Ficam parados.
F: Fila ou publicação e assinatura?
V: Fila: um consumidor. Assinatura: todos os assinantes.
F: Para que serve a marca d'água no streaming?
V: Definir até quando esperar eventos atrasados.
