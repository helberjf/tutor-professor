# 02. Limpeza, reconciliação, incidentes e controles
@ 7 Limpeza, padronização, enriquecimento, reconciliação, detecção de anomalias, causa-raiz, gestão de incidentes, controles e trilhas de auditoria; qualidade aplicada a modelos analíticos e de IA.

## Cada tratamento
• Limpeza: corrige ou remove erros.
• Padronização: leva ao mesmo formato (SP, S. Paulo e São Paulo).
• Enriquecimento: acrescenta atributos de outra fonte.
• Reconciliação: compara origem e destino, por contagem, soma e chave.
• Deduplicação: identifica registros da mesma entidade.

Totais iguais não provam que tudo está certo: erros podem se compensar.

## Causa-raiz e controles
Corrigir o dado resolve o caso. Corrigir a origem evita a repetição.

• Controle preventivo: impede o erro (validação na entrada).
• Controle detectivo: encontra o erro (reconciliação).
• Controle corretivo: restaura (reprocessamento).

Cinco porquês e diagrama de Ishikawa ajudam a achar a causa-raiz.

## Incidente e trilha
Ciclo do incidente: detectar, registrar, classificar, conter, corrigir, comunicar e aprender.

A trilha de auditoria guarda quem fez, o quê, quando e o valor antes e depois. Deve ser protegida contra alteração, inclusive por quem administra o sistema.

Em modelos de IA, dado ruim no treino vira decisão ruim em escala. Verifique rótulos, representatividade e mudança de distribuição.

## Questões
Q: Após uma carga, a origem e o destino têm 10.000 registros e a mesma soma de valores. Ao comparar por chave, a equipe achou um contrato com R$ 500 a mais e outro com R$ 500 a menos. O caso mostra que
- a comparação por chave é dispensável em cargas pequenas. :: Foi ela que revelou a falha.
- a reconciliação por contagem basta quando a soma também coincide. :: Foi exatamente essa combinação que não revelou o erro.
- a carga está correta, pois a diferença líquida é nula. :: Cada contrato precisa estar correto.
+ a reconciliação por totais pode ocultar erros que se compensam. :: A soma e a contagem batem, mas dois registros estão errados.
- a origem está errada, pois o destino só recebe os dados. :: O enunciado não indica onde surgiu o erro.
E: Totais são um controle rápido. A comparação por chave localiza o erro.

Q: Todo mês, a equipe corrige à mão o código de município em 300 registros enviados pela mesma instituição. A correção é rápida e nunca falhou. Para tratar a causa-raiz, a medida mais adequada é
- excluir os registros com código incorreto. :: Perde dados e não evita novos erros.
- aumentar a equipe responsável pela correção. :: Trata o efeito, e não a causa.
+ validar o código na entrada do arquivo. :: O controle atua na origem e impede a repetição.
- registrar cada correção em uma planilha compartilhada com a instituição. :: Dá rastreabilidade, mas não elimina a origem.
- automatizar a correção mensal com um script. :: Agiliza o conserto, mas o erro continua entrando.
E: Se o mesmo conserto se repete, o problema está antes dele.

Q: Um órgão adotou três controles: (1) o formulário recusa CNPJ inválido; (2) um relatório diário compara os totais do sistema com os do arquivo; (3) uma rotina restaura a última versão correta da tabela. Esses controles são, respectivamente,
- detectivo, corretivo e preventivo. :: Nenhum dos três está na posição certa.
+ preventivo, detectivo e corretivo. :: O primeiro impede, o segundo revela, e o terceiro restaura.
- corretivo, detectivo e preventivo. :: O formulário não conserta, e a restauração ocorre depois da falha.
- detectivo, preventivo e corretivo. :: O formulário impede a entrada, e o relatório só revela a diferença.
- preventivo, corretivo e detectivo. :: O relatório não corrige, e a rotina não detecta.
E: Localize o controle no tempo: antes, durante a verificação ou depois do erro.

Q: Uma auditoria constatou que o administrador do banco pode alterar os dados e também apagar os registros da trilha de auditoria. O maior risco dessa situação é
- perder a completude dos dados de negócio. :: O enunciado trata do registro das ações.
- violar a normalização das tabelas auditadas. :: Não há relação com a modelagem.
+ perder a confiança na trilha como prova. :: A trilha precisa ser protegida de quem é auditado.
- impedir a restauração de cópias de segurança. :: A trilha não é cópia de segurança.
- perder desempenho, pois a trilha ocupa espaço em disco. :: É um custo, e não o risco descrito.
E: Separe funções e grave a trilha em local que o administrador não possa alterar.

Q: Uma equipe treinou um modelo para classificar reclamações de clientes. Descobriu-se que dois rotuladores usavam critérios diferentes para “fraude” e “golpe”, e o modelo passou a confundir as classes. A primeira providência de qualidade é
+ definir um critério único de rotulagem. :: O defeito está no rótulo, que é a referência do aprendizado.
- aumentar o número de camadas do modelo. :: Um modelo maior aprende o mesmo rótulo contraditório.
- trocar a métrica de avaliação do modelo. :: Muda a medida, e não a qualidade do dado.
- remover das bases as reclamações mais longas. :: Não há relação com o conflito de critérios.
- treinar por mais tempo com os mesmos dados. :: Repete o erro presente nos rótulos.
E: Rótulo também é dado. Sem critério único, não há exatidão a aprender.

Q: Uma equipe recebeu a informação de que o indicador de crédito publicado de manhã estava errado. O relatório já foi usado por outras áreas. Na gestão desse incidente de dados, a conduta mais adequada é
- corrigir o número sem avisar, para evitar alarme. :: Quem usou o dado errado continuaria sem saber.
- corrigir o número e dispensar a análise, já que o erro acabou. :: Sem achar a causa, o erro pode voltar.
- aguardar a apuração completa da causa antes de avisar. :: O uso do dado errado seguiria durante a apuração.
- apagar o relatório e os registros da carga. :: Elimina evidências necessárias à investigação.
+ conter o uso, avisar as áreas, corrigir e registrar a causa. :: Une contenção, comunicação, correção e aprendizado.
E: Em incidente, contenha e comunique cedo. A causa vem em seguida, mas não pode faltar.

Q: Um valor de R$ 80 milhões apareceu na carteira de uma cooperativa cuja média é R$ 200 mil. A regra automática o apontou como anomalia. O tratamento inicial correto é
- dividir o valor por cem, supondo erro de casas decimais. :: É uma suposição sem verificação.
- excluir o registro, pois valores extremos são erros. :: Extremo não é sinônimo de erro.
- trocar o valor pela média da carteira. :: Altera o dado sem saber se está errado.
+ investigar a origem antes de alterar o valor. :: O valor pode ser digitação errada ou operação incomum verdadeira.
- manter o valor e desligar a regra que gerou o alerta. :: A regra cumpriu o seu papel.
E: Detectar não é julgar. A anomalia abre a investigação.

Q: Uma base traz “Banco Alfa S.A.”, “BANCO ALFA SA” e “Bco Alfa”, todos com o mesmo CNPJ. A equipe converteu os nomes para a forma oficial e, depois, acrescentou o porte da instituição, obtido de outra base. As duas operações são, respectivamente,
- perfilamento e limpeza. :: Os nomes foram alterados, e o porte não era um erro.
+ padronização e enriquecimento. :: Primeiro se uniformizou a forma. Depois se acrescentou um atributo.
- enriquecimento e padronização. :: A ordem está invertida.
- padronização e reconciliação. :: Acrescentar atributo não é comparar bases.
- reconciliação e enriquecimento. :: Não houve comparação de origem e destino.
E: Padronizar muda a forma do que existe. Enriquecer traz o que não havia.

## Flashcards
F: O que é reconciliação?
V: Comparação entre origem e destino por contagem, soma e chave.
F: Totais iguais provam que a carga está certa?
V: Não. Erros podem se compensar.
F: Controle preventivo, detectivo e corretivo?
V: Impede, revela e restaura.
F: O que uma trilha de auditoria registra?
V: Quem, o quê, quando e os valores antes e depois.
