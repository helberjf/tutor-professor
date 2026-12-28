# 04. Modelagem relacional e normalização
@ 1 Modelagem conceitual, lógica e física; entidade-relacionamento; cardinalidade; integridade referencial; normalização e desnormalização.

## Três níveis
• Conceitual: entidades e relações, sem tecnologia.
• Lógico: tabelas, chaves e tipos, sem produto definido.
• Físico: índices, partições e armazenamento no SGBD.

## Chaves e cardinalidade
• Superchave: identifica, mesmo com sobra. Candidata: mínima. Primária: a escolhida.
• Estrangeira: aponta para a chave de outra tabela (integridade referencial). Pode ser nula, se a relação for opcional.
• 1:N: a chave vai para o lado N. N:N: cria tabela associativa.
• Entidade fraca: depende de outra para se identificar.

## Formas normais
• 1FN: valores atômicos, sem grupos repetidos.
• 2FN: 1FN e nenhum atributo depende só de parte da chave composta.
• 3FN: 2FN e nenhum atributo não chave depende de outro não chave (transitiva).
• FNBC: todo determinante é chave candidata.

Chave simples na 1FN já está na 2FN. Desnormalizar troca redundância por leitura mais rápida.

## Questões
Q: Na tabela VISTORIA(num_vistoria, cnpj, nome_empresa, data, nota), a chave é num_vistoria, e o CNPJ determina o nome da empresa. Todos os valores são atômicos. A forma normal mais alta atendida é a
- 1FN, pois o nome depende de parte da chave. :: A chave é simples e não tem partes.
- 3FN, pois a chave determina todos os atributos. :: O nome também depende do CNPJ, que não é chave.
+ 2FN, pois há dependência transitiva. :: Chave simples garante a 2FN, mas o nome depende da chave por meio do CNPJ.
- FNBC, pois todo determinante é uma chave. :: O CNPJ determina o nome e não é chave da tabela.
- 3FN, pois não há grupos repetidos na tabela. :: Isso garante só a 1FN.
E: Parte da chave: problema da 2FN. Não chave determina não chave: problema da 3FN.

Q: Na tabela ITEM(num_contrato, cod_produto, nome_produto, quantidade), a chave é {num_contrato, cod_produto}. O nome do produto depende só do código. Para chegar à 2FN, deve-se
+ mover nome_produto para uma tabela PRODUTO, com chave cod_produto. :: Elimina a dependência de parte da chave.
- mover quantidade para uma tabela PRODUTO, com chave cod_produto. :: A quantidade depende da chave inteira.
- incluir nome_produto na chave primária da tabela ITEM. :: Aumenta a chave e mantém a redundância.
- trocar a chave por num_contrato, sem o código do produto. :: O contrato pode ter vários produtos.
- repetir num_contrato na tabela PRODUTO, como chave primária. :: Criaria nova redundância.
E: O atributo vai morar com a parte da chave que o determina.

Q: Um auditor pode participar de várias fiscalizações, e cada fiscalização pode ter vários auditores, com a função exercida em cada uma. No modelo relacional, a função deve ficar
- nas duas tabelas, para acelerar as consultas. :: Repete o dado e não representa o par.
- na tabela de fiscalizações, como atributo de cada trabalho. :: Cada trabalho tem várias funções.
+ na tabela associativa, com as chaves de auditor e fiscalização. :: A função depende do par, e não de um dos lados.
- na chave estrangeira criada na tabela de auditores. :: Chave no lado do auditor permitiria só uma fiscalização.
- na tabela de auditores, como atributo de cada pessoa. :: A função muda conforme a fiscalização.
E: Atributo do relacionamento N:N mora na tabela associativa.

Q: A tabela OPERACAO tem chave estrangeira para INSTITUICAO, sem ação em cascata. Ao tentar excluir uma instituição que tem operações, o SGBD
- exclui a instituição e deixa nula a chave nas operações. :: Isso exigiria ON DELETE SET NULL.
+ rejeita a exclusão, para preservar a integridade referencial. :: Não pode sobrar operação apontando para o nada.
- exclui a instituição e todas as suas operações. :: Isso exigiria ON DELETE CASCADE.
- exclui a instituição e mantém as operações sem alteração. :: Violaria a integridade referencial.
- rejeita a exclusão, para preservar a integridade de domínio. :: Domínio trata dos valores permitidos na coluna.
E: Sem cascata, o filho segura o pai.

Q: Uma combinação de colunas identifica cada linha de forma única e não pode perder nenhuma coluna sem deixar de identificar. Ela não foi escolhida como a principal. Trata-se de uma chave
- substituta, também chamada de artificial. :: É gerada pelo sistema, sem sentido de negócio.
- estrangeira, também chamada de externa. :: Estrangeira aponta para outra tabela.
- parcial, também chamada de discriminadora. :: É usada em entidade fraca.
+ candidata, também chamada de alternativa. :: É única e mínima, mas não foi a escolhida.
- primária, também chamada de principal. :: O enunciado diz que não foi escolhida.
E: Candidata que não foi eleita é alternativa.

Q: Uma consulta frequente junta seis tabelas normalizadas e está lenta, mesmo com índices adequados. A equipe decide guardar o nome da instituição também na tabela de operações. O custo dessa decisão é
- perder o ganho de leitura por causa da redundância. :: A leitura tende a melhorar, com menos junções.
- transformar a tabela em um banco não relacional. :: O modelo continua relacional.
- impedir o uso de chave primária na tabela alterada. :: A chave continua possível.
- elevar a forma normal da tabela de operações. :: A redundância reduz a forma normal.
+ precisar atualizar o nome em mais de um lugar. :: Redundância cria risco de inconsistência.
E: Desnormalizar é escolha consciente: leitura melhor, escrita mais delicada.

Q: Em um projeto, a equipe já definiu tabelas, colunas e chaves. Agora decide o particionamento por mês e os índices para o PostgreSQL. Essa decisão pertence ao modelo
- externo, que define as visões de cada usuário. :: Trata da apresentação dos dados.
- lógico, que define as tabelas e as chaves. :: Essa etapa já foi concluída.
+ físico, que depende do SGBD escolhido. :: Trata de armazenamento e acesso.
- dimensional, que separa fatos e dimensões. :: É outro tipo de modelagem, para análise.
- conceitual, que descreve entidades e relações. :: É a visão sem tecnologia.
E: Índice, partição e tablespace: físico.

Q: Sobre a modelagem relacional, avalie as afirmativas a seguir.\nI. Uma tabela na 1FN com chave primária simples está na 2FN.\nII. Uma chave estrangeira pode aceitar valor nulo.\nIII. Uma relação na 3FN está sempre na FNBC.\nEstá correto o que se afirma em
- I, apenas. :: A II também é verdadeira.
- II, apenas. :: A I também é verdadeira.
+ I e II, apenas. :: Sem chave composta não há dependência parcial, e a relação pode ser opcional.
- I e III, apenas. :: A III é falsa.
- II e III, apenas. :: Um determinante não chave pode determinar parte de uma chave.
E: FNBC é mais rigorosa que a 3FN.

## Flashcards
F: 2FN elimina o quê?
V: Dependência de parte da chave composta.
F: 3FN elimina o quê?
V: Dependência transitiva entre atributos não chave.
F: Onde fica a chave em 1:N?
V: No lado N.
F: Superchave ou candidata?
V: A candidata é uma superchave mínima.
F: O que é a FNBC?
V: Todo determinante é chave candidata.
