# 02. Probabilidade condicionada, independência e teorema de Bayes
@ Probabilidade, probabilidade condicionada, independência, teorema de Bayes.

## Regras que resolvem quase tudo
• Complementar: P(não A) = 1 − P(A).
• União: P(A ou B) = P(A) + P(B) − P(A e B).
• Condicionada: P(A | B) = P(A e B) / P(B).
• Produto: P(A e B) = P(B) · P(A | B).

"Pelo menos um" quase sempre se resolve pelo complementar: 1 − P(nenhum).

## Independência não é exclusão mútua
Independentes: saber que B ocorreu não muda a chance de A. Equivale a P(A e B) = P(A)·P(B).

Mutuamente exclusivos: não ocorrem juntos, P(A e B) = 0.

Se dois eventos têm probabilidade positiva e são exclusivos, eles são dependentes: a ocorrência de um zera a chance do outro. A FGV gosta de afirmar o contrário.

## Probabilidade total
Se os cenários B1, B2, ... cobrem tudo sem sobreposição:

P(A) = P(B1)·P(A | B1) + P(B2)·P(A | B2) + ...

É uma média das probabilidades condicionadas, ponderada pelo peso de cada cenário.

## Teorema de Bayes
P(B | A) = P(B) · P(A | B) / P(A)

Ele inverte a condicional: do "alerta dado fraude" para o "fraude dado alerta".

Exemplo: 1% das transações são fraudulentas. O modelo alerta 90% das fraudes e 5% das legítimas. Em 10.000 transações:
• 100 fraudes, com 90 alertas;
• 9.900 legítimas, com 495 alertas.
P(fraude | alerta) = 90 / 585 ≈ 15%.

O modelo é bom, mas a maioria dos alertas é falsa, porque a fraude é rara. Ignorar esse 1% é a falácia da taxa-base. Na prova, monte a tabela com 10.000 casos: é mais rápido e mais seguro que a fórmula.

## Questões
Q: Um modelo de monitoramento do Pix sinaliza 90% das transações fraudulentas e, por engano, 5% das legítimas. Estima-se que 1% das transações do segmento analisado seja fraudulenta. Um gestor, ao ver a taxa de 90%, propõe bloquear automaticamente toda transação sinalizada. Antes de decidir, a equipe calcula a probabilidade de uma transação sinalizada ser de fato fraudulenta. O valor é aproximadamente
- 90%. :: É a chance de alerta dado fraude, a condicional invertida.
- 85%. :: É a chance de a transação sinalizada ser legítima.
+ 15%. :: 0,009 / (0,009 + 0,0495) = 0,154.
- 5%. :: É a taxa de alerta entre as legítimas.
- 0,9%. :: É a probabilidade conjunta de fraude e alerta. Faltou dividir pelo total de alertas.
E: Com evento raro, mesmo uma taxa pequena de falso alarme gera mais alertas falsos que verdadeiros.

Q: Em uma população de instituições, a probabilidade de atraso em remessa regulatória é 0,4, a de troca recente de diretoria é 0,5 e a de ocorrer ao menos um dos dois eventos é 0,7. Um relatório afirma que os eventos “não têm relação entre si”. Com base apenas nesses números, é correto concluir que os eventos são
- mutuamente exclusivos, pois a probabilidade da união é menor que 1. :: Exclusão exigiria união igual a 0,9.
- dependentes, pois a probabilidade da união difere da soma das probabilidades. :: A diferença só mostra que podem ocorrer juntos.
- independentes e mutuamente exclusivos. :: Com probabilidades positivas, as duas propriedades não coexistem.
+ independentes, pois a probabilidade conjunta é 0,2. :: 0,4 + 0,5 − 0,7 = 0,2, igual a 0,4 × 0,5.
- dependentes, pois a probabilidade conjunta é diferente de zero. :: Conjunta nula define exclusão, e não independência.
E: Primeiro ache a interseção pela regra da união. Depois compare com o produto das probabilidades.

Q: Três provedores processam as remessas de dados de um órgão: Norte responde por 50% dos arquivos, Centro por 30% e Sul por 20%. As proporções de arquivos com falha são, respectivamente, 2%, 3% e 6%. Um arquivo escolhido ao acaso apresentou falha. A equipe quer iniciar a apuração pelo provedor mais provável. É correto afirmar que o provedor mais provável é
+ Sul, com probabilidade próxima de 39%. :: 0,012 / 0,031 ≈ 0,387.
- Norte, com probabilidade de 50%, por processar mais arquivos. :: Usa só o volume e ignora a informação da falha.
- Sul, com probabilidade próxima de 55%. :: Divide 6% por 11%, sem ponderar pelo volume de cada um.
- Norte, com probabilidade próxima de 39%. :: Norte fica com 0,010 / 0,031 ≈ 32%.
- Centro, com probabilidade próxima de 29%. :: O valor é o de Centro, mas não é o maior dos três.
E: Falha total: 0,010 + 0,009 + 0,012 = 0,031. Bayes combina o volume com a taxa de falha.

Q: Em uma amostra de 200 instituições fiscalizadas, 120 são bancos e 80 são cooperativas. Foram encontradas irregularidades em 30 bancos e em 10 cooperativas. Uma manchete interna afirma: “75% dos bancos fiscalizados estão irregulares”. Avaliando a frase com base nos dados, é correto afirmar que ela
- está correta, pois 30 das 40 irregularidades são de bancos. :: Essa conta descreve as irregulares, e não os bancos.
- está errada, pois o percentual correto de bancos irregulares é 15%. :: 15% é 30/200, a probabilidade conjunta.
- está errada, pois o percentual correto de bancos irregulares é 60%. :: 60% é a fatia de bancos na amostra.
- está correta, desde que a amostra seja aleatória. :: O sorteio não corrige a troca de denominador.
+ está errada, pois confunde a proporção de bancos entre as irregulares com a de irregulares entre os bancos. :: 30/40 = 75% e 30/120 = 25%.
E: O denominador é o grupo que vem depois do “dado que”. Trocar o grupo inverte a condicional.

Q: Um processo de liquidação depende de três validações automáticas independentes, cada uma com probabilidade de 10% de falhar em um dia crítico. Basta uma falha para acionar o plano de contingência. A probabilidade de o plano ser acionado em um dia crítico é
- 30,0%. :: Soma as probabilidades e conta mais de uma vez os dias com falhas simultâneas.
- 0,1%. :: É a chance de as três falharem juntas.
+ 27,1%. :: 1 − 0,9³ = 1 − 0,729.
- 24,3%. :: É a chance de exatamente uma falhar: 3 × 0,1 × 0,81.
- 72,9%. :: É a chance de nenhuma falhar.
E: “Basta uma” equivale a “pelo menos uma”. Use o complementar de “nenhuma”.

Q: Em um segmento, 1% das contas é usado para fraude. Dois detectores alertam 90% das contas fraudulentas e 5% das legítimas, e seus resultados são independentes entre si quando se conhece a real situação da conta. Uma conta recebeu alerta dos dois detectores. A probabilidade de ela ser fraudulenta é de aproximadamente
- 99%. :: Ignora a raridade da fraude e supõe que dois alertas eliminam a dúvida.
- 81%. :: É a chance de dois alertas dado que há fraude (0,9²).
- 31%. :: Dobra a probabilidade obtida com um alerta, o que não tem base.
- 15%. :: É o resultado com apenas um alerta.
+ 77%. :: 0,01 × 0,81 = 0,0081 e 0,99 × 0,0025 = 0,002475. A razão é 0,0081 / 0,010575 ≈ 0,766.
E: Cada evidência independente atualiza a probabilidade anterior. O segundo alerta parte de 15%, e não de 1%.

Q: De um lote de 10 contratos, 4 têm cláusula irregular. Um auditor sorteia 2 contratos distintos para exame, sem reposição. A probabilidade de que exatamente um deles seja irregular é
- 48,0%. :: É o resultado com reposição: 2 × 0,4 × 0,6.
+ 53,3%. :: 2 × (4/10) × (6/9) = 48/90.
- 26,7%. :: Considera uma só ordem. Faltou somar regular-irregular e irregular-regular.
- 66,7%. :: É a chance de ao menos um irregular: 1 − 30/90.
- 13,3%. :: É a chance de os dois serem irregulares: 12/90.
E: Sem reposição, o segundo sorteio tem 9 contratos. “Exatamente um” soma as duas ordens possíveis.

Q: Um parecer sustenta: “Se a instituição fosse regular, a chance de observar este padrão de transações seria de 1 em 1.000. Logo, a chance de a instituição ser regular é de 1 em 1.000”. O erro de raciocínio desse parecer consiste em
- supor que o padrão e a regularidade são eventos independentes. :: O parecer usa justamente uma relação entre eles.
- usar uma probabilidade pequena demais para permitir conclusão. :: O tamanho do número não é o problema.
- tratar eventos mutuamente exclusivos como complementares. :: Ser regular e apresentar o padrão podem ocorrer juntos.
+ tomar a chance do padrão dada a regularidade pela chance da regularidade dado o padrão. :: As duas condicionais só se ligam por Bayes, que exige a taxa-base.
- desprezar a regra da soma para eventos que podem ocorrer juntos. :: O parecer não calcula probabilidade de união.
E: É a condicional transposta, ou falácia do promotor. Falta saber quantas instituições são irregulares e com que frequência elas exibem o padrão.

Q: Um índice de alerta atribuído às instituições supervisionadas segue distribuição normal com média 50 e desvio padrão 10. O histórico mostra que a probabilidade de se confirmar irregularidade em uma inspeção depende da faixa do índice: 0,50 quando ele é superior a 60; 0,20 quando está entre 40 e 60; e 0,05 quando é inferior a 40. Uma instituição foi escolhida ao acaso, sem que se olhasse o índice, e a inspeção confirmou irregularidade.\nSe necessário, use P(Z > 1) = 0,16.\nA probabilidade de que o índice dessa instituição seja superior a 60 é
- 1/2. :: É a chance de irregularidade dada a faixa, e não a da faixa dada a irregularidade.
- 4/25. :: É a proporção de instituições acima de 60 antes de conhecer o resultado da inspeção.
- 17/28. :: É a probabilidade a posteriori da faixa intermediária: 0,136/0,224.
- 2/25. :: É a probabilidade conjunta, 0,16 × 0,50 = 0,08, sem dividir pela total.
+ 5/14. :: 0,08 / (0,08 + 0,136 + 0,008) = 0,08/0,224 = 5/14.
E: A normal fornece os pesos das faixas (0,16; 0,68; 0,16), a probabilidade total soma os três caminhos e Bayes divide o caminho pedido por essa soma. A faixa central pesa mais por reunir a maioria das instituições.

Q: No planejamento de fiscalizações, estima-se que, em certo segmento, a probabilidade de uma instituição ter falha cadastral (evento A) seja 0,7 e a de ter falha em controles internos (evento B) seja 0,5. O relatório não informa a probabilidade conjunta, e a equipe discute o que pode ser concluído apenas com esses números.\nAvalie as afirmativas a seguir.\nI. A e B não podem ser mutuamente exclusivos.\nII. O menor valor possível para a probabilidade de ocorrerem as duas falhas é 0,2.\nIII. Se A e B forem independentes, a probabilidade de haver ao menos uma das falhas é 0,85.\nEstá correto o que se afirma em
- I, apenas. :: As outras também valem: 0,7 + 0,5 − 1 = 0,2, e 0,7 + 0,5 − 0,35 = 0,85.
- I e II, apenas. :: Descarta a III, que é verdadeira: a conjunta sob independência é 0,35.
- I e III, apenas. :: Descarta a II, que é verdadeira: a união não passa de 1, logo a conjunta é no mínimo 0,2.
- II e III, apenas. :: Descarta a I. Se fossem exclusivos, a união seria 1,2, o que é impossível.
+ I, II e III. :: As três decorrem de a probabilidade da união não poder passar de 1.
E: A probabilidade da união é a soma das duas menos a conjunta, e não passa de 1. Daí vêm o mínimo da conjunta e a impossibilidade de exclusão mútua quando a soma das probabilidades passa de 1.

Q: Dois controles automáticos independentes examinam cada arquivo recebido por um órgão. O primeiro detecta um arquivo corrompido com probabilidade 0,8, e o segundo, com probabilidade 0,5. Em um arquivo sabidamente corrompido, o registro mostra que ao menos um dos controles acusou o problema, mas não informa qual. A probabilidade de que os dois tenham acusado é
- 2/5. :: É a probabilidade conjunta, 0,8 × 0,5, sem considerar que ao menos um acusou.
+ 4/9. :: 0,4 dividido por 0,9, que é a chance de ao menos um acusar.
- 1/2. :: É a chance do segundo controle, sem usar a informação do registro.
- 5/9. :: É a chance de exatamente um ter acusado: 0,5/0,9.
- 8/9. :: É a chance de o primeiro ter acusado, dado que ao menos um acusou: 0,8/0,9.
E: A informação “ao menos um” reduz o espaço amostral. O denominador é 1 − 0,2 × 0,5 = 0,9, e o evento “os dois” já está contido na condição.

## Flashcards
F: Como testar se dois eventos são independentes?
V: Verifique se P(A e B) = P(A)·P(B).
F: Eventos exclusivos, com probabilidade positiva, são independentes?
V: Não. São dependentes: um impede o outro.
F: Como calcular "pelo menos um"?
V: 1 − P(nenhum).
F: Por que um bom detector gera muitos alertas falsos?
V: Porque o evento é raro. A taxa-base baixa reduz P(evento | alerta).
F: Qual é o denominador do teorema de Bayes?
V: A probabilidade total da evidência, somada em todos os cenários.
