# 04. Metadados, dados mestres e produtos de dados
@ 7 Gestão de metadados, dados mestres e de referência, catálogo, glossário, linhagem, acesso, compartilhamento, ciclo de vida e produtos de dados.

## Onde achar cada resposta
• Glossário de negócio: o que o termo significa. “O que é inadimplência?”
• Dicionário de dados: detalhe técnico do campo: tipo, tamanho, domínio.
• Catálogo: inventário pesquisável das bases, com dono, descrição e classificação.
• Linhagem: de onde o dado veio e por quais transformações passou.

Linhagem responde a duas perguntas: de onde veio este número (origem) e quem é afetado se eu mudar este campo (impacto).

## Mestre, referência e transação
• Dado mestre: entidade central do negócio, usada por muitos sistemas: cliente, instituição, servidor.
• Dado de referência: lista de valores que classifica outros: países, moedas, tipo de operação.
• Dado transacional: evento, como um pagamento.

A gestão de dados mestres (MDM) cria o registro único confiável, chamado registro de ouro (golden record).

## Produto e ciclo de vida
Produto de dados é um conjunto pronto para uso, com dono, documentação, qualidade medida, forma de acesso e consumidores conhecidos.

Compartilhar exige finalidade, base legal, classificação, controle de acesso e registro. Ao fim do prazo de guarda, o dado é descartado de forma segura ou arquivado.

## Questões
Q: Um diretor pergunta por que a taxa de inadimplência do painel mudou depois da última atualização. A equipe precisa identificar as tabelas de origem e as transformações aplicadas até o painel. O recurso de governança mais adequado é
- o dicionário de dados. :: Detalha campos, sem mostrar o fluxo completo.
+ a linhagem de dados. :: Ela mostra o caminho do dado, da origem ao consumo.
- o glossário de negócio. :: Explica o conceito de inadimplência, e não o caminho do dado.
- o cadastro de dados mestres. :: Unifica entidades, sem explicar transformações.
- a classificação da informação. :: Define o nível de sigilo.
E: “De onde veio?” e “por onde passou?” são perguntas de linhagem.

Q: Em uma base de operações de câmbio, há a tabela de instituições autorizadas, a lista de códigos de moeda e o registro de cada operação fechada. Esses dados são, respectivamente,
- de referência, transacionais e mestres. :: Nenhum dos três está na posição certa.
- mestres, transacionais e de referência. :: Moeda não é evento, e operação não é lista de classificação.
- transacionais, de referência e mestres. :: Os extremos estão trocados.
+ mestres, de referência e transacionais. :: Entidade central, lista de classificação e evento.
- de referência, mestres e transacionais. :: Instituição é entidade central, e código de moeda é classificação.
E: Mestre: sobre quem. Referência: classificado como. Transacional: o que aconteceu.

Q: Três sistemas guardam o mesmo cliente com endereços diferentes. O projeto de MDM comparou os registros, identificou que são da mesma pessoa e, por regras de prioridade entre as fontes, formou um único registro confiável. Esse resultado é conhecido como
- registro órfão. :: É o que aponta para uma entidade inexistente.
- registro fantasma. :: Está ligado à concorrência em transações.
- registro de auditoria. :: Guarda ações feitas no sistema.
- registro de operações de tratamento. :: É o documento exigido pela LGPD.
+ registro de ouro. :: É a versão consolidada e confiável da entidade.
E: MDM faz o encontro dos registros e aplica regras para escolher o melhor valor.

Q: A equipe pretende mudar o tipo de um campo na tabela de origem. Antes, quer saber quais relatórios, modelos e integrações deixariam de funcionar. A análise necessária é a de
- maturidade, com a nota do programa de governança. :: Avalia a organização, e não o campo.
- causa-raiz, com a linhagem lida do consumo para a origem. :: Esse sentido explica a origem de um número.
+ impacto, com a linhagem lida da origem para o consumo. :: Seguir o fluxo para a frente mostra os dependentes.
- completude, com a contagem de nulos do campo. :: Mede qualidade, e não dependência.
- perfilamento, com o exame dos valores do campo. :: Mostra o conteúdo, e não os dependentes.
E: Para a frente, impacto. Para trás, origem.

Q: Uma equipe publicou uma tabela no repositório e passou a chamá-la de “produto de dados”. Não há dono, descrição, meta de qualidade nem canal para dúvidas. A crítica correta é que um produto de dados
+ exige responsável, documentação e qualidade. :: É o que diferencia o produto de uma tabela solta.
- deve ser vendido a clientes externos à organização. :: O consumidor pode ser interno.
- deve conter somente dados agregados. :: Pode conter dados detalhados, se a finalidade permitir.
- exige apenas que a tabela esteja no formato Parquet. :: O formato não define o produto.
- deve ficar sob a responsabilidade exclusiva da TI. :: O responsável costuma estar no domínio de negócio.
E: Tratar dado como produto é assumir compromisso com quem o usa.

Q: Um analista novo quer saber se já existe uma base com dados de cooperativas, quem responde por ela, qual é o seu nível de sigilo e como pedir acesso. A ferramenta que deve reunir essas respostas é o
- log de transações. :: Registra alterações para recuperação do banco.
+ catálogo de dados. :: É o inventário pesquisável, com dono, descrição, classificação e acesso.
- modelo dimensional. :: Organiza fatos e dimensões para análise.
- glossário de negócio. :: Traz o significado dos termos, e não o inventário das bases.
- plano de continuidade. :: Trata de interrupções.
E: Catálogo encontra. Glossário define. Dicionário detalha.

Q: Uma base de reclamações com dados pessoais atingiu o prazo de guarda previsto na tabela de temporalidade, e não há obrigação legal de conservá-la. A área quer mantê-la “para o caso de ser útil”. A orientação correta é
- manter a base, pois armazenar custa pouco. :: Custo baixo não é justificativa para guardar dado pessoal.
- apagar a base e também o registro do descarte. :: O registro é necessário para prestar contas.
- mover a base para um servidor sem controle de acesso. :: Aumenta o risco e não encerra o tratamento.
- renomear a base e reiniciar a contagem do prazo. :: É uma forma de burlar a regra de guarda.
+ descartar de forma segura e registrar o descarte. :: Finalidade encerrada e prazo vencido levam à eliminação, com prova.
E: Ciclo de vida tem fim. “Pode ser útil” não é finalidade.

Q: Sobre metadados, avalie as afirmativas a seguir.\nI. O horário da última carga e a quantidade de linhas processadas são metadados operacionais.\nII. O tipo e o tamanho de uma coluna são metadados técnicos.\nIII. A definição de “cliente ativo” aprovada pela área é metadado de negócio.\nEstá correto o que se afirma em
- I, apenas. :: As outras duas também são verdadeiras.
- II, apenas. :: A I e a III também são verdadeiras.
- I e II, apenas. :: A III também é verdadeira.
- II e III, apenas. :: A I também é verdadeira.
+ I, II e III. :: Execução, estrutura e significado, nessa ordem.
E: Operacional: como rodou. Técnico: como é feito. Negócio: o que significa.

## Flashcards
F: Catálogo, glossário e dicionário?
V: Catálogo encontra a base. Glossário define o termo. Dicionário detalha o campo.
F: Dado mestre ou de referência?
V: Mestre: entidade central. Referência: lista que classifica.
F: O que é golden record?
V: O registro único e confiável criado pelo MDM.
F: Para que serve a linhagem?
V: Mostrar origem, transformações e impacto de mudanças.
