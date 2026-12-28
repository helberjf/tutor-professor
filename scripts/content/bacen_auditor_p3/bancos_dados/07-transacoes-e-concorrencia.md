# 07. Transações, concorrência, índices e partições
@ 1 Transações, ACID, concorrência, bloqueios e recuperação; índices e particionamento.

## ACID
• Atomicidade: tudo ou nada.
• Consistência: respeita as regras.
• Isolamento: uma não atrapalha a outra.
• Durabilidade: confirmada, sobrevive à falha (log).

## Problemas e níveis de isolamento
• Leitura suja: vê dado não confirmado.
• Leitura não repetível: a mesma linha muda entre leituras.
• Fantasma: surgem linhas novas na mesma consulta.

Read uncommitted permite os três. Read committed evita a suja. Repeatable read evita também a não repetível. Serializable evita todos.

Deadlock: um espera o outro em círculo. O SGBD cancela uma transação. Acessar as tabelas sempre na mesma ordem reduz o risco. MVCC guarda versões: leitura não bloqueia escrita.

## Índices e partições
• B-tree: igualdade e intervalo. Hash: só igualdade. Bitmap: poucos valores, em ambiente analítico.
• Clusterizado: define a ordem física. Só um por tabela.
• Composto (a, b): ajuda filtro por a, ou por a e b. Não ajuda bem só por b.

Índice acelera leitura e encarece escrita. Particionar por data permite ler só os meses pedidos (poda).

## Questões
Q: Um sistema de ouvidoria executa a todo momento a consulta que busca as reclamações com situação igual a “aberta” de uma instituição, das mais antigas para as mais novas. O índice mais adequado é o
- composto em (data_registro, instituicao, situacao). :: Começa pela data, que não é filtrada por igualdade.
- simples em data_registro. :: Traz a ordem, mas não localiza a instituição.
+ composto em (instituicao, situacao, data_registro). :: As igualdades localizam o trecho, que já está em ordem de data.
- simples em texto_reclamacao. :: A coluna não participa da consulta.
- composto em (data_registro, texto_reclamacao). :: Nenhuma das colunas filtradas está no índice.
E: Igualdade primeiro, ordem ou intervalo depois.

Q: Uma transferência debita uma conta e credita outra. O sistema cai depois do débito e antes do crédito. Ao voltar, o SGBD desfaz o débito. A propriedade e o recurso envolvidos são
- consistência e particionamento da tabela. :: Partição não desfaz operação.
- durabilidade e índice clusterizado. :: Nada foi confirmado, e índice não recupera falha.
- atomicidade e réplica assíncrona. :: Quem desfaz é o log, e não a réplica.
+ atomicidade e log de transações. :: Tudo ou nada, com o registro que permite desfazer.
- isolamento e bloqueio compartilhado. :: O problema não é concorrência.
E: Não confirmado se desfaz. Confirmado se refaz.

Q: A transação T1 lê o saldo de uma conta: 100. T2 altera o saldo para 80 e confirma. T1 lê de novo e encontra 80. O fenômeno e o menor nível padrão que o evita são
- leitura não repetível e read committed. :: Esse nível permite o fenômeno.
- leitura suja e repeatable read. :: O dado lido estava confirmado.
+ leitura não repetível e repeatable read. :: A mesma linha mudou dentro da mesma transação.
- leitura fantasma e serializable. :: Não surgiram linhas novas.
- leitura suja e read committed. :: T2 já havia confirmado.
E: Não confirmado: suja. Linha mudou: não repetível. Linha surgiu: fantasma.

Q: T1 bloqueou a tabela A e espera a B. T2 bloqueou a B e espera a A. Para reduzir a ocorrência dessa situação, os programas devem
- usar um índice diferente em cada tabela. :: Não elimina a espera em círculo.
+ acessar as tabelas sempre na mesma ordem. :: Quebra a espera em círculo.
- repetir o comando até que ele funcione. :: O bloqueio continua, sem tratar a causa.
- desativar o log das duas transações. :: Compromete a recuperação.
- aumentar a duração de cada transação. :: Bloqueios longos aumentam o risco.
E: Mesma ordem para todos, transações curtas.

Q: Uma tabela de cotações com índice clusterizado em (moeda, data) passou a receber cargas de cotações antigas, corrigidas fora de ordem. Sobre os efeitos desse índice, é correto afirmar que ele
- guarda só ponteiros, e a ordem de chegada das linhas não importa. :: Descreve o índice não clusterizado.
- acelera apenas buscas por igualdade, e não por período. :: Buscas por período são o seu ponto forte.
+ favorece buscas por moeda e período, e encarece essas cargas. :: As linhas seguem a ordem do índice, e encaixar as antigas divide páginas.
- pode ser repetido em (data, moeda), para atender às duas ordens. :: A tabela só pode ter uma ordem física.
- impede a existência de outros índices na mesma tabela. :: Índices não clusterizados continuam possíveis.
E: Uma tabela, uma ordem física, um índice clusterizado.

Q: Uma tabela de transações é particionada por mês. A consulta filtra apenas pelo CPF e continua lenta. O motivo é que
+ o filtro não usa a chave de partição. :: Sem data no filtro, não há poda de partições.
- o particionamento por mês impede a criação de índices. :: Índices podem ser criados nas partições.
- o CPF deveria ser a chave primária da tabela. :: Um CPF tem várias transações.
- a partição mais recente bloqueia a leitura das outras. :: Partições são lidas de forma independente.
- a tabela particionada não aceita filtros em texto. :: Não há essa restrição.
E: Partição só ajuda quando o filtro usa a sua chave.

Q: Depois de criar 14 índices em uma tabela que recebe milhares de inserções por segundo, as gravações ficaram lentas. A explicação é que
- cada índice cria uma cópia completa da tabela na memória. :: O índice guarda chaves e referências.
+ cada inserção precisa atualizar também os índices. :: O custo da escrita cresce com o número de índices.
- os índices obrigam a tabela a mudar de forma normal. :: Índice é estrutura física.
- as inserções passam a exigir isolamento serializable. :: Índice não muda o nível de isolamento.
- os índices bloqueiam as leituras feitas por outras sessões. :: O sintoma informado é na escrita.
E: Mantenha só os índices que as consultas usam.

Q: Sobre transações, avalie as afirmativas a seguir.\nI. O ROLLBACK desfaz as alterações da transação ainda não confirmada.\nII. No MVCC, leitores enxergam uma versão consistente sem bloquear quem escreve.\nIII. O nível serializable costuma permitir mais concorrência que o read committed.\nEstá correto o que se afirma em
- I, apenas. :: A II também é verdadeira.
- III, apenas. :: Mais isolamento tende a reduzir a concorrência.
+ I e II, apenas. :: Desfaz o não confirmado e usa versões para leitura.
- I e III, apenas. :: A III é falsa.
- II e III, apenas. :: A III é falsa.
E: Mais isolamento, menos trabalho simultâneo.

## Flashcards
F: Índice (a, b) ajuda filtro só por b?
V: Em regra, não. A coluna inicial precisa estar no filtro.
F: Suja, não repetível e fantasma?
V: Não confirmado; a linha mudou; surgiram linhas.
F: Como evitar deadlock?
V: Mesma ordem de acesso e transações curtas.
F: Quantos índices clusterizados por tabela?
V: Um.
F: O que é poda de partições?
V: Ler só as partições que atendem ao filtro.
