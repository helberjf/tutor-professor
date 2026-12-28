# 05. Modelagem dimensional
@ 1 Modelagem dimensional: fatos, dimensões, estrela, floco de neve, dimensões de mudança lenta e indicadores.

## Fato e dimensão
Primeiro defina o grão: o que uma linha do fato representa.

• Fato: medidas e chaves das dimensões. Dimensão: contexto (quem, onde, quando).
• Aditiva: soma em tudo (valor vendido). Semiaditiva: não soma no tempo (saldo). Não aditiva: não soma (percentual).
• Fato sem fatos: registra que o evento ocorreu, sem medida.

## Estrela e floco
• Estrela: dimensões desnormalizadas, menos junções.
• Floco de neve: dimensões normalizadas, menos redundância e mais junções.

Tipos de dimensão: conformada (compartilhada), degenerada (número do documento no fato), múltiplos papéis (data do pedido e da entrega) e ponte (relação multivalorada).

## Mudança lenta (SCD)
• Tipo 0: não muda.
• Tipo 1: sobrescreve. Perde o histórico.
• Tipo 2: nova linha, com nova chave substituta e vigência. Guarda tudo.
• Tipo 3: nova coluna com o valor anterior. Guarda só uma mudança.

## Questões
Q: Uma instituição mudou de segmento em março. Os relatórios de janeiro devem mostrar o segmento antigo, e os de abril, o novo. A dimensão deve usar o tratamento
+ tipo 2, com nova linha, chave substituta e período de vigência. :: Cada fato aponta para a versão válida na época.
- tipo 0, com a manutenção do valor gravado na primeira carga. :: Abril mostraria o segmento antigo.
- tipo 3, com a troca da chave natural por uma coluna de datas. :: O tipo 3 guarda o valor anterior em outra coluna.
- tipo 1, com a troca do valor antigo pelo novo na mesma linha. :: Janeiro passaria a mostrar o segmento novo.
- tipo 1, com o histórico guardado em cópia de segurança. :: O backup não atende aos relatórios.
E: Histórico completo por época: tipo 2.

Q: Um fato guarda o saldo diário de cada conta. Um relatório somou os saldos dos 30 dias de junho e informou “saldo do mês: R$ 3 milhões”. O erro é tratar como aditiva uma medida
- derivada, que precisa ser calculada na dimensão de tempo. :: O problema é a soma no tempo.
+ semiaditiva, que não pode ser somada no tempo. :: O mesmo dinheiro foi contado 30 vezes.
- conformada, que só pode ser usada em outro data mart. :: Esse termo se aplica a dimensões.
- não aditiva, que não pode ser somada em nenhuma dimensão. :: Saldos de contas diferentes podem ser somados.
- degenerada, que deveria estar em uma dimensão própria. :: Esse termo se aplica a números de documento.
E: Para saldo no tempo, use o último dia ou a média.

Q: Comparado ao esquema estrela, o floco de neve
- desnormaliza as dimensões, com mais redundância e menos junções. :: Descreve a estrela.
- elimina as dimensões, com todos os atributos dentro do fato. :: Seria uma tabela única.
- normaliza a tabela fato, com menos medidas e mais chaves. :: A diferença está nas dimensões.
- dispensa a tabela fato, com as medidas dentro das dimensões. :: O fato existe nos dois esquemas.
+ normaliza as dimensões, com menos redundância e mais junções. :: Divide a dimensão em tabelas ligadas.
E: O floco divide as pontas da estrela.

Q: Cada auto de infração pode ter vários relatores, com percentuais de participação que somam 100%. O fato AUTO precisa ser analisado por relator, sem contar o valor da multa mais de uma vez. A técnica adequada é
- a dimensão degenerada, com os nomes dos relatores no fato. :: Serve a identificadores sem outros atributos.
- o floco de neve, com a normalização da dimensão relator. :: Não resolve a relação de muitos para muitos com o fato.
+ a tabela ponte, com o peso de cada relator no auto. :: Resolve a relação multivalorada, e o peso reparte o valor.
- a dimensão de múltiplos papéis, uma para cada relator. :: Serve a uma dimensão usada com sentidos diferentes.
- o fato sem fatos, com uma linha para cada auto. :: Retiraria o valor da multa da análise.
E: Muitos valores para um fato: ponte, com peso para ratear.

Q: No projeto de um fato de pagamentos, a equipe começou a listar medidas e discordou sobre incluir ou não o número da parcela. A decisão que deveria vir antes é
- a escolha da ferramenta de painéis usada pela diretoria. :: A ferramenta não define o nível de detalhe.
- a criação dos índices de cada chave da tabela fato. :: É etapa física, posterior.
- a carga do histórico completo dos últimos dez anos. :: A carga depende do modelo definido.
+ a definição do grão, ou seja, do que cada linha representa. :: Sem o grão, não se sabe quais medidas e dimensões cabem.
- a normalização das dimensões até a terceira forma normal. :: É escolha de esquema, depois do grão.
E: Processo, grão, dimensões e fatos, nessa ordem.

Q: O número da nota fiscal aparece no fato para agrupar os itens, mas não tem outros atributos que justifiquem uma tabela. Ele é uma dimensão
- conformada. :: É compartilhada entre fatos diferentes.
- de mudança lenta. :: Trata da evolução dos atributos.
+ degenerada. :: É uma chave de dimensão sem tabela própria.
- de referência. :: Classificação de tipo de dado, e não dessa técnica.
- multivalorada. :: Tem vários valores para um mesmo fato.
E: Só o número, sem descrição: fica no fato.

Q: Uma dimensão de clientes do tipo 2 tem para o mesmo CPF três linhas. O relatório contou linhas da dimensão e informou o triplo de clientes. A contagem correta usa
+ a chave natural distinta, como o CPF. :: Cada pessoa é contada uma vez, com todas as versões.
- a soma das versões, dividida pelo número de anos. :: Não corresponde ao número de pessoas.
- a data de início de vigência de cada linha. :: Conta datas de mudança.
- a chave substituta distinta, gerada em cada versão. :: Continuaria contando as três versões.
- o número de linhas do fato no período consultado. :: Conta eventos, e não clientes.
E: Substituta identifica a versão. Natural identifica a pessoa.

Q: Sobre modelagem dimensional, avalie as afirmativas a seguir.\nI. O tipo 1 de mudança lenta preserva todo o histórico do atributo.\nII. Uma mesma dimensão de datas pode ser usada em papéis diferentes no fato.\nIII. Percentual de inadimplência é exemplo de medida não aditiva.\nEstá correto o que se afirma em
- I, apenas. :: O tipo 1 sobrescreve o valor.
- II, apenas. :: A III também é verdadeira.
- I e III, apenas. :: A I é falsa.
+ II e III, apenas. :: Datas de pedido e entrega, e razão que não se soma.
- I, II e III. :: A I é falsa.
E: Guarde numerador e denominador no fato e calcule a razão na consulta.

## Flashcards
F: SCD tipos 1, 2 e 3?
V: Sobrescreve; nova linha com vigência; nova coluna com o anterior.
F: Saldo é medida de que tipo?
V: Semiaditiva: não se soma no tempo.
F: Estrela ou floco?
V: Estrela: dimensão desnormalizada. Floco: normalizada, com mais junções.
F: O que é o grão?
V: O que cada linha do fato representa.
