# 06. Power BI: modelagem e relacionamentos
@ 5 Business Intelligence e Power BI: modelagem, relacionamentos; filtros.

## Partes
• Power Query: conecta e transforma dados (linguagem M).
• Modelo: tabelas, relacionamentos e medidas (DAX).
• Relatório: páginas interativas. Painel (dashboard) do serviço: uma página com blocos de um ou mais relatórios.

Modos: Importação copia os dados e é rápida. DirectQuery consulta a fonte a cada interação: dado recente, resposta mais lenta.

## Modelo estrela
Fato no centro, dimensões em volta. O filtro vai da dimensão (lado 1) para o fato (lado muitos).

• 1:N é o relacionamento recomendado.
• Direção única é o padrão. A bidirecional pode gerar ambiguidade e lentidão.
• N:N pede cuidado: use uma tabela ponte.
• Só um relacionamento ativo entre duas tabelas. O inativo é usado com USERELATIONSHIP.

Tabela de datas: contínua, sem falhas, marcada como tabela de data. É a base das funções de tempo.

## Segurança
RLS (segurança em nível de linha): o papel filtra as linhas que cada usuário vê. Esconder uma página não protege os dados.

## Questões
Q: Um modelo tem a tabela fato Operações e a dimensão Instituição, ligadas em 1:N, com direção única. Ao selecionar uma instituição em um filtro, ocorre que
- nenhuma medida muda, pois a direção é única. :: A direção única permite o filtro da dimensão para o fato.
- as operações das demais instituições são apagadas. :: Filtro muda a visão, e não os dados.
- o relacionamento passa a ser de muitos para muitos. :: A seleção não altera a cardinalidade.
- só as instituições com operações continuam no modelo. :: Isso exigiria que o filtro fosse do fato para a dimensão.
+ só as operações dessa instituição entram nos cálculos. :: O filtro segue do lado 1 para o lado muitos.
E: Dimensão filtra fato. Pense no fluxo do 1 para o N.

Q: A tabela Pedidos tem data do pedido e data de entrega. As duas se relacionam com a tabela Calendário, mas só uma relação fica ativa, a do pedido. Para criar uma medida pela data de entrega, usa-se
- duas relações ativas entre as mesmas tabelas. :: O modelo permite apenas uma ativa entre elas.
+ CALCULATE com USERELATIONSHIP sobre a relação inativa. :: A função ativa a relação só durante aquele cálculo.
- a exclusão da relação pela data do pedido. :: Quebraria as medidas existentes.
- uma medida SUM simples sobre a coluna de valor. :: Usaria a relação ativa.
- a direção bidirecional na relação já ativa. :: Continuaria usando a data do pedido.
E: Relação inativa fica de reserva. A medida escolhe quando usá-la.

Q: Um painel precisa mostrar dados com atraso máximo de um minuto, e a base tem bilhões de linhas em um banco otimizado. O modo de conexão mais adequado e a sua desvantagem são, respectivamente,
- DirectQuery e impossibilidade de criar qualquer medida. :: Medidas são permitidas, com algumas limitações.
- Importação e maior dependência do banco em cada clique. :: Na importação, os cliques usam a cópia em memória.
- Importação e ausência de compressão dos dados no modelo. :: A importação comprime os dados.
+ DirectQuery e resposta mais lenta a cada interação. :: A consulta vai à fonte, sem cópia, mas depende do desempenho dela.
- DirectQuery e maior uso de memória com a cópia dos dados. :: Não há cópia completa nesse modo.
E: Importação: velocidade. DirectQuery: atualidade.

Q: Para que cada supervisor veja só as instituições da sua região, a equipe criou uma página para cada região e escondeu as demais. A crítica correta é que
- as páginas ocultas aumentam o tamanho do modelo de dados. :: Não é esse o risco principal.
- o controle deve ser feito com filtros visuais em cada página. :: Filtros visuais também não são segurança.
+ os dados continuam acessíveis, e o controle deve ser por RLS. :: Página oculta é organização visual, e não segurança.
- o controle deve ser feito com cores diferentes por região. :: Cor não restringe acesso.
- a solução está correta, pois o usuário não vê a página. :: Ele pode acessar os dados por outros caminhos.
E: Segurança fica no modelo. Aparência fica no relatório.

Q: Um modelo junta, em uma só tabela, operações, dados cadastrais das instituições e calendário, com centenas de colunas repetidas. A recomendação para o Power BI é
+ separar em fato e dimensões, no esquema estrela. :: Reduz a repetição, simplifica as medidas e melhora o desempenho.
- normalizar ao máximo, com dezenas de tabelas encadeadas. :: O excesso de tabelas aumenta as junções e a complexidade.
- duplicar a tabela para cada página do relatório. :: Aumenta o tamanho e o risco de divergência.
- manter a tabela única e criar relações bidirecionais. :: Não há com que relacionar uma tabela única.
- converter todas as colunas em texto para padronizar. :: Piora a compressão e impede cálculos.
E: Estrela: um fato, várias dimensões, filtros claros.

Q: A função que calcula o acumulado do ano devolve resultados vazios em alguns meses. A tabela de datas foi criada a partir das datas que aparecem nas vendas. A causa provável é que essa tabela
+ tem falhas, pois faltam os dias sem venda. :: Funções de tempo precisam de datas contínuas.
- deveria estar ligada a todas as colunas de texto. :: Não há relação com colunas de texto.
- não pode ser relacionada com a tabela de vendas. :: O relacionamento é necessário.
- só funciona com a relação de muitos para muitos. :: O correto é uma data para muitas vendas.
- deveria conter apenas o primeiro dia de cada mês. :: Criaria ainda mais falhas.
E: Crie o calendário completo, do primeiro ao último dia dos anos.

Q: No Power BI, a troca de “S. Paulo” por “São Paulo”, a remoção de colunas e a união de arquivos mensais, antes da carga no modelo, são feitas no
- RLS, com regras de acesso às linhas da tabela. :: RLS restringe o acesso.
- DAX, com medidas calculadas a cada interação do usuário. :: DAX calcula sobre o modelo já carregado.
- tema do relatório, com cores e fontes padronizadas. :: O tema trata da aparência.
+ Power Query, com etapas registradas e repetidas a cada atualização. :: É a camada de conexão e transformação.
- painel do serviço, com blocos fixados de vários relatórios. :: O painel exibe, e não transforma.
E: Transformar é no Power Query. Calcular é no DAX.

Q: Sobre a modelagem no Power BI, avalie as afirmativas a seguir.\nI. A relação bidirecional deve ser usada como padrão em todo o modelo.\nII. Uma tabela ponte ajuda a resolver relações de muitos para muitos.\nIII. No esquema estrela, medidas numéricas ficam no fato, e atributos, nas dimensões.\nEstá correto o que se afirma em
- I, apenas. :: O padrão recomendado é a direção única.
- III, apenas. :: A II também é verdadeira.
- I e II, apenas. :: A I é falsa.
+ II e III, apenas. :: Ponte para N:N e separação entre fato e dimensão.
- I, II e III. :: A I é falsa.
E: Bidirecional pode criar mais de um caminho de filtro.

## Flashcards
F: Importação ou DirectQuery?
V: Importação: cópia rápida. DirectQuery: consulta à fonte, dado recente.
F: Como usar uma relação inativa?
V: CALCULATE com USERELATIONSHIP.
F: O que é RLS?
V: Segurança em nível de linha: filtra o que cada papel vê.
F: Para onde vai o filtro em 1:N?
V: Do lado 1 (dimensão) para o lado muitos (fato).
