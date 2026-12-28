# 02. Chaves, integridade e normalização
@ Letramento 1.4 e 1.7. Chaves primárias e estrangeiras; integridade referencial, redundância e normalização.

## Chave primária
Identifica cada linha sem repetição. Não aceita valor repetido nem nulo. Pode ter mais de uma coluna (chave composta). Matrícula serve. Nome não serve, pois há homônimos.

## Chave estrangeira e integridade referencial
Chave estrangeira é a coluna que aponta para a chave primária de outra tabela, ou da mesma.

Integridade referencial: todo valor da chave estrangeira precisa existir na tabela apontada, ou ser nulo, quando permitido. O SGBD então impede:
• lotar um servidor em setor que não existe;
• apagar um setor que ainda tem servidores, salvo regra diferente, como apagar em cascata.

Chave estrangeira pode repetir. Vários servidores têm o mesmo setor.

## Redundância e anomalias
Redundância é guardar o mesmo dado em vários lugares. Causa três problemas:
• atualização: muda em um lugar e não em outro;
• inclusão: não se cadastra um setor sem ter um servidor;
• exclusão: apagar o último servidor apaga o setor junto.

## Normalização
Organiza as tabelas para reduzir redundância e anomalias.
• 1ª forma normal: um só valor em cada célula.
• 2ª: tudo depende da chave inteira, e não de parte dela.
• 3ª: nenhum campo comum depende de outro campo comum.

Normalizar costuma aumentar o número de tabelas. A finalidade é a consistência, e não a rapidez de toda consulta.

## Questões
Q: Na tabela VISITANTE, um técnico precisa escolher a chave primária. Há as colunas nome, telefone, número do CPF e cidade. Todos os visitantes têm CPF. A escolha mais adequada é
- o telefone, pois é um número. :: Pode ser compartilhado, mudar ou faltar.
- o nome junto com a cidade, pois a chave precisa ser composta. :: A chave composta é possível, mas não obrigatória, e essa ainda pode repetir.
- a cidade, pois agrupa os visitantes. :: Repete-se em muitas linhas.
+ o número do CPF, pois não se repete nem fica vazio. :: Atende às duas exigências da chave primária.
- o nome, pois identifica a pessoa. :: Duas pessoas podem ter o mesmo nome.
E: Chave primária: única e nunca nula.

Q: A tabela BEM tem a coluna cod_setor, chave estrangeira que aponta para a tabela SETOR. Um usuário tenta cadastrar um bem com o código 99, que não existe em SETOR. Com a integridade referencial ativa, o SGBD
- cria automaticamente o setor 99, com os demais campos vazios. :: O SGBD não inventa registros para satisfazer a regra.
- rejeita, pois chave estrangeira não pode se repetir. :: Ela pode repetir. O problema é não existir o setor.
- aceita, pois a regra só vale para exclusões. :: Vale para inclusão, alteração e exclusão.
- aceita a inclusão e marca o bem como pendente. :: A restrição impede a gravação.
+ rejeita a inclusão, pois o setor referenciado não existe. :: Toda chave estrangeira não nula deve ter correspondente na tabela apontada.
E: Integridade referencial: não se aponta para o que não existe.

Q: Uma planilha traz, em cada linha, o bem, o nome do setor e o telefone do setor. O telefone do setor de Compras mudou, mas foi alterado em apenas 12 das 40 linhas. O problema descrito é
- a anomalia de exclusão, causada pela falta de chave. :: Nada foi apagado.
+ a anomalia de atualização, causada pela redundância. :: O mesmo dado estava em 40 lugares, e parte ficou desatualizada.
- a anomalia de inclusão, causada pela falta de registro. :: O problema não ocorreu ao cadastrar.
- o excesso de normalização, causado pela divisão em tabelas. :: É o contrário: os dados estão todos em uma tabela.
- a quebra da integridade referencial, causada pela chave nula. :: O caso não envolve referência a registro que não existe.
E: Dado repetido precisa mudar em todos os lugares. Quando não muda, há divergência.

Q: Para resolver o caso do telefone repetido em cada linha da tabela de bens, a medida que segue a normalização é
- proibir a mudança de telefone depois do cadastro. :: Não elimina a redundância e impede a correção.
+ criar a tabela SETOR, com o telefone, e só citá-la em BEM. :: O telefone depende do setor, e não do bem.
- juntar o nome e o telefone do setor em uma só coluna. :: Piora: a célula passa a ter mais de um valor.
- usar o telefone como chave primária da tabela BEM. :: Vários bens têm o mesmo telefone.
- criar na tabela BEM uma coluna para cada telefone do setor. :: Aumenta a repetição.
E: Campo que depende de outro campo comum vai para tabela própria.

Q: Avalie as afirmativas sobre chaves e assinale (V) ou (F).\n( ) Uma chave primária pode ser formada por mais de uma coluna.\n( ) Uma chave estrangeira não pode ter valores repetidos.\n( ) Uma tabela pode ter mais de uma chave estrangeira.\nAs afirmativas são, respectivamente,
- V, V e V. :: Vários servidores podem apontar para o mesmo setor.
- V, F e F. :: Uma tabela pode apontar para várias outras.
+ V, F e V. :: A chave pode ser composta. A estrangeira repete, e pode haver várias.
- F, V e F. :: As três avaliações estão invertidas.
- F, F e V. :: A chave primária composta existe.
E: Quem não repete é a chave primária.

Q: Um analista afirma que normalizar um banco “sempre deixa qualquer consulta mais rápida”. A afirmação é
- incorreta, pois a normalização aumenta a redundância. :: Ela a reduz.
- correta, pois a normalização elimina as chaves estrangeiras. :: Ela costuma criar novas chaves estrangeiras.
- incorreta, pois a normalização só se aplica a bancos sem tabelas. :: As formas normais são do modelo relacional.
+ incorreta, pois consultas podem exigir mais junções. :: Mais tabelas podem significar mais junções na leitura.
- correta, pois tabelas menores sempre são lidas em menos tempo pelo SGBD. :: A consulta pode precisar juntar várias delas.
E: Normalizar busca consistência. Velocidade é outra questão.

## Flashcards
F: Duas exigências da chave primária?
V: Não repetir e não ser nula.
F: O que é integridade referencial?
V: Toda chave estrangeira não nula deve existir na tabela apontada.
F: Quais são as três anomalias da redundância?
V: De inclusão, de atualização e de exclusão.
F: O que exige a 1ª forma normal?
V: Um único valor em cada célula.
F: Chave estrangeira pode repetir?
V: Sim.
