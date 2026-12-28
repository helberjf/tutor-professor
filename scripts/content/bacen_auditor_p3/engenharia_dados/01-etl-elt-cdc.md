# 01. ETL, ELT e captura de mudanças
@ 3 ETL e ELT; validação, reconciliação e captura de mudanças (CDC); idempotência, repetição e recuperação.

## Ordem das etapas
• ETL: extrai, transforma e só depois carrega. Bom quando o dado sensível deve ser tratado antes de entrar.
• ELT: extrai, carrega o bruto e transforma no destino. Usa a força do ambiente analítico e permite reprocessar.

Área de preparação (staging): local temporário entre origem e destino.

## Carga e mudanças
• Completa: tudo de novo. Incremental: só o que mudou.
• CDC por log: lê o log do banco. Vê exclusões e pesa pouco na origem.
• CDC por data de atualização: simples, mas não vê exclusões.
• CDC por trigger: vê tudo, mas pesa em cada gravação.

Marca d'água: até onde já foi lido.

## Confiança
• Idempotência: repetir a carga dá o mesmo resultado. Use MERGE pela chave ou regrave a partição inteira.
• Reconciliação: compare contagem, soma e chaves entre origem e destino.
• Repetição com espera crescente e limite de tentativas.

## Questões
Q: Uma carga diária usa INSERT. O processo falhou no meio e foi executado de novo, e parte das linhas ficou duplicada. A mudança que torna a carga idempotente é
- retirar a chave da tabela de destino. :: Facilita a entrada de repetidos.
- registrar a hora de início em um arquivo de log. :: Ajuda a investigar, sem evitar a duplicação.
+ usar MERGE pela chave de negócio. :: Atualiza o que existe e insere só o que falta.
- aumentar o tempo limite de cada execução. :: Reduz falhas, mas não trata a repetição.
- executar a carga duas vezes todos os dias. :: Aumentaria a duplicação.
E: Pergunte: e se rodar duas vezes?

Q: Uma captura incremental lê as linhas cuja data de atualização é maior que a da última execução. Clientes apagados na origem continuam no destino. A alternativa que resolve isso com pouco peso na origem é
- a criação de um índice na data de atualização. :: Acelera, mas não mostra exclusões.
+ a captura pelo log de transações do banco. :: O log registra também as exclusões.
- a leitura mais frequente pela mesma data. :: A linha apagada não aparece na leitura.
- a criação de triggers em todas as tabelas da origem. :: Vê as exclusões, mas pesa em cada gravação.
- a troca da data de atualização pela de criação. :: Perderia também as alterações.
E: O que foi apagado não tem data para ser lida.

Q: Por norma, o CPF deve ser mascarado antes de entrar no ambiente analítico em nuvem. O fluxo mais adequado é
- replicação direta, com a máscara aplicada no painel. :: O dado completo ficaria no destino.
- ETL, com a transformação depois da carga. :: No ETL, a transformação vem antes.
- ELT, com a transformação depois da carga. :: O CPF entraria completo no destino.
+ ETL, com a transformação antes da carga. :: O dado chega ao destino já mascarado.
- ELT, com a carga do bruto em uma área pública. :: Expõe o dado pessoal.
E: A ordem das letras diz onde o dado bruto fica.

Q: Depois da carga, a origem tem 10.000 linhas e soma R$ 5,2 milhões. O destino tem 10.000 linhas e soma R$ 5,1 milhões. É correto concluir que
+ há divergência de valor, embora a contagem confira. :: A soma revela alteração ou troca de linhas.
- há linhas duplicadas na origem, pois a soma é maior. :: Os dados não permitem essa conclusão.
- a carga está correta, pois o número de linhas é igual. :: Contagem igual não garante conteúdo igual.
- faltam linhas no destino, pois a soma é menor. :: A contagem é a mesma.
- a diferença é normal, pois o destino é analítico. :: A reconciliação deve fechar ou ser explicada.
E: Reconcilie contagem, soma e chaves.

Q: Uma vantagem do ELT sobre o ETL em um lakehouse é
- usar só o servidor de origem para transformar os dados. :: Usa a capacidade do destino.
- eliminar o custo de armazenamento do dado bruto. :: Guardar o bruto tem custo.
- impedir que dados sem tratamento cheguem ao destino. :: No ELT, eles chegam.
- dispensar qualquer regra de qualidade na transformação. :: As regras continuam necessárias.
+ poder reprocessar com novas regras a partir do dado bruto. :: O bruto continua guardado no destino.
E: A regra mudou? Refaça a transformação sem extrair de novo.

Q: Uma chamada a um serviço externo falha às vezes por excesso de acessos. A política de repetição mais adequada é
+ tentar de novo com espera crescente e número máximo. :: Dá tempo de recuperação e evita repetição sem fim.
- tentar de novo com espera fixa de um milissegundo. :: O intervalo é curto demais.
- encerrar todo o processo na primeira falha. :: Uma falha passageira pode ser superada.
- tentar de novo imediatamente, até funcionar. :: Aumenta a sobrecarga do serviço.
- ignorar a falha e seguir com os dados vazios. :: Produz resultado incompleto sem aviso.
E: Falha passageira: repita. Falha permanente: pare e avise.

Q: Uma carga incremental gravou como marca d'água a hora do fim da execução, e não o maior horário lido. O risco é
- apagar os registros que já estavam no destino. :: A marca não apaga dados.
- transformar a carga incremental em completa. :: Continua incremental.
- impedir a leitura dos registros mais antigos já carregados. :: Eles já foram lidos.
- ler duas vezes todos os registros do dia. :: O problema é pular registros.
+ perder registros criados durante a execução. :: Eles têm hora anterior à marca, mas não foram lidos.
E: A marca deve refletir o que foi lido, e não quando terminou.

Q: Sobre integração de dados, avalie as afirmativas a seguir.\nI. A área de staging é um espaço intermediário entre origem e destino.\nII. A carga completa é sempre preferível, por ser mais simples.\nIII. Uma carga idempotente pode ser repetida sem alterar o resultado.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Em volumes grandes, o custo a torna inviável.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Definições de staging e de idempotência.
- II e III, apenas. :: A II é falsa.
E: Simples não é sempre melhor: veja volume e janela de tempo.

## Flashcards
F: ETL ou ELT?
V: ETL transforma antes de carregar. ELT carrega o bruto e transforma no destino.
F: Que CDC vê exclusões com pouco peso?
V: O que lê o log de transações.
F: O que é idempotência?
V: Repetir a operação não muda o resultado final.
F: O que comparar na reconciliação?
V: Contagem, soma e chaves.
