# 01. Banco de dados, SGBD e modelagem
@ Letramento 1.1 a 1.3. Conceitos de banco de dados e SGBD; tabelas, registros, campos, atributos e relacionamentos; modelagem: entidades, atributos, relacionamentos e cardinalidade.

## Banco de dados e SGBD
Banco de dados é um conjunto organizado de dados relacionados. O SGBD é o programa que cria, guarda, protege e consulta esses dados. MySQL, PostgreSQL, Oracle e SQL Server são SGBD.

O SGBD cuida de:
• acesso de vários usuários ao mesmo tempo;
• permissões;
• cópia e recuperação;
• regras de integridade;
• independência: o programa não precisa saber como os dados estão gravados no disco.

## Tabela, registro e campo
No modelo relacional, os dados ficam em tabelas.
• Linha: registro ou tupla. Representa um item, como um servidor.
• Coluna: campo ou atributo. Representa uma característica, como a matrícula.
• Domínio: os valores aceitos em uma coluna.

Dado é o valor bruto: 38,5. Informação é o dado com contexto: a temperatura da sala do cofre é 38,5 °C.

## Entidade, atributo e relacionamento
O modelo entidade-relacionamento é o desenho feito antes das tabelas.
• Entidade: algo sobre o qual se guardam dados, como Servidor e Setor.
• Atributo: propriedade da entidade, como nome.
• Relacionamento: ligação entre entidades, como “trabalha em”.

## Cardinalidade
Diz quantos itens de um lado se ligam a quantos do outro.
• 1:1: um servidor tem um crachá ativo, e o crachá é de um servidor.
• 1:N: um setor tem muitos servidores, e cada servidor está em um setor.
• N:N: um servidor faz muitos cursos, e cada curso tem muitos servidores.

No 1:N, a chave do lado 1 vai para a tabela do lado N. O N:N exige uma tabela intermediária.

## Questões
Q: Um órgão guardava o cadastro de bens em planilhas soltas e passou a usar um SGBD. Um ganho que decorre diretamente do uso do SGBD é
- a obrigação de gravar todos os dados em uma única tabela. :: O usual é o contrário: várias tabelas relacionadas.
- a eliminação da necessidade de cópias de segurança dos dados. :: O SGBD ajuda a fazer cópias, mas não as dispensa.
+ o controle do acesso simultâneo de vários usuários. :: É função típica do SGBD coordenar acessos concorrentes.
- a dispensa de definir quais usuários podem alterar cada tabela. :: As permissões continuam necessárias e são definidas no SGBD.
- a garantia de que os dados digitados correspondem à realidade. :: O sistema valida formato e regras, e não a verdade do que se digita.
E: SGBD é o programa que administra o banco: acesso, integridade, segurança e recuperação.

Q: Na tabela SERVIDOR, cada linha traz matrícula, nome e data de ingresso de uma pessoa. Nessa tabela, “data de ingresso” e o conjunto de dados de uma pessoa são, respectivamente,
- um registro e um atributo. :: Inverte linha e coluna.
- uma tupla e um campo. :: Tupla é a linha, e não a coluna.
+ um atributo e um registro. :: Coluna é atributo ou campo. Linha é registro ou tupla.
- um campo e uma chave estrangeira. :: Chave estrangeira aponta para outra tabela.
- uma entidade e um domínio. :: Entidade é Servidor. Domínio são os valores aceitos em uma coluna.
E: Coluna = campo = atributo. Linha = registro = tupla.

Q: Em um sistema de capacitação, cada servidor pode fazer vários cursos, e cada curso pode ter vários servidores. Para representar isso em um banco relacional, a solução adequada é
- repetir os dados do servidor em cada linha da tabela de cursos. :: Gera redundância e risco de dados divergentes.
- incluir a chave do servidor na tabela de cursos. :: Cada curso só poderia ter um servidor.
- incluir a chave do curso na tabela de servidores. :: Cada servidor só poderia ter um curso.
- criar uma coluna por curso na tabela de servidores. :: A tabela mudaria a cada novo curso e teria muitos vazios.
+ criar uma tabela com as chaves de servidor e de curso. :: O relacionamento N:N é desfeito em dois 1:N por essa tabela.
E: Muitos para muitos pede uma tabela de ligação.

Q: O modelo de dados de um almoxarifado traz as regras: “cada material pertence a uma única classe” e “cada classe reúne vários materiais”. A cardinalidade entre CLASSE e MATERIAL e o local da chave estrangeira são, respectivamente,
- 1:1, em qualquer das tabelas. :: Uma classe reúne vários materiais.
- N:1, na tabela de classes. :: A ordem foi invertida, e a chave está no lado errado.
- 1:N, na tabela de classes. :: Assim, cada classe teria um só material.
- N:N, em uma tabela intermediária. :: Seria o caso se um material tivesse várias classes.
+ 1:N, na tabela de materiais. :: O lado N recebe a chave do lado 1.
E: No 1:N, a chave estrangeira fica no lado N.

Q: Sobre dado, informação e banco de dados, considere:\nI. O número 1420, isolado, é um dado.\nII. “O setor de protocolo recebeu 1.420 documentos em maio” é uma informação.\nIII. Banco de dados e SGBD são a mesma coisa.\nEstá correto o que se afirma em
- I, II e III. :: A III confunde os dados com o programa.
- II e III, apenas. :: O banco é o conjunto de dados, e o SGBD, o programa.
- II, apenas. :: A I também está certa.
+ I e II, apenas. :: O contexto transforma dado em informação. O SGBD é o programa que administra o banco.
- I, apenas. :: A II também está certa: traz contexto e significado.
E: Dado + contexto = informação.

Q: Ao desenhar o modelo entidade-relacionamento de um sistema de visitantes, um técnico listou: Visitante, Nome, Visita, Documento de identidade e Horário de entrada. São candidatos naturais a entidade
- Documento de identidade e Horário de entrada. :: São atributos do visitante e da visita.
- Visita e Horário de entrada. :: O horário é atributo da visita.
- Visitante e Nome. :: O nome é atributo do visitante.
+ Visitante e Visita. :: São coisas sobre as quais se guardam dados. Os demais são características delas.
- Nome e Documento de identidade. :: São atributos do visitante.
E: Entidade tem atributos. Atributo descreve uma entidade.

## Flashcards
F: O que é SGBD?
V: O programa que cria, protege, administra e consulta o banco de dados.
F: Linha e coluna de uma tabela têm quais outros nomes?
V: Linha: registro ou tupla. Coluna: campo ou atributo.
F: O que é cardinalidade?
V: Quantos itens de uma entidade se ligam a quantos da outra.
F: No 1:N, onde fica a chave estrangeira?
V: Na tabela do lado N.
F: Como representar N:N em tabelas?
V: Com uma tabela intermediária.
